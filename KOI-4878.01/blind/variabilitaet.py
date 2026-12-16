"""Blinde Sinussuche in den Langzeit-Lichtkurven. Keine Transitmaske oder Ephemeride."""
import csv
from pathlib import Path
import sys

import numpy as np
from astropy.io import fits
from astropy.timeseries import LombScargle
from matplotlib.figure import Figure

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from archiv import DATA, STAMP, filename


OUT = Path(__file__).resolve().parent / "ergebnisse"
BANDS = ((.1, 1), (1, 10), (10, 100))
OVERSAMPLE = 8
COUNT = 5


def residual(t, y, degree):
    """Ungewichteter Referenztrend je Quartal auf zentrierter Zeitachse."""
    x = t - t.mean()
    return y - np.polyval(np.polyfit(x, y, degree), x)


def quarter(time, pdc, sap):
    """Gemeinsame Maske, damit alle Varianten dieselben Zeitstempel benutzen."""
    pdc = (pdc / np.median(pdc) - 1) * 1e6
    sap = (sap / np.median(sap) - 1) * 1e6
    keep = np.ones(time.size, dtype=bool)
    for flux in (pdc, sap):
        y = residual(time, flux, 1)
        delta = np.abs(y - np.median(y))
        scale = np.median(delta) * 1.4826
        if scale > 0:
            keep &= delta <= 6 * scale
    time, pdc, sap = time[keep], pdc[keep], sap[keep]
    return np.column_stack((time, residual(time, pdc, 1), residual(time, pdc, 2),
                            residual(time, sap, 1)))


def read():
    rows = []
    for q in STAMP:
        with fits.open(DATA / filename(q)) as f:
            if (f[0].header["KEPLERID"], f[0].header["QUARTER"]) != (11804437, q):
                raise ValueError(f"Falsches FITS-Produkt für Q{q}")
            d = f[1].data
            values = [d[k].astype(float) for k in ("TIME", "PDCSAP_FLUX", "SAP_FLUX")]
            good = (d["SAP_QUALITY"] == 0) & np.isfinite(values).all(axis=0)
            rows.append(quarter(*(a[good] for a in values)))
    return np.vstack(rows).T


def spectrum(t, flux):
    step = 1 / (OVERSAMPLE * np.ptp(t))
    freq = np.arange(1 / BANDS[-1][1], 1 / BANDS[0][0], step)
    power = LombScargle(t, flux).power(freq, method="fast", assume_regular_frequency=True)
    return freq, power


def peaks(freq, power, low_day, high_day):
    """Maxima mit zwei Rayleigh-Breiten Abstand innerhalb eines Periodenbands."""
    maxima = np.flatnonzero((power[1:-1] > power[:-2]) & (power[1:-1] >= power[2:])) + 1
    maxima = maxima[(freq[maxima] > 1 / high_day) & (freq[maxima] <= 1 / low_day)]
    selected = []
    for j in maxima[np.argsort(-power[maxima])]:
        if all(abs(j - k) >= 2 * OVERSAMPLE for k in selected):
            selected.append(j)
            if len(selected) == COUNT:
                break
    return selected


def fit(t, flux, f):
    """Exakter linearer Sinusfit bei f. Phase des Maximums ab Beobachtungsbeginn."""
    angle = 2 * np.pi * f * t
    design = np.column_stack((np.ones(t.size), np.cos(angle), np.sin(angle)))
    coeff = np.linalg.lstsq(design, flux, rcond=None)[0]
    power = 1 - np.var(flux - design @ coeff) / np.var(flux)
    return np.hypot(*coeff[1:]), (np.arctan2(coeff[2], coeff[1]) / (2 * np.pi)) % 1, power


def window(t, f):
    """Leistung des normierten Spektralfensters der verwendeten Zeitstempel."""
    return abs(np.exp(2j * np.pi * f * t).mean()) ** 2


def evaluate(t, pdc, quadratic, sap, freq, power):
    block = np.minimum((4 * t / np.ptp(t)).astype(int), 3)
    for low, high in BANDS:
        for rank, j in enumerate(peaks(freq, power, low, high), 1):
            f = freq[j]
            row = {"band_min_days": low, "band_max_days": high, "rank": rank,
                   "period_days": 1 / f, "frequency_per_day": f, "window_power": window(t, f)}
            for name, flux in (("pdc", pdc), ("pdc2", quadratic), ("sap", sap)):
                a, phi, p = fit(t, flux, f)
                row.update({name+"_semiamplitude_ppm": a, name+"_phase": phi, name+"_power": p})
            for i in range(4):
                m = block == i
                a, phi, p = fit(t[m], pdc[m], f)
                row.update({f"block{i+1}_semiamplitude_ppm": a, f"block{i+1}_phase": phi,
                            f"block{i+1}_power": p})
            yield row


def repeats(t, pdc, quadratic, sap):
    """Unabhängige Frequenzsuche je Ausschnitt, ohne Vorgabe des Gesamtmaximums."""
    for parts in (1, 2, 4):
        labels = np.minimum((parts * t / np.ptp(t)).astype(int), parts - 1)
        for i in range(parts):
            yield f"PDCSAP_{i+1}_von_{parts}", t[labels == i], pdc[labels == i]
    yield "PDCSAP_quadratisch", t, quadratic
    yield "SAP_linear", t, sap


