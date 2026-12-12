"""Lokale Tests ohne Fenster, Downloads oder Änderungen an historischen Exporten."""

import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pandas as pd
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
# Die alten Skripte wurden für den direkten Start im jeweiligen Ordner geschrieben.
with patch.object(sys, "path", [str(ROOT / "Exoplanets"), str(ROOT / "Yard-sale-model"),
                               str(ROOT), *sys.path]):
    from dice_rolling import main as dice
    from f_01_main import main as export_planets
    from f_04_df import f_df
    from f_04_df_filter import f_df_filter
    from f_05_solarSystem import f_solarSystem
    from play_a_round import play_a_round, simulate


class DiceTests(unittest.TestCase):
    def test_all_rolls_contribute_to_average(self):
        with patch.object(dice, "roll_dice", return_value=[1, 6]), redirect_stdout(io.StringIO()) as out:
            dice.main()
        self.assertIn("3.50", out.getvalue())

    def test_number_and_range(self):
        rolls = dice.roll_dice(40, 4)
        self.assertEqual(len(rolls), 40)
        self.assertTrue(all(1 <= roll <= 4 for roll in rolls))
        with self.assertRaises(ValueError):
            dice.roll_dice(0)


class YardSaleTests(unittest.TestCase):
    def test_stake_is_based_on_smaller_balance(self):
        with patch("numpy.random.randint", side_effect=[0, 1]):
            self.assertEqual(play_a_round(100, 1000), (120, 980, 1, 0))
            self.assertEqual(play_a_round(1000, 100), (980, 120, 0, 1))

    def test_series_conserves_money_and_records_one_win_per_round(self):
        a, b, wins_a, wins_b = simulate()
        self.assertEqual((len(a), len(b), wins_a + wins_b), (1000, 1000, 999))
        for first, second in zip(a, b):
            self.assertAlmostEqual(first + second, 1100)
            self.assertGreaterEqual(min(first, second), 0)


class PlanetTests(unittest.TestCase):
    def test_units_and_solar_references(self):
        catalog = f_df(ROOT / "Exoplanets")
        kepler = catalog.loc[catalog["Planet_Name"] == "Kepler-452 b"].iloc[0]
        self.assertAlmostEqual(kepler["Rp_ERadia"], 1.54)
        self.assertAlmostEqual(kepler["Distance_LJ"], 1799.5)
        with_references = f_solarSystem(catalog)
        self.assertEqual(len(with_references), len(catalog) + 4)
        self.assertNotIn("Earth", catalog["Planet_Name"].values)

    def test_radius_limits_are_exclusive(self):
        sample = pd.DataFrame({"Rp_ERadia": [1, 2, 7, 8, None]})
        self.assertEqual(f_df_filter(sample, 2, "<")["Rp_ERadia"].tolist(), [1])
        self.assertEqual(f_df_filter(sample, 7, ">")["Rp_ERadia"].tolist(), [8])
        with self.assertRaises(ValueError):
            f_df_filter(sample, 7, "=")

    def test_export_in_temporary_directory(self):
        with TemporaryDirectory() as temp, redirect_stdout(io.StringIO()):
            target = Path(temp) / "Eigene Diagramme"
            export_planets(target)
            self.assertEqual(len(list(target.glob("Exoplanets_*.png"))), 4)
            for path in target.glob("*.png"):
                with Image.open(path) as image:
                    self.assertEqual(image.width, 1920)
                    image.verify()
            self.assertTrue((target / "Exoplanets.png").is_file())
            self.assertTrue((target / "Exoplanets.pdf").read_bytes().startswith(b"%PDF-"))


if __name__ == "__main__":
    unittest.main()
