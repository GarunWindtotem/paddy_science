"""Numerische Kontrollen an künstlichen Messungen und den Kepler-Daten."""
import csv
from pathlib import Path
import unittest

import numpy as np

from lichtkurve.daten import Daten, load_folder
from lichtkurve.faltung import fold


ROOT = Path(__file__).resolve().parents[1]


def observations(time, flux, q=None):
    n = len(time)
    if q is None:
        q = np.zeros(n, int)
    return Daten(1, time, np.arange(n), q, np.zeros(n, int), flux.copy(),
                 flux.copy(), flux.copy(), np.full(n, np.nan))


class Synthetic(unittest.TestCase):
    def setUp(self):
        # 2 vollständige Zyklen in unterschiedlichen Quartalen. Der Stern wird
        # erst um 100, dann um 300 ppm dunkler. Die Basis selbst ist geneigt.
        h = np.arange(-23.75, 24., .5)
        t = np.r_[h / 24, 5 + h / 24]
        q = np.repeat([0, 1], len(h))
        y = (5000 + 8000 * q + 2 * t) * (1 - (np.tile(abs(h), 2) < 4) * (1 + 2 * q) * 1e-4)
        self.data = observations(t, y, q)
        self.ppm = np.zeros_like(y)

    def test_equal_weight_variable_density(self):
        d = self.data
        # Der erste Termin hat nur 12 Innenwerte, der zweite 16.
        d.quality[(d.time > 0) & (d.time < 2 / 24)] = 128
        d.pdc[d.quality != 0] = 50_000.
        result = fold(d, self.ppm, 5., 5., 8.)
        self.assertEqual(result.n, 2)
        self.assertEqual([e.cycle for e in result.events], [-1, 0])
        self.assertEqual([e.count for e in result.events], [12, 16])
        np.testing.assert_allclose([e.depth for e in result.events], [100., 300.], atol=1e-6)
        self.assertAlmostEqual(result.depth, 200.)
        lost = result.x == 1
        self.assertTrue(np.isnan(result.events[0].y[lost]).all())
        np.testing.assert_equal(result.coverage[lost], 1)
        np.testing.assert_allclose(result.average[lost], -300.)
        np.testing.assert_allclose(result.average[(abs(result.x) < 4) & ~lost], -200.)
        np.testing.assert_allclose(result.average[abs(result.x) > 4], 0., atol=1e-6)
        self.assertAlmostEqual(fold(d, self.ppm, 5., 0., 8., .5).depth, result.depth)

    def test_empty_reference_and_gap(self):
        d = self.data
        d.time[d.time < -5 / 24] = np.nan
        d.pdc[np.abs(d.time - 5) <= 4 / 24] = np.nan
        result = fold(d, self.ppm, 5., 0., 8.)
        self.assertEqual(result.n, 0)
        self.assertTrue(np.isnan(result.depth))
        self.assertTrue(np.isnan(result.average).all())
        self.assertIn("Vergleich", result.events[0].reason)
        self.assertEqual(result.events[1].count, 0)
        self.assertIn("Lücke", result.events[1].reason)
        self.assertFalse(any(e.good for e in result.events))

    def test_quarter_change(self):
        d = self.data
        d.quarter[d.time > 5 + 5 / 24] = 2
        result = fold(d, self.ppm, 5., 0., 8.)
        self.assertEqual(result.n, 1)
        self.assertAlmostEqual(result.depth, 100.)
        self.assertFalse(result.events[1].good)

    def test_short_period_and_epoch_shift(self):
        t = np.arange(-60, 60, .5) / 24
        y = 10. * (1 - 1e-4 * (np.abs((t + .25) % .5 - .25) < 1.5 / 24 + 1e-9))
        d = observations(t, y)
        a = fold(d, y, .5, 0., 3.)
        b = fold(d, y, .5, 1., 3.)
        self.assertLessEqual(a.span, 6.)
        self.assertEqual(a.n, 9)
        self.assertAlmostEqual(a.depth, 100.)
        np.testing.assert_allclose(a.average, b.average)
        self.assertEqual(a.events[1].cycle - b.events[1].cycle, 2)

    def test_invalid_inputs_and_no_overlap(self):
        for args in [(0, 0, 8), (1., np.nan, 3), (2., .1, 0), (5., .2, 8, 0)]:
            with self.assertRaises(ValueError):
                fold(self.data, self.ppm, *args)
        result = fold(self.data, self.ppm, 100., 30., 8.)
        self.assertEqual(result.events, [])
        self.assertTrue(np.isnan(result.average).all())


@unittest.skipUnless(len(list((ROOT / "originale").glob("*_llc.fits"))) == 15,
                     "Für die Archivtests werden alle 15 Kepler-Quartale benötigt.")
class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load_folder(ROOT / "originale")
        cls.ppm = np.zeros_like(cls.data.pdc)

    def test_catalog(self):
        data = fold(self.data, self.ppm, 449.01499, 144.707, 12.58, catalog=True)
        self.assertEqual([e.q for e in data.events], [1, 6, 11, None])
        self.assertEqual([e.count for e in data.events], [26, 20, 24, 0])
        self.assertEqual((data.span, data.n), (18., 3))
        with (ROOT / "ergebnisse/ereignisse.csv").open(encoding="utf-8-sig") as file:
            depths = [float(r["depth_ppm"]) for r in csv.DictReader(file)
                      if r["field"] == "PDCSAP_FLUX"]
        np.testing.assert_allclose([e.depth for e in data.events if e.good], depths, atol=1e-6)
        self.assertAlmostEqual(data.depth, np.mean(depths), places=6)

    def test_blind_search_model_times(self):
        with (ROOT / "blind/ergebnisse/langsignal_dauer.csv").open(encoding="utf-8-sig") as file:
            rows = list(csv.DictReader(file))
        for h in sorted({int(r["hours"]) for r in rows}):
            reference = [float(r["pdc_ppm"]) if r["pdc_ppm"] else np.nan for r in rows
                         if int(r["hours"]) == h]
            result = fold(self.data, self.ppm, 316.8551138751, 335.761346077, h)
            self.assertEqual([e.q for e in result.events], [3, 7, 10, 14])
            self.assertFalse(result.events[2].good)
            np.testing.assert_allclose([e.depth for e in result.events], reference,
                                       rtol=0, atol=1e-5, equal_nan=True)


if __name__ == "__main__":
    unittest.main()
