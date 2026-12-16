"""Nur diese Nachanalyse kennt die Ephemeride des KOI und der Testsignale."""
import numpy as np

from ephemeride import CENTERS, DURATION
from .kontrollen import INJECT
from .suche import HOURS, CACHE, bank, candidates, events, rank, read, save_csv, OUT


def matching(rows, centers, duration):
    """Erster passender Treffer, gleiche Zahl fortlaufender Perioden zwischen den Mitten."""
    p, t = rows[:, 0], rows[:, 1]
    first = np.rint((centers[0] - t) / p)
    delta = np.zeros(len(rows))
    for k, center in enumerate(centers):
        delta = np.maximum(delta, np.abs(t + (first + k) * p - center))
    return np.flatnonzero(delta <= duration / 48)


def catalogue(name, b):
    a = candidates(np.load(CACHE / (name + ".npy")))
    allowed = matching(a, CENTERS[:3], DURATION)
    if not len(allowed):
        return None
    # Auch ein Treffer jenseits der ersten 2000 soll einen überprüfbaren Rang bekommen.
    superior = a[a[:, 3] >= np.max(a[allowed, 3])]
    rr = rank(superior, b, len(superior))
    matches = matching(rr, CENTERS[:3], DURATION)
    if not len(matches):
        raise ValueError("Beste passende Lösung mit abweichender Phase zusammengefasst")
    pos = matches[0]
    long_rank = np.count_nonzero(rr[:pos+1, 0] >= 100)
    p, t, h, score, n = rr[pos]
    shifts = (t + np.arange(3) * p - CENTERS[:3]) * 24
    return (name, pos + 1, long_rank, p, t, h, score, int(n), *shifts)


def wide(qs, row):
    """Exakte Modellzeiten. Weitere Referenzbereiche für die kurzen Perioden."""
    p, t, h = row[:3]
    duration = h / 24
    for q in qs:
        k = int(np.ceil((q.times.min() - t) / p))
        while t + k * p <= q.times.max():
            center = t + k * p
            x = (q.times - center) / duration
            k += 1
            base = (np.abs(x) < min(p / duration / 2, 5)) & (np.abs(x) >= 2.5)
            inside = np.abs(x) <= .5
            size = duration / q.cadence
            if (min((base & (x < 0)).sum(), (base & (x > 0)).sum()) < .8 * size
                    or inside.sum() < .6 * size):
                continue
            slope, offset = np.polyfit(x[base], q.flux[base], 1)
            y = 1e6 * (q.flux / (offset + slope * x) - 1)
            profile = []
            for mid in np.arange(-2, 2.1, .5):
                sel = np.abs(x - mid) < .25
                profile.append(y[sel].mean() if sel.any() else np.nan)
            yield (center, (k-1) % 2, -y[inside].mean(), *profile)


def selected(rr):
    """Erste fünf, beste pro kurzem Band, zwei für 2–10 Tage und KOI."""
    subset = list(range(5))
    for low, high, limit in [(.5, 2, 1), (2, 10, 2), (10, 100, 1)]:
        subset.extend(np.flatnonzero((rr[:, 0] >= low) & (rr[:, 0] < high))[:limit])
    subset.extend(matching(rr, CENTERS[:3], DURATION)[:1])
    return sorted(set(subset))


def diagnostics(rr, primary, sap, qs):
    rows, detail, profiles = [], [], []
    t = np.concatenate([q.times for q in qs])
    gaps = np.flatnonzero(np.diff(t) > .25)
    for i in selected(rr):
        row = rr[i]
        p, t0, h, score, n = row
        b, alt = primary[h], sap[h]
        k, idx = events(b, row)
        valid = b.index[idx] >= 0
        contributions = b.score[idx[valid]]
        assert n == valid.sum() and np.isclose(score, contributions.sum()/np.sqrt(n))
        depths = b.depth[idx[valid]]
        split = idx[valid] * b.step < b.span / 2
        maxgap = []
        for j, index in zip(k[valid], idx[valid]):
            mid = b.start + b.step * index
            half = 2.25 * h / 24
            relevant = gaps[(t[gaps] < mid + half) & (t[gaps+1] > mid - half)]
            gap = max((t[g+1] - t[g] for g in relevant), default=0.) * 24
            maxgap.append(gap)
            detail.append((i+1, p, j, b.index[index], t0+j*p, mid, b.depth[index], alt.depth[index],
                           b.score[index], gap))
        without_best = (contributions.sum() - max(contributions)) / np.sqrt(n-1)
        means = [np.mean(depths[sel]) if sel.any() else "" for sel in (split, ~split)]
        rows.append((i+1, p, h, score, int(n), int((depths > 0).sum()), np.mean(depths),
                     np.nanmean(alt.depth[idx[valid]]), without_best, *means, sum(g > 0 for g in maxgap)))
        if 2 <= p < 10 or i in matching(rr, CENTERS[:3], DURATION)[:1]:
            test = np.array(list(wide(qs, row)))
            profiles.append((i+1, p, len(test), test[:, 2].mean(),
                             *(test[test[:, 1] == parity, 2].mean() for parity in [0, 1]),
                             *np.nanmean(test[:, 3:], axis=0)))
    save_csv("auswahl.csv", ("rank period_d duration_h score events positive mean_ppm sap_mean_ppm "
             "score_without_best first_half_ppm second_half_ppm near_gaps").split(), rows)
    save_csv("einzelereignisse.csv", ("rank period_d cycle quarter model_bkjd grid_bkjd "
             "pdc_ppm sap_ppm score gap_over_6h_hours").split(), detail)
    save_csv("profil.csv", ["rank", "period_d", "n", "wide_depth_ppm", "even_ppm", "odd_ppm",
             *[f"flux_{x:g}D" for x in np.arange(-2, 2.1, .5)]], profiles)


def recover(b):
    rr = np.loadtxt(OUT / "implantate.csv", delimiter=",", skiprows=1)[:, 1:]
    table = []
    for p, t, d, loss in INJECT:
        times = np.arange(t, b.start + b.span, p)
        hits = matching(rr, times, d)
        found = (hits[0]+1, *rr[hits[0]]) if len(hits) else ("",)*6
        table.append((p, t, d, loss, len(times), *found))
    save_csv("wiederfund.csv", ("input_period_d input_bkjd h depth_ppm n_expected "
             "rank period_d epoch_bkjd duration_h score n_used").split(), table)


def run():
    qs, alt = read(), read("SAP_FLUX")
    banks = {h: bank(qs, h) for h in HOURS}
    sap = {h: bank(alt, h) for h in HOURS}
    b = banks[HOURS[0]]
    comparisons = [catalogue(key, b) for key in ["blind", "sap", "luecken"]]
    save_csv("abgleich.csv", ("run rank rank_over_100d period_d epoch_bkjd duration_h score events "
             "delta1_h delta2_h delta3_h").split(), [r for r in comparisons if r is not None])
    trials = np.load(CACHE / "blind.npy")
    print("Phasen gesamt", int(np.floor(trials[:, 0]*144/trials[:, 1]+.5).sum()))
    rr = rank(candidates(trials), b)
    diagnostics(rr, banks, sap, qs)
    recover(b)


if __name__ == "__main__":
    run()
