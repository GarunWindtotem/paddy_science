"""Pixelkontrolle für KIC 11804437, ohne Positions- oder Planetenbestätigung.

RAW_CNTS enthält unkalibrierte Zählwerte einschließlich des Detektorsockels.
FLUX ist bereits kalibriert und hintergrundbereinigt. Nur die Summe von FLUX
in der optimalen Maske kann SAP_FLUX reproduzieren (MAST Archive Manual §2.3.2).
"""
import csv

import numpy as np
from astropy.io import fits

from archiv import DATA, ROOT, filename
from ephemeride import CENTERS, DURATION, EVENTS


def measure(hours, series):
    """Lokaler Referenztrend je Spalte. Tiefen positiv, Versatz in Millipixeln."""
    inside = np.abs(hours) <= DURATION / 2
    before = (hours >= -36) & (hours <= -9)
    after = (hours >= 9) & (hours <= 36)
    if inside.sum() < 18 or min(before.sum(), after.sum()) < 35:
        return None
    outside = before | after
    slope, intercept = np.polyfit(hours[outside], series[outside], 1)
    trend = intercept + hours[inside, None] * slope
    observed = series[inside]
    depths = 1e6 * (1 - observed[:, :5] / trend[:, :5]).mean(axis=0)
    shift = 1e3 * (observed[:, 5:] - trend[:, 5:]).mean(axis=0)
    return {
        "raw_ppm": depths[0], "apertur_ppm": depths[1], "sap_ppm": depths[2],
        "kern_ppm": depths[3], "rest_ppm": depths[4],
        "kern_minus_rest_ppm": depths[3] - depths[4],
        "dx_mpix": shift[0], "dy_mpix": shift[1], "abstand_mpix": np.hypot(*shift),
    }


def inspect_event(q, center, pixels, lc, mask):
    if not (np.array_equal(pixels["CADENCENO"], lc["CADENCENO"])
            and np.array_equal(pixels["TIME"], lc["TIME"], equal_nan=True)
            and np.array_equal(pixels["QUALITY"], lc["SAP_QUALITY"])):
        raise ValueError(f"Q{q} passt zeitlich oder qualitativ nicht zur Lichtkurve")

    raw = pixels["RAW_CNTS"][:, mask]
    flux = pixels["FLUX"][:, mask].astype(float)
    sap = lc["SAP_FLUX"].astype(float)
    good = ((pixels["QUALITY"] == 0) & np.isfinite(pixels["TIME"]) & np.isfinite(sap)
            & (raw != -1).all(axis=1) & np.isfinite(flux).all(axis=1))
    time, cadence = pixels["TIME"][good], pixels["CADENCENO"][good]
    hours = (time - center) * 24
    flux = flux[good]
    total = flux.sum(axis=1)
    counts = raw[good].sum(axis=1)
    window = np.abs(hours) <= 36

    # Die vier hellsten Pixel anhand der Flanken auswählen. Die Zuordnung
    # gilt unverändert für alle Kontrollfenster in diesem Quartal.
    med = np.median(flux[window & (np.abs(hours) >= 9)], axis=0)
    core = np.argsort(med)[-4:]
    bright = flux[:, core].sum(axis=1)
    y, x = np.nonzero(mask)
    series = np.column_stack((counts, total, sap[good], bright, total - bright,
                              (flux @ x) / total, (flux @ y) / total))
    event = measure(hours, series)
    if event is None:
        raise ValueError(f"Zu wenige Messwerte für Q{q}")
    # Tägliches Raster, ±36 h abgedeckt, keine Überschneidung mit dem
    # Ereignis. Die Kontrollen untereinander sind nicht unabhängig.
    controls = []
    for day in range(int(np.ceil((hours.min() + 36) / 24)),
                     int(np.floor((hours.max() - 36) / 24)) + 1):
        if abs(day) >= 4:
            result = measure(hours - day * 24, series)
            if result is not None:
                controls.append(result)
    delta = np.abs(total[window] / sap[good][window] - 1) * 1e6
    summary = {
        "quartal": q, "pixel": int(mask.sum()), "kernanteil": med[core].sum() / med.sum(),
        "innen": int((np.abs(hours) <= DURATION / 2).sum()), "max_sap_abweichung_ppm": delta.max(),
        **event, "kontrollen": len(controls),
    }
    for name in ("raw_ppm", "kern_minus_rest_ppm", "abstand_mpix"):
        sample = np.array([c[name] for c in controls])
        summary[f"vergleich_median_{name}"] = np.median(sample)
        summary[f"vergleich_streuung_{name}"] = 1.4826 * np.median(abs(sample - np.median(sample)))
        summary[f"vergleich_betrag_ge_{name}"] = int((abs(sample) >= abs(event[name])).sum())

    rows = []
    for i in np.flatnonzero(window):
        rows.append({
            "quartal": q, "kadenz": cadence[i],
            "bkjd": time[i], "stunden": hours[i], "raw_counts": counts[i],
            "apertur_e_s": total[i], "sap_e_s": series[i, 2],
            "kern_e_s": bright[i], "rest_e_s": total[i] - bright[i],
        })
    return summary, rows


def main():
    summaries, samples = [], []
    for q, center in zip(EVENTS, CENTERS):
        with fits.open(DATA / filename(q, True)) as tpf, fits.open(DATA / filename(q)) as lc:
            summary, rows = inspect_event(q, center, tpf[1].data,
                                          lc[1].data, (tpf[2].data & 2) != 0)
        summaries.append(summary)
        samples.extend(rows)
    out = ROOT / "ergebnisse"
    out.mkdir(exist_ok=True)
    for name, records in (("pixel.csv", summaries), ("pixel_messwerte.csv", samples)):
        with (out / name).open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=records[0].keys(), lineterminator="\n")
            writer.writeheader()
            for record in records:
                writer.writerow({k: round(float(v), 9) if isinstance(v, np.floating) else v
                                 for k, v in record.items()})


if __name__ == "__main__":
    main()
