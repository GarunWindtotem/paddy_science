"""Nachträglicher Stresstest. Die erste Rangliste bleibt unverändert."""
import numba as nb
import numpy as np

from archiv import verify
from .suche import HOURS, CACHE, bank, candidates, rank, read, save_csv, scan, lines, COLUMN


def exclude_gaps(b, quarters):
    """Entferne ganze Messfenster, wenn ihre Innen- oder Referenzzeit eine Lücke >6 h berührt."""
    t = np.concatenate([q.times for q in quarters])
    grid = b.start + b.step * np.arange(len(b.score))
    half = 2.25 * b.h / 24
    veto = np.zeros(len(grid), bool)
    for i in np.flatnonzero(np.diff(t) > 6/24):
        lo, hi = np.searchsorted(grid, [t[i] - half, t[i+1] + half])
        veto[lo:hi] = True
    b.index[veto] = -1
    b.depth[veto] = np.nan
    b.score[veto] = 0.
    return b


def run():
    verify()
    nb.set_num_threads(min(8, nb.get_num_threads()))
    qs = read()
    banks = [exclude_gaps(bank(qs, h), qs) for h in HOURS]
    trials = scan(banks)
    CACHE.mkdir(exist_ok=True)
    np.save(CACHE / "luecken.npy", trials)
    for name, inverted in [("luecken", False), ("luecken_invers", True)]:
        rr = rank(candidates(trials, inverted), banks[0])
        save_csv(name + ".csv", ["rank", *COLUMN], lines(rr))
        print(name, rr[:3], flush=True)


if __name__ == "__main__":
    run()
