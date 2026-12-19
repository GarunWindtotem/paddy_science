"""MAST-Download ohne Netz mit kleinen FITS aus zwei Quartalen prüfen."""
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import numpy as np
from astropy.io import fits

from lichtkurve import archivdaten as archive
from lichtkurve.daten import load_folder


KIC = 8644288
SOURCE = "https://archive.stsci.edu/pub/kepler/lightcurves/0086/008644288/"
Q0 = "kplr008644288-2009131105131_llc.fits"
Q2 = "kplr008644288-2009259160929_llc.fits"
PAGE = f"""<html><body>
<a href="{Q2}">Q2</a><a href="{Q0}">Q0</a><a href="{Q0}">Q0</a>
<a href="kplr008644288-2009259160929_slc.fits">kurz</a>
<a href="kplr009000000-2009259160929_llc.fits">fremd</a>
<a href="../kplr008644288-2009166043257_llc.fits">falscher Pfad</a>
<a href="kplr008644288_lc_Q101000000000000000.tar">alle</a>
</body></html>""".encode()


def lightcurve(q, kic=KIC):
    head = fits.PrimaryHDU()
    head.header.update(MISSION="Kepler", OBSMODE="long cadence", KEPLERID=kic, QUARTER=q)
    names = ["TIME", "CADENCENO", "SAP_QUALITY", "SAP_FLUX", "PDCSAP_FLUX", "SAP_BKG"]
    table = fits.BinTableHDU.from_columns([
        fits.Column(name=n, format="D", array=[10 * q + 1, 10 * q + 2]) for n in names
    ])
    table.header.update(TIMESYS="TDB", BJDREFI=2454833, BJDREFF=0., TIMEDEL=.02043359821692)
    mask = fits.ImageHDU(np.array([[2]], dtype=np.int16))
    file = BytesIO()
    fits.HDUList([head, table, mask]).writeto(file, checksum=True)
    return file.getvalue()


class ArchiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = {SOURCE: PAGE, SOURCE + Q0: lightcurve(0), SOURCE + Q2: lightcurve(2)}

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.target = self.root / str(KIC)
        self.messages = []

    def run_download(self, kic=KIC, cancel=lambda: False):
        return archive.download(kic, self.root, self.messages.append, cancel)

    def example(self):
        with patch.object(archive, "_fetch", side_effect=lambda url, stop: self.data[url]) as req:
            folder = self.run_download()
            self.assertEqual([call.args[0] for call in req.call_args_list], list(self.data))
        return folder

    def test_import_and_offline_reuse(self):
        self.assertEqual(self.example(), self.target)
        archive.validate_folder(KIC, self.target)
        self.assertEqual(load_folder(self.target).missing_pixels, (0, 2))
        self.assertTrue(any("2 von 2" in text for text in self.messages))
        with patch.object(archive, "_fetch") as req:
            self.assertEqual(self.run_download(), self.target)
            req.assert_not_called()
        with self.assertRaises(FileExistsError):
            archive.create_manifest(KIC, self.target)

    def test_invalid_kic_before_fetch(self):
        with patch.object(archive, "_fetch") as req:
            for value in (0, True, -2, "123", "../", 1000000000, 3.14):
                with self.subTest(kic=value), self.assertRaisesRegex(ValueError, "KIC"):
                    self.run_download(value)
            req.assert_not_called()

    def test_index_incomplete_or_empty(self):
        for page in [PAGE[:-15], b"<html></html>", PAGE.replace(Q0.encode(), b"")]:
            with patch.object(archive, "_fetch", return_value=page), self.assertRaises(ValueError):
                self.run_download()
        self.assertEqual(list(self.root.iterdir()), [])

    def test_cancel_during_or_after_transfer(self):
        for prefix in ("Lade Lichtkurve 2", "Prüfe Stern"):
            self.messages.clear()
            with patch.object(archive, "_fetch", side_effect=lambda url, stop: self.data[url]):
                with self.assertRaises(InterruptedError):
                    self.run_download(cancel=lambda: any(m.startswith(prefix) for m in self.messages))
            self.assertEqual(list(self.root.iterdir()), [])

    def test_bad_fits_or_quarter_never_published(self):
        bad = bytearray(self.data[SOURCE + Q2])
        bad[-100] ^= 1
        for data in (b"<html>", bytes(bad), bad[:-1], lightcurve(2, 1), lightcurve(0), lightcurve(3)):
            with patch.object(archive, "_fetch", side_effect=[PAGE, self.data[SOURCE + Q0], data]):
                with self.assertRaises(ValueError):
                    self.run_download()
            self.assertEqual(list(self.root.iterdir()), [])

    def test_missing_data_or_changed_manifest(self):
        folder = self.example()
        manifest = folder / "quellen.csv"
        original = manifest.read_bytes()
        manifest.write_bytes(original.replace(b"archive.stsci.edu", b"example.org"))
        with self.assertRaisesRegex(ValueError, "Quellenliste"):
            archive.validate_folder(KIC, folder)
        manifest.write_bytes(original)
        (folder / Q0).unlink()
        with self.assertRaisesRegex(ValueError, "Quellenliste"):
            self.run_download()
        self.assertEqual((folder / Q2).read_bytes(), self.data[SOURCE + Q2])

    def test_existing_folder_untouched(self):
        self.target.mkdir()
        note = self.target / "Notiz.txt"
        note.write_bytes(b"behalten")
        with patch.object(archive, "_fetch") as req:
            with self.assertRaisesRegex(ValueError, "umbenennen"):
                self.run_download()
            req.assert_not_called()
        self.assertEqual(note.read_bytes(), b"behalten")

    def test_http_errors_and_incomplete_body(self):
        with patch.object(archive, "build_opener") as opener:
            request = opener.return_value.open
            response = request.return_value.__enter__.return_value
            response.status = 200
            response.headers = {"Content-Length": str(len(PAGE) + 10)}
            response.read.side_effect = [PAGE, b""]
            with self.assertRaisesRegex(ValueError, "unvollständig"):
                self.run_download()
            request.side_effect = HTTPError(SOURCE, 404, "Not found", {}, None)
            with self.assertRaisesRegex(ValueError, "KIC"):
                self.run_download()
            request.side_effect = TimeoutError()
            with self.assertRaisesRegex(ValueError, "Internetverbindung"):
                self.run_download()


if __name__ == "__main__":
    unittest.main()
