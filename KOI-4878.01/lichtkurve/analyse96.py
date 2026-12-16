"""Lokale Nachprüfung des ausgewählten BLS-Treffers aus KIC 11804437.

Im Ordner KOI-4878.01 mit python -m lichtkurve.analyse96 aufrufen.
Alle Tiefen in ppm, ein positives Vorzeichen bezeichnet Lichtverlust.
"""
from dataclasses import replace
from pathlib import Path

import numpy as np

from lichtkurve.daten import load_folder
from lichtkurve.lokal import evaluate, leave_one_out, local_test
from lichtkurve.suche import bls_mask, detrend


ROOT = Path(__file__).resolve().parents[1]
PERIOD = 96.04361685171787
EPOCH = 162.59292335903106
WIDTH = 12.


def measure(data, offset=0.):
    return evaluate(data, PERIOD, EPOCH, WIDTH, WIDTH, offset)


def depths(result):
    return np.array([e.depth for e in result.events])


def main():
    data = load_folder(ROOT / "originale")
    if data.kic != 11804437 or len(np.unique(data.quarter)) != 15:
        raise ValueError("Für dieses Beispiel werden 15 Quartale von KIC 11804437 benötigt.")
    print(f"KIC {data.kic}    P = {PERIOD} d    T0 = {EPOCH} BKJD    Breite = {WIDTH} h")
    print("Alle Tiefen in ppm. Positive Werte entsprechen einer Verdunkelung.")
    result = measure(data)
    local = local_test(data, PERIOD, EPOCH, WIDTH, WIDTH, 0)
    print(f"\n{local.n} gemeinsame Termine, {local.controls} Kontrollfenster, Seed {local.seed}")
    for width, depth in zip(local.widths, local.depths):
        print(f"{width:5.1f} h    {depth:7.3f}")
    print(f"Fest {local.hits}/{local.runs}    größte Tiefe bei {local.best_width:g} h"
          f"    nach Breitenwahl {local.best_hits}/{local.runs}")
    print(f"Kontrollmittel {local.fixed.mean():.3f}    Streuung {local.noise:.3f}"
          f"    lokales S/R {local.snr:.4f}")
    print("Periode, Epoche und Versatz bleiben im lokalen Test fest.")

    # Die Mindestabdeckung der Suche umfasst auch beide Flanken. BLS
    # selbst kann zusätzlich Innenwerte aus unvollständigen Terminen nutzen.
    mask = bls_mask(data, detrend(data))
    strict = measure(replace(data, quality=np.where(mask, 0, 1)))
    sap = measure(replace(data, pdc=data.sap))
    pdc_depth, sap_depth = depths(result), depths(sap)
    enough = np.isfinite(depths(strict))
    valid = np.isfinite(pdc_depth)
    same = valid & np.isfinite(sap_depth)
    loo = leave_one_out(result)
    print("\n  k   Q   Mitte BKJD   innen   BLS innen   Flanken*   PDCSAP       SAP    ohne k")
    for i, e in enumerate(result.events):
        q = str(e.q) if e.q is not None else "-"
        ok = "ja" if enough[i] else "nein"
        print(f"{e.cycle:3} {q:>3}   {e.center:10.4f}   {e.count:5}   {strict.events[i].count:9}"
              f"   {ok:>8}   {e.depth:7.3f}   {sap_depth[i]:7.3f}   {loo[i]:7.3f}")
    print("* Mindestabdeckung innen und an beiden Flanken nach BLS-Randschutz.")
    print(f"{valid.sum()} verwertbare Termine, {sum(pdc_depth > 0)} davon mit Lichtverlust.")
    print(f"Bei {same.sum()} gemeinsamen Terminen    PDCSAP {pdc_depth[same].mean():.3f}"
          f"    SAP {sap_depth[same].mean():.3f}")
    print("SAP und PDCSAP stammen aus denselben Messungen.")

    # Immer dieselben lokalen Tiefen vergleichen. Die strengere Maske
    # ordnet die Termine nur einer Gruppe zu, sie ändert keine Tiefe.
    cycles = np.array([e.cycle for e in result.events])
    early = np.cumsum(valid) <= result.n // 2
    print("\nTeilstichproben nach vollständiger Umlaufnummer k und Zeitfolge")
    for name, pick in [("gerade k", cycles % 2 == 0), ("ungerade k", cycles % 2 != 0),
                       ("erste Hälfte der Termine", early), ("zweite Hälfte der Termine", ~early),
                       ("BLS-Abdeckung erfüllt", enough), ("übrige Termine", ~enough)]:
        values = pdc_depth[valid & pick]
        print(f"{name:<28}  n = {len(values):2}   {values.mean():7.3f}")

    offsets = (-2, -1, 0, 1, 2)
    trials = np.stack([depths(measure(data, shift)) for shift in offsets])
    common = np.isfinite(trials).all(axis=0)
    lost = [e.q for e, missing in zip(result.events, valid & ~common) if missing]
    print(f"\nMitte verschieben bei {WIDTH:g} h Breite. Gemeinsam {common.sum()} Termine."
          f" Ausgelassene Quartale {lost}")
    print("Versatz    n   alle nutzbaren    gemeinsam")
    for offset, row in zip(offsets, trials):
        print(f"{offset:+5} h   {np.isfinite(row).sum():2}   {np.nanmean(row):13.3f}"
              f"    {row[common].mean():9.3f}")


if __name__ == "__main__":
    main()
