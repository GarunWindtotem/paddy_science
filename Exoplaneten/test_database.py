"""Offline-Tests der EAOT-Speicherung und des optionalen NASA-Abgleichs."""

import csv
import io
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import aliases
import database as db
import mast
from catalog import Catalog, export_csv


def _row(name, catalog, **values):
    return {**dict.fromkeys(mast.COLUMNS), "Planet_Name": name, "Catalog_Name": catalog, **values}


NEX = _row("Test b", "nexsci", Period=10, Rp=0.15, Transit_Flag=True)
EXO = _row("Test b", "exoplanets.org", Period=10.001, Rp=0.14)
TOI = _row("TOI 123.02", "toi", Period=10, Distance=2, Transit_Flag=False)
LIVE = [NEX, EXO, TOI]
INDEX = {"TOI 123.02": ("CP", 10, "Test b", "321")}


class TestDatabase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "Test mit Leerzeichen.sqlite3"

    def test_repeat_and_change_counts_are_per_dataset(self):
        self.assertEqual(db.save(self.path, "live", LIVE + [EXO]), (4, 0, 0))
        db.save(self.path, "archive", [EXO])
        repeat = [EXO, TOI, EXO, dict(NEX, Catalog_Name=" NExScI ", Period="10.0", Transit_Flag="1")]
        self.assertEqual(db.save(self.path, "live", repeat), (0, 0, 4))
        records = db.load(self.path, "live")
        self.assertEqual(len(records), 3)
        self.assertEqual({r["catalog"]: r["copies"] for r in records},
                         {"nexsci": 1, "exoplanets.org": 2, "toi": 1})
        # Ein geänderter Messwert ersetzt eine Zeile, eine Mehrfachkopie entfällt.
        changed = [NEX, TOI, dict(EXO, Rp=0.16)]
        self.assertEqual(db.save(self.path, "live", changed), (1, 2, 2))
        self.assertEqual(db.load(self.path, "archive")[0]["raw"]["Rp"], EXO["Rp"])
        summary, _ = db.overview(self.path)
        self.assertEqual((summary["archive"]["total"], summary["live"]["total"]), (1, 3))
        self.assertEqual(db.save(self.path, "live", changed), (0, 0, 3))

    def test_incomplete_or_invalid_input_keeps_previous_snapshot(self):
        db.save(self.path, "live", LIVE)
        initial = db.load(self.path, "live")
        for invalid in ([], [NEX, TOI], LIVE + [{}], LIVE + [dict(NEX, Rp="inf")],
                        LIVE + [dict(TOI, Transit_Flag=2)], LIVE + [dict(EXO, Planet_Name=" ")]):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                db.save(self.path, "live", invalid)
            self.assertEqual(db.load(self.path, "live"), initial)

    def test_database_error_rolls_back_rows_and_aliases_together(self):
        db.save(self.path, "live", LIVE, INDEX)
        original = db.load(self.path, "live"), db.overview(self.path)
        # Eine Störung erst beim Schreiben der Importstatistik provozieren.
        with db.connect(self.path) as conn:
            conn.execute("""CREATE TRIGGER stop_save BEFORE INSERT ON sources
                            BEGIN SELECT RAISE(ABORT, 'Testabbruch'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "Testabbruch"):
            db.save(self.path, "live", [dict(NEX, Period=14), EXO, TOI],
                    {"TOI 123.02": ("FP", 10, None, "321")})
        self.assertEqual((db.load(self.path, "live"), db.overview(self.path)), original)

    def test_nasa_unavailable_does_not_clear_aliases(self):
        db.save(self.path, "live", LIVE, INDEX)
        old_date = db.overview(self.path)[1]
        with patch.object(mast, "fetch_all", return_value=LIVE + [TOI]), \
                patch.object(aliases, "download_index", side_effect=TimeoutError("Offline")):
            delta, note = db.sync(self.path)
        self.assertEqual(delta, (1, 0, 3))
        self.assertIn("Offline", note)
        info, date = db.overview(self.path)
        self.assertEqual((info["live"]["note"], date), (note, old_date))
        candidate = next(r for r in db.load(self.path, "live") if r["catalog"] == "toi")
        self.assertEqual((candidate["alias"], candidate["copies"]), ("Test b", 2))

    def test_missing_and_nonphysical_values_preserve_raw_data(self):
        case = dict(NEX, Period=-1, Teq=0, Teff="", Mp="NaN", Distance="--", log10g_s=0,
                    Transit_Flag="null")
        db.save(self.path, "csv", [case])
        row, = db.load(self.path, "csv")
        self.assertEqual((row["raw"]["Period"], row["raw"]["Teq"], row["logg"]), (-1, 0, 0))
        for key in ("period", "teq", "teff", "mass", "mass_earth", "distance", "transit"):
            self.assertIsNone(row[key], key)
        self.assertAlmostEqual(row["radius"], 0.15 * 71492 / 6378.1)
        self.assertAlmostEqual(db.record(TOI)["distance"], 2 * 3.26156)
        self.assertIs(db.record(TOI)["transit"], False)

    def test_earth_mass_is_derived_from_the_selected_catalog_row(self):
        factor = 1.2668653e17 / 3.986004e14
        data = [dict(NEX, Mp=0.003), dict(EXO, Mp=0), TOI]
        db.save(self.path, "live", data)
        c = Catalog(db.load(self.path, "live"))
        row, = c.preferred("nexsci")
        self.assertEqual(row["raw"]["Mp"], 0.003)
        self.assertEqual(row["mass"], 0.003)
        self.assertAlmostEqual(row["mass_earth"], 0.003 * factor)
        for catalog in ("exoplanets.org", "toi"):
            self.assertIsNone(c.preferred(catalog)[0]["mass_earth"])
        self.assertIsNone(db.record(dict(NEX, Mp=-1))["mass_earth"])
        target = self.path.with_suffix(".csv")
        export_csv(target, [row, c.preferred("toi")[0]])
        with target.open(encoding="utf-8-sig", newline="") as stream:
            found, missing = csv.DictReader(stream, delimiter=";")
        self.assertAlmostEqual(float(found["Masse [M⊕]"].replace(",", ".")), 0.003 * factor)
        self.assertEqual(found["Masse [MJ]"], "0,003")
        self.assertAlmostEqual(float(found["MJ [M⊕]"].replace(",", ".")), factor)
        self.assertEqual(missing["Masse [M⊕]"], "")

    def test_signed_zero_and_missing_flags_have_stable_digest(self):
        db.save(self.path, "csv", [dict(NEX, log10g_s=-0.0, Transit_Flag=None)])
        for flag in ("NaN", "--", "", " null "):
            with self.subTest(flag=flag):
                row = dict(NEX, log10g_s="0", Transit_Flag=flag)
                self.assertEqual(db.save(self.path, "csv", [row]), (0, 0, 1))
                self.assertIsNone(db.load(self.path, "csv")[0]["transit"])

    def test_csv_duplicate_column_rejected(self):
        path = self.path.with_suffix(".csv")
        path.write_text(",".join(mast.COLUMNS) + ",Rp\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Doppelte"):
            db.read_csv(path)

    def test_csv_excel_and_mast(self):
        path = self.path.with_suffix(".csv")
        for sep, value in [(";", "0,12"), (",", "0.12")]:
            with self.subTest(sep=sep):
                with path.open("w", encoding="utf-8-sig", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=mast.COLUMNS[::-1], delimiter=sep)
                    writer.writeheader()
                    writer.writerow(dict(NEX, Planet_Name="Test, ä; b", Rp=value))
                db.save(self.path, "csv", db.read_csv(path))
                row, = db.load(self.path, "csv")
                self.assertEqual((row["name"], row["raw"]["Rp"], row["transit"]),
                                 ("Test, ä; b", 0.12, True))
        for text in ["Planet_Name,Rp\n", ",".join(mast.COLUMNS) + "\nTest,1\n",
                     ",".join(mast.COLUMNS) + "\n" + "," * len(mast.COLUMNS)]:
            path.write_text(text, encoding="utf-8")
            with self.assertRaises(ValueError):
                db.read_csv(path)


class TestAliases(unittest.TestCase):
    def test_toi_needs_status_matching_tic_and_unique_period(self):
        tables = {
            "pscomppars": [("Test b", "TIC 321", "10"), ("Test c", "TIC 321", "20"),
                           ("Andere b", "TIC 111", "10"), ("Test d", "TIC 321", "19.999")],
            "toi": [
                ("123.02", "321", "CP", "10.002"), ("124.01", "321", "KP", "10"),
                ("125.01", "321", "PC", "10"), ("126.01", "321", "FP", "10"),
                ("127.01", "321", "CP", "20"), ("128.01", "321", "CP", ""),
                ("129.01", "321", "CP", "10.012"), ("130.01", "999", "KP", "10"),
            ],
            "cumulative": [],
        }
        index = aliases.build_index(tables)
        self.assertEqual({k: v[2] for k, v in index.items() if v[2]},
                         {"TOI 123.02": "Test b", "TOI 124.01": "Test b"})
        self.assertEqual(index["TOI 126.01"][0], "FP")
        for period in (None, 0, 11, 10.001):
            row = {"name": "TOI-123.02", "period": period}
            aliases.annotate(row, index)
            self.assertEqual(row.get("alias"), "Test b" if period == 10.001 else None)

    def test_koi_suffix_and_confirmation(self):
        index = aliases.build_index({"toi": [], "pscomppars": [], "cumulative": [
            ("K00009.02", "Beispiel c", "CONFIRMED", "3.7"),
            ("K00009.01", "Beispiel b", "CANDIDATE", "2.1"),
        ]})
        self.assertEqual(index["KOI 9.02"][2], "Beispiel c")
        self.assertIsNone(index["KOI 9.01"][2])
        self.assertEqual(aliases.identifier("koi-009.02"), "KOI 9.02")
        for name in ("KOI 9", "KOI 9 c", "TOI 123.2"):
            self.assertIsNone(aliases.identifier(name))

    def test_tap_incomplete_response_rejected_before_use(self):
        def fake(url, timeout):
            params = parse_qs(urlsplit(url).query)
            table = params["query"][0].split()[-1]
            return io.BytesIO((aliases.FIELDS[table] + "\n" + "1,2,3,4\n").encode())

        with patch.object(aliases, "urlopen", side_effect=fake):
            with self.assertRaises(ValueError):
                aliases.download_index()


if __name__ == "__main__":
    unittest.main()
