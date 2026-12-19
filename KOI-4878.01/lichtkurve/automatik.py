"""Mehrere vollständige BLS-Suchen mit getrennten Messreihen und Vergleichen."""
import csv
from dataclasses import dataclass, field

import numpy as np

from lichtkurve.daten import Daten
from lichtkurve.faltung import Fold
from lichtkurve.globaltest import SEED, Calibration, Rate, calibrate, saved_calibration
from lichtkurve.lokal import LocalResult, evaluate, leave_one_out, local_test
from lichtkurve.stufen import (DEFAULT_ROUNDS, MAX_ROUNDS, PADDING_H, comparison,
                              remaining, search_input)
from lichtkurve.suche import Peak, search

TOP = 5
NEW_CONTROLS = 19
# Eine Arbeitshilfe zur Auswahl für weitere Messungen, keine Validierungsgrenze.
FOLLOW_UP = .05


@dataclass
class Finding:
    peak: Peak
    folded: Fold
    dimmer: int
    without_deepest: float
    rate: Rate | None
    local: LocalResult | None
    local_note: str
    comparison: bool
    shared: tuple[Peak, ...] = ()

    @property
    def repeatable(self):
        return (self.folded.n >= 3 and self.dimmer * 2 > self.folded.n
                and self.folded.depth > 0 and self.without_deepest > 0)

    @property
    def follow_up(self):
        return self.repeatable and self.rate is not None and self.rate.fap <= FOLLOW_UP

    @property
    def conclusion(self):
        if self.folded.n < 3:
            return "Zu wenige Messungen"
        if not self.repeatable:
            return "Einbrüche zu uneinheitlich"
        if self.rate is None:
            return "Wiederkehrender Einbruch · Zufall noch ungeprüft"
        if self.follow_up:
            return "Weitere Beobachtungen sinnvoll"
        if self.rate.low <= FOLLOW_UP:
            return "Zufallsvergleich noch unsicher"
        return "Kein klarer Hinweis auf einen Planeten"


@dataclass
class Report:
    bounds: tuple[float, float]
    measurements: int
    peaks: list[Peak]
    findings: list[Finding]
    data: Daten
    ppm: np.ndarray
    controls: Calibration | None = None
    saved: bool = False
    empty_reason: str = ""
    later: list["Report"] = field(default_factory=list)

    @property
    def rounds(self):
        return [self, *self.later]

    @property
    def preferred(self):
        return next((i for i, f in enumerate(self.findings) if f.follow_up and not f.comparison), 0)


def selection(peaks, reference):
    """Erst nach der vollständigen Suche zwei frühere Fragestellungen einordnen."""
    chosen = [(p, False) for p in peaks[:TOP]]
    if reference and peaks:
        for period in (316.8551138751, 449.01499):
            p = min(peaks, key=lambda x: abs(x.period-period))
            if abs(p.period-period) <= .25 and all(p != hit for hit, _ in chosen):
                chosen.append((p, True))
    return chosen


def _samples(data, finding):
    """Die tatsächlich in verwertbare Prüffenster fallenden Messpunkte."""
    inside = set()
    good = ((data.quality == 0) & np.isfinite(data.time) & np.isfinite(data.pdc))
    indices = np.flatnonzero(good)
    time = data.time[indices]
    radius = finding.peak.hours / 48 + 1e-9 / 24
    for event in finding.folded.events:
        if event.good:
            a = np.searchsorted(time, event.center-radius)
            b = np.searchsorted(time, event.center+radius, side="right")
            selected = indices[a:b]
            inside.update(selected[data.quarter[selected] == event.q])
    return inside


def _inspect(report, chosen, progress, cancelled, stage):
    data, controls = report.data, report.controls
    findings = []
    for i, (peak, comparison) in enumerate(chosen):
        if cancelled():
            return None
        stage(f"Ich prüfe die einzelnen Termine für Muster {i+1} von {len(chosen)}.")
        args = (data, peak.period, peak.epoch, peak.hours, peak.hours, 0.)
        folded = evaluate(*args)
        dimmer = sum(e.good and e.depth > 0 for e in folded.events)
        rest = float(np.nanmin(leave_one_out(folded))) if folded.n >= 2 else np.nan
        note = ""
        try:
            local = local_test(*args, cancelled=cancelled, seed=SEED)
        except ValueError as exc:
            # Bei Lücken oder kurzen Perioden fehlen oft getrennte Vergleichsfenster.
            local, note = None, str(exc)
        if cancelled():
            return None
        findings.append(Finding(peak, folded, dimmer, rest, controls.stats(peak.score) if controls else None,
                                local, note, comparison))
        progress(88 + int(11*(i+1)/len(chosen)))
    samples = [_samples(data, f) for f in findings]
    for i, f in enumerate(findings):
        f.shared = tuple(other.peak for j, other in enumerate(findings)
                         if i != j and not samples[i].isdisjoint(samples[j]))
    report.findings = findings


