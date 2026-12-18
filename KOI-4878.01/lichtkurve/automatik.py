"""Ein Suchlauf vom vollständigen BLS-Raster bis zu den erklärbaren Befunden."""
import csv
from dataclasses import dataclass

import numpy as np

from lichtkurve.daten import Daten
from lichtkurve.faltung import Fold
from lichtkurve.globaltest import SEED, Calibration, Rate, calibrate, saved_calibration
from lichtkurve.lokal import LocalResult, evaluate, leave_one_out, local_test
from lichtkurve.suche import Peak, bls_mask, search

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
    rate: Rate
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
        return self.repeatable and self.rate.fap <= FOLLOW_UP

    @property
    def conclusion(self):
        if self.folded.n < 3:
            return "Zu wenige Messungen"
        if not self.repeatable:
            return "Einbrüche zu uneinheitlich"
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
    controls: Calibration | None = None
    saved: bool = False
    empty_reason: str = ""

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


def run(data: Daten, ppm, verified_dir=None, *, progress=lambda pct: None,
        cancelled=lambda: False, stage=lambda text: None) -> Report | None:
    """Suche neu rechnen. verified_dir nur bei vollständig geprüften Originaldateien setzen."""
    progress(0)
    if cancelled():
        return None
    t = data.time[bls_mask(data, ppm)]
    span = float(np.ptp(t)) if len(t) else 0.
    bounds = (.5, min(735., span/2))
    if len(t) < 9 or span <= 1:
        progress(100)
        return Report(bounds, len(t), [], [], empty_reason=(
            "Nach der Prüfung der Messqualität bleibt zu wenig Beobachtungszeit. "
            "Mit weiteren Quartalen lässt sich länger nach Wiederholungen suchen."))
    stage("Ich suche nach regelmäßig wiederkehrenden Lichtverlusten.")
    limit = 76 if verified_dir is not None else 5
    peaks = search(data, ppm, *bounds, lambda p: progress(int(p*limit/100)), cancelled)
    if cancelled():
        return None
    if not peaks:
        progress(100)
        return Report(bounds, len(t), [], [], empty_reason=(
            "Die Suche fand kein Muster mit mindestens drei ausreichend beobachteten Terminen. "
            "Kleine Einbrüche können in den Schwankungen verborgen bleiben."))

    controls = saved_calibration(verified_dir, peaks[0], bounds, span, "rotate")
    saved = controls is not None
    if not saved:
        stage(f"Ich wiederhole die ganze Suche auf {NEW_CONTROLS} verschobenen Messreihen. "
              "Das kann einige Minuten dauern.")
        controls = calibrate(data, ppm, *bounds, NEW_CONTROLS, SEED,
                             lambda p: progress(limit+int(p*(88-limit)/100)), cancelled,
                             original=peaks[0])
    if cancelled() or controls is None:
        return None
    progress(88)
    chosen = selection(peaks, verified_dir is not None)
    findings = []
    for i, (peak, comparison) in enumerate(chosen):
        if cancelled():
            return None
        stage(f"Ich prüfe die einzelnen Termine und den Zufallsvergleich für Muster {i+1} von {len(chosen)}.")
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
        findings.append(Finding(peak, folded, dimmer, rest, controls.stats(peak.score),
                                local, note, comparison))
        progress(88 + int(11*(i+1)/len(chosen)))
    samples = [_samples(data, f) for f in findings]
    for i, f in enumerate(findings):
        f.shared = tuple(other.peak for j, other in enumerate(findings)
                         if i != j and not samples[i].isdisjoint(samples[j]))
    if cancelled():
        return None
    progress(100)
    return Report(bounds, len(t), peaks, findings, controls, saved)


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
               "Lokale_Ziehungen", "Lokal_fest", "Lokal_nach_Breitenwahl", "Lokal_Hinweis"])
        for f in report.findings:
            p, r, local = f.peak, f.rate, f.local
            write([kic, "Vergleich" if f.comparison else "Suche", p.rank,
                   *map(value, (p.period, p.epoch, p.hours, p.score)), len(f.folded.events),
                   f.folded.n, f.dimmer, value(f.folded.depth), value(f.without_deepest),
                   " / ".join(str(q.rank) for q in f.shared), r.n, r.hits, value(r.fap),
                   f.conclusion, *map(value, report.bounds), report.measurements,
                   report.controls.method, report.controls.seed, "ja" if report.saved else "nein",
                   local.runs if local else "", local.hits if local else "",
                   local.best_hits if local else "", f.local_note])
