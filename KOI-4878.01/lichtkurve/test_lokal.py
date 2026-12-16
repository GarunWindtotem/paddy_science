"""Prüfung der festen Referenz und des lokalen Zufallstests."""
from pathlib import Path
import unittest

import numpy as np

from lichtkurve.daten import load_folder
from lichtkurve.lokal import evaluate, leave_one_out, limits, local_test
from lichtkurve.test_faltung import observations


ROOT = Path(__file__).resolve().parents[1]
PERIOD, EPOCH = 96.04361685171787, 162.59292335903106


class Synthetic(unittest.TestCase):
    def setUp(self):
        # Drei 4-h-Transits, jeweils 3 h später als erwartet.
        t = (np.arange(90 * 48) + .5) / 48
        q = (t / 30).astype(int)
        h = (t - 15 - 30 * q) * 24
        loss = (abs(h - 3) < 2) * (1 + q) * 1e-4
        self.data = observations(t, (5000 + 3000 * q + 2 * t) * (1 - loss), q)

    def test_move_window_only(self):
        for catalog, width in [(False, 12.), (True, 12.58)]:
            old = evaluate(self.data, 30, 15, width, width, 0, catalog=catalog)
            new = evaluate(self.data, 30, 15, width, 4, 3, catalog=catalog)
            self.assertAlmostEqual(new.depth, 200.)
            self.assertLess(old.depth, 80.)
            np.testing.assert_array_equal(new.x, old.x)
            np.testing.assert_allclose(new.average, old.average, atol=1e-8)
            self.assertEqual([e.center for e in new.events], [15, 45, 75])
            self.assertEqual([e.count for e in new.events], [8, 8, 8])
            np.testing.assert_allclose(leave_one_out(new), [250, 200, 150])

    def test_quality_flags_change_coverage(self):
        d = self.data
        d.quality[(d.time > 15 + 1/24) & (d.time < 15 + 5/24)] = 128
        wide = evaluate(d, 30, 15, 12, 12, 0)
        narrow = evaluate(d, 30, 15, 12, 4, 3)
        self.assertEqual((wide.n, narrow.n), (3, 2))
        self.assertFalse(narrow.events[0].good)
        self.assertIn("Lücke", narrow.events[0].reason)
        self.assertTrue(np.all(narrow.coverage == 2))
        np.testing.assert_allclose(leave_one_out(narrow), [np.nan, 300, 200])

    def test_invalid_width_offset_and_dense_events(self):
        self.assertEqual(limits(12), (1, 17.5, 2.75))
        self.assertEqual(limits(12.58, 4, catalog=True), (1, 17.5, 6.75))
        for duration, offset in [(.5, 0), (12, -3), (12, np.nan), (17.51, 0)]:
            with self.assertRaises(ValueError):
                evaluate(self.data, 30, 15, 12, duration, offset)
        for period in (3, 100):
            with self.assertRaises(ValueError):
                local_test(self.data, period, 15, 12, 12, 0)
        for kwargs in ({"seed": -2}, {"runs": 1}, {"runs": 1_000_001}):
            with self.assertRaises(ValueError):
                local_test(self.data, 30, 15, 12, 12, 0, **kwargs)

    def test_require_common_events_for_width_comparison(self):
        d = self.data
        # 6 fehlende Kadenzen lassen sich bei 12 h noch verkraften, bei 6 h nicht.
        d.quality[abs(d.time - 15) < 1.5 / 24] = 128
        self.assertEqual(evaluate(d, 30, 15, 12, 12, 0).n, 3)
        self.assertEqual(evaluate(d, 30, 15, 12, 6, 0).n, 2)
        with self.assertRaisesRegex(ValueError, "drei Termine"):
            local_test(d, 30, 15, 12, 12, 0)

    def test_controls_same_trials_and_cancellation(self):
        progress = []
        args = self.data, 30, 15, 12, 4, 3
        r = local_test(*args, runs=50, progress=progress.append)
        np.testing.assert_allclose(r.widths, [4, 6, 8, 10])
        self.assertAlmostEqual(r.depth, 200.)
        self.assertEqual(r.best_width, 4.)
        self.assertEqual(r.best_hits, 0)
        self.assertEqual((progress[0], progress[-1]), (0, 100))
        self.assertTrue(np.all(r.best >= r.fixed))
        # Die Kontrollen dürfen kein Zielsignal enthalten.
        np.testing.assert_allclose(r.best, 0, atol=1e-7)
        progress.clear()
        self.assertIsNone(local_test(*args, runs=50, progress=progress.append,
                                     cancelled=lambda: progress[-1] > 0))
        self.assertLess(progress[-1], 100)

    def test_multiple_per_quarter_and_ties(self):
        d = self.data
        d.quarter[:] = 0
        d.pdc[:] = 10
        r = local_test(d, 30, 15, 12, 12, 0, runs=50)
        self.assertEqual((r.n, r.hits, r.best_hits), (3, 50, 50))
        self.assertTrue(np.isnan(r.snr))


@unittest.skipUnless(len(list((ROOT / "originale").glob("*_llc.fits"))) == 15,
                     "Für die Archivtests werden alle 15 Kepler-Quartale benötigt.")
class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load_folder(ROOT / "originale")

    def test_96_days(self):
        args = self.data, PERIOD, EPOCH, 12, 12, 0
        f = evaluate(*args)
        r = local_test(*args)
        self.assertEqual((f.n, r.n, r.controls, r.runs), (10, 10, 224, 100_000))
        np.testing.assert_array_equal(r.widths, [6, 8, 10, 12, 14, 16])
        np.testing.assert_allclose(r.depths, [28.107, 27.732, 31.039, 39.301, 37.352, 33.619],
                                   atol=.001)
        self.assertAlmostEqual(f.depth, r.depth)
        self.assertEqual((r.hits, r.best_hits), (2, 73))
        self.assertAlmostEqual(r.noise, 9.52939, places=5)
        self.assertAlmostEqual(r.snr, 3.87390, places=5)
        self.assertAlmostEqual(np.nanmin(leave_one_out(f)), 33.40861, places=5)
        self.assertAlmostEqual(np.nanmax(leave_one_out(f)), 44.30194, places=5)

    def test_catalog_offset_and_extra_width(self):
        args = self.data, 449.01499, 144.707, 12.58, 12., .25
        f = evaluate(*args, catalog=True)
        r = local_test(*args, catalog=True, runs=50)
        self.assertEqual((f.n, r.n), (3, 3))
        self.assertAlmostEqual(f.depth, r.depth)
        self.assertIn(12., r.widths)
        self.assertTrue(np.all(r.widths / 2 + .25 < 9))


if __name__ == "__main__":
    unittest.main()
