"""Signalprüfung mit festen Referenzzeiten und quartalsweisen Kontrollfenstern.

Ein größerer Lichtverlust ist eine positive Tiefe. Die relative Helligkeit
derselben Messung steht in der Zeichnung unter null. Alle Zeiten in Stunden,
mit Ausnahme von Periode (Tage) und nomineller Mitte (BKJD).
"""

from dataclasses import dataclass, replace
from math import floor

import numpy as np

from lichtkurve.daten import Daten, _LC_DAYS
from lichtkurve.faltung import Fold, fold

_EPS = 1e-9  # Toleranz an den Zeitgrenzen in Stunden
_CADENCE = 24 * _LC_DAYS


@dataclass(frozen=True)
class LocalResult:
    n: int                  # zu allen Breiten gemeinsam auswertbare Termine
    controls: int           # verschiedene reale Fenster in den Vergleichspools
    runs: int
    seed: int
    widths: np.ndarray      # Stunden
    depths: np.ndarray      # ppm, je Breite dieselben Termine
    depth: float            # ausgewählte Breite im gemeinsamen Satz
    best_depth: float       # größte mittlere Tiefe
    best_width: float
    noise: float            # Streuung simulierter mittlerer Tiefen in ppm
    snr: float              # Abstand vom Kontrollmittel in Einheiten der Streuung
    hits: int
    best_hits: int
    fixed: np.ndarray       # simulierte Tiefe bei fester Breite
    best: np.ndarray        # größte simulierte Tiefe über alle Breiten


def limits(hours, duration=None, *, catalog=False):
    """Minimale und maximale Breite, maximaler symmetrischer Versatz.

    Zwischen dem Prüffenster und der ersten Vergleichsmessung bleiben
    mindestens 15 Minuten frei. Der Versatz gilt für die gewählte Breite.
    """
    if not np.isfinite(hours) or hours < 1:
        raise ValueError("Die ursprüngliche Dauer muss mindestens eine Stunde betragen.")
    maximum = 2 * ((9. if catalog else .75 * hours) - .25)
    current = hours if duration is None else duration
    if not np.isfinite(current) or not 1 <= current <= maximum + _EPS:
        raise ValueError("Dauer außerhalb des freien Bereichs zwischen den Vergleichsfenstern.")
    return 1., maximum, max(0., (maximum - current) / 2)


def _check(hours, duration, offset, catalog):
    if not np.isfinite(offset) or abs(offset) > limits(hours, duration, catalog=catalog)[2] + _EPS:
        raise ValueError("Der Versatz verschiebt das Prüffenster in den Vergleichsbereich.")


def _reference(period, hours, catalog):
    return (9., 36.) if catalog else (.75 * hours, min(2.25 * hours, 12 * period))


def _divide(a, b):
    return np.divide(a, b, out=np.full_like(b, np.nan, dtype=float), where=b != 0)


