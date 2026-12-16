"""Unabhängige numerische Vergleichsrechnungen, keine Netzwerkverbindung."""
import unittest
import numpy as np

from .abgleich import matching
from .luecken import exclude_gaps
from .suche import (HOURS, Quarter, OUT, bank, candidates, distinct, events, fold,
                    local_depths, periods, scan)
from .variabilitaet import self_test


class SearchTests(unittest.TestCase):
    def test_slope_and_missing_data(self):
        time = np.arange(0., 10., 1/48)
        dt = time - 5.
        flux = (1 + time*.01) * np.where(abs(dt) <= .125, 1-.00012, 1.)
        select = (dt < -.03) | (dt > .02)
        q = Quarter(0, time[select], flux[select], 1/48)
        depth = local_depths(q, np.array([.05, 2., 5., 8.]), .25)
        self.assertTrue(np.isnan(depth[0]))
        np.testing.assert_allclose(depth[1:], [0., 120., 0.], atol=1e-6)

    def test_fast_fold_against_enumeration(self):
        rng = np.random.default_rng(42)
        y = rng.normal(size=411)
        mask = rng.integers(0, 3, size=len(y)) > 0
        y[~mask] = 0
        grid = np.array([6.0, 10.77, 12.5, 37.1, 81.94, 135., 216.])
        computed = fold(y, mask.astype(np.int32), grid, 410.)
        for p, row in zip(grid, computed):
            values = []
            for phase in range(int(p+.5)):
                ix = phase + np.floor(p * np.arange(len(y)) + .5).astype(int)
                ix = ix[ix < len(y)]
                ix = ix[mask[ix]]
                if len(ix) < max(3, np.ceil(.35*410/p)):
                    continue
                values.append((y[ix].sum()/np.sqrt(len(ix)), phase, len(ix)))
            if not values:
                np.testing.assert_array_equal(row, np.zeros(6))
            else:
                lo, hi = min(values), max(values)
                np.testing.assert_allclose(row, [*hi, -lo[0], *lo[1:]], atol=1e-12)

    def test_grid(self):
        for h in HOURS:
            p = periods(1470., h)
            self.assertTrue(np.all(1470*np.diff(p)/p[:-1] <= h/24/5 + 1e-10))
            self.assertGreaterEqual(p[0], .5)
            self.assertLessEqual(p[-1], 735)

    def test_disjoint_phase_and_harmonic(self):
        a = np.array([[10, 5, 4, 9, 6], [10.001, 5, 3, 8, 6],
                      [10, 7, 4, 7, 5], [20, 5, 4, 6, 3]], dtype=float)
        subset = distinct(a, 0., 100., 4)
        np.testing.assert_array_equal(subset, a[[0, 2, 3]])
        np.testing.assert_array_equal(matching(a, [5, 15, 25], 3), [0, 1])

    def test_injected_with_gap(self):
        rng = np.random.default_rng(551)
        t = np.arange(0., 110., 1/48)
        t = t[(t < 40) | (t > 50)]
        phase = (t - .8 + 2.65) % 5.3 - 2.65
        flux = 1 + (rng.normal(0, 65, len(t)) - 130*(abs(phase) < 1.5/24)) * 1e-6
        q = Quarter(0, t, flux, 1/48)
        b = bank([q], 3)
        rows = candidates(scan([b]))
        best = rows[np.argmax(rows[:, 3])]
        self.assertAlmostEqual(best[0], 5.3, delta=.01)
        self.assertAlmostEqual(best[1], .8, delta=.1)
        _, idx = events(b, best)
        self.assertEqual((b.index[idx] >= 0).sum(), best[4])
        self.assertTrue(np.any(b.index[idx] < 0))
        self.assertFalse(np.isfinite(exclude_gaps(b, [q]).depth[round(45 / b.step)]))

    def test_sinus(self):
        self_test()

    def test_saved_ranking(self):
        rr = np.loadtxt(OUT / "treffer.csv", delimiter=",", skiprows=1)
        self.assertTrue(np.all(np.diff(rr[:, 4]) <= 0))
        self.assertTrue(np.all(rr[:, 5] >= 3))
        self.assertEqual(len(rr), 2000)
        ref = np.loadtxt(OUT / "abgleich.csv", delimiter=",", skiprows=1, usecols=range(1,11))[0]
        np.testing.assert_allclose(rr[int(ref[0])-1, 1:], ref[2:7], atol=1e-6)


if __name__ == "__main__":
    unittest.main()
