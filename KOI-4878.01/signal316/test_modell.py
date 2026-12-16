"""Numerische Kontrollfälle für die bedingte Radius- und Bahnrechnung."""

import unittest

from .modell import NOMINAL, depth_variants, inputs, model, star_variants


class ModelTests(unittest.TestCase):
    def test_sun_earth(self):
        r = model(365.2569, 84.05, mass_sun=1, radius_sun=1, lum_sun=1)
        self.assertAlmostEqual(r["radius_earth"], 1, delta=0.001)
        self.assertAlmostEqual(r["axis_au"], 1, delta=0.00001)
        self.assertAlmostEqual(r["axis_km"], 149_597_871, delta=1000)
        self.assertAlmostEqual(r["flux_earth"], 1, delta=0.00001)
        self.assertAlmostEqual(r["flux_w_m2"], 1361, delta=1)
        self.assertAlmostEqual(r["duration_b0_h"], 13.1, delta=0.1)
        self.assertLess(r["duration_b08_h"], r["duration_b0_h"])

    def test_scaling(self):
        a = model(100, 25, **NOMINAL)
        b = model(800, 100, **NOMINAL)
        self.assertAlmostEqual(b["radius_km"] / a["radius_km"], 2)
        self.assertAlmostEqual(b["axis_au"] / a["axis_au"], 4)
        self.assertAlmostEqual(b["flux_earth"] / a["flux_earth"], 1 / 16)

    def test_gap_and_depth(self):
        period, hours, events = inputs()
        self.assertEqual([r["quarter"] for r in events], ["3", "7", "14"])
        variants = list(depth_variants(period, hours, events))
        self.assertTrue(all("10" not in row["quarters"] for row in variants))
        self.assertAlmostEqual(variants[0]["mean_ppm"], 96.66727, places=5)
        self.assertAlmostEqual(variants[0]["radius_earth"], 1.10568, places=5)
        self.assertAlmostEqual(variants[1]["mean_ppm"], 87.54429, places=5)
        self.assertEqual(len([v for v in variants if v["variant"] == "Modellzeit"]), 16)

    def test_catalogue_endpoints(self):
        rows = {r["variant"]: r for r in star_variants(316.855, 96.67)}
        self.assertEqual(len(rows), 7)
        self.assertAlmostEqual(rows["mass_sun_unten"]["axis_au"], 0.88278, places=5)
        self.assertLess(rows["mass_sun_oben"]["flux_earth"], rows["Zentralwerte"]["flux_earth"])
        self.assertEqual(rows["radius_sun_oben"]["flux_earth"], rows["Zentralwerte"]["flux_earth"])
        self.assertEqual(rows["lum_sun_unten"]["axis_au"], rows["Zentralwerte"]["axis_au"])

    def test_invalid_depth(self):
        for depth in (-1, 0, float("nan"), 1e6):
            with self.assertRaises(ValueError):
                model(316.855, depth, **NOMINAL)


if __name__ == "__main__":
    unittest.main()