def run(data: Daten, ppm, verified_dir=None, *, rounds=DEFAULT_ROUNDS, presets=None,
        progress=lambda pct: None, cancelled=lambda: False, stage=lambda text: None) -> Report | None:
    """Ein Abbruch verwirft alle neuen Runden. Vergleiche steuern nie die Maskierung."""
    if type(rounds) is not int or not 1 <= rounds <= MAX_ROUNDS:
        raise ValueError(f"Bitte 1 bis {MAX_ROUNDS} Suchrunden wählen.")
    progress(0)
    first = None
    for step in range(1, rounds+1):
        if cancelled():
            return None

        def update(pct):
            progress(((step-1)*100 + pct)//rounds)

        def explain(text):
            stage(f"Runde {step} von {rounds}  ·  {text}")

        count, span, bounds = search_input(data, ppm)
        current = Report(bounds, count, [], [], data, ppm)
        if first is None:
            first = current
        if count < 9 or span <= 1:
            first.empty_reason = "Nach der Prüfung der Messqualität bleibt zu wenig Beobachtungszeit."
            break
        explain("Ich suche nach regelmäßigen Einbrüchen." if step == 1 else
                "Frühere Einbrüche sind ausgeblendet. Ich durchsuche die übrigen Messungen.")
        limit = 76 if step > 1 or verified_dir else 12
        peaks = search(data, ppm, *bounds, lambda p: update(p*limit//100), cancelled)
        if cancelled():
            return None
        if not peaks:
            first.empty_reason = "Die Suche fand kein Muster mit mindestens drei ausreichend beobachteten Terminen."
            break
        current.peaks = peaks
        controls = (saved_calibration(verified_dir, peaks[0], bounds, span, "rotate")
                    if step == 1 else None)
        if controls is None:
            controls = comparison(presets, data, ppm, bounds, peaks[0], step)
        current.saved = controls is not None
        if step == 1 and controls is None:
            explain(f"Ich wiederhole die Suche auf {NEW_CONTROLS} verschobenen Messreihen. "
                    "Das kann einige Minuten dauern.")
            controls = calibrate(data, ppm, *bounds, NEW_CONTROLS, SEED,
                                 lambda p: update(limit+p*(88-limit)//100), cancelled,
                                 original=peaks[0])
        if cancelled() or (step == 1 and controls is None):
            return None
        current.controls = controls
        update(88)
        chosen = selection(peaks, verified_dir is not None) if step == 1 else [(peaks[0], False)]
        _inspect(current, chosen, update, cancelled, explain)
        if cancelled():
            return None
        if step > 1:
            first.later.append(current)
        if step < rounds:
            data, ppm = remaining(data, ppm, peaks[0])
    progress(100)
    return first


def write_csv(path, report, kic):
    """Ein Datensatz pro angezeigter Periode mit Suchgrenzen und Kontrollverfahren."""
    def value(x):
        return str(float(x)).replace(".", ",") if np.isfinite(x) else ""

    with open(path, "w", encoding="utf-8-sig", newline="") as file:
        write = csv.writer(file, delimiter=";").writerow
        write(["KIC", "Auswahl", "BLS_Rang", "Periode_d", "Epoche_BKJD", "Dauer_h", "Suchwert",
               "Erwartet", "Verwertbar", "Dunkler", "Tiefe_ppm", "Ohne_staerksten_ppm",
               "Gemeinsame_Messwerte_mit_Rang", "Kontrollen", "Mindestens_so_stark",
               "Fehlalarmrate_plus_eins", "Einschaetzung", "Suchbereich_von_d", "bis_d",
               "Messwerte", "Verfahren", "Startwert", "Kontrollen_gespeichert",
               "Lokale_Ziehungen", "Lokal_fest", "Lokal_nach_Breitenwahl", "Lokal_Hinweis",
               "Suchrunde", "Ausgeblendet_Perioden_d", "Ausgeblendet_Halbfenster_h", "Vergleichsbasis"])
        for i, current in enumerate(report.rounds):
            previous = [s.peaks[0] for s in report.rounds[:i]]
            controls = current.controls
            for f in current.findings:
                p, r, local = f.peak, f.rate, f.local
                write([kic, "Vergleich" if f.comparison else "Suche", p.rank,
                       *map(value, (p.period, p.epoch, p.hours, p.score)), len(f.folded.events),
                       f.folded.n, f.dimmer, value(f.folded.depth), value(f.without_deepest),
                       " / ".join(str(q.rank) for q in f.shared),
                       r.n if r else "", r.hits if r else "", value(r.fap) if r else "",
                       f.conclusion, *map(value, current.bounds), current.measurements,
                       controls.method if controls else "", controls.seed if controls else "",
                       "ja" if current.saved else "nein", local.runs if local else "",
                       local.hits if local else "", local.best_hits if local else "", f.local_note,
                       i+1, " / ".join(value(q.period) for q in previous),
                       " / ".join(value(q.hours/2+PADDING_H) for q in previous),
                       ("Restreihe mit festen Lücken" if i else "Gesamte Reihe") if r else "ungeprüft"])
