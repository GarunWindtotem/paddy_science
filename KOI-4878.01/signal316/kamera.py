"""Pixelkontrolle des langen Suchtreffers. Im KOI-Ordner mit python -m signal316.kamera."""

import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure

from archiv import DATA, ROOT, filename, verify


OUT = Path(__file__).resolve().parent / "ergebnisse"
EPOCHS = ROOT / "blind" / "ergebnisse" / "langsignal.csv"
RB_BITS = 131072 | 262144
INK = "#14334e"
MUTED = "#45647e"
BLUE = "#1470ad"
ORANGE = "#c84912"


def mad(a):
    a = np.asarray(a)
    return 1.4826 * np.median(np.abs(a - np.median(a, axis=0)), axis=0)


@dataclass
class Window:
    left: np.ndarray
    inside: np.ndarray
    right: np.ndarray
    alpha: float

    def images(self, series):
        baseline = (1 - self.alpha) * series[self.left].mean(axis=0)
        baseline += self.alpha * series[self.right].mean(axis=0)
        return baseline, baseline - series[self.inside].mean(axis=0)


def window(hours, cadence_h, flank=6):
    """Gleiche Gewichte und Mindestabdeckung wie in blind.suche.local_depths."""
    left = np.flatnonzero((-flank - 12 <= hours) & (hours <= -flank))
    inside = np.flatnonzero(np.abs(hours) <= 4)
    right = np.flatnonzero((flank <= hours) & (hours <= flank + 12))
    if len(inside) * cadence_h < 4.8 or min(len(left), len(right)) * cadence_h < 6:
        return None
    a, b, c = (hours[i].mean() for i in (left, inside, right))
    return Window(left, inside, right, (b - a) / (c - a))


def depth(base, loss):
    return 1e6 * loss.sum() / base.sum()


def light_profile(hours, counts, w):
    """Lokale Referenz für die Darstellung der Einzelmessungen."""
    x = [hours[s].mean() for s in (w.left, w.right)]
    y = [counts[s].mean() for s in (w.left, w.right)]
    selection = abs(hours) <= 18
    h = hours[selection]
    reference = y[0] + (h - x[0]) * (y[1] - y[0]) / (x[1] - x[0])
    return h, 1e6 * (counts[selection] / reference - 1)


def spatial(base, loss, xy):
    """Echte Bildverschiebung und Rest der flussproportionalen Vorlage."""
    position = base @ xy / base.sum()
    residual = loss - base * loss.sum() / base.sum()
    # Das erste Moment der Restkarte ist unabhängig vom Koordinatenursprung.
    moment = residual @ (xy - position)
    shift = -moment / (base - loss).sum()
    return position, residual, moment, shift


def control_centers(t, epoch):
    """Tägliche Vergleichsfenster ohne Kontakt zum Ereignis oder zu Lücken > 6 h."""
    gaps = np.flatnonzero(np.diff(t) > 6 / 24)
    for day in range(int(np.ceil(t[0] + .75 - epoch)), int(np.floor(t[-1] - .75 - epoch)) + 1):
        center = epoch + day
        if abs(day) >= 2 and not np.any((t[gaps] < center + .75) & (t[gaps + 1] > center - .75)):
            yield center


def pointing_test(event, controls):
    """Lineare Abhängigkeit der Tiefe von der Bildbewegung, nur an Kontrollen geschätzt."""
    fields = ("pointing_x_mpix", "pointing_y_mpix")
    x = np.array([[c[k] for k in fields] for c in controls])
    y = np.array([c["pixels_ppm"] for c in controls])
    coeff = np.linalg.lstsq(x, y, rcond=None)[0]
    predicted = np.array([event[k] for k in fields]) @ coeff
    return dict(motion_prediction_ppm=predicted, motion_adjusted_ppm=event["pixels_ppm"] - predicted)