class _Windows:
    """Je Termin eine feste Gerade. Alle Fensterbreiten teilen diese Referenz."""

    def __init__(self, data, centers, quarters, guard, outer, catalog):
        self.catalog = catalog
        self.n = len(centers)
        dated = np.isfinite(data.time)
        valid = dated & np.isfinite(data.pdc) & (data.quality == 0)
        t = data.time[valid]
        begin = np.searchsorted(t, centers - (outer + _EPS) / 24)
        end = np.searchsorted(t, centers + (outer + _EPS) / 24, side="right")
        # Die Zeitabschnitte liegen disjunkt. Einen exakt gemeinsamen
        # Grenzpunkt wie in der Faltung nur dem späteren Fenster zuordnen.
        end[:-1] = np.minimum(end[:-1], begin[1:])
        lengths = end - begin
        event = np.repeat(np.arange(self.n), lengths)
        indices = np.arange(len(event)) + np.repeat(begin - np.cumsum(lengths) + lengths, lengths)
        keep = data.quarter[valid][indices] == quarters[event]
        self.event = event[keep]
        indices = indices[keep]
        self.h = h = 24 * (t[indices] - centers[self.event])
        self.flux = y = data.pdc[valid][indices].astype(float)
        left, right = h <= -guard + _EPS, h >= guard - _EPS
        nl, nr = self.total(left), self.total(right)
        self.reasons = np.full(self.n, "", dtype=object)
        if catalog:
            # Kataloganalyse wie in faltung.fold mit linearer Regression.
            ref = left | right
            h0 = _divide(self.total(ref, h), nl + nr)
            y0 = _divide(self.total(ref, y), nl + nr)
            dh, dy = h - h0[self.event], y - y0[self.event]
            slope = _divide(self.total(ref, dh * dy), self.total(ref, dh * dh))
            min_side = 35
            for q in np.unique(quarters[quarters >= 0]):
                times = data.time[dated & (data.quarter == q)]
                edge = (centers - outer/24 < times[0]) | (centers + outer/24 > times[-1])
                self.reasons[(quarters == q) & edge] = "Referenz am Quartalsrand unvollständig"
        else:
            h0 = _divide(self.total(left, h), nl)
            y0 = _divide(self.total(left, y), nl)
            slope = _divide(_divide(self.total(right, y), nr) - y0,
                            _divide(self.total(right, h), nr) - h0)
            min_side = .5 * (outer - guard) / _CADENCE
        self.reasons[np.minimum(nl, nr) < min_side] = "Zu wenige Vergleichswerte"
        self.missing = quarters < 0
        intercept = y0 - h0 * slope
        usable = np.isfinite(intercept) & (intercept > outer * abs(slope))
        self.reasons[(self.reasons == "") & ~usable] = "Keine gültige Referenz"
        self.base = intercept[self.event] + self.h * slope[self.event]
        self.ppm = (np.divide(y, self.base, out=np.full_like(y, np.nan),
                              where=usable[self.event]) - 1) * 1e6

    def total(self, mask, array=None):
        weights = None if array is None else array[mask]
        return np.bincount(self.event[mask], weights=weights, minlength=self.n)

    def measure(self, duration, offset):
        inside = abs(self.h - offset) <= duration / 2 + _EPS
        count = self.total(inside)
        if self.catalog:
            # Die Katalogauswertung fordert bei 12,58 h mindestens 18
            # Innenwerte. Bei anderen Breiten bleibt dieser Anteil fest.
            minimum = 18 * duration / 12.58
            depth = -_divide(self.total(inside, self.ppm), count)
        else:
            minimum = .6 * duration / _CADENCE
            sums = self.total(inside, self.base)
            depth = 1e6 * _divide(sums - self.total(inside, self.flux), sums)
        reason = self.reasons.copy()
        reason[count < minimum - _EPS] = "Zu wenige Messungen im Fenster"
        reason[count == 0] = "Lücke im Prüffenster"
        reason[self.missing] = "Kein Quartal mit Messdaten"
        depth[reason != ""] = np.nan
        return depth, count, reason

    def curves(self, good, template):
        h, span, width = self.h, template.span, template.bin_hours
        show = good[self.event] & (h >= -span - _EPS) & (h < span - _EPS)
        cols = len(template.x)
        column = np.floor((h[show] + _EPS) / width).astype(int) + cols // 2
        index = self.event[show] * cols + column
        counts = np.bincount(index, minlength=self.n * cols)
        sums = np.bincount(index, weights=self.ppm[show], minlength=self.n * cols)
        return _divide(sums, counts).reshape(self.n, cols)


def _observations(data, template, period, hours, catalog):
    centers = np.array([e.center for e in template.events])
    quarters = np.array([e.q if e.q is not None else -1 for e in template.events])
    return _Windows(data, centers, quarters, *_reference(period, hours, catalog), catalog)


def evaluate(data: Daten, period: float, epoch: float, hours: float, duration: float,
             offset: float, bin_hours=2., *, catalog=False) -> Fold:
    """Prüfe Breite und Lage bei unveränderten Bezugszeiten der Faltung.

    Event.center bleibt der vorhergesagte Zeitpunkt. Die neue Mitte liegt
    bei Event.center + offset / 24. Positive Werte prüfen einen späteren
    Durchgang. Auch die Schrittweite der gezeichneten Punkte bleibt fest.
    """
    _check(hours, duration, offset, catalog)
    # fold benötigt nur die Form der Reihe und berechnet die eigene Referenz.
    template = fold(data, data.pdc, period, epoch, hours, bin_hours, catalog=catalog)
    if not template.events or (hours == duration and offset == 0):
        return template
    windows = _observations(data, template, period, hours, catalog)
    depths, counts, reasons = windows.measure(duration, offset)
    good = np.isfinite(depths)
    values = windows.curves(good, template)
    coverage = np.isfinite(values).sum(axis=0)
    events = [replace(e, count=int(counts[i]), good=bool(good[i]), y=values[i],
                      depth=float(depths[i]), reason=reasons[i])
              for i, e in enumerate(template.events)]
    return replace(template, events=events, coverage=coverage,
                   average=_divide(np.nansum(values, axis=0), coverage),
                   n=int(good.sum()), depth=float(depths[good].mean()) if good.any() else np.nan)


def leave_one_out(result: Fold) -> np.ndarray:
    """Mittlere Tiefe ohne den jeweiligen Termin, in Reihenfolge von events."""
    depths = np.array([e.depth for e in result.events], dtype=float)
    if result.n < 2:
        return np.full_like(depths, np.nan)
    return (np.nansum(depths) - depths) / (result.n - 1)


