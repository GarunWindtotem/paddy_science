"""Von einer unbekannten Lichtkurve bis zum erklärten Treffer und zum Export."""
import csv
from dataclasses import replace
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from lichtkurve.app import AUTO, BASE, Window, create_app
from lichtkurve.automatik import NEW_CONTROLS, run, selection
from lichtkurve.globaltest import load_csv, saved_calibration
from lichtkurve.labor import saved_bls
from lichtkurve.suche import detrend
from lichtkurve.test_suche_gui import example


class Algorithmus(unittest.TestCase):
    def test_blind_recovery_and_new_controls(self):
        data = example()
        data.quarter[:] = np.floor((data.time-120)/15)
        steps = []
        report = run(data, detrend(data), progress=steps.append)
        self.assertEqual(steps, sorted(steps))
        self.assertEqual((steps[0], steps[-1]), (0, 100))
        self.assertFalse(report.saved)
        self.assertEqual(len(report.findings), 5)
        first = report.findings[0]
        self.assertAlmostEqual(first.peak.period, 3.2719, delta=.005)
        self.assertEqual(first.rate.n, NEW_CONTROLS)
        self.assertTrue(first.repeatable)
        self.assertFalse(replace(first, without_deepest=-1.).repeatable)
        self.assertFalse(replace(first, dimmer=1).repeatable)
        self.assertFalse(any(f.comparison for f in report.findings))
        self.assertTrue(first.follow_up)
        self.assertIn("Beobachtungen", first.conclusion)

    def test_empty_and_cancel(self):
        data = example()
        values = detrend(data)
        self.assertIsNone(run(data, values, cancelled=lambda: True))
        self.assertIn("zu wenig", run(data, np.full_like(values, np.nan)).empty_reason)
        self.assertIn("kein Muster", run(data, np.zeros_like(values)).empty_reason)
        progress = []
        self.assertIsNone(run(data, values, progress=progress.append,
                              cancelled=lambda: bool(progress) and progress[-1] >= 6))
        self.assertLess(progress[-1], 100)

    def test_strict_reference_and_separate_selection(self):
        folder = BASE/"lichtkurve"/"ergebnisse"
        peaks = saved_bls(folder/"bls.csv")
        self.assertEqual([p.rank for p, _ in selection(peaks, False)], [1,2,3,4,5])
        self.assertEqual([p.rank for p, extra in selection(peaks, True) if extra], [31,66])
        self.assertEqual(selection([peaks[65]], True), [(peaks[65], False)])
        args = (peaks[0], (.5, 733.), 1466., "rotate")
        self.assertIsNone(saved_calibration(None, *args))
        self.assertIsNone(saved_calibration(folder, peaks[0], (80., 110.), 1466., "rotate"))
        self.assertIsNone(saved_calibration(folder, peaks[1], *args[1:]))
        with TemporaryDirectory() as tmp:
            (Path(tmp)/"global96.csv").write_bytes(b"falsch")
            self.assertIsNone(saved_calibration(Path(tmp), *args))


@unittest.skipUnless(len(list((BASE/"originale").glob("*_llc.fits"))) == 15, "Archiv fehlt")
class Einstieg(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.w = Window()
        cls.w.load(BASE/"originale")
        cls.w.show()
        cls.a = cls.w.auto
        cls.app.processEvents()

    @classmethod
    def tearDownClass(cls):
        cls.w.close()

    def finish(self):
        self.assertTrue(self.a.worker.wait(60_000))
        for _ in range(3):
            self.app.processEvents()
        self.assertIsNone(self.a.worker)
        self.assertTrue(self.w.open_folder.isEnabled())

    def test_run_export_navigation_and_cancel(self):
        w, a = self.w, self.a
        self.assertEqual(w.pages.currentIndex(), AUTO)
        self.assertFalse(w.csv.isEnabled())
        self.assertTrue(a.start.isEnabled())
        self.assertEqual(a.rounds.value(), 3)
        a.rounds.setValue(1)
        # Die BLS-Rechnung selbst läuft ungepatcht im EXE-Selbsttest und im Injektionstest.
        with patch("lichtkurve.automatik.search", return_value=w.lab.reference_bls) as search:
            a.start.click()
            self.assertFalse(w.open_folder.isEnabled())
            self.assertFalse(w.navigation[1].isEnabled())
            self.finish()
            search.assert_called_once()
        r = a.report
        self.assertTrue(r.saved)
        self.assertEqual(w.lab.peak, r.peaks[0])
        self.assertTrue(w.csv.isEnabled())
        self.assertEqual([f.rate.hits for f in r.findings], [62, 91, 96, 96, 96, 99, 99])
        self.assertEqual([f.dimmer for f in r.findings], [8, 8, 3, 3, 3, 3, 3])
        self.assertFalse(any(f.follow_up for f in r.findings))
        self.assertEqual([p.rank for p in r.findings[2].shared], [5, 31])
        self.assertTrue(r.findings[2].local_note)
        self.assertIsNone(r.findings[2].local)
        self.assertEqual(a.timeline.counts, (8, 2, 5))
        self.assertIn("62 von 99", a.control_title.text())
        w.resize(980, 600)
        self.app.processEvents()
        self.assertEqual(w.width(), 980)
        self.assertFalse(a.profile.isVisible())
        self.assertTrue(a.meaning.isVisible())
        w.resize(1260, 814)
        self.app.processEvents()
        self.assertTrue(a.profile.isVisible())
        self.assertFalse(w.grab().isNull())
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"test.csv"
            w.write_csv(path)
            with path.open(encoding="utf-8-sig", newline="") as file:
                rows = list(csv.DictReader(file, delimiter=";"))
            self.assertEqual(len(rows), 7)
            self.assertEqual(rows[0]["Mindestens_so_stark"], "62")
            self.assertEqual(rows[-1]["Auswahl"], "Vergleich")
            self.assertEqual(rows[2]["Lokale_Ziehungen"], "")
        called = []
        a.help_requested.disconnect()
        a.help_requested.connect(lambda: called.append(True))
        a.why.click()
        self.assertEqual(called, [True])
        a.choices[5].click()
        a.open_details.click()
        self.assertEqual(w.pages.currentIndex(), 3)
        self.assertEqual(w.lab.peak.rank, 31)
        self.assertIs(w.check.local, r.findings[5].local)
        self.assertIs(w.check.calibration(), r.controls)
        w.home.click()
        a.choices[6].click()
        a.all.click()
        self.assertEqual(w.pages.currentIndex(), 1)
        self.assertEqual(w.lab.peak.rank, 66)
        w.home.click()
        a.repeat.click()
        a.start.click()
        self.finish()
        self.assertTrue(a.back.isVisible())
        self.assertIs(a.report, r)
        a.back.click()
        self.assertTrue(w.csv.isEnabled())
        self.assertEqual(a.selected, 6)
        w.load(BASE/"originale")
        self.assertIsNone(a.report)
        self.assertFalse(w.csv.isEnabled())
        self.assertEqual(a.stack.currentIndex(), 0)
