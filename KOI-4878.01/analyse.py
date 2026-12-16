"""KOI-4878.01 • Vergleich bei vorgegebener Ephemeride, keine Planetensuche."""
from dataclasses import dataclass
import csv

from astropy.io import fits
from astropy.time import Time
import numpy as np

from archiv import DATA, ROOT, STAMP, filename, verify
from ephemeride import CENTERS, DURATION, EVENTS, T0

OUT = ROOT / "ergebnisse"
FIELDS = ("SAP_FLUX", "PDCSAP_FLUX")
EXTRA_FLAGS = 128 | 8192


def calendar(t):
    return Time(t + 2454833, format="jd", scale="tdb").iso[:19]


def write(name, columns, rows):
    with (OUT / name).open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(columns.split())
        writer.writerows(rows)


def read_quarters():
    quarters = {}
    for q in STAMP:
        with fits.open(DATA / filename(q), memmap=False) as f:
            primary, curve = f[0].header, f[1].header
            if (primary["QUARTER"], primary["KEPLERID"], primary["DATA_REL"],
                curve["BJDREFI"], curve["BJDREFF"], curve["TIMESYS"]) != (
                    q, 11804437, 25, 2454833, 0, "TDB"):
                raise ValueError(f"Unerwartete Herkunft oder Zeitskala Q{q}")
            # FITS speichert einige Spalten mit nur 32 Bit. Vor der Normierung umwandeln.
            d = {k: f[1].data[k].astype(float) for k in (
                "TIME", "CADENCENO", "SAP_QUALITY", *FIELDS, "SAP_FLUX_ERR",
                "PDCSAP_FLUX_ERR", "SAP_BKG", "MOM_CENTR1", "MOM_CENTR2")}
            d["SAP_QUALITY"] = d["SAP_QUALITY"].astype(int)
            d["module"], d["channel"] = primary["MODULE"], primary["CHANNEL"]
            d["start"], d["end"] = np.nanmin(d["TIME"]), np.nanmax(d["TIME"])
            quarters[q] = d
    return quarters


@dataclass
class Measurement:
    hours: np.ndarray
    good: np.ndarray
    inside: np.ndarray
    outside: np.ndarray
    trend: np.ndarray
    ppm: np.ndarray
    depth: float


def measure(d, center, field, width=36, degree=1, allow=0, duration=DURATION):
    """Tiefe als positive Abnahme. Schutzbereich bis ±9 h bleibt aus der Basis."""
    h = (d["TIME"] - center) * 24
    flux = d[field]
    good = np.isfinite(h) & np.isfinite(flux) & ((d["SAP_QUALITY"] & ~allow) == 0)
    inside = good & (np.abs(h) <= duration / 2)
    outside = good & (np.abs(h) >= 9) & (np.abs(h) <= width)
    min_side = 20 if width == 24 else 35
    if (inside.sum() < 18 or min((outside & (h < 0)).sum(),
                               (outside & (h > 0)).sum()) < min_side
            or center - width / 24 < d["start"] or center + width / 24 > d["end"]):
        return None
    trend = np.polyval(np.polyfit(h[outside], flux[outside], degree), h)
    ppm = 1e6 * (flux / trend - 1)
    return Measurement(h, good, inside, outside, trend, ppm, -ppm[inside].mean())


def controls(d, center, field):
    """Verschiebe das ganze Experiment tageweise. Die Vergleichsfenster überlappen."""
    for offset in range(-100, 101):
        if abs(offset) >= 4:
            test = measure(d, center + offset, field)
            if test is not None:
                yield offset, test.depth


def sensitivity(d, t, field):
    for width in (24, 36, 48, 72):
        for degree in (1, 2):
            for allow in (0, EXTRA_FLAGS):
                result = measure(d, t, field, width, degree, allow)
                if result is not None:
                    yield width, degree, allow, result.inside.sum(), result.depth


def timing(d, t, field):
    """Einzeln variieren. Keine Optimierung der Mitte auf das tiefste Fenster."""
    for offset, duration in [(-2, DURATION), (-1, DURATION), (0, DURATION),
                             (1, DURATION), (2, DURATION), (0, DURATION - 1), (0, DURATION + 1)]:
        m = measure(d, t + offset / 24, field, duration=duration)
        if m is not None:
            yield offset, duration, m.inside.sum(), m.depth


