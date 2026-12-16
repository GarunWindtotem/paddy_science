"""Abbildungen für den Offline-Bericht. Alle Diagramme aus den FITS-Dateien."""
import numpy as np
from astropy.io import fits
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter
from matplotlib.colors import PowerNorm
from matplotlib.patches import Rectangle

from archiv import DATA, filename
from ephemeride import CENTERS, DURATION, EVENTS as Q

INK, MUTED, GRID = "#122e4b", "#435f79", "#dae4ec"
BLUE, PALE, TEAL, GOLD = "#145daa", "#e7f2fe", "#00776f", "#a04612"
DATES = ("26. Mai 2009", "18. August 2010", "10. November 2011")


def paper(height, title, caption):
    fig = Figure(figsize=(11, height), facecolor="white")
    fig.text(.055, 1-.39/height, "KEPLER     /     KIC 11804437     /     KOI-4878.01",
             color=BLUE, fontsize=10, weight="bold")
    fig.text(.055, 1-.82/height, title, color=INK, fontsize=20, weight="bold")
    fig.text(.055, 1-1.11/height, caption, color=MUTED, fontsize=11)
    return fig


def axes(fig, x, y, w, h):
    a = fig.add_axes([x, y, w, h])
    a.spines[:].set_visible(False)
    a.tick_params(length=0, pad=6, labelsize=10, colors=MUTED)
    a.set_axisbelow(True)
    return a


def label(a, x, y, s, color=INK, align="left", size=11):
    a.text(x, y, s, color=color, transform=a.transAxes, ha=align, fontsize=size,
           fontweight="bold" if color != MUTED else "normal")


def mean2(x, y):
    edges = np.arange(-24, 25, 2)
    bins = np.digitize(x, edges)
    return [np.mean(y[bins == i]) if np.any(bins == i) else np.nan
            for i in range(1, len(edges))]


def panels(data, results, out):
    fig = paper(11.25, "Drei Verdunkelungen im Abstand von 449 Tagen",
                "Korrigierter Lichtfluss (PDCSAP) relativ zum lokalen Trend in ppm. Die blaue Fläche umfasst 12,58 Stunden.")
    rows = []
    for i, q in enumerate(Q):
        m = results[q, "PDCSAP_FLUX"]
        sel = m.good & (abs(m.hours) < 24)
        rows.append((m.hours[sel], m.ppm[sel]))
    for i in range(4):
        a = axes(fig, .093, .68-i*.19, .85, .135)
        a.axvspan(-DURATION / 2, DURATION / 2, color=PALE, zorder=-3)
        a.axhline(0, color=MUTED, lw=.9, ls="--")
        a.grid(axis="y", color=GRID, lw=.7)
        a.set(ylim=(-320, 320), xlim=(-24, 24), yticks=[-200, 0, 200],
              xticks=np.arange(-24, 25, 6))
        if i < 3:
            q = Q[i]
            x, y = rows[i]
            m = results[q, "PDCSAP_FLUX"]
            label(a, 0, 1.1, f"{i+1}     {DATES[i]}    ·    Q{q}")
            label(a, 1, 1.1, f"{m.inside.sum()} Messungen im Fenster    /    {m.depth:.0f} ppm Tiefe",
                  BLUE, "right")
            a.scatter(x, y, color=BLUE, s=12, alpha=.44, lw=0)
            means = mean2(x, y)
            a.tick_params(labelbottom=False)
        else:
            label(a, 0, 1.1, "Alle drei übereinander")
            label(a, 1, 1.1, "Gleiches Gewicht je Ereignis und Zeitabschnitt", TEAL, "right")
            for x, y in rows:
                a.scatter(x, y, color=MUTED, s=9, alpha=.22, lw=0)
            means = np.mean([mean2(x, y) for x, y in rows], axis=0)
            a.set_xlabel("Stunden relativ zur erwarteten Mitte", fontsize=11, color=INK, labelpad=10)
        a.plot(np.arange(-23, 24, 2), means, color=BLUE if i < 3 else TEAL,
               lw=2, marker="o", markersize=4)
    fig.text(.055, .029, "Punkte sind Einzelmessungen ohne Qualitätsmarkierung. Linien verbinden 2-Stunden-Mittel. "
             "Die Zeiten folgen dem Katalog.", fontsize=10, color=MUTED)
    fig.savefig(out / "lichtkurven.png", dpi=165)


