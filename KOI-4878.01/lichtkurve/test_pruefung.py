"""Durchgängige Bedienung und Konsistenz der Signalprüfung."""
import csv
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from lichtkurve.app import BASE, Window, create_app


@unittest.skipUnless(len(list((BASE / "originale").glob("*_llc.fits"))) == 15, "Archiv fehlt")
class Signalpruefung(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.w = Window()
        cls.w.load(BASE / "originale")
        cls.w.show()
        cls.s = cls.w.check
        cls.lab = cls.w.lab
        cls.app.processEvents()

    @classmethod
    def tearDownClass(cls):
        cls.w.close()

    def setUp(self):
        self.w.navigation[3].click()
        self.s.quick.click()
        self.s.method.setCurrentIndex(0)
        self.s.tabs[0].click()
        self.app.processEvents()

    def complete(self, worker):
        self.assertTrue(worker.wait(60000))
        self.app.processEvents()
        self.assertIsNone(self.s.worker)
        self.assertTrue(self.w.open_folder.isEnabled())

    def test_move_fixed_window_jump_and_restore(self):
        s = self.s
        self.assertEqual(self.w.pages.currentIndex(), 3)
        self.assertEqual(self.lab.method.currentIndex(), 2)
        self.assertEqual(s.result.n, 10)
        self.assertAlmostEqual(s.result.depth, 39.301, places=3)
        s.events.selectRow(2)
        s.width_slide.setValue(64)
        s.flush()
        self.assertAlmostEqual(s.result.depth, 33.62, places=2)
        self.assertEqual(s.offset.maximum(), .75)
        s.center_slide.setValue(2)
        s.flush()
        self.assertEqual(s.plot.offset, .5)
        self.assertEqual(s.plot.focus, 2)
        s.open_date.click()
        self.assertEqual(self.w.pages.currentIndex(), 0)
        self.assertEqual(self.w.chart.duration, 16)
        self.assertAlmostEqual(self.w.active[1], s.result.events[2].center+.5/24)
        self.w.navigation[3].click()
        self.assertEqual(s.offset.value(), .5)
        s.reset.click()
        self.assertEqual((s.duration.value(), s.offset.value()), (12, 0))

    def test_csv_local_and_global(self):
        s = self.s
        s.tabs[1].click()
        s.run_local.click()
        self.assertFalse(self.w.open_folder.isEnabled())
        self.complete(s.worker)
        self.assertEqual(s.local.hits, 2)
        s.width_mode.setCurrentIndex(1)
        self.assertIn("73 von", s.local_result.text())
        s.tabs[2].click()
        self.assertEqual(s.calibration().stats().hits, 62)
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"signal.csv"
            self.w.write_csv(path)
            with path.open(encoding="utf-8-sig", newline="") as file:
                rows = list(csv.reader(file, delimiter=";"))
            self.assertEqual(rows[1][-2:], ["10", "15"])
            self.assertEqual(rows[2][-1], "Ohne_ppm")
            self.assertEqual(next(r for r in rows if r[0] == "Monte Carlo")[-1], "73")
            self.assertEqual(next(r for r in rows if r[0] == "rotate")[6:8], ["99", "62"])
            self.assertEqual(rows[-1][0], "99")
        s.duration.setValue(10)
        s.flush()
        self.assertIsNone(s.local)
        self.assertEqual(s.calibration().stats().hits, 62)
        s.method.setCurrentIndex(1)
        self.assertEqual(s.calibration().method, "sign")
        self.assertEqual(s.calibration().stats().hits, 85)

    def test_stop_control_without_overwriting(self):
        s = self.s
        s.tabs[2].click()
        previous = s.calibration()
        s.run_global.click()
        self.assertTrue(s.worker)
        self.assertFalse(self.w.navigation[1].isEnabled())
        s.run_global.click()
        self.complete(s.worker)
        self.assertIs(s.calibration(), previous)
        self.assertIn("Abgebrochen", s.notice.text())

    def test_custom_run_new_bounds(self):
        s, lab = self.s, self.lab
        self.w.navigation[1].click()
        lab.low.setValue(448)
        lab.high.setValue(450)
        lab.run_button.click()
        self.complete(lab.worker)
        lab.expand.click()
        lab.check_button.click()
        s.tabs[2].click()
        self.assertIsNone(s.calibration())
        s.runs.setValue(2)
        s.run_global.click()
        self.complete(s.worker)
        result = s.calibration()
        self.assertEqual((result.lo, result.hi), (448, 450))
        self.assertEqual(result.stats().n, 2)
        self.assertEqual(result.original, lab.peak)
        s.runs.setValue(99)

    def test_catalog_and_archive_no_bls_statistics(self):
        s, lab = self.s, self.lab
        self.w.navigation[2].click()
        lab.use_catalog.click()
        lab.check_button.click()
        self.assertEqual(s.duration.value(), 12.58)
        self.assertAlmostEqual(s.result.depth, 88.213, places=3)
        s.tabs[2].click()
        self.assertFalse(s.run_global.isVisible())
        self.w.navigation[1].click()
        lab.method.setCurrentIndex(0)
        lab.go316.click()
        self.w.navigation[3].click()
        self.assertEqual(s.duration.value(), 8)
        self.assertFalse(s.is_bls)
        self.assertEqual(s.result.n, 3)

    def test_small_window(self):
        self.w.resize(980, 600)
        for tab in self.s.tabs:
            tab.click()
            self.app.processEvents()
            self.assertEqual(self.w.width(), 980)
            self.assertEqual(self.w.height(), 600)
            self.assertFalse(self.s.grab().isNull())
        self.w.resize(1260, 814)