def point_rows(q, d, sap, pdc):
    def val(x):
        return f"{x:.8f}" if np.isfinite(x) else ""

    for j in np.flatnonzero(abs(sap.hours) <= 36):
        yield (q, int(d["CADENCENO"][j]), f'{d["TIME"][j]:.9f}', f"{sap.hours[j]:.6f}",
               int(d["SAP_QUALITY"][j]), int(sap.good[j]), int(pdc.good[j]),
               int(abs(sap.hours[j]) <= DURATION / 2), int(sap.outside[j]),
               *(val(d[k][j]) for k in ("SAP_FLUX", "SAP_FLUX_ERR", "PDCSAP_FLUX",
                                         "PDCSAP_FLUX_ERR", "SAP_BKG", "MOM_CENTR1", "MOM_CENTR2")),
               val(sap.trend[j]), val(pdc.trend[j]), val(sap.ppm[j]), val(pdc.ppm[j]))


def comparison(quarters):
    """Drei gleich weit getrennte Fenster, ganzzahlig verschoben, durch alle Quartale."""
    rows = []
    for shift in range(-int(T0), int(quarters[17]["end"] - CENTERS[2]) + 1):
        times = np.array(CENTERS[:3]) + shift
        if np.min(abs(times[:, None] - CENTERS[:3])) < 4:
            continue
        qs = [next((q for q, d in quarters.items() if d["start"] <= t <= d["end"]),
                   None) for t in times]
        if None in qs:
            continue
        tests = [measure(quarters[q], t, "PDCSAP_FLUX") for q, t in zip(qs, times)]
        if all(tests):
            depths = [test.depth for test in tests]
            rows.append((shift, *qs, *depths, np.mean(depths)))
    return rows


def main():
    import pixel
    from diagramme import panels, comparison_plot, pixel_plot

    verify()
    OUT.mkdir(exist_ok=True)
    data = read_quarters()
    write("quartale.csv", "quarter module channel start_bkjd end_bkjd rows pdc_quality0",
          ((q, d["module"], d["channel"], d["start"], d["end"], len(d["TIME"]),
            (np.isfinite(d["TIME"]) & np.isfinite(d["PDCSAP_FLUX"]) &
             (d["SAP_QUALITY"] == 0)).sum()) for q, d in data.items()))
    points, summary, alternatives, placebo, shifted = [], [], [], [], []
    results = {}
    for q, center in zip(EVENTS, CENTERS):
        d = data[q]
        for field in FIELDS:
            m = measure(d, center, field)
            results[q, field] = m
            tests = list(controls(d, center, field))
            null = np.array([v for _, v in tests])
            placebo.extend((q, field, off, v) for off, v in tests)
            alternatives.extend((q, field, *r) for r in sensitivity(d, center, field))
            shifted.extend((q, field, *r) for r in timing(d, center, field))
            summary.append((q, field, f"{center:.5f}", calendar(center), m.inside.sum(),
                            (abs(m.hours) <= DURATION / 2).sum(), m.outside.sum(), m.depth,
                            np.std(m.ppm[m.outside], ddof=1), len(tests), (null >= m.depth).sum(),
                            np.std(null, ddof=1), *np.percentile(null, [16, 50, 84])))
        points.extend(point_rows(q, d, *(results[q, f] for f in FIELDS)))
    write("messpunkte.csv", "quarter cadence bkjd hours quality sap_valid pdc_valid in_window "
          "sap_baseline sap_e_s sap_err_e_s pdc_e_s pdc_err_e_s background_e_s centroid_col_px "
          "centroid_row_px sap_trend_e_s pdc_trend_e_s sap_ppm pdc_ppm", points)
    write("ereignisse.csv", "quarter field center_bkjd date_tdb n_used n_all n_baseline "
          "depth_ppm baseline_sd_ppm n_control n_at_least_as_deep control_sd_ppm "
          "control_p16_ppm control_p50_ppm control_p84_ppm", summary)
    write("varianten.csv", "quarter field width_h polynomial_degree allowed_bits n depth_ppm",
          alternatives)
    write("kontrollen.csv", "quarter field offset_days depth_ppm", placebo)
    write("zeitfenster.csv", "quarter field offset_hours duration_hours n depth_ppm", shifted)
    triples = comparison(data)
    write("dreiergruppen.csv", "offset_days q1 q2 q3 depth1_ppm depth2_ppm depth3_ppm mean_ppm", triples)
    print("Gleich gewichtete Ereignisse, Tiefe in ppm")
    for f in FIELDS:
        depths = [results[q, f].depth for q in EVENTS]
        print(f, np.round(depths, 2), "Mittel", round(np.mean(depths), 2))
    print("Vergleichsgruppen", len(triples), "maximale mittlere Tiefe", max(r[-1] for r in triples))
    pixel.main()
    panels(data, results, OUT)
    comparison_plot(data, results, placebo, triples, OUT)
    pixel_plot(OUT, CENTERS)


if __name__ == "__main__":
    main()
