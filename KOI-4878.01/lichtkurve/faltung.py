"""Faltung an den vorhergesagten Mitten. Alle Messzeiten bleiben unverändert."""
from dataclasses import dataclass
from math import ceil, floor

import numpy as np

from lichtkurve.daten import Daten, _LC_DAYS


@dataclass(frozen=True)
class Event:
    center: float            # vorausgesagte Mitte in BKJD
    q: int | None            # None zwischen den beobachteten Quartalen
    cycle: int
    depth: float             # ppm, positiv bei Verdunkelung, NaN bei fehlender Abdeckung
    good: bool
    reason: str
    y: np.ndarray            # ppm je Zeitabschnitt, negativ bei Verdunkelung
    count: int               # unmarkierte Innenmessungen, auch für verworfene Termine


@dataclass(frozen=True)
class Fold:
    events: list[Event]
    x: np.ndarray            # Stunden zur Mitte
    span: float              # halbe Breite der Darstellung in Stunden
    average: np.ndarray      # gleiches Gewicht je beitragendem Termin
    depth: float
    n: int                   # verwendete Termine
    coverage: np.ndarray     # Zahl beitragender Termine je Zeitabschnitt
    bin_hours: float


def _ratio(top, bottom):
    """Unbelegte Gruppen bleiben leer."""
    return np.divide(top, bottom, out=np.full(len(bottom), np.nan), where=bottom != 0)


