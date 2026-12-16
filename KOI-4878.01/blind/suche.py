"""Blinde Suche nach periodischen Verdunkelungen in Kepler-Lichtkurven.

Nur Long-Cadence-FITS werden zur Suche geöffnet. Kein Katalog und keine
Abhängigkeit vom Abgleich. Ausführung im KOI-Ordner mit python -m blind.suche
"""
from dataclasses import dataclass
from pathlib import Path
import csv
import time

import numba as nb
import numpy as np
from astropy.io import fits

from archiv import DATA, STAMP, filename, verify

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "ergebnisse"
CACHE = ROOT / "_cache"
HOURS = (2, 3, 4, 6, 8, 12, 16, 24)
PHASE_STEPS = 6
COLUMN = "period_d epoch_bkjd duration_h score events".split()


@dataclass
class Quarter:
    number: int
    times: np.ndarray
    flux: np.ndarray
    cadence: float


@dataclass
class Bank:
    h: int
    start: float
    span: float
    depth: np.ndarray
    index: np.ndarray
    score: np.ndarray

    @property
    def step(self):
        return self.h / (24 * PHASE_STEPS)


def read(field="PDCSAP_FLUX", injections=()):
    quarters = []
    for q in STAMP:
        with fits.open(DATA / filename(q), memmap=False) as f:
            d = f[1].data
            good = (d["SAP_QUALITY"] == 0) & np.isfinite(d["TIME"]) & np.isfinite(d[field])
            t = d["TIME"][good].astype(float)
            y = d[field][good].astype(float)
            if not np.all(np.diff(t) > 0) or (quarters and quarters[-1].times[-1] >= t[0]):
                raise ValueError(f"Zeitachsen prüfen, Q{q}")
            for period, epoch, duration, depth in injections:
                hours = ((t - epoch + period / 2) % period - period / 2) * 24
                y[np.abs(hours) <= duration / 2] *= 1 - depth * 1e-6
            quarters.append(Quarter(q, t, y, f[1].header["TIMEDEL"]))
    return quarters


def local_depths(quarter, grid, duration):
    """Gemittelte Flanken als lineare Referenz an der mittleren Innenzeit.

    Die tatsächlichen Zeiten der Punkte berücksichtigen ungleichmäßige Lücken.
    Das Raster wird nur für die Mitten verwendet. Es ersetzt keine Messungen.
    """
    t, y = quarter.times, quarter.flux
    t0 = t[0]
    level = np.median(y)
    ys = np.r_[0., np.cumsum(y / level - 1.)]
    ts = np.r_[0., np.cumsum(t - t0)]

    def region(left, right, fraction):
        a = np.searchsorted(t, grid + left * duration)
        b = np.searchsorted(t, grid + right * duration, side="right")
        n = b - a
        enough = n >= fraction * (right - left) * duration / quarter.cadence
        return enough, (ys[b] - ys[a]) / np.maximum(n, 1), (ts[b] - ts[a]) / np.maximum(n, 1)

    l, yl, xl = region(-2.25, -.75, .5)
    m, ym, xm = region(-.5, .5, .6)
    r, yr, xr = region(.75, 2.25, .5)
    valid = l & m & r
    base = yl[valid] + (yr[valid] - yl[valid]) * (xm[valid] - xl[valid]) / (xr[valid] - xl[valid])
    result = np.full(len(grid), np.nan)
    result[valid] = 1e6 * (base - ym[valid]) / (1. + base)
    return result


def mad(v):
    return 1.4826 * np.median(np.abs(v - np.median(v)))


def bank(quarters, h):
    start = quarters[0].times[0]
    span = quarters[-1].times[-1] - start
    step = h / (24 * PHASE_STEPS)
    grid = start + step * np.arange(int(span / step) + 1)
    index = np.full(len(grid), -1, dtype=int)
    depth = np.full(len(grid), np.nan)
    score = np.zeros(len(grid))
    for q in quarters:
        part = (grid >= q.times[0]) & (grid <= q.times[-1])
        depth[part] = local_depths(q, grid[part], h / 24)
        index[part & np.isfinite(depth)] = q.number
    floor = .6 * mad(depth[index >= 0])
    for q in quarters:
        sel = index == q.number
        if not sel.any():
            continue
        z = depth[sel] / max(mad(depth[sel]), floor, 1e-9)
        z = np.clip(z, -5, 5)
        score[sel] = z - z.mean()
    return Bank(h, start, span, depth, index, score)


def periods(span, h):
    lo = max(.5, h / 4, (h / 5) ** 3)
    hi = min(span / 2, h ** 3)
    if lo > hi:
        return np.empty(0)
    steps = int(np.ceil(np.log(hi / lo) / np.log1p(h / (24 * 5 * span))))
    return np.geomspace(lo, hi, steps + 1)


