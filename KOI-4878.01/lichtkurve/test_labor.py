"""Tatsächliche Klicks, Zustandswechsel und Rechenläufe der drei Ansichten."""
import csv
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from lichtkurve.app import BASE, Window, create_app
from lichtkurve.labor import reference


@unittest.skipUnless(len(list((BASE / "originale").glob("*_llc.fits"))) == 15, "Archiv fehlt")
class Verknuepfung(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.w = Window()
        cls.w.load(BASE / "originale")
        cls.lab = cls.w.lab
        cls.w.show()
        cls.app.processEvents()

    @classmethod
    def tearDownClass(cls):
        cls.w.close()

    def setUp(self):
        self.w.resize(1260, 814)
        self.w.navigation[1].click()
        self.lab.method.setCurrentIndex(0)
        self.lab.select(45)
        self.app.processEvents()

    def test_peaks_to_curves(self):
        lab = self.lab
        self.assertEqual(len(lab.spectrum.points), 2000)
        for rank, usable in [(14, 3), (1, 2), (46, 3), (56, 0)]:
            pos = lab.spectrum.points[rank-1].toPoint()
            QTest.mouseClick(lab.spectrum, Qt.MouseButton.LeftButton, pos=pos)
            self.app.processEvents()
            self.assertEqual(lab.peak.rank, rank)
            self.assertEqual(lab.hits.currentIndex().row(), rank-1)
            self.assertIs(lab.result, lab.preview.result)
            self.assertIs(lab.result, lab.big.result)
            self.assertEqual(lab.result.n, usable)
            self.assertEqual(lab.preview_note.text(), lab.status.text())
            self.assertNotIn("nan", lab.preview_note.text().lower())
        self.assertIn("Keine Tiefe", lab.preview_note.text())

    def test_incomplete_folder_never_borrows_archived_peaks(self):
        with TemporaryDirectory() as tmp:
            self.assertEqual(reference(Path(tmp), BASE), [])
            self.assertEqual(reference(BASE / "originale", Path(tmp)), [])

    def test_fold_and_back(self):
        lab, w = self.lab, self.w
        lab.go316.click()
        lab.expand.click()
        self.app.processEvents()
        self.assertEqual(w.pages.currentIndex(), 2)
        self.assertAlmostEqual(lab.result.depth, 89.4, places=1)
        self.assertFalse(lab.result.events[2].good)
        lab.dates.selectRow(1)
        lab.go_to.click()
        self.assertEqual(w.pages.currentIndex(), 0)
        self.assertEqual(w.active[0], 7)
        self.assertEqual(w.chart.duration, 8)
        self.assertAlmostEqual(w.active[1], lab.peak.epoch + lab.peak.period)
        w.group.setCurrentIndex(1)
        w.fold_button.click()
        self.assertEqual(w.pages.currentIndex(), 2)
        self.assertTrue(lab.catalog)
        self.assertAlmostEqual(lab.result.depth, 88.213, places=3)
        lab.dates.selectRow(3)
        lab.go_to.click()
        self.assertEqual(w.pages.currentIndex(), 0)
        self.assertIsNone(w.active[0])
        self.assertEqual(len(w.chart.indices()), 0)
        w.group.setCurrentIndex(0)
        w.fold_button.click()
        self.assertEqual(lab.peak.rank, 14)
        self.assertFalse(lab.catalog)

    def test_period_changes_centers_and_csv(self):
        w, lab = self.w, self.lab
        with TemporaryDirectory() as tmp:
            filename = Path(tmp) / "ansicht.csv"

            def read():
                w.write_csv(filename)
                with filename.open(encoding="utf-8-sig", newline="") as file:
                    return list(csv.reader(file, delimiter=";"))

            self.assertEqual(len(read()), 2001)
            lab.expand.click()
            lab.use_catalog.click()
            x = np.array([e.center for e in lab.result.events])
            depth = lab.result.depth
            lab.bin_size.setCurrentIndex(1)
            self.assertAlmostEqual(lab.result.depth, depth)
            lab.shift.setValue(12)
            rows = read()
            self.assertEqual(len(rows), 6)
            self.assertEqual(rows[-2][8], "")
            self.assertEqual(rows[-1][3], "Mittel")
            self.assertAlmostEqual(float(rows[1][1].replace(",", ".")), 449.26499)
            np.testing.assert_allclose(np.array([e.center for e in lab.result.events])-x,
                                       np.arange(4)*.25)
            lab.restore.click()
            lab.bin_size.setCurrentIndex(2)
            self.assertAlmostEqual(lab.result.depth, depth)

    def test_trend_and_filter(self):
        w = self.w
        w.navigation[0].click()
        w.source.setCurrentIndex(0)
        w.strict.setChecked(True)
        w.units.setCurrentIndex(2)
        self.assertEqual(len(w.chart.valid), 44463)
        self.assertIs(w.chart.y, w.lab.ppm)
        w.strict.setChecked(False)
        self.assertEqual(w.units.currentIndex(), 0)
        self.assertEqual(len(w.chart.valid), 51973)
        w.strict.setChecked(True)

    def test_new_search_and_cancel(self):
        lab = self.lab
        lab.low.setValue(.5)
        lab.high.setValue(735)
        lab.run_button.click()
        self.assertFalse(self.w.open_folder.isEnabled())
        lab.run_button.click()
        self.assertTrue(lab.worker.wait(60_000))
        self.app.processEvents()
        self.assertTrue(self.w.open_folder.isEnabled())
        self.assertEqual(lab.peak.rank, 46)
        self.assertIn("abgebrochen", lab.message.text())
        lab.low.setValue(448)
        lab.high.setValue(450)
        lab.run_button.click()
        self.assertTrue(lab.worker.wait(60_000))
        self.app.processEvents()
        self.assertEqual(lab.method.currentIndex(), 1)
        self.assertLess(abs(lab.peak.period-449), .1)
        self.assertEqual(lab.result.n, 3)
        self.assertFalse(lab.go316.isEnabled())
        self.assertTrue(lab.go449.isEnabled())
        self.assertIs(lab.preview.result, lab.result)
        lab.method.setCurrentIndex(0)
        self.assertEqual(lab.peak.rank, 46)
        self.assertEqual(len(lab.peaks), 2000)


if __name__ == "__main__":
    unittest.main()