def _control_pool(data, q, anchor, avoid, guard, outer, catalog, widths, offset):
    """Zeitlich getrennte, vollständig im selben Quartal liegende Vergleichsfenster."""
    t = data.time[(data.quarter == q) & (data.quality == 0)
                  & np.isfinite(data.time) & np.isfinite(data.pdc)]
    # Für 12 h Prüfdauer liegt die Referenz außen bei ±27 h.
    # Für längere Dauern wächst der Abstand, um Messwerte nie doppelt zu zählen.
    spacing = max(3, floor(outer / 12) + 1)
    centers = anchor + spacing * np.arange(-40, 41)
    centers = centers[(centers - outer / 24 >= t[0]) & (centers + outer / 24 <= t[-1])]
    for center in avoid:
        centers = centers[abs(centers - center) > outer / 12 + _EPS]
    if not len(centers):
        return np.empty((0, len(widths)))
    windows = _Windows(data, centers, np.full(len(centers), q), guard, outer, catalog)
    values = np.column_stack([windows.measure(w, offset)[0] for w in widths])
    return values[np.isfinite(values).all(axis=1)]


def local_test(data: Daten, period: float, epoch: float, hours: float,
               duration: float, offset: float, *, catalog=False,
               runs=100_000, seed=960436, progress=lambda n: None,
               cancelled=lambda: False) -> LocalResult | None:
    """Empirische Kontrolle für die hier gewählten Termine und den festen Versatz.

    Jeder Durchlauf zieht pro Quartal gleich viele Vergleichsfenster, wie
    dort echte Termine vorliegen. Innerhalb eines Durchlaufs wird kein
    Fenster doppelt gezogen. Alle Breiten verwenden dieselben Ziehungen.
    Die Suche nach Periode, Epoche oder Versatz wird hierbei nicht wiederholt.
    """
    if not isinstance(runs, (int, np.integer)) or not 2 <= runs <= 1_000_000:
        raise ValueError("Für die lokale Kontrolle 2 bis 1.000.000 Wiederholungen wählen.")
    if not isinstance(seed, (int, np.integer)) or seed < 0:
        raise ValueError("Als Startwert eine ganze Zahl ab null wählen.")
    _check(hours, duration, offset, catalog)
    progress(0)
    if cancelled():
        return None
    original = fold(data, data.pdc, period, epoch, hours, catalog=catalog)
    guard, outer = _reference(period, hours, catalog)
    if period <= 2 * outer / 12:
        raise ValueError("Die Termine liegen zu dicht für unabhängige Vergleichsfenster.")
    # Relative Breiten von 1/2 bis 4/3 der Suchdauer, plus die aktuelle Wahl.
    # Für die 12-h-Suche sind dies 6, 8, 10, 12, 14 und 16 Stunden.
    widths = hours * np.arange(3, 9) / 6
    widths = widths[(widths >= 1) & (widths/2 + abs(offset) <= guard - .25 + _EPS)]
    widths = np.sort(np.r_[widths[abs(widths-duration) > 1e-8], duration])
    selected = int(np.argmin(abs(widths - duration)))
    windows = _observations(data, original, period, hours, catalog)
    all_depths = np.column_stack([windows.measure(w, offset)[0] for w in widths])
    common = np.isfinite(all_depths).all(axis=1)
    n = int(common.sum())
    if n < 3:
        raise ValueError("Weniger als drei Termine sind für alle getesteten Breiten belegt.")
    observed = all_depths[common].mean(axis=0)
    groups = {}
    for e, include in zip(original.events, common):
        if include:
            groups.setdefault(e.q, []).append(e.center)

    rng = np.random.default_rng(seed)
    sums = np.zeros((runs, len(widths)))
    controls = 0
    for i, (q, centers) in enumerate(groups.items()):
        if cancelled():
            return None
        avoid = [e.center for e in original.events if e.q == q]
        pool = _control_pool(data, q, centers[0], avoid, guard, outer, catalog, widths, offset)
        count = len(centers)
        if len(pool) < max(4, 2 * count):
            raise ValueError(f"Q{q} bietet für diese Breiten zu wenige getrennte Vergleichsfenster.")
        controls += len(pool)
        for start in range(0, runs, 4096):
            if cancelled():
                return None
            block = sums[start:start + 4096]
            if count == 1:
                block += pool[rng.integers(len(pool), size=len(block))]
            else:
                keys = rng.random((len(block), len(pool)))
                indices = np.argpartition(keys, count-1, axis=1)[:, :count]
                block += pool[indices].sum(axis=1)
        progress(int(98 * (i+1) / len(groups)))

    if cancelled():
        return None
    sums /= n
    fixed = sums[:, selected].copy()
    best = sums.max(axis=1)
    which = int(np.argmax(observed))
    depth, best_depth = float(observed[selected]), float(observed[which])
    noise = float(fixed.std(ddof=1))
    snr = float((depth - fixed.mean()) / noise) if noise > 1e-10 else np.nan
    progress(100)
    return LocalResult(n, controls, runs, seed, widths, observed, depth, best_depth,
                       float(widths[which]), noise, snr,
                       int(np.count_nonzero(fixed >= depth)),
                       int(np.count_nonzero(best >= best_depth)), fixed, best)