@nb.njit(cache=True, parallel=True)
def fold(z, valid, period_bins, span_bins):
    """Fold complete event trains using contiguous shifts. Keep both signs."""
    output = np.zeros((len(period_bins), 6))
    invroot = np.zeros(len(z) + 2)
    for k in range(1, len(invroot)):
        invroot[k] = 1. / np.sqrt(k)
    for i in nb.prange(len(period_bins)):
        p = period_bins[i]
        nphase = int(np.floor(p + .5))
        need = max(3, int(np.ceil(.35 * span_bins / p)))
        sums = np.zeros(nphase)
        counts = np.zeros(nphase, dtype=np.int32)
        cycle = 0
        while True:
            offset = int(np.floor(cycle * p + .5))
            if offset >= len(z):
                break
            for j in range(min(nphase, len(z) - offset)):
                sums[j] += z[offset+j]
                counts[j] += valid[offset+j]
            cycle += 1
        high, low = -1.e20, 1.e20
        for j in range(nphase):
            n = counts[j]
            if n < need:
                continue
            value = sums[j] * invroot[n]
            if value > high:
                high = value
                output[i, 0] = high
                output[i, 1] = j
                output[i, 2] = n
            if value < low:
                low = value
                output[i, 3] = -low
                output[i, 4] = j
                output[i, 5] = n
    return output


def scan(banks, signs=None, interval=None):
    rows = []
    for b in banks:
        ps = periods(b.span, b.h)
        if interval is not None:
            ps = ps[(ps >= interval[0]) & (ps < interval[1])]
            if not len(ps):
                continue
        scores = b.score if signs is None else b.score * signs[b.index]
        results = fold(scores, (b.index >= 0).astype(np.int32), ps / b.step, b.span / b.step)
        for k in (1, 4):
            results[:, k] = b.start + results[:, k] * b.step
        rows.append(np.column_stack((ps, np.full(len(ps), b.h), results)))
    return np.vstack(rows)


def candidates(trials, inverted=False):
    a = trials[:, [0, 6, 1, 5, 7] if inverted else [0, 3, 1, 2, 4]]
    return a[a[:, 4] >= 3]


@nb.njit(cache=True)
def distinct(ranked, start, span, limit):
    kept = np.empty((limit, 5))
    count = 0
    middle = start + span / 2
    for i in range(len(ranked)):
        p, t, h = ranked[i, 0], ranked[i, 1], ranked[i, 2]
        duplicate = False
        for j in range(count):
            prior, epoch = kept[j, 0], kept[j, 1]
            tolerance = max(h, kept[j, 2]) / 24
            if abs(prior - p) * span > tolerance * min(p, prior):
                continue
            # Relative Phase beider Modelle zur zeitlichen Mitte der Mission
            phase = (middle - t) / p - (middle - epoch) / prior
            if abs(phase - np.rint(phase)) * min(p, prior) <= tolerance:
                duplicate = True
                break
        if not duplicate:
            kept[count] = ranked[i]
            count += 1
            if count == limit:
                break
    return kept[:count]


def rank(a, b, limit=2000):
    return distinct(a[np.argsort(-a[:, 3], kind="stable")], b.start, b.span, limit)


def events(b, row):
    p, t = row[:2]
    first = round((t - b.start) / b.step)
    cycle = np.arange(int(np.ceil(b.span / p)) + 1)
    indices = first + np.floor(cycle * (p / b.step) + .5).astype(int)
    use = indices < len(b.score)
    return cycle[use], indices[use]


def save_csv(name, fields, records):
    OUT.mkdir(exist_ok=True)
    with (OUT / name).open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(fields)
        writer.writerows(records)


def lines(ranked):
    for i, (p, t, h, z, n) in enumerate(ranked):
        yield (i + 1, f"{p:.10f}", f"{t:.9f}", int(h), f"{z:.6f}", int(n))


def run():
    verify()
    nb.set_num_threads(min(8, nb.get_num_threads()))
    base = time.perf_counter()
    quarters = read()
    banks = [bank(quarters, h) for h in HOURS]
    print("Messpunkte", sum(len(q.times) for q in quarters), "Zeitspanne", banks[0].span, flush=True)
    trials = scan(banks)
    print("Raster", len(trials), "Laufzeit", round(time.perf_counter() - base, 1), flush=True)
    CACHE.mkdir(exist_ok=True)
    np.save(CACHE / "blind.npy", trials)
    for prefix, invert, cutoff in [("treffer", False, 0), ("lang", False, 100), ("invers", True, 0)]:
        a = candidates(trials, invert)
        ranked = rank(a[a[:, 0] >= cutoff], banks[0])
        save_csv(prefix + ".csv", ["rank", *COLUMN], lines(ranked))
        print(prefix, len(ranked), ranked[:5], flush=True)


if __name__ == "__main__":
    run()
