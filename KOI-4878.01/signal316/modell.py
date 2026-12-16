"""Rechenbeispiel für das 316,855-Tage-Muster, falls KIC 11804437 bedeckt wird."""

import csv
from math import asin, isfinite, pi, sqrt
from pathlib import Path
from statistics import mean, stdev

HERE = Path(__file__).resolve().parent
INPUT = HERE.parent / "blind" / "ergebnisse"
OUTPUT = HERE / "ergebnisse"

# IAU 2012 B2 und 2015 B3. Erdradien beziehen sich auf den Äquator.
AU_M = 149_597_870_700
GM_SUN = 1.3271244e20  # m³/s²
L_SUN = 3.828e26  # W
R_SUN_KM = 695_700
R_EARTH_KM = 6_378.1
F_EARTH = L_SUN / (4 * pi * AU_M**2)

# Berger et al. (2026), VizieR J/AJ/171/23/table3, ID=kic11804437.
# Jeweils Zentralwert, Betrag der unteren und der oberen Abweichung.
STAR = {
    "mass_sun": (0.9878, 0.07361, 0.06165),
    "radius_sun": (1.031, 0.03703, 0.04882),
    "lum_sun": (1.210, 0.0448, 0.0483),
}
NOMINAL = {name: values[0] for name, values in STAR.items()}


def model(period_d, depth_ppm, *, mass_sun, radius_sun, lum_sun):
    """Undurchsichtige Scheibe vor einem gleichmäßig hellen Stern, Kreisbahn."""
    for value in (period_d, depth_ppm, mass_sun, radius_sun, lum_sun):
        if not isfinite(value) or value <= 0:
            raise ValueError("Alle Eingaben müssen endlich und positiv sein.")
    if depth_ppm >= 1e6:
        raise ValueError("Die Helligkeit muss über null bleiben.")
    k = sqrt(depth_ppm * 1e-6)
    radius_km = k * radius_sun * R_SUN_KM
    axis_m = (GM_SUN * mass_sun * (period_d * 86400 / (2 * pi))**2)**(1 / 3)
    flux = lum_sun * L_SUN / (4 * pi * axis_m**2)
    axis_rstar = axis_m / (radius_sun * R_SUN_KM * 1000)
    if axis_rstar <= 1 + k:
        raise ValueError("Die Bahn schneidet die Sternoberfläche.")

    def duration(b):
        # Erster bis vierter Kontakt, b in Sternradien (Winn 2010).
        chord = sqrt(((1 + k)**2 - b**2) / (axis_rstar**2 - b**2))
        return period_d * 24 / pi * asin(chord)

    return dict(radius_ratio=k, radius_earth=radius_km / R_EARTH_KM,
                radius_km=radius_km, axis_au=axis_m / AU_M, axis_km=axis_m / 1000,
                flux_earth=flux / F_EARTH, flux_w_m2=flux,
                duration_b0_h=duration(0), duration_b08_h=duration(0.8))


def read(name):
    with (INPUT / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def inputs():
    """Prüfe, dass Suchtreffer, vier aufeinanderfolgende Termine und Breiten passen."""
    hit = read("ohne_koi.csv")[0]
    period = float(hit["period_d"])
    width = float(hit["duration_h"])
    events = read("langsignal.csv")
    if round(period, 3) != 316.855 or len(events) != 4:
        raise ValueError("Die Blinddaten enthalten eine andere Ereignisfolge.")
    for i, row in enumerate(events):
        expected = float(hit["epoch_bkjd"]) + period * i
        if abs(float(row["model_bkjd"]) - expected) > 1e-6:
            raise ValueError("Zeitpunkte und Suchtreffer passen nicht zusammen.")
    observed = [r for r in events if int(r["n_inside"]) > 0]
    if len(observed) != int(hit["events"]) or len(observed) != 3:
        raise ValueError("Diese Auswertung erwartet drei belegte Zeitfenster.")
    return period, width, observed


def depth_variants(period, width, observed):
    """Alle Vergleiche beziehen sich auf dieselben belegten Termine, außer Auslassungen."""
    def estimate(label, source, hours, rows, key):
        depths = [float(r[key]) for r in rows]
        depth = mean(depths)  # Jedes Ereignis bekommt dasselbe Gewicht.
        result = model(period, depth, **NOMINAL)
        return dict(variant=label, flux=source, window_h=hours,
                    quarters="+".join(r["quarter"] for r in rows),
                    mean_ppm=depth, sample_sd_ppm=stdev(depths),
                    radius_earth=result["radius_earth"], radius_km=result["radius_km"])

    yield estimate("Raster", "PDCSAP", width, observed, "pdc_ppm")
    yield estimate("Raster", "SAP", width, observed, "sap_ppm")
    yield estimate("Modellzeit_ferne_Referenz", "PDCSAP", width, observed, "wide_pdc_ppm")
    for skip in observed:
        subset = [r for r in observed if r != skip]
        yield estimate("Raster_ohne_Q" + skip["quarter"], "PDCSAP", width, subset, "pdc_ppm")
    widths = read("langsignal_dauer.csv")
    lookup = {(r["quarter"], float(r["model_bkjd"]), float(r["hours"])): r for r in widths}
    for hours in sorted({float(r["hours"]) for r in widths}):
        rows = [lookup[r["quarter"], float(r["model_bkjd"]), hours] for r in observed]
        for source, key in (("PDCSAP", "pdc_ppm"), ("SAP", "sap_ppm")):
            yield estimate("Modellzeit", source, hours, rows, key)


def star_variants(period, depth):
    """Nur jeweils einen Katalogwert variieren, keine gemeinsamen Konfidenzgrenzen."""
    def evaluate(label, star):
        return dict(variant=label, period_d=period, depth_ppm=depth,
                    **star, **model(period, depth, **star))

    yield evaluate("Zentralwerte", NOMINAL)
    for name, (value, minus, plus) in STAR.items():
        yield evaluate(name + "_unten", {**NOMINAL, name: value - minus})
        yield evaluate(name + "_oben", {**NOMINAL, name: value + plus})


def save(name, rows):
    OUTPUT.mkdir(exist_ok=True)
    with (OUTPUT / name).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: f"{v:.10g}" if isinstance(v, float) else v for k, v in row.items()})


def run():
    period, width, observed = inputs()
    depths = list(depth_variants(period, width, observed))
    stars = list(star_variants(period, depths[0]["mean_ppm"]))
    save("modell.csv", stars)
    save("modell_tiefen.csv", depths)
    r = stars[0]
    values = (f"{r['depth_ppm']:.2f} ppm  |  {r['radius_earth']:.3f} Erdradien  |  "
              f"{r['axis_au']:.4f} AE  |  {r['flux_earth']:.3f}-fache Einstrahlung der Erde")
    print("Unter der Annahme eines Transits vor KIC 11804437")
    print(values.replace(".", ","))


if __name__ == "__main__":
    run()
