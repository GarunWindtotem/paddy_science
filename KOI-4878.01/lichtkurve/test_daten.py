"""Offline-Tests der Lichtkurvenansicht, einschließlich archivierter Pixelwerte."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from astropy.io import fits

if __package__:
    from .daten import load_folder, moving_average
else:
    from daten import load_folder, moving_average


ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "originale"


class MovingAverage(unittest.TestCase):
    def test_centered_window_missing_point_and_edges(self):
        x = np.arange(11) * 0.49 / 24
        y = np.full(11, 100.)
        y[4] = np.nan
        y[5] = 90
        mean = moving_average(x, y, np.zeros(11), 3.5)
        self.assertAlmostEqual(mean[5], 100 - 10 / 6)
        self.assertEqual(mean[9], 100)
        self.assertTrue(np.isnan(mean[[0, 4, 10]]).all())

    def test_actual_time_controls_membership(self):
        x = np.array([0, .48, .98, 1.50, 1.99, 2.48]) / 24
        y = np.array([100., 90, 100, 0, 40, 100])
        # Bei 0,98 h liegt der nächste Punkt rechts außerhalb der ±0,5 h.
        self.assertEqual(moving_average(x, y, np.zeros(6), 1)[2], 95)

    def test_separate_quarters_and_gaps(self):
        x = np.arange(50) * .49 / 24
        y = np.repeat([10., 50.], 25)
        for offset, q in [(0, np.repeat([0, 1], 25)), (2, np.zeros(50))]:
            t = x.copy()
            t[25:] += offset / 24
            mean = moving_average(t, y, q, 8)
            # Das 8-h-Fenster reicht in beiden Fällen bis in den anderen Abschnitt.
            np.testing.assert_equal(mean[[23, 24, 25, 26]], [10, np.nan, np.nan, 50])

    def test_gaps_from_rejected_points(self):
        x = np.arange(50) * .49 / 24
        y = np.repeat([10., 50.], 25)
        y[23:27] = np.nan
        x[23] = np.nan
        mean = moving_average(x, y, np.zeros(50), 8)
        self.assertTrue(np.isnan(mean[22:28]).all())
        np.testing.assert_equal(mean[[21, 28]], [10, 50])

    def test_invalid_input(self):
        self.assertEqual(moving_average([], [], [], 4).size, 0)
        for hours in [0, -3, np.nan, np.inf]:
            with self.assertRaises(ValueError):
                moving_average([1], [1], [1], hours)
        with self.assertRaises(ValueError):
            moving_average([2, 1], [1, 1], [1, 1], 4)


@unittest.skipUnless(len(list(ARCHIVE.glob("*_llc.fits"))) >= 15,
                     "Für die Archivtests werden alle 15 Kepler-Quartale benötigt.")
class OriginalData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load_folder(ARCHIVE)

    def test_complete_table_and_short_quarter(self):
        d = self.data
        self.assertEqual(d.kic, 11804437)
        self.assertEqual(d.missing_pixels, ())
        self.assertEqual(len(d.time), 54876)
        self.assertEqual(np.count_nonzero(d.quarter == 4), 1021)
        self.assertEqual(np.count_nonzero(np.isfinite(d.raw)), 53029)
        self.assertEqual(np.count_nonzero(np.isfinite(d.pdc) & (d.quality == 0)), 45267)
        self.assertTrue(np.isnan(d.raw[~np.isfinite(d.time)]).all())

    def test_archived_pixel_sums(self):
        ref = np.genfromtxt(ROOT / "ergebnisse" / "pixel_messwerte.csv",
                            delimiter=",", names=True, encoding="utf-8-sig")
        d = self.data
        indices = np.searchsorted(d.cadence, ref["kadenz"])
        np.testing.assert_equal(d.cadence[indices], ref["kadenz"])
        np.testing.assert_equal(d.quarter[indices], ref["quartal"])
        np.testing.assert_allclose(d.time[indices], ref["bkjd"], rtol=0, atol=1e-8)
        np.testing.assert_equal(d.raw[indices], ref["raw_counts"])
        np.testing.assert_allclose(d.sap[indices], ref["sap_e_s"], rtol=0, atol=1e-8)

    def test_quarter_order_and_target(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            first, second = sorted(ARCHIVE.glob("*_llc.fits"))[:2]
            (folder / "z_llc.fits").write_bytes(first.read_bytes())
            other = folder / "a_llc.fits"
            with fits.open(second, memmap=False) as hdus:
                hdus.writeto(other)
                self.assertEqual(load_folder(folder).missing_pixels, (0, 1))
                hdus[0].header["QUARTER"] = 0
                hdus.writeto(other, overwrite=True)
                with self.assertRaisesRegex(ValueError, "mehrfach"):
                    load_folder(folder)
                hdus[0].header["QUARTER"] = 1
                hdus[0].header["KEPLERID"] += 1
                hdus.writeto(other, overwrite=True)
                with self.assertRaisesRegex(ValueError, "KIC"):
                    load_folder(folder)

    def test_missing_and_modified_pixels(self):
        # Nur Kopien von Q0 ändern. Die Originaldaten bleiben schreibgeschützt geöffnet.
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            lc = min(ARCHIVE.glob("*_llc.fits"))
            (folder / lc.name).write_bytes(lc.read_bytes())
            d = load_folder(folder)
            self.assertEqual(d.missing_pixels, (0,))
            self.assertTrue(np.isnan(d.raw).all())
            self.assertTrue(np.isfinite(d.sap).any())

            tpf = min(ARCHIVE.glob("*_lpd-targ.fits.gz"))
            with fits.open(tpf, memmap=False) as hdus:
                i = np.flatnonzero(np.isfinite(d.time))[0]
                row, col = np.argwhere((hdus[2].data & 2) != 0)[0]
                hdus[1].data["RAW_CNTS"][i, row, col] = -1
                hdus.writeto(folder / tpf.name)
                self.assertTrue(np.isnan(load_folder(folder).raw[i]))
                hdus[1].data["TIME"][i] += .01
                hdus.writeto(folder / tpf.name, overwrite=True)
                with self.assertRaisesRegex(ValueError, "Zeitpunkte"):
                    load_folder(folder)
                hdus[2].data[0, 0] ^= 2
                hdus.writeto(folder / tpf.name, overwrite=True)
                with self.assertRaisesRegex(ValueError, "Aperturmaske"):
                    load_folder(folder)


if __name__ == "__main__":
    unittest.main()
