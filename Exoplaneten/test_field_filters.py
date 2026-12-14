"""Grenzfälle der freien Filter ohne Netzwerk oder produktive Datenbank."""
from dataclasses import FrozenInstanceError, asdict
import math
import unittest

from catalog import COLUMNS
from field_filters import FIELDS, Rule, apply_rules, operators


class FieldFilterTests(unittest.TestCase):
    def test_all_table_fields_and_operator_types(self):
        self.assertCountEqual(list(FIELDS), [column[0] for column in COLUMNS])
        self.assertEqual(len(set(FIELDS.values())), len(FIELDS))
        common = {"eq", "ne", "empty", "present"}
        for key in FIELDS:
            with self.subTest(key=key):
                choices = operators(key)
                self.assertEqual(len(choices), len(set(choices.values())))
                if key in ("source", "status", "transit"):
                    self.assertEqual(set(choices), common)
                elif key in ("name", "names", "warning"):
                    self.assertEqual(set(choices), common | {"contains", "not_contains", "starts", "ends"})
                else:
                    self.assertEqual(set(choices), common | {"gt", "ge", "lt", "le", "between"})
                    self.assertTrue(Rule(key, "eq", "0").matches({key: 0}))
        operators("status").clear()
        self.assertEqual(set(operators("status")), common)

    def test_comparison_before_rounding_and_interval_endpoints(self):
        rows = [{"radius": r} for r in (.79999, .8, 1, 1.25, 1.25001)]
        for op, indices in (("gt", [3, 4]), ("ge", [2, 3, 4]), ("lt", [0, 1]),
                            ("le", [0, 1, 2]), ("eq", [2]), ("ne", [0, 1, 3, 4])):
            with self.subTest(op=op):
                self.assertEqual(apply_rules(rows, [Rule("radius", op, "1,0")]),
                                 [rows[i] for i in indices])
        rule = Rule("radius", "between", " 0,8 ", "1.25")
        self.assertEqual(apply_rules(rows, [rule]), rows[1:4])
        self.assertEqual(rule.describe(), "0,8 ≤ Radius [R⊕] ≤ 1,25")
        self.assertEqual(apply_rules(rows, [Rule("radius", "between", "1", "1")]), rows[2:3])

    def test_scientific_notation_negative_magnitudes_and_zero(self):
        for entered, expected in (("1,2E-09", 1.2e-9), ("+0.20", .2), ("−2", -2),
                                  ("-0.1", -.1), (",002", .002), ("5e-324", 5e-324), ("0", 0)):
            with self.subTest(entered=entered):
                self.assertTrue(Rule("kmag", "eq", entered).matches({"kmag": expected}))
        self.assertFalse(Rule("mass", "eq", "0").matches({"mass": 1e-16}))
        self.assertTrue(Rule("snrk", "present").matches({"snrk": 0.0}))
        self.assertNotEqual(Rule("mass", "eq", "1e-16").describe(), Rule("mass", "eq", "0").describe())

    def test_missing_cells_never_match_negative_conditions(self):
        for key in FIELDS:
            sample = "Ja" if key == "transit" else "1"
            for value in (None, "", "  ", math.nan, math.inf):
                with self.subTest(key=key, value=value):
                    self.assertTrue(Rule(key, "empty").matches({key: value}))
                    self.assertFalse(Rule(key, "present").matches({key: value}))
                    self.assertFalse(Rule(key, "ne", sample).matches({key: value}))
        self.assertFalse(Rule("warning", "not_contains", "Radius").matches({"warning": ""}))
        self.assertTrue(Rule("snr15", "empty").matches({}))

    def test_text_categories_and_transits(self):
        row = dict(name="Kepler-62 e", names="KOI 701.03, K00701.03", warning="Unklare Größe",
                   source="NExScI", status="Offen", transit=False,
                   members=[{"catalog": "toi", "name": "Alias b", "transit": True}])
        for key, op, arg in [("name", "starts", "kepler"), ("name", "ends", "E"),
                             ("warning", "contains", "GRÖSSE"), ("warning", "not_contains", "Radius"),
                             ("names", "contains", "701.03"), ("source", "eq", "nexsci"),
                             ("status", "ne", "Bestätigt"), ("transit", "eq", "nein"),
                             ("transit", "ne", "Ja")]:
            with self.subTest(key=key, op=op):
                self.assertTrue(Rule(key, op, arg).matches(row))
        self.assertFalse(Rule("names", "eq", "KOI 701.03").matches(row))
        self.assertFalse(Rule("source", "eq", "TOI").matches(row))
        self.assertFalse(Rule("name", "contains", "Alias").matches(row))
        self.assertTrue(Rule("transit", "present").matches(row))
        self.assertTrue(Rule("transit", "eq", "Ja").matches({"transit": True}))
        self.assertFalse(Rule("transit", "eq", "Ja").matches(row))

    def test_and_or_preserve_rows_without_duplicating_results(self):
        rows = [{"teq": t, "source": c} for t, c in ((278, "TOI"), (100, "TOI"),
                                                   (278, "NExScI"), (None, "NExScI"))]
        rules = [Rule("teq", "eq", "278"), Rule("source", "eq", "TOI")]
        self.assertEqual(apply_rules(rows, rules), rows[:1])
        either = apply_rules(iter(rows), iter(rules), match_any=True)
        self.assertEqual(either, rows[:3])
        self.assertIs(either[0], rows[0])
        self.assertEqual(apply_rules(rows, [], match_any=True), rows)
        self.assertEqual(apply_rules(rows, []), rows)

    def test_validated_immediately(self):
        invalid = [("raw", "eq", "1"), ("source", "gt", "5"), ("status", "contains", "TO"),
                   ("name", "starts", "   "), ("mass", "contains", "14"),
                   ("teq", "between", "2", "1"), ("teq", "between", "1", ""),
                   ("transit", "eq", "Manchmal"), ("radius", "gt", None)]
        invalid += [("period", "gt", s) for s in ("", "1,2.0", "1_000", "NaN", "inf", "1e500",
                                                  "1e-500", "1e", "1 000", "2 K")]
        for args in invalid:
            with self.subTest(args=args), self.assertRaises(ValueError):
                Rule(*args)

    def test_immutable_roundtrip_and_single_line(self):
        rule = Rule("snr5", "gt", "0,001")
        self.assertEqual(asdict(rule), dict(key="snr5", op="gt", first="0,001", second=""))
        self.assertEqual(Rule(**asdict(rule)), rule)
        with self.assertRaises(FrozenInstanceError):
            rule.first = "7"
        self.assertEqual(rule.describe(), "SNR Emission 5 µm > 0,001")
        self.assertEqual(Rule("transit", "eq", "nein").describe(), "Transit = Nein")
        description = Rule("name", "contains", "A\nB" * 50).describe()
        self.assertNotIn("\n", description)
        self.assertIn("A B" * 50, description)
