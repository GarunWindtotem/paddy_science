"""Vollständige Wiederholungen mit veränderten Eingangsdaten."""
import time

import numba as nb
import numpy as np
from archiv import verify
from .suche import HOURS, CACHE, bank, candidates, rank, read, save_csv, scan, lines, COLUMN

# Periode (d), Epoche (BKJD), Dauer (h), Tiefe (ppm). Künstliche Testfälle.
INJECT = ((3.14159, 121.61, 3, 50), (57.375, 149.25, 6, 110), (395.38, 176.41, 12, 210))


def run():
    verify()
    nb.set_num_threads(min(8, nb.get_num_threads()))
    base = time.perf_counter()
    orig = read()
    banks = [bank(orig, h) for h in HOURS]
    fields = ["run", "flipped_quarters", "best_period_d", "best_score", "long_period_d", "long_score"]
    controls = []

    def report(name, a, flipped=""):
        long = a[a[:, 0] >= 100]
        best = a[np.argmax(a[:, 3])]
        slow = long[np.argmax(long[:, 3])]
        controls.append((name, flipped, best[0], best[3], slow[0], slow[3]))
        print(round(time.perf_counter() - base, 1), controls[-1], flush=True)

    trials = np.load(CACHE / "blind.npy")
    report("PDCSAP", candidates(trials))
    report("invertiert", candidates(trials, True), "alle")
    for title, field, inject in (("sap", "SAP_FLUX", ()), ("implantate", "PDCSAP_FLUX", INJECT)):
        obs = read(field, inject)
        bs = [bank(obs, h) for h in HOURS]
        ts = scan(bs)
        np.save(CACHE / (title + ".npy"), ts)
        a = candidates(ts)
        report(title, a)
        save_csv(title + ".csv", ["rank", *COLUMN], lines(rank(a, bs[0], 2000)))

    rng = np.random.default_rng(20261216)
    for i in range(8):
        signs = np.ones(18)
        for q in orig:
            signs[q.number] = rng.choice([-1., 1.])
        a = candidates(scan(banks, signs))
        report(f"wechsel_{i+1}", a, " ".join(map(str, np.flatnonzero(signs < 0))))
    save_csv("kontrollen.csv", fields, controls)


if __name__ == "__main__":
    run()
