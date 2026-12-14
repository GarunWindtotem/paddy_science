"""Scatterplot-Tests für freie Achsen, Referenzen und individuelle Farben."""
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtGui import QImage, QPainter

from app import application
from catalog import AXES, band_labels, categorize
from options import Settings
from plot import Scatter, _export_text, axis_ticks
from solar import SOLAR


class PlotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = application()

    def setUp(self):
        self.chart = Scatter()
        self.addCleanup(self.chart.close)
        row = dict.fromkeys(AXES, 1.5)
        row.update(name="Beispiel b", source="NExScI", transit=True, teq=278, band=3)
        self.rows = [row, dict(row, name="Beispiel c", source="TOI", transit=False, snr15=0,
                               snr5=0, kmag=-2.3, period=None, teq=None, band=4)]
        categorize(self.rows)

    def test_all_axis_pairs_at_minimum_size(self):
        image = QImage(420, 238, QImage.Format.Format_RGB32)
        p = QPainter(image)
        try:
            for x in AXES:
                for y in AXES:
                    with self.subTest(x=x, y=y):
                        self.chart.populate(self.rows, x, SOLAR, y)
                        self.chart.draw(p, 420, 238, interactive=True)
                        self.assertTrue(self.chart.area.isValid())
                        self.assertTrue(any(it is self.rows[0] for _, _, it in self.chart.hot))
                        self.assertTrue(all(math.isfinite(v) for v in self.chart.view))
        finally:
            p.end()

    def test_snr_linear_includes_zero_without_period(self):
        self.chart.populate(self.rows, "snr15", SOLAR, "snr5")
        self.assertEqual(len(self.chart.points), 1)
        self.assertFalse(self.chart.ref_points)
        self.chart.populate(self.rows, "snr5", SOLAR, "snr15", False, False)
        self.assertEqual({(x,y) for x,y,_,_ in self.chart.points}, {(0,0), (1.5,1.5)})
        self.chart.populate(self.rows, "kmag", SOLAR, "snr15", True, False)
        self.assertEqual(len(self.chart.points), 1)
        self.chart.populate(self.rows, "kmag", SOLAR, "snr15", False, False)
        self.assertEqual(len(self.chart.points), 2)

    def test_no_invented_coordinates(self):
        self.chart.populate(self.rows, "period", SOLAR, "parsec")
        self.assertEqual(len(self.chart.ref_points), 6)
        for x,y,ref in self.chart.ref_points:
            self.assertAlmostEqual(x, math.log10(ref.period))
            self.assertIsNone(y)
        self.chart.populate(self.rows, "distance", SOLAR, "radius")
        for x,y,ref in self.chart.ref_points:
            self.assertIsNone(x)
            self.assertAlmostEqual(y, math.log10(ref.radius))
        self.chart.populate(self.rows, "distance", SOLAR, "parsec")
        self.assertFalse(self.chart.ref_points)
        self.chart.populate(self.rows, "mass", SOLAR, "radius", True, False)
        for x,y,ref in self.chart.ref_points:
            self.assertAlmostEqual(x, math.log10(ref.mass))
            self.assertAlmostEqual(y, ref.radius)

    def test_earth_mass_references_on_both_axes(self):
        self.assertEqual(SOLAR[2].mass_earth, 1)
        self.assertEqual(SOLAR[4].mass, 1)
        self.assertAlmostEqual(SOLAR[4].mass_earth, 317.8284065946748)
        self.chart.populate(self.rows, "mass_earth", SOLAR, "mass", False, False)
        self.assertEqual(len(self.chart.ref_points), 6)
        for x,y,ref in self.chart.ref_points:
            self.assertEqual(x, ref.mass_earth)
            self.assertEqual(y, ref.mass)
            self.assertAlmostEqual(x, y * Settings().mass_factor)

    def test_color_and_category_labels(self):
        s = Settings(cold=220, hot=330, center=285, width=8,
                     colors=("#ff0000","#ffffff","#00aa00","#0000ff","#665599"))
        self.chart.populate(self.rows, "source_id", SOLAR, "name_id", settings=s)
        self.assertEqual(self.chart.bands, tuple(zip(s.colors, band_labels(s))))
        self.assertFalse(self.chart.ref_points)
        for key,texts in (("transit",["Nein","Ja"]), ("source_id",["NExScI","TOI"]),
                          ("name_id",["Beispiel b","Beispiel c"])):
            labels = list(axis_ticks(key, 0, 3, 5, False, self.chart.categories))
            self.assertEqual([text for _, text in labels], texts)

    def test_png_filters_add_only_header_space(self):
        self.chart.populate(self.rows, "radius", SOLAR)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "Export.png"
            self.chart.export(path, "MAST")
            plain = QImage(str(path))
            self.assertEqual((plain.width(), plain.height()), (2880, 1640))
            self.chart.export(path, "MAST", "  ")
            self.assertEqual(QImage(str(path)), plain)
            self.chart.export(path, "MAST", "NExScI · Radius < 2 R⊕")
            short = QImage(str(path))
            self.assertGreater(short.height(), plain.height())
            many = " · ".join(f"Regel {i} ≥ 1" for i in range(100))
            self.chart.export(path, "MAST", many)
            long = QImage(str(path))
            self.assertGreater(long.height(), short.height())
            for image in (short, long):
                self.assertEqual(image.width(), plain.width())
                # Der eigentliche Plot mit Legende und Fußzeile bleibt unverändert.
                body = plain.height()-180
                self.assertEqual(image.copy(0, image.height()-body, image.width(), body),
                                 plain.copy(0, 180, plain.width(), body))

    def test_png_filter_wraps_long_words_without_truncation(self):
        value = "Himmelskörper" * 100 + " und letzte Regel"
        layout, height = _export_text(value, 1252)
        self.assertGreater(layout.lineCount(), 3)
        lines = [layout.lineAt(i) for i in range(layout.lineCount())]
        self.assertEqual(sum(line.textLength() for line in lines), len(value))
        for line in lines:
            self.assertLessEqual(line.naturalTextWidth(), 1252)
            self.assertLessEqual(line.y()+line.height(), height)