@dataclass
class Stamp:
    times: np.ndarray
    flux: np.ndarray
    sap: np.ndarray
    background: np.ndarray
    motion: np.ndarray
    coordinates: np.ndarray
    aperture: np.ndarray
    core: np.ndarray
    cadence_h: float

    def measure(self, center):
        w = window(24 * (self.times - center), self.cadence_h)
        if w is None:
            return None
        base, loss = w.images(self.flux)
        a = self.aperture
        rest = a & ~self.core
        dp = depth(base[a], loss[a])
        pos, residual, moment, shift = spatial(base[a], loss[a], self.coordinates[a])
        _, drift = w.images(self.motion)
        _, background = w.images(self.background)
        peak = self.coordinates[np.argmax(loss)]
        row = dict(
            grid_bkjd=center, n_left=len(w.left), n_inside=len(w.inside), n_right=len(w.right),
            pixels_ppm=dp, sap_ppm=depth(*w.images(self.sap)), all_pixels_ppm=depth(base, loss),
            core_fraction=base[self.core].sum() / base[a].sum(),
            core_ppm=depth(base[self.core], loss[self.core]), rest_ppm=depth(base[rest], loss[rest]),
            loss_e_s=loss[a].sum(), core_loss_e_s=loss[self.core].sum(),
            reference_x=pos[0], reference_y=pos[1], max_loss_x=peak[0], max_loss_y=peak[1],
            shift_x_mpix=1000 * shift[0], shift_y_mpix=1000 * shift[1],
            pointing_x_mpix=-1000 * drift[0], pointing_y_mpix=-1000 * drift[1],
            shift_mpix=1000 * np.linalg.norm(shift), pointing_mpix=1000 * np.linalg.norm(drift),
            background_ppm=1e6 * background / base[a].sum(),
            residual_e_s=np.linalg.norm(residual),
            moment_x=moment[0], moment_y=moment[1],
        )
        return row, base, loss


