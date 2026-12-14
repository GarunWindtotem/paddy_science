"""Transporttests mit dem Format der öffentlichen EAOT-JSON-API."""

import ssl
import unittest
from unittest.mock import patch
from urllib.error import URLError
from urllib.parse import parse_qs, urlsplit

import mast


def _data(*items):
    # Abweichende Spaltenfolge, damit die Zuordnung über Metadaten geprüft wird.
    columns = mast.COLUMNS[::-1]
    return {
        "info": [{"name": field} for field in columns],
        "data": [[item.get(field) for field in columns] for item in items],
    }


EXO = {"Catalog_Name": "exoplanets.org", "Planet_Name": "11 Com b", "Rp": None}
NEX = {"Catalog_Name": "nexsci", "Planet_Name": "11 Com b", "Rp": 1.2}
TOI = {"Catalog_Name": "toi", "Planet_Name": "TOI 1272.01", "Transit_Flag": True}


@patch.object(mast, "PAGE_SIZE", 2)
class TestMast(unittest.TestCase):
    def test_all_pages_and_source_duplicates(self):
        size = {"data": [[5]]}
        responses = [size, _data(EXO, NEX), _data(TOI, TOI), _data(dict(TOI, Rp=0.41)), size]
        with patch.object(mast, "_request", side_effect=responses) as get:
            rows = mast.fetch_all()
        self.assertEqual(len(rows), 5)
        self.assertIsNone(rows[0]["Rp"])
        self.assertEqual(rows[1]["Rp"], 1.2)
        self.assertEqual(rows[2], rows[3])
        self.assertEqual(rows[4]["Rp"], 0.41)
        urls = [call.args[0] for call in get.call_args_list]
        self.assertEqual(urls[0], mast.COUNT_URL)
        self.assertEqual(urls[-1], mast.COUNT_URL)
        for i, url in enumerate(urls[1:-1], 1):
            params = parse_qs(urlsplit(url).query)
            self.assertEqual(params["page"], [str(i)])
            self.assertEqual(params["pagesize"], ["2"])
            self.assertIn("sort_by", params)

    def test_abort_incomplete_snapshots(self):
        size = {"data": [[3]]}
        other_size = {"data": [[4]]}
        bad_header = _data(TOI)
        bad_header["info"].pop()
        bad_row = _data(TOI)
        bad_row["data"][0].pop()
        for reason, responses in {
            "Anzahl": [{"data": [[0]]}],
            "Seitengröße": [size, _data(EXO)],
            "Überlappung": [other_size, _data(EXO, NEX), _data(EXO, NEX)],
            "Geänderte Anzahl": [size, _data(EXO, NEX), _data(TOI), other_size],
            "Katalog fehlt": [size, _data(EXO, NEX), _data(dict(NEX, Planet_Name="c")), size],
            "Spalten fehlen": [size, _data(EXO, NEX), bad_header],
            "Zeile defekt": [size, _data(EXO, NEX), bad_row],
            "Radius ungültig": [size, _data(EXO, NEX), _data(dict(TOI, Rp=float("inf")))],
        }.items():
            with self.subTest(reason=reason), patch.object(mast, "_request", side_effect=responses):
                with self.assertRaises(mast.MastError):
                    mast.fetch_all()

    def test_network_errors(self):
        with patch.object(mast, "urlopen", side_effect=URLError(ssl.SSLError())) as get:
            with self.assertRaisesRegex(mast.MastError, "sichere Verbindung"):
                mast.fetch_all()
            self.assertEqual(get.call_count, 1)
        with patch.object(mast, "urlopen", side_effect=TimeoutError()) as get, patch("time.sleep"):
            with self.assertRaisesRegex(mast.MastError, "Internetverbindung"):
                mast.fetch_all()
            self.assertEqual(get.call_count, 2)


if __name__ == "__main__":
    unittest.main()
