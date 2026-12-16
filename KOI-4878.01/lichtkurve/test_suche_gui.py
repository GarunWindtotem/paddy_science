"""Offline-Prüfungen von Trend, Archiv und eigener BLS-Rechnung der Oberfläche."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from lichtkurve.daten import Daten, _LC_DAYS, load_folder
from lichtkurve.suche import archived, bls_mask, detrend, search, _grid, _observed


ROOT = Path(__file__).resolve().parents[1]


def example():
    t = np.arange(120., 210., _LC_DAYS)
    phase = (t - 121.5 + 3.2719 / 2) % 3.2719 - 3.2719 / 2
    y = 120000. * (1 + np.random.default_rng(42).normal(0, .00008, len(t)))
    y[np.abs(phase) < 2 / 24] -= 50.
    flags = np.where((t > 143) & (t < 153), 2, 0)
    return Daten(100, t, np.arange(len(t)), np.zeros(len(t)), flags, y, y, y, y)


class PeriodTests(unittest.TestCase):
    def test_exact_median_per_quarter_with_gaps(self):
        d = example()
        d.quarter[d.time > 133.] = 1
        d.pdc[d.time > 133.] *= 2
        d.pdc[d.time > 153.] *= .5
        d.pdc[8] = np.nan
        d.time[51] = np.nan
        values = detrend(d)
        self.assertTrue(np.all(np.isnan(values[(d.quality != 0)])))
        self.assertTrue(np.all(np.isnan(values[[8, 51]])))
        for time in (120., 122., 132.9, 133.2, 142.9, 153.2, 209.9):
            i = np.nanargmin(abs(d.time - time))
            take = ((d.quality == 0) & (d.quarter == d.quarter[i])
                    & (abs(d.time - d.time[i]) <= 1.5))
            expected = (d.pdc[i] / np.nanmedian(d.pdc[take]) - 1.) * 1e6
            self.assertAlmostEqual(values[i], expected)

    def test_margin_at_every_gap_and_quarter(self):
        d = example()
        d.quarter[d.time > 160.] = 1
        values = detrend(d)
        keep = bls_mask(d, values)
        before = np.flatnonzero(d.time < 143.)
        self.assertFalse(keep[before[-1]])
        for t in (120.1, 142., 154., 159., 161., 209.):
            self.assertFalse(keep[np.argmin(abs(d.time - t))])
        for t in (122., 141., 155., 158., 162., 208.):
            self.assertTrue(keep[np.argmin(abs(d.time - t))])
        self.assertTrue(np.isfinite(values[0]))  # Anzeige unverändert

    def test_grid(self):
        bands = list(_grid(.5, 725, 1450))
        periods = np.concatenate([p for p, _, _ in bands])
        self.assertGreater(np.diff(periods).min(), 0.)
        np.testing.assert_allclose(periods[[0, -1]], [.5, 725])
        for p, durations, _ in bands:
            self.assertTrue((np.diff(p) * 1450 / p[:-1] <= 1.5 * min(durations) + 1e-10).all())

    def test_coverage_needs_center_and_both_sides(self):
        t = np.arange(0., 40., _LC_DAYS)
        for missing, expected in (([], 4), ([15], 3), ([15, 25.4], 2)):
            observed = t.copy()
            for center in missing:
                observed = observed[abs(observed - center) > .25]
            self.assertEqual(_observed(observed, np.array([0, len(observed)]), 10, 5, .25),
                             expected)
        edges = np.array([0, np.searchsorted(t, 15.1), len(t)])
        self.assertEqual(_observed(t, edges, 10, 5, .25), 3)

    def test_blind_recovery(self):
        d = example()
        progress = []
        peaks = search(d, detrend(d), .5, 20., progress.append, lambda: False)
        self.assertEqual((progress[0], progress[-1]), (0, 100))
        self.assertEqual(progress, sorted(progress))
        self.assertAlmostEqual(peaks[0].period, 3.2719, delta=.005)
        self.assertAlmostEqual(peaks[0].epoch, 121.5 + 3.2719, delta=.05)
        self.assertAlmostEqual(peaks[0].hours, 4.)
        self.assertTrue(all(.5 <= p.period <= 20. and p.events >= 3 for p in peaks))
        self.assertEqual([p.rank for p in peaks], list(range(1, len(peaks) + 1)))
        self.assertTrue(np.all(np.diff([p.score for p in peaks]) <= 0.))

    def test_cancel_invalid_and_missing(self):
        d = example()
        progress = []
        values = detrend(d)
        self.assertEqual(search(d, values, .5, 20., progress.append,
                                lambda: progress[-1] > 0), [])
        self.assertLess(progress[-1], 100)
        for lo, hi in ((0, 20.), (5, 4), (5, np.inf)):
            with self.assertRaises(ValueError):
                search(d, values, lo, hi, progress.append, lambda: False)
        for fill in (0., np.nan):
            self.assertEqual(search(d, np.full_like(values, fill), 1., 20.,
                                    progress.append, lambda: False), [])
        self.assertEqual(search(d, values, 50., 100., progress.append, lambda: False), [])

    def test_archive_has_exact_epochs(self):
        peaks = archived(ROOT / "blind/ergebnisse/treffer.csv")
        self.assertEqual(len(peaks), 2000)
        self.assertAlmostEqual(peaks[13].period, 316.8551138751)
        self.assertAlmostEqual(peaks[45].epoch, 144.650234966)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "treffer.csv"
            path.write_text("rank,period_d\n1,2.0\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                archived(path)

    @unittest.skipUnless(len(list((ROOT / "originale").glob("*_llc.fits"))) >= 15,
                         "Kepler-Archiv fehlt.")
    def test_kepler_interval(self):
        d = load_folder(ROOT / "originale")
        values = detrend(d)
        self.assertEqual(np.isfinite(values).sum(), 44463)
        self.assertEqual(bls_mask(d, values).sum(), 34777)
        peaks = search(d, values, 448., 450., lambda _: None, lambda: False)
        self.assertTrue(peaks)
        self.assertEqual(peaks[0].events, 3)
        self.assertAlmostEqual(peaks[0].period, 449., delta=.1)
        self.assertAlmostEqual(peaks[0].epoch, 144.707, delta=.1)


if __name__ == "__main__":
    unittest.main()
