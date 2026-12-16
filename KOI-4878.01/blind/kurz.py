"""Nachträglicher Test im Bereich 2–10 d mit identischen Vorzeichenwechseln."""
from dataclasses import replace
import numba as nb
import numpy as np
from archiv import verify
from .suche import HOURS, bank, candidates, rank, read, save_csv, scan, lines, COLUMN

BAND = (2., 10.)


def run():
    verify()
    nb.set_num_threads(min(8, nb.get_num_threads()))
    qs = read()
    half = (qs[0].times[0] + qs[-1].times[-1]) / 2
    for part in (1, 2):
        segment = []
        for q in qs:
            sel = q.times < half if part == 1 else q.times >= half
            if sel.any():
                segment.append(replace(q, times=q.times[sel], flux=q.flux[sel]))
        bs = [bank(segment, h) for h in HOURS]
        ts = scan(bs, interval=BAND)
        rr = rank(candidates(ts), bs[0], 500)
        save_csv(f"kurz_teil{part}.csv", ["rank", *COLUMN], lines(rr))
        print("Teil", part, rr[:3], flush=True)

    bs = [bank(qs, h) for h in HOURS]
    rng = np.random.default_rng(20261216)
    checks = []
    for i in range(9):
        signs = np.ones(18)
        if i:
            for q in qs:
                signs[q.number] = rng.choice([-1., 1.])
        ts = scan(bs, signs, interval=BAND)
        a = candidates(ts)
        inv = candidates(ts, True)
        best = a[np.argmax(a[:, 3])]
        reverse = inv[np.argmax(inv[:, 3])]
        checks.append((i, best[0], best[3], reverse[0], reverse[3]))
        print(checks[-1], flush=True)
    save_csv("kurz_kontrollen.csv", ["flip", "p_d", "score", "inverted_p_d", "inverted_score"], checks)


if __name__ == "__main__":
    run()