def analyze(q, epoch):
    with fits.open(DATA / filename(q, True)) as f, fits.open(DATA / filename(q)) as lc:
        d, light = f[1].data, lc[1].data
        for file in (f, lc):
            if file[0].header["KEPLERID"] != 11804437 or file[0].header["QUARTER"] != q:
                raise ValueError(f"Unerwartetes FITS-Produkt für Q{q}")
        for field in ("CADENCENO", "TIME", "QUALITY"):
            comparison = light["SAP_QUALITY" if field == "QUALITY" else field]
            if not np.array_equal(d[field], comparison, equal_nan=True):
                raise ValueError(f"Unterschiedliches {field} in Q{q}")

        mask = f[2].data
        observed = (mask & 1) != 0
        aperture = (mask[observed] & 2) != 0
        xy = np.argwhere(observed)[:, ::-1]
        good = (d["QUALITY"] == 0) & np.isfinite(d["TIME"])
        t = d["TIME"][good].astype(float)
        cube = d["FLUX"][good][:, observed].astype(float)
        sap = light["SAP_FLUX"][good].astype(float)
        bkg = d["FLUX_BKG"][good][:, observed][:, aperture].astype(float).sum(axis=1)
        motion = np.column_stack([d[k][good] for k in ("POS_CORR1", "POS_CORR2")]).astype(float)
        if not (np.all(np.diff(t) > 0) and all(np.isfinite(v).all() for v in (cube, sap, bkg, motion))):
            raise ValueError(f"Fehlende oder ungeordnete Daten in Q{q}")
        core = np.zeros_like(aperture)
        order = np.argsort(np.median(cube[:, aperture], axis=0))
        core[np.flatnonzero(aperture)[order[-4:]]] = True
        stamp = Stamp(t, cube, sap, bkg, motion, xy, aperture, core, f[1].header["TIMEDEL"] * 24)
        sky = [f[0].header[k] for k in ("RA_OBJ", "DEC_OBJ")]
        catalog = WCS(f[2].header, naxis=2).all_world2pix([sky], 0)[0]
        h = (t - epoch) * 24
        rb = (d["QUALITY"] & RB_BITS) != 0
        rb_h = 24 * (d["TIME"][rb] - epoch)
        summary = dict(
            quarter=q, grid_bkjd=epoch, channel=f[0].header["CHANNEL"],
            n_inside=int((abs(h) <= 4).sum()), n_pixels=len(xy), n_aperture=aperture.sum(),
            max_gap_h=np.diff(h)[(h[:-1] < 18) & (h[1:] > -18)].max(),
            max_sap_error_e_s=np.max(np.abs(cube[:, aperture].sum(axis=1) - sap)),
            rb_inside=int((abs(rb_h) <= 4).sum()),
            rb_flanks=int(((abs(rb_h) >= 6) & (abs(rb_h) <= 18)).sum()),
            catalog_x=catalog[0], catalog_y=catalog[1],
        )
        if summary["max_sap_error_e_s"] > 0.05:
            raise ValueError(f"Pixelsumme und SAP weichen in Q{q} ab")
        target = stamp.measure(epoch)
        if target is None:
            return summary, [], [], None
        event, base, loss = target
        summary.update(event)
        controls, maps = [], []
        for center in control_centers(t, epoch):
            test = stamp.measure(center)
            if test:
                controls.append(dict(quarter=q, **test[0]))
                maps.append(test[2])
        summary["n_controls"] = len(controls)
        summary.update(pointing_test(event, controls))
        for key in ("pixels_ppm", "core_ppm", "rest_ppm", "background_ppm", "shift_x_mpix", "shift_y_mpix",
                    "shift_mpix", "pointing_mpix", "residual_e_s"):
            v = np.array([c[key] for c in controls])
            summary[key + "_median"] = np.median(v)
            summary[key + "_mad"] = mad(v)
            summary[key + "_ge"] = int((v >= event[key]).sum())

        # Restmomente auf den beobachteten Gesamtverlust skalieren. Keine Division
        # durch die nahe null liegenden, teils negativen Kontrollverluste.
        xy_keys = ("moment_x", "moment_y")
        offset = np.array([event[k] for k in xy_keys]) / event["loss_e_s"]
        ctrl_offsets = np.array([[c[k] for k in xy_keys] for c in controls]) / event["loss_e_s"]
        summary["loss_offset_x"], summary["loss_offset_y"] = offset
        summary["loss_offset_pix"] = np.linalg.norm(offset)
        summary["ctrl_offset_p68_pix"] = np.quantile(np.linalg.norm(ctrl_offsets, axis=1), .68)
        summary["peak_catalog_pix"] = np.linalg.norm(xy[np.argmax(loss)] - catalog)
        summary["reference_catalog_pix"] = np.linalg.norm([event["reference_x"], event["reference_y"]] - catalog)

        # Sensitivität gegenüber der Referenzzeit und den Nachbarn von Bandartefakten.
        wide = window(h, stamp.cadence_h, flank=9)
        if wide:
            summary["outer_ppm"] = depth(*wide.images(cube[:, aperture]))
        for pad in (1, 2):
            keep = np.ones(len(h), dtype=bool)
            for flagged in rb_h[abs(rb_h) <= 18 + pad]:
                keep &= abs(h - flagged) > pad
            clean = window(h[keep], stamp.cadence_h)
            if clean:
                summary[f"rb_pad_{pad}h_ppm"] = depth(*clean.images(cube[keep][:, aperture]))
                summary[f"rb_pad_{pad}h_n"] = len(clean.inside)

        expected = base * event["pixels_ppm"] / 1e6
        scatter = mad(maps)
        pixels = [dict(quarter=q, x=x, y=y, in_aperture=int(aperture[i]), core=int(core[i]),
                       base_e_s=base[i], loss_e_s=loss[i], scaled_e_s=expected[i], mad_e_s=scatter[i])
                  for i, (x, y) in enumerate(xy)]
        profile = light_profile(h, cube[:, aperture].sum(axis=1), window(h, stamp.cadence_h))
        images = (observed, aperture, catalog, base, loss, expected, profile, rb_h[abs(rb_h) <= 18])
        return summary, controls, pixels, images


def decimal(value, digits=1):
    return f"{value:.{digits}f}".replace(".", ",")


def heading(fig, title, caption):
    fig.text(.045, .963, title, fontsize=21, weight="bold", color=INK, va="top")
    fig.text(.046, .917, caption, fontsize=11, color=MUTED, va="top")


def edge(ax, mask):
    """Tatsächliche Pixelkanten statt schräger Konturen an den Ecken."""
    for y, x in np.argwhere(mask):
        for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            if (0 <= x + dx < mask.shape[1] and 0 <= y + dy < mask.shape[0]
                    and mask[y + dy, x + dx]):
                continue
            xx, yy = x + dx / 2, y + dy / 2
            ax.plot([xx - dy / 2, xx + dy / 2], [yy - dx / 2, yy + dx / 2], lw=1.5, color=INK)


