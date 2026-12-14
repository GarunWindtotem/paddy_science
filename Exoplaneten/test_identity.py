import unittest

from identity import group_records


def row(name, period, catalog="nexsci", **extra):
    return dict(name=name, period=period, catalog=catalog, **extra)


class IdentityTests(unittest.TestCase):
    def groups(self, rows):
        groups = group_records(rows)
        self.assertEqual(sorted(i for group in groups for i in group.indices), list(range(len(rows))))
        return groups

    def test_normalize_but_keep_planet_and_component(self):
        rows = [row("Kepler‑12 b", 4, "exoplanets.org"), row("KEPLER 12b", 4),
                row("Kepler-12 c", 4), row("Kepler-12 A b", 4), row("Kepler-12 B b", 4)]
        groups = self.groups(rows)
        self.assertEqual(len(groups), 4)
        self.assertEqual(groups[0].indices, (1, 0))
        self.assertTrue(groups[0].reason)

    def test_keep_coordinate_sign_and_historical_psr_suffix(self):
        names = ["BD -11 4672 b", "BD+11 4672 b", "BD-1 14672 b",
                 "PSR B1257+12 B", "PSR B1257+12 b"]
        rows = [row(name, 10) for name in names] + [row("BD-11 4672 b", 10, "exoplanets.org")]
        groups = self.groups(rows)
        self.assertEqual(len(groups), 5)
        self.assertEqual(groups[0].indices, (0, 5))

    def test_candidates_use_period_not_decimal_order(self):
        rows = [row("TOI-700 d", 37.4235), row("TOI-00700 c", 16.0511),
                row("TOI 700.01", 16.0511, "toi"), row("TOI 700.02", 37.4237, "toi"),
                row("TOI 701.01", 37.4237, "toi")]
        self.assertEqual([g.indices for g in self.groups(rows)], [(0, 3), (1, 2), (4,)])

    def test_nasa_links_across_different_names(self):
        rows = [row("K01725.01", 9.8786, "exoplanets.org", alias="Kepler-1651 b"),
                row("TOI 6004.01", 9.8787, "toi", alias="Kepler-1651 b"),
                row("Kepler-1651 b", 9.8786)]
        group, = self.groups(rows)
        self.assertEqual(group.indices, (2, 0, 1))
        self.assertIn("TIC", group.reason)
        self.assertIn("Kepler-Name", group.reason)

    def test_ambiguous_matching_in_both_directions(self):
        candidate = row("TOI 12.01", 5, "toi")
        planet = row("TOI-12 b", 5)
        for third in (row("TOI 12.02", 5, "toi"), row("TOI-12 c", 5)):
            groups = self.groups([candidate, planet, third])
            self.assertEqual(len(groups), 3)
            self.assertIn("TOI-12 b", groups[0].warning)

    def test_false_positives_do_not_link(self):
        for status in ("FP", "FA", "FALSE POSITIVE"):
            for alias in (None, "TOI-12 b"):
                rows = [row("TOI 12.01", 5, "toi", alias=alias, disposition=status),
                        row("TOI-12 b", 5)]
                self.assertEqual(len(self.groups(rows)), 2)

    def test_alias_does_not_override_conflicting_or_missing_period(self):
        for period in (None, 0, -1, float("nan"), 1.01):
            rows = [row("TOI 12.01", period, "toi", alias="HD 88 b"), row("HD 88 b", 1)]
            groups = self.groups(rows)
            self.assertEqual(len(groups), 2)
            self.assertIn("HD 88 b", groups[0].warning)
            self.assertIn("TOI 12.01", groups[1].warning)

    def test_candidate_conflict_and_ordinary_name_warning(self):
        rows = [row("TOI 261.02", 10.2146, "toi"), row("TOI-261.02", 13.0394),
                row("HATS-4 b", 2.1567, "exoplanets.org"), row("HATS-4 b", 2.5167)]
        groups = self.groups(rows)
        self.assertEqual([g.indices for g in groups], [(0,), (1,), (3, 2)])
        self.assertTrue(all(g.warning for g in groups))

    def test_keep_source_variants_and_missing_designations(self):
        rows = [row("TOI 1272.01", 3.316, "toi", radius=4.2),
                row("TOI 1272.01", 3.316, "toi", radius=4.5),
                row("TOI-1272", 3.316), row("TOI-1272", 3.316),
                row("HD 12", 3.316), row("HD-12", 3.316),
                row(None, 3.316), row("", 3.316)]
        groups = self.groups(rows)
        self.assertEqual(len(groups), 7)
        self.assertIn("Fassungen", groups[0].warning)
        self.assertEqual(self.groups([]), [])

    def test_no_transitive_alias_chain(self):
        rows = [row("KOI 1.01", 9.991, "exoplanets.org", alias="Kepler-1 b"),
                row("TOI 1.01", 10.009, "toi", alias="Kepler-1 b"), row("Kepler-1 b", 10)]
        groups = self.groups(rows)
        self.assertEqual(len(groups), 3)
        self.assertTrue(all(g.warning for g in groups))


if __name__ == "__main__":
    unittest.main()