def fold(data: Daten, ppm: np.ndarray, period: float, epoch: float, hours: float,
         bin_hours: float = 2., *, catalog: bool = False) -> Fold:
    """Vergleiche gleich lange Fenster um epoch + k × period in Tagen.

    Die Suchreihe ppm dient zur Auswahl der Periode. Für die Tiefe nutzen wir
    erneut PDCSAP, damit die Referenz den vermuteten Transit selbst ausspart.
    Bei Suchtreffern entsprechen die Flanken und Mindestbelegungen blind.suche.
    Wir zentrieren auf die tatsächliche Modellzeit, auch zwischen Rasterpunkten.
    catalog=True verwendet die Referenz der separaten Kataloganalyse analyse.py.
    """
    if np.shape(ppm) != data.time.shape:
        raise ValueError("Suchreihe und Zeitachse müssen gleich lang sein.")
    if (not np.isfinite([period, epoch, hours, bin_hours]).all()
            or min(hours, period, bin_hours) <= 0 or hours >= 12 * period):
        raise ValueError("Periode, Bezugszeit, Fenster und Zeitabschnitt prüfen.")
    if catalog and (hours >= 18 or period <= 3):
        raise ValueError("Das Katalogfenster benötigt freie Vergleichszeiten von 9 bis 36 h.")

    # Vergleichsfenster benachbarter Umläufe dürfen sich nicht überschneiden.
    guard, outer = (9., 36.) if catalog else (.75 * hours, min(2.25 * hours, 12 * period))
    extent = 18. if catalog else outer
    width = min(bin_hours, hours / 2)
    half_bins = floor(extent / width + 1e-10)
    span = width * half_bins

    dated = np.isfinite(data.time)
    t, quarters = data.time[dated], data.quarter[dated]
    if not len(t) or np.any(np.diff(t) <= 0):
        raise ValueError("Eine streng aufsteigende Zeitreihe ist nötig.")
    first = ceil((t[0] - epoch) / period - 1e-10)
    last = floor((t[-1] - epoch) / period + 1e-10)
    n = last - first + 1
    if max(n, 1) * 2 * half_bins > 2_000_000:
        raise ValueError("Zu viele Zeitabschnitte. Bitte eine größere Breite wählen.")
    x = (np.arange(-half_bins, half_bins) + .5) * width
    if not n:
        return Fold([], x, span, np.full_like(x, np.nan), np.nan, 0,
                    np.zeros(len(x), int), width)

    centers = epoch + np.arange(first, last + 1) * period
    cuts = np.r_[0, np.flatnonzero(np.diff(quarters)) + 1, len(t)]
    starts, ends = t[cuts[:-1]], t[cuts[1:] - 1]
    block = np.maximum(0, np.searchsorted(starts, centers, side="right") - 1)
    q = np.where((centers >= starts[block]) & (centers <= ends[block]),
                 quarters[cuts[block]], -1)

    # Eine einzige Zuordnung aller Aufnahmen zum nächsten Termin. Das hält
    # die Berechnung auch bei mehreren tausend Umläufen interaktiv.
    valid = dated & (data.quality == 0) & np.isfinite(data.pdc)
    t = data.time[valid]
    event = np.clip(np.floor((t - centers[0]) / period + .5).astype(int), 0, n - 1)
    offset = (t - centers[event]) * 24
    eps = 1e-9  # Stunden, nur zum Ausgleich von Rundung an exakten Grenzen
    take = (q[event] == data.quarter[valid]) & (np.abs(offset) <= outer + eps)
    event, h, flux = event[take], offset[take], data.pdc[valid][take].astype(float)
    left = h <= -guard + eps
    right = h >= guard - eps
    inside = np.abs(h) <= hours / 2 + eps

    def total(mask, values=None):
        weights = None if values is None else values[mask]
        return np.bincount(event[mask], weights=weights, minlength=n)

    nl, nr, ni = total(left), total(right), total(inside)
    if catalog:
        # Lineare Ausgleichsgerade durch alle Referenzmessungen je Termin.
        ref = left | right
        h0 = _ratio(total(ref, h), nl + nr)
        f0 = _ratio(total(ref, flux), nl + nr)
        dh, df = h - h0[event], flux - f0[event]
        slope = _ratio(total(ref, dh * df), total(ref, dh * dh))
        min_in, min_side = 18, 35
    else:
        # Gerade durch die beiden Flankenmittel an ihren mittleren Messzeiten.
        h0 = _ratio(total(left, h), nl)
        f0 = _ratio(total(left, flux), nl)
        slope = _ratio(_ratio(total(right, flux), nr) - f0,
                       _ratio(total(right, h), nr) - h0)
        min_in = .6 * hours / (24 * _LC_DAYS)
        min_side = .5 * (outer - guard) / (24 * _LC_DAYS)

    reasons = np.full(n, "", dtype=object)
    if catalog:
        edge = (centers - outer / 24 < starts[block]) | (centers + outer / 24 > ends[block])
        reasons[edge] = "Referenz am Quartalsrand unvollständig"
    reasons[np.minimum(nl, nr) < min_side] = "Zu wenige Vergleichswerte"
    reasons[ni < min_in] = "Zu wenige Messungen im Fenster"
    reasons[ni == 0] = "Lücke im Prüffenster"
    reasons[q < 0] = "Kein Quartal mit Messdaten"
    intercept = f0 - slope * h0
    usable = np.isfinite(intercept) & (intercept > np.abs(slope) * outer)
    reasons[(reasons == "") & ~usable] = "Keine gültige Referenz"
    good = reasons == ""

    # Die Tiefe beruht auf den Einzelwerten. Wechsel der Darstellungsbreite
    # darf das gemessene Ergebnis nicht ändern.
    base = intercept[event] + slope[event] * h
    rel = 1e6 * (np.divide(flux, base, out=np.full_like(flux, np.nan),
                           where=usable[event]) - 1.)
    if catalog:
        depths = -_ratio(total(inside, rel), ni)
    else:
        # Wie im Suchalgorithmus am mittleren Innenzeitpunkt vergleichen.
        sums = total(inside, base)
        depths = 1e6 * _ratio(sums - total(inside, flux), sums)
    depths[~good] = np.nan

    # Jeder Termin bekommt pro Bin eine Stimme. Fehlende Bins liefern keine.
    shown = good[event] & (h >= -span - eps) & (h < span - eps)
    column = np.floor((h[shown] + eps) / width).astype(int) + half_bins
    index = event[shown] * len(x) + column
    size = n * len(x)
    counts = np.bincount(index, minlength=size)
    sums = np.bincount(index, weights=rel[shown], minlength=size)
    values = _ratio(sums, counts).reshape(n, len(x))
    coverage = np.sum(np.isfinite(values), axis=0)
    average = _ratio(np.nansum(values, axis=0), coverage)
    events = [
        Event(float(c), int(q[i]) if q[i] >= 0 else None, first + i, float(depths[i]),
              bool(good[i]), reasons[i], values[i], int(ni[i])) for i, c in enumerate(centers)
    ]
    return Fold(events, x, span, average, float(depths[good].mean()) if good.any() else np.nan,
                int(good.sum()), coverage, width)