def record(name, t, y, freq, power, start):
    for rank, j in enumerate(peaks(freq, power, BANDS[0][0], BANDS[-1][1]), 1):
        f = freq[j]
        a, phi, p = fit(t, y, f)
        yield dict(series=name, start_bkjd=t[0] + start, end_bkjd=t[-1] + start,
                   n=t.size, rank=rank, period_days=1 / f, frequency_per_day=f,
                   semiamplitude_ppm=a, phase=phi, power=p, window_power=window(t, f))


def save(name, rows):
    with (OUT / name).open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: round(float(v), 10) if isinstance(v, np.floating) else v
                             for k, v in row.items()})


def plot(grids, checks):
    ink, quiet, blue, teal, amber = "#122e4b", "#435f79", "#145daa", "#00776f", "#a04612"
    fig = Figure(figsize=(10.5, 7.5), facecolor="white")
    fig.text(.06, .94, "KEPLER     /     KIC 11804437     /     SINUSSUCHE", color=blue,
             fontsize=10, weight="bold")
    fig.text(.06, .882, "Welche Perioden fallen in der Helligkeit auf?",
             fontsize=19, weight="bold", color=ink)
    fig.text(.06, .838, "Erklärter Varianzanteil eines Sinus in Prozent. Ausschnitt der Suche von 0,1 bis 100 Tagen.",
             color=quiet, fontsize=11)
    rows = (("PDCSAP_1_von_1", "Gesamte Messreihe", blue),
            ("PDCSAP_1_von_2", "Erste Hälfte", teal),
            ("PDCSAP_2_von_2", "Zweite Hälfte", amber))
    best = {r["series"]: r for r in checks if r["rank"] == 1}
    period = best[rows[0][0]]["period_days"]
    for i, (name, title, color) in enumerate(rows):
        ax = fig.add_axes([.09, .61 - i * .225, .86, .16])
        freq, power = grids[name]
        mask = (freq > 1 / 32) & (freq < 1 / 5)
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=5, labelsize=10, colors=quiet, labelbottom=i == 2)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#dae4ec", linewidth=.7)
        ax.set(xlim=(5, 32), ylim=(0, 5), xticks=np.arange(5, 31, 5), yticks=[0, 2, 4])
        ax.axvline(period, ls="--", color=blue, alpha=.7, lw=1.2)
        ax.plot(1 / freq[mask], 100 * power[mask], color=color, lw=1.35)
        peak = best[name]
        ax.scatter(peak["period_days"], peak["power"] * 100, color=color, s=35)
        ax.text(0, 1.05, title, transform=ax.transAxes, weight="bold", color=ink, fontsize=11)
        label = f'Stärkste Periode   {peak["period_days"]:.2f} Tage'.replace(".", ",")
        ax.text(1, 1.05, label, transform=ax.transAxes, weight="bold", color=color, ha="right", fontsize=11)
    ax.set_xlabel("Periode in Tagen", color=ink, fontsize=11, labelpad=5)
    fig.text(.06, .037, "Gestrichelt ist das Gesamtmaximum. Die beiden Hälften wurden getrennt durchsucht. "
             "Die Ursache bleibt offen.", color=quiet, fontsize=10)
    fig.savefig(OUT / "wellen.png", dpi=155)


def self_test():
    """Simulierte Messungen mit Lücken, Instrumentendrift und Ausreißern."""
    rng = np.random.default_rng(42)
    rows = []
    period, semiamp = 6.789, 90
    for q in range(6):
        t = 90 * q + np.arange(0, 75, 1 / 40)
        t = t[rng.random(t.size) > .25]
        y = (semiamp * np.cos(2 * np.pi * (t / period - .3)) + .2 * t +
             rng.normal(0, 60, t.size))
        y[::341] += 5000
        rows.append(quarter(t, 1 + y * 1e-6, 2 + y * 2e-6))
    t, y, _, _ = np.vstack(rows).T
    freq, power = spectrum(t, y)
    f = freq[np.argmax(power)]
    amplitude = fit(t, y, f)[0]
    if abs(1 / period - f) > 1 / (OVERSAMPLE * np.ptp(t)) or abs(amplitude - semiamp) > 5:
        raise AssertionError((period, 1 / f, semiamp, amplitude))
    return 1 / f, amplitude


def main():
    t, pdc, quadratic, sap = read()
    start = t[0]
    t = t - start
    grids, checks = {}, []
    for name, time, values in repeats(t, pdc, quadratic, sap):
        freq, power = spectrum(time, values)
        if name in ("PDCSAP_1_von_1", "PDCSAP_1_von_2", "PDCSAP_2_von_2"):
            grids[name] = freq, power
        entries = list(record(name, time, values, freq, power, start))
        print(name, len(time), round(entries[0]["period_days"], 4), "d")
        checks.extend(entries)
    results = list(evaluate(t, pdc, quadratic, sap, *grids["PDCSAP_1_von_1"]))
    OUT.mkdir(exist_ok=True, parents=True)
    save("wellen.csv", results)
    save("wellen_vergleich.csv", checks)
    plot(grids, checks)


if __name__ == "__main__":
    main()
