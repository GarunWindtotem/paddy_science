"""Kontrollsuchen mit synthetischen Messungen und unabhängigem BLS-Vergleich."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from lichtkurve.globaltest import Calibration, calibrate, load_csv, save_csv, sections, surrogate
from lichtkurve.suche import Peak, bls_mask, detrend, search
from lichtkurve.test_suche_gui import example


class ControlTests(unittest.TestCase):
    def setUp(self):
        self.data = example()
        self.data.quarter[self.data.time > 172] = 1
        self.ppm = detrend(self.data)
        self.parts = sections(self.data, self.ppm)
        self.peak = Peak(3.2, 122., 4., 7., 8, 1)

    def test_rolls_preserve_mask_values_and_neighbours(self):
        d, y = self.data, self.ppm
        keep = bls_mask(d, y)
        self.assertEqual(len(self.parts), 3)
        np.testing.assert_array_equal(np.concatenate(self.parts), np.flatnonzero(keep))
        raw = y.copy()
        changed = surrogate(d, y, self.parts, 834, 2)
        np.testing.assert_array_equal(y, raw)
        np.testing.assert_array_equal(keep, bls_mask(d, changed))
        np.testing.assert_array_equal(changed[~keep], y[~keep])
        np.testing.assert_array_equal(changed, surrogate(d, y, self.parts, 834, 2))
        self.assertFalse(np.allclose(changed[keep], surrogate(d, y, self.parts, 834, 3)[keep]))
        for idx in self.parts:
            self.assertEqual(np.ptp(d.quarter[idx]), 0)
            self.assertLessEqual(np.diff(d.time[idx]).max(), .25)
            shift = np.argmax(changed[idx]) - np.argmax(y[idx])
            np.testing.assert_array_equal(changed[idx], np.roll(y[idx], shift))

    def test_one_sign_per_quarter(self):
        d, y = self.data, self.ppm
        keep = bls_mask(d, y)
        changed = surrogate(d, y, self.parts, 44, 1, "sign")
        np.testing.assert_array_equal(changed[~keep], y[~keep])
        for q in np.unique(d.quarter):
            m = keep & (d.quarter == q)
            self.assertTrue(np.array_equal(changed[m], y[m]) or np.array_equal(changed[m], -y[m]))

    def test_repeats_identical_search(self):
        progress = []
        args = 3., 3.5
        d, y = self.data, self.ppm
        result = calibrate(d, y, *args, 2, 31, progress.append, lambda: False)
        self.assertAlmostEqual(result.original.period, 3.2719, delta=.005)
        self.assertEqual(len(result.controls), 2)
        for i, peak in enumerate((result.original, *result.controls)):
            values = surrogate(d, y, self.parts, 31, i) if i else y
            peaks = search(d, values, *args, lambda pct: None, lambda: False)
            self.assertEqual(peak, peaks[0] if peaks else None)
        self.assertEqual((progress[0], progress[-1]), (0, 100))
        self.assertEqual(progress, sorted(set(progress)))

    def test_cancellation_and_empty_original(self):
        progress = []
        result = calibrate(self.data, self.ppm, 3., 3.5, 2, 31, progress.append,
                           lambda: bool(progress) and progress[-1] > 45)
        self.assertIsNone(result)
        self.assertLess(progress[-1], 100)
        with self.assertRaisesRegex(ValueError, "Originalreihe"):
            calibrate(self.data, np.zeros_like(self.ppm), 3., 3.5, 2, 1, progress.append,
                      lambda: False)
        for n, seed, method in ((0, 1, "rotate"), (1, -3, "sign"), (1, 1, "other")):
            with self.assertRaises(ValueError):
                calibrate(self.data, self.ppm, 3., 3.5, n, seed, progress.append,
                          lambda: False, method)

    def test_empty_control_ties_and_wilson(self):
        p = self.peak
        sequences = [[p], [], [replace(p, score=6.)], [p], [replace(p, score=8.)]]
        with patch("lichtkurve.globaltest.search", side_effect=sequences):
            result = calibrate(self.data, self.ppm, 3., 3.5, 4, 381, lambda x: None, lambda: False)
        rate = result.stats()
        self.assertEqual((rate.hits, rate.n, rate.fap), (2, 4, .6))
        self.assertAlmostEqual(rate.low, .150039, places=5)
        self.assertAlmostEqual(rate.high, .849961, places=5)
        self.assertEqual(result.stats(6.).hits, 3)
        self.assertEqual(result.stats(9.).fap, .2)
        with self.assertRaises(ValueError):
            result.stats(np.nan)

    def test_csv_keeps_empty_controls_and_rejects_bad_rows(self):
        result = Calibration(self.peak, (None, self.peak), 78, .5, 735.)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "kontrollen.csv"
            save_csv(path, result)
            self.assertEqual(result, load_csv(path))
            text = path.read_text(encoding="utf-8")
            for bad in (text.replace("2,78,", "2,79,"), text.replace("2,78,", "1,78,"),
                        text.replace("3.2,", "nan,"), text.splitlines()[0]):
                path.write_text(bad, encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_csv(path)


class ReferenceTests(unittest.TestCase):
    def test_reference(self):
        controls = load_csv(Path(__file__).parent / "ergebnisse" / "global96.csv")
        self.assertEqual((controls.method, controls.seed, controls.lo, controls.hi),
                         ("rotate", 960436, .5, 735.))
        p = controls.original
        self.assertAlmostEqual(p.period, 96.0436168517)
        self.assertAlmostEqual(p.score, 7.46487248506)
        self.assertEqual((p.hours, p.events), (12., 5))
        r = controls.stats()
        self.assertEqual((r.hits, r.n, r.fap), (62, 99, .63))
        self.assertAlmostEqual(r.low, .52792445)
        self.assertAlmostEqual(r.high, .71516817)

    def test_quarter_sign_reference(self):
        root = Path(__file__).parent / "ergebnisse"
        signed = load_csv(root / "sign96.csv")
        self.assertEqual(signed.original, load_csv(root / "global96.csv").original)
        self.assertEqual((signed.method, signed.seed, signed.lo, signed.hi),
                         ("sign", 960436, .5, 735.))
        r = signed.stats()
        self.assertEqual((r.hits, r.n, r.fap), (85, 99, .86))
        self.assertAlmostEqual(r.low, .77652791)
        self.assertAlmostEqual(r.high, .91385514)


if __name__ == "__main__":
    unittest.main()
