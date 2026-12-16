"""Offline-Tests der interaktiven Ansicht und der exportierten Daten."""
import csv
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from lichtkurve.ansicht import EVENTS, export, local_ppm, series, tdb
from lichtkurve.app import BASE, Window, create_app
from lichtkurve.daten import Daten


def example():
    time = np.arange(-100, 101) * .49 / 24
    q = np.where(time < 0, 0, 1)
    y = np.where(q == 0, 500., 2000.)
    flags = np.zeros_like(q)
    flags[0] = 128
    y[0] = 505.
    return Daten(1, time, np.arange(len(y)), q, flags, y * 100, y, y, y / 10)


class Display(unittest.TestCase):
    def test_reference(self):
        data = example()
        y, mean = series(data, "pdc", True, True, 4)
        self.assertTrue(np.isnan(y[0]))
        self.assertTrue(np.all(y[1:] == 0))
        self.assertTrue(np.all(mean[np.isfinite(mean)] == 0))
        self.assertEqual(data.pdc[0], 505.)
        relaxed, _ = series(data, "pdc", False, True, 4)
        self.assertAlmostEqual(relaxed[0], 10_000.)

    def test_export_keeps_flagged_source_and_bounds(self):
        data = example()
        y, mean = series(data, "raw", True, False, 8)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "licht.csv"
            export(path, data, (data.time[0], data.time[2]), y, mean, "raw", True, False, 8)
            with path.open(encoding="utf-8-sig", newline="") as f:
                rows = list(csv.reader(f, delimiter=";"))
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[1][5:7], ["128", "50500,0"])
        self.assertEqual(rows[1][-2:], ["", ""])
        self.assertEqual(rows[2][-2], "50000,0")

    def test_clock_and_epochs(self):
        self.assertEqual(tdb(0).isoformat(), "2009-01-01T12:00:00")
        with (BASE / "blind/ergebnisse/langsignal.csv").open(encoding="utf-8-sig") as file:
            events = [(int(r["quarter"]), float(r["grid_bkjd"])) for r in csv.DictReader(file)]
        self.assertEqual(tuple(events), EVENTS[0][2])


@unittest.skipUnless(len(list((BASE / "originale").glob("*.fits*"))) >= 30, "Archiv fehlt")
class KeplerView(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.gui = Window()
        cls.gui.load(BASE / "originale")
        cls.gui.show()
        cls.app.processEvents()

    @classmethod
    def tearDownClass(cls):
        cls.gui.close()

    def test_local_reference_all_widths_and_native_units(self):
        with (BASE / "lichtkurve/ergebnisse/fenster.csv").open(encoding="utf-8-sig") as file:
            rows = list(csv.DictReader(file))
        data = self.gui.data
        self.assertEqual(len(rows), 24)
        for relative in (False, True):
            for h in (2, 4, 8, 12, 24, 48):
                y, mean = series(data, "pdc", True, relative, h)
                for q, t in EVENTS[0][2]:
                    delta = local_ppm(data, (q, t), y, mean, relative)
                    ref = next(r["abweichung_ppm"] for r in rows if int(r["quartal"]) == q
                               and int(r["fenster_h"]) == h)
                    if q == 10:
                        self.assertTrue(np.isnan(delta))
                        self.assertFalse(ref)
                    else:
                        self.assertAlmostEqual(delta, float(ref), places=4)

    def test_controls_render_and_restore(self):
        w = self.gui
        c = w.chart
        w.jumps[1].click()
        self.assertIn("-124,9", w.local.text())
        w.presets[48].click()
        self.assertIn("-36,8", w.local.text())
        w.line.click()
        self.assertFalse(c.line)
        w.dots.click()
        self.assertTrue(c.line)
        w.dots.click()
        w.jumps[2].click()
        w.zoom(.25)
        self.assertEqual(c.indices().size, 0)
        self.assertFalse(c.snapshot().isNull())
        w.full.click()
        self.assertEqual(c.bounds, c.total)
        w.quarters.setCurrentIndex(4)
        self.assertTrue(np.all(w.data.quarter[c.indices()] == 3))
        w.strict.click()
        self.assertEqual(len(c.valid), 51973)
        w.source.setCurrentIndex(2)
        w.units.setCurrentIndex(1)
        self.assertEqual(len(c.valid), 53029)
        self.assertEqual(c.unit, "Counts/Kadenz")
        w.resize(980, 600)
        self.app.processEvents()
        self.assertFalse(w.grab().isNull())


if __name__ == "__main__":
    unittest.main()