def plot_images(images):
    fig = Figure(figsize=(12, 12.2))
    heading(fig, "Wo auf dem Detektor fehlt Licht?",
            "KIC 11804437   /   316,855 Tage     •     Umriss = Kepler-Apertur     •     Kreuz = Katalogposition laut WCS")
    grid = fig.add_gridspec(3, 3, left=.17, right=.97, top=.827, bottom=.155, wspace=.12, hspace=.23)
    colors = LinearSegmentedColormap.from_list("loss", ["#205f9b", "#fbfcfe", "#cc4212"])
    titles = ["Helligkeit vor und danach", "Gemessener Lichtverlust", "Bei gleicher relativer Tiefe"]
    for i, (row, (observed, aperture, catalog, base, loss, expected, *_)) in enumerate(images):
        mask = np.zeros_like(observed)
        mask[observed] = aperture
        axes = [fig.add_subplot(grid[i, j]) for j in range(3)]
        for j, (ax, values) in enumerate(zip(axes, (base / 1000, loss, expected))):
            arr = np.full(mask.shape, np.nan)
            arr[observed] = values
            ax.set_facecolor("#e3eaf0")
            if j == 0:
                light = ax.imshow(arr, origin="lower", cmap="Blues", vmin=0, vmax=55)
            else:
                difference = ax.imshow(arr, origin="lower", cmap=colors, vmin=-13, vmax=13)
            edge(ax, mask)
            for col, size in (("white", 4.5), (INK, 2)):
                ax.plot(*catalog, marker="+", color=col, markersize=14, mew=size)
            ax.set_xticks(range(mask.shape[1]))
            ax.set_yticks(range(mask.shape[0]))
            ax.tick_params(length=0, labelsize=9, colors=MUTED)
            ax.spines[:].set_visible(False)
            if i == 0:
                ax.set_title(titles[j], pad=17, size=12, weight="bold", color=INK)
        y = axes[0].get_position().y0 + axes[0].get_position().height / 2
        fig.text(.046, y + .027, f"Q{row['quarter']}", fontsize=18, weight="bold", color=INK)
        fig.text(.046, y, f"Kanal {row['channel']}", color=MUTED, fontsize=11)
        fig.text(.046, y - .027, f"{decimal(row['pixels_ppm'])} ppm", color=ORANGE, fontsize=12, weight="bold")
    for obj, left, width, label, ticks in (
        (light, .19, .21, "Tausend Elektronen pro Sekunde", [0, 10, 20, 30, 40, 50]),
        (difference, .48, .445, "Elektronen pro Sekunde    /    Blau = heller, Rot = dunkler", [-12, -6, 0, 6, 12]),
    ):
        bar = fig.colorbar(obj, cax=fig.add_axes((left, .102, width, .011)), orientation="horizontal", ticks=ticks)
        bar.ax.tick_params(colors=MUTED, labelsize=9, length=2)
        bar.outline.set_visible(False)
        bar.set_label(label, color=INK, size=10)
    fig.text(.046, .027, "Ausschnitte in lokalen Pixelkoordinaten. Grau markiert fehlende Pixel. In Q10 fehlt das gesamte Zeitfenster von ±4 h.",
             color=MUTED, size=10)
    fig.savefig(OUT / "kamera.png", dpi=160)


