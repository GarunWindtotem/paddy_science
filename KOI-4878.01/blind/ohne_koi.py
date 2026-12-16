"""Gezielte Nachprüfung auf unabhängige Perioden nach der Blindsuche."""
from dataclasses import replace
import numba as nb
import numpy as np

from archiv import verify
from ephemeride import CENTERS, DURATION
from .luecken import exclude_gaps
from .suche import HOURS, bank, candidates, rank, read, save_csv, scan, lines, COLUMN, events


def run():
    verify()
    nb.set_num_threads(min(8, nb.get_num_threads()))
    qs = []
    for q in read():
        distance = np.min(abs(q.times[:, None] - CENTERS[:3]), axis=1)
        keep = distance * 24 > DURATION / 2
        qs.append(replace(q, times=q.times[keep], flux=q.flux[keep]))
    banks = [exclude_gaps(bank(qs, h), qs) for h in HOURS]
    trials = scan(banks)
    rr = rank(candidates(trials), banks[0])
    save_csv("ohne_koi.csv", ["rank", *COLUMN], lines(rr))
    print("Mit Lückenausschluss und ohne bekannte Zeitfenster", rr[:6])
    ref = []
    for i, row in enumerate(rr[:5]):
        b = banks[HOURS.index(row[2])]
        k, idx = events(b, row)
        for cycle, j in zip(k, idx):
            if b.index[j] >= 0:
                ref.append((i+1, row[0], cycle, b.index[j], b.start + j*b.step, b.depth[j], b.score[j]))
    save_csv("ohne_koi_ereignisse.csv", ("rank period_d cycle quarter grid_bkjd "
             "depth_ppm score").split(), ref)


if __name__ == "__main__":
    run()
