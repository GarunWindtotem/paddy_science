"""Parallele Referenzrechnung für KIC 11804437 mit den lokalen FITS-Dateien.

Im Verzeichnis KOI-4878.01 startet python -m lichtkurve.lauf96 die 99
Verschiebungen und --method sign stattdessen 99 Vorzeichenkontrollen.
Ergebnisse mit abweichender Kontrollzahl erhalten einen eigenen Dateinamen.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from time import perf_counter

from lichtkurve.daten import load_folder
from lichtkurve.globaltest import Calibration, _maximum, save_csv, sections, surrogate
from lichtkurve.suche import detrend

ROOT = Path(__file__).resolve().parents[1]
SEED = 960436
BOUNDS = .5, 735.


def _init(data, ppm, method):
    global STATE
    STATE = data, ppm, sections(data, ppm), method


def _one(run):
    data, ppm, parts, method = STATE
    values = ppm if not run else surrogate(data, ppm, parts, SEED, run, method)
    return _maximum(data, values, *BOUNDS, lambda percent: None, lambda: False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=6, choices=range(1, 8))
    parser.add_argument("--runs", type=int, default=99)
    parser.add_argument("--method", choices=("rotate", "sign"), default="rotate")
    opts = parser.parse_args()
    if opts.runs < 1:
        parser.error("Mindestens eine Kontrolle erforderlich.")
    begin = perf_counter()
    d = load_folder(ROOT / "originale")
    ppm = detrend(d)
    parts = sections(d, ppm)
    print("BLS", sum(map(len, parts)), "Messungen in", len(parts), "Abschnitten", flush=True)
    stem = "sign96" if opts.method == "sign" else "global96"
    suffix = "" if opts.runs == 99 else f"_{opts.runs}"
    target = ROOT / "lichtkurve" / "ergebnisse" / f"{stem}{suffix}.csv"
    target.parent.mkdir(exist_ok=True)
    with ProcessPoolExecutor(max_workers=opts.workers, initializer=_init,
                             initargs=(d, ppm, opts.method)) as pool:
        controls = []
        for i, peak in enumerate(pool.map(_one, range(opts.runs+1))):
            if not i:
                original = peak
                print("Original", original, flush=True)
                if (not original or abs(original.period - 96.0436168517) > 1e-6
                        or abs(original.score - 7.46487248506) > 1e-5):
                    raise ValueError("Das Originalmaximum weicht von der vorherigen Suche ab.")
                continue
            controls.append(peak)
            if i % 10 == 0 or i == opts.runs:
                result = Calibration(original, tuple(controls), SEED, *BOUNDS, opts.method)
                print(f"{i}/{opts.runs} {perf_counter()-begin:.1f} s", result.stats(), flush=True)
    save_csv(target, result)


if __name__ == "__main__":
    main()
