"""Offline-Prüfung. Für die Archivtests zuerst python archiv.py ausführen."""
import gzip
import unittest

from astropy.io import fits
import numpy as np

from analyse import calendar, comparison, controls, measure, read_quarters, sensitivity
from archiv import DATA, filename, products, verify
from ephemeride import CENTERS, EVENTS
from pixel import inspect_event


class Synthetic(unittest.TestCase):
    def setUp(self):
        h = np.arange(-48, 48.5, 0.5)
        trend = 5000 + 2 * h
        self.d = {"TIME": h / 24, "start": -2, "end": 2, "SAP_QUALITY": np.zeros(h.size, int),
                  "flux": trend * np.where(abs(h) <= 6.29, .9999, 1.)}

    def test_linear_trend_flag_and_buffer(self):
        d = self.d
        d["SAP_QUALITY"][96] = 128
        d["flux"][96] = 0
        d["flux"][110] = 1e5  # 7 h, gehört weder zur Basis noch zum Transit
        d["flux"][100] = np.nan
        result = measure(d, 0, "flux")
        self.assertAlmostEqual(result.depth, 100, places=6)
        self.assertEqual(result.inside.sum(), 23)
        self.assertGreater(measure(d, 0, "flux", allow=128).depth, 1000)

    def test_no_interpolation_over_gap(self):
        self.d["flux"][80:110] = np.nan
        self.assertIsNone(measure(self.d, 0, "flux"))

    def test_missing_side(self):
        self.d["flux"][:80] = np.nan
        self.assertIsNone(measure(self.d, 0, "flux"))


@unittest.skipUnless(all((DATA / name).is_file() for _, _, name in products()),
                     "Originaldateien fehlen. Zuerst python archiv.py aufrufen.")
class Kepler(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read_quarters()

    def test_integrity(self):
        complete = all((DATA / name).is_file() for _, _, name in products(True))
        verify(complete)
        # Diese Produkte haben CHECKSUM, aber kein DATASUM. Das Einerkomplement
        # direkt über die unveränderten 32-Bit-Wörter jedes FITS-Blocks prüfen.
        for _, _, name in products(complete):
            raw = (DATA / name).read_bytes()
            if name.endswith(".gz"):
                raw = gzip.decompress(raw)
            with fits.open(DATA / name) as f:
                for hdu in f:
                    info = hdu.fileinfo()
                    end = info["datLoc"] + info["datSpan"]
                    words = np.frombuffer(raw[info["hdrLoc"]:end], dtype=">u4")
                    total = int(words.sum(dtype=np.uint64))
                    while total >> 32:
                        total = (total & 0xFFFFFFFF) + (total >> 32)
                    self.assertEqual(total, 0xFFFFFFFF, (name, hdu.name))

    def test_coverage(self):
        self.assertEqual([calendar(t)[:10] for t in CENTERS],
                         ["2009-05-26", "2010-08-18", "2011-11-10", "2013-02-01"])
        self.assertEqual(len(self.data), 15)
        self.assertEqual(self.data[4]["module"], 3)
        self.assertEqual([q for q, d in self.data.items() for t in CENTERS
                          if d["start"] <= t <= d["end"]], list(EVENTS))
        self.assertTrue(self.data[15]["end"] < CENTERS[-1] < self.data[17]["start"])

    def test_events(self):
        for i, (q, t) in enumerate(zip(EVENTS, CENTERS)):
            d = self.data[q]
            m = measure(d, t, "PDCSAP_FLUX")
            self.assertEqual(m.inside.sum(), [26, 20, 24][i])
            self.assertAlmostEqual(m.depth, [90.382, 120.657, 53.600][i], places=3)
            self.assertEqual(len(list(sensitivity(d, t, "PDCSAP_FLUX"))), 16)
            other = list(controls(d, t, "PDCSAP_FLUX"))
            self.assertEqual(len(other), [18, 65, 65][i])
            self.assertEqual(sum(v >= m.depth for _, v in other), [0, 0, 5][i])

    def test_pixel_sum(self):
        for q, t in zip(EVENTS, CENTERS):
            with fits.open(DATA / filename(q, True)) as f, fits.open(DATA / filename(q)) as lc:
                result, rows = inspect_event(q, t, f[1].data, lc[1].data, (f[2].data & 2) != 0)
            self.assertLess(result["max_sap_abweichung_ppm"], .11)
            self.assertAlmostEqual(result["apertur_ppm"],
                                   measure(self.data[q], t, "SAP_FLUX").depth, delta=.02)
            self.assertEqual(len(rows), result["innen"] + np.count_nonzero(
                (abs((self.data[q]["TIME"] - t) * 24) > 6.29) &
                (abs((self.data[q]["TIME"] - t) * 24) <= 36) &
                (self.data[q]["SAP_QUALITY"] == 0)))

    def test_joint_shifts(self):
        rows = comparison(self.data)
        self.assertEqual(len(rows), 85)
        self.assertAlmostEqual(max(row[-1] for row in rows), 50.39319, places=4)
        self.assertTrue(all(abs(row[0]) >= 4 for row in rows))


if __name__ == "__main__":
    unittest.main()