def comparison_plot(data, results, placebo, triples, out):
    fig = paper(8.7, "Wie ungewöhnlich sind die drei Zeitfenster?",
                "Lichtverlust in ppm. Jeder graue Punkt ist eine zeitlich verschobene Messung am selben Stern (PDCSAP).")
    a = axes(fig, .135, .405, .8, .406)
    a.axvline(0, color=MUTED, lw=1, ls="--")
    a.grid(axis="x", color=GRID, lw=.7)
    a.set(xlim=(-80, 155), ylim=(-.6, 3.8), yticks=[3, 2, 1, 0],
          yticklabels=["Q1", "Q6", "Q11", "Dreiermittel"])
    a.set_xlabel("Heller als der Trend    ←    0 ppm    →    dunkler als der Trend", labelpad=9, color=INK)
    a.axhline(.5, color=GRID, lw=1)
    rng = np.random.default_rng(4878)
    depths = [results[q, "PDCSAP_FLUX"].depth for q in Q]
    for i, value in enumerate([*depths, np.mean(depths)]):
        y = 3 - i
        controls = [r[-1] for r in triples] if i == 3 else [
            v for q, f, _, v in placebo if q == Q[i] and f == "PDCSAP_FLUX"]
        color = TEAL if i == 3 else BLUE
        a.scatter(controls, y + rng.uniform(-.14, .14, len(controls)), s=18, color=MUTED, alpha=.55, lw=0)
        a.scatter(value, y, s=85, marker="D", color=color, edgecolor="white")
        a.text(value+4, y+.21, f"{value:.0f} ppm", color=color, weight="bold")
        count = sum(v >= value for v in controls)
        a.text(-79, y+.3, f"{count} von {len(controls)} mindestens so tief", fontsize=9.5, color=MUTED)
    a = axes(fig, .072, .165, .86, .082)
    a.set(xlim=(100, 1610), ylim=(0, 1), yticks=[], xticks=[])
    label(a, 0, 1.24, "Wann hat Kepler diesen Stern erfasst?")
    for q, d in data.items():
        t = d["TIME"][np.isfinite(d["PDCSAP_FLUX"]) & np.isfinite(d["TIME"])]
        for segment in np.split(t, np.flatnonzero(np.diff(t) > .05) + 1):
            a.fill_between([segment[0], segment[-1]], .25, .48, color="#9abedc", lw=0)
    for i, t in enumerate(CENTERS):
        a.plot([t, t], [.17, .58], color=GOLD if i == 3 else BLUE, lw=2)
        a.text(t, .7, ["Q1", "Q6", "Q11", "Q16 fehlt"][i], color=GOLD if i == 3 else BLUE,
               ha="center", weight="bold")
    for date, x in zip(range(2009, 2014), [121, 366, 731, 1096, 1462]):
        a.text(x, -.09, str(date), color=MUTED)
    fig.text(.055, .076, "Für das Dreiermittel wurden alle drei Fenster gemeinsam verschoben. Die Abstände blieben gleich.",
             fontsize=10.5, color=INK)
    fig.text(.055, .042, "Die Kontrollen überlappen und die Termine waren schon bekannt. Aus den Rängen folgt keine Fehlalarmwahrscheinlichkeit.",
             fontsize=10, color=MUTED)
    fig.savefig(out / "vergleich.png", dpi=165)


def pixel_plot(out, centers):
    fig = paper(9.5, "Vom Kamerabild zu den Zählwerten",
                "Links der Stern auf dem Detektor, rechts die unkalibrierte Summe der umrandeten Pixel je Aufnahme.")
    for i, (q, t) in enumerate(zip(Q, centers)):
        with fits.open(DATA / filename(q, True)) as f:
            d, aperture = f[1].data, (f[2].data & 2) != 0
            h = (d["TIME"] - t) * 24
            good = ((np.abs(h) <= 36) & (d["QUALITY"] == 0) &
                    (d["RAW_CNTS"][:, aperture] != -1).all(axis=1))
            baseline = d["FLUX"][good & (abs(h) >= 9)]
            valid = np.isfinite(baseline).all(axis=0)
            img = np.full(aperture.shape, np.nan)
            img[valid] = np.median(baseline[:, valid], axis=0)
            raw = d["RAW_CNTS"][good][:, aperture].sum(axis=1)
        bottom = .65 - .253 * i
        a = axes(fig, .057, bottom, .19, .17)
        a.imshow(img, origin="lower", cmap="Blues", norm=PowerNorm(.4, vmin=0),
                 interpolation="none")
        a.set(xticks=[], yticks=[], facecolor="#e8eef4")
        for r, c in zip(*np.where(aperture)):
            a.add_patch(Rectangle((c-.5, r-.5), 1, 1, fill=False, lw=1.15, ec="#ed842d"))
        label(a, .5, 1.13, f"Q{q}    ·    {aperture.sum()} Pixel", align="center")
        a = axes(fig, .38, bottom, .56, .17)
        label(a, 0, 1.13, DATES[i])
        label(a, 1, 1.13, "RAW_CNTS", BLUE, "right")
        a.axvspan(-DURATION / 2, DURATION / 2, color=PALE, zorder=-3)
        a.grid(axis="y", color=GRID, lw=.7)
        a.scatter(h[good], raw, s=12, color=BLUE, alpha=.65, lw=0)
        a.set(xlim=(-36, 36), xticks=np.arange(-36, 37, 12))
        a.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:,.0f}".replace(",", " ")))
        if i == 2:
            a.set_xlabel("Stunden relativ zur erwarteten Mitte", color=INK, labelpad=6)
    fig.text(.055, .053, "Blau im Bild zeigt den kalibrierten Lichtfluss außerhalb des Fensters. Die Farbskala ist je Quartal separat gestreckt.",
             color=MUTED, fontsize=10)
    fig.text(.055, .026, "Rohzählwerte enthalten Detektorsockel und Hintergrund. Sie sind zwischen den Quartalen nicht direkt vergleichbar.",
             color=MUTED, fontsize=10)
    fig.savefig(out / "kamera.png", dpi=165)