def plot_controls(images, controls):
    fig = Figure(figsize=(13, 8.8))
    heading(fig, "Drei Helligkeitseinbrüche im Vergleich",
            "KIC 11804437   /   316,855 Tage     •     Blau = Referenzfenster     •     Orange = untersuchte acht Stunden")
    grid = fig.add_gridspec(2, 3, left=.082, right=.967, top=.80, bottom=.15, wspace=.19, hspace=.48)
    ymax = max(np.max(np.abs(maps[-2][1])) for _, maps in images) * 1.12
    for j, (row, maps) in enumerate(images):
        (h, f), rb = maps[-2:]
        a = fig.add_subplot(grid[0, j])
        b = fig.add_subplot(grid[1, j])
        for ax in (a, b):
            ax.spines[["top", "right"]].set_visible(False)
            ax.spines[["left", "bottom"]].set_color("#bed0de")
            ax.tick_params(labelsize=9, colors=MUTED, length=3)
            ax.grid(axis="y", color="#dde6ed", lw=.65)
            ax.set_axisbelow(True)
        a.set_title(f"Q{row['quarter']}    /    {row['n_inside']} Innenwerte    /    {decimal(row['pixels_ppm'])} ppm",
                    fontsize=12, color=INK, weight="bold", loc="left", pad=15)
        a.axhline(0, lw=1, color=MUTED)
        for left, right, color in ((-18, -6, BLUE), (6, 18, BLUE), (-4, 4, ORANGE)):
            a.axvspan(left, right, color=color, alpha=.08, lw=0)
        a.scatter(h, f, c=np.where(abs(h) <= 4, ORANGE, np.where(abs(h) >= 6, BLUE, "#869db0")),
                  s=19, linewidths=0, zorder=3)
        a.hlines(-row["pixels_ppm"], -4, 4, lw=2, color=ORANGE)
        a.scatter(rb, np.full(len(rb), .94 * ymax), marker="v", s=32, color="#794394")
        a.set(xlim=(-18, 18), ylim=(-ymax, ymax), xticks=np.arange(-18, 19, 6))
        a.set_xlabel("Stunden zur Suchmitte", color=INK, labelpad=6)
        tests = [c for c in controls if c["quarter"] == row["quarter"]]
        b.scatter([c["pixels_ppm"] for c in tests], [c["shift_mpix"] for c in tests],
                  color=BLUE, alpha=.60, s=24, linewidths=0)
        b.axvline(0, color=MUTED, lw=.9, zorder=0)
        b.scatter(row["pixels_ppm"], row["shift_mpix"], color=ORANGE, marker="D", s=90,
                  edgecolors="white", lw=1.2, zorder=4)
        b.set_yscale("log")
        b.set(xlim=(-230, 365), ylim=(.004, 2.2), xticks=np.arange(-200, 350, 100))
        b.set_yticks([.01, .03, .1, .3, 1], ["0,01", "0,03", "0,1", "0,3", "1"])
        b.minorticks_off()
        b.set_xlabel("Tiefe in ppm", color=INK, labelpad=6)
        b.set_title(f"{len(tests)} Vergleiche    /    Streuung {decimal(row['pixels_ppm_mad'])} ppm",
                    color=INK, size=11, loc="left", pad=10)
        if j == 0:
            a.set_ylabel("Helligkeit zum Trend in ppm", color=INK, labelpad=8)
            b.set_ylabel("Schwerpunktversatz in Millipixeln", color=INK, labelpad=8)
    fig.text(.045, .06, "Oben zeigt der orange Strich die gemessene Tiefe. Violette Dreiecke markieren ausgelassene Aufnahmen mit Bandartefakt.",
             color=MUTED, size=10)
    fig.text(.045, .032, "Unten steht jede Raute für das Suchfenster. Die blauen Punkte sind überlappende Vergleichsfenster desselben Quartals.",
             color=MUTED, size=10)
    fig.savefig(OUT / "kamera_kontrollen.png", dpi=160)


def save(name, rows):
    fields = dict.fromkeys(k for row in rows for k in row)
    with (OUT / name).open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run():
    verify(complete=True)
    OUT.mkdir(exist_ok=True)
    summaries, controls, pixels, images = [], [], [], []
    with EPOCHS.open(encoding="utf-8") as file:
        for source in csv.DictReader(file):
            row, tests, values, maps = analyze(int(source["quarter"]), float(source["grid_bkjd"]))
            if row["n_inside"] != int(source["n_inside"]):
                raise ValueError("Abweichende Zahl von Innenwerten gegenüber der Suche")
            if maps and not np.isclose(row["sap_ppm"], float(source["sap_ppm"]), atol=1e-5, rtol=0):
                raise ValueError("Abweichende SAP-Tiefe gegenüber der Suche")
            summaries.append(row)
            controls.extend(tests)
            pixels.extend(values)
            if maps:
                images.append((row, maps))
    save("kamera.csv", summaries)
    save("kamera_kontrollen.csv", controls)
    save("kamera_pixel.csv", pixels)
    plot_images(images)
    plot_controls(images, controls)


if __name__ == "__main__":
    run()
