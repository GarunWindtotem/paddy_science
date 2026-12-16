"""Navigation, Bilder und Datenbeispiele im Kepler-Wissensbereich."""
import csv
import os
from pathlib import Path
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from lichtkurve.app import create_app
from lichtkurve.wissen import APERTURE, KAPITEL, PEAKS, PIXELS, Wissen


ROOT = Path(__file__).resolve().parents[1]


class Beispiele(unittest.TestCase):
    def test_blind_peaks(self):
        with (ROOT / "blind/ergebnisse/treffer.csv").open(encoding="utf-8-sig") as file:
            data = list(csv.DictReader(file))
        for rank, period, score in PEAKS:
            row = data[rank-1]
            self.assertEqual(int(row["rank"]), rank)
            self.assertAlmostEqual(float(row["period_d"]), period, places=3)
            self.assertAlmostEqual(float(row["score"]), score, places=3)

    def test_aperture_image_from_q7(self):
        with (ROOT / "signal316/ergebnisse/kamera_pixel.csv").open(encoding="utf-8-sig") as file:
            data = [r for r in csv.DictReader(file) if int(r["quarter"]) == 7]
        self.assertEqual(len(data), sum(bool(p) for row in PIXELS for p in row))
        for row in data:
            x, y = int(row["x"]), int(row["y"])
            self.assertEqual(PIXELS[y][x], round(float(row["base_e_s"])))
            # Ungerade Anzahl geschnittener Kanten rechts der Pixelmitte = innen.
            crosses = sum(x0 == x1 and x0 > x and min(y0, y1) <= y < max(y0, y1)
                          for (x0, y0), (x1, y1) in zip(APERTURE, APERTURE[1:]))
            self.assertEqual(crosses % 2, int(row["in_aperture"]))


class Kapitel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()

    def setUp(self):
        self.w = Wissen(kapitel=2)
        self.w.show()
        self.app.processEvents()
        self.addCleanup(self.w.close)

    def test_direct_entry_and_demo(self):
        w = self.w
        self.assertEqual(w.kapitel, 2)
        self.assertTrue(w.demo.isVisible())
        normal = w.image.grab().toImage()
        for choice, offset, side in ((0, -6, "rechts"), (2, 6, "links")):
            w.offsets.button(choice).click()
            self.assertEqual(w.image.shift, offset)
            self.assertIn(side, w.effect.text())
            self.assertNotEqual(w.image.grab().toImage(), normal)
        w.offsets.button(1).click()
        self.assertEqual(w.image.grab().toImage(), normal)
        w.back.click()
        self.assertEqual(w.kapitel, 1)
        self.assertFalse(w.demo.isVisible())

    def test_chapter_navigation_and_small_window(self):
        w = self.w
        w.resize(w.minimumSize())
        w.topics.button(0).click()
        self.assertFalse(w.back.isEnabled())
        for index, (_, question, _, alternative, blocks) in enumerate(KAPITEL):
            self.app.processEvents()
            self.assertEqual(w.topics.checkedId(), index)
            self.assertEqual(w.question.text(), question)
            self.assertEqual(w.image.accessibleDescription(), alternative)
            self.assertFalse(w.image.grab().isNull())
            self.assertEqual(w.scroll.horizontalScrollBar().maximum(), 0)
            self.assertEqual(w.scroll.verticalScrollBar().value(), 0)
            self.assertEqual(sum(block.isVisible() for block, _, _ in w.blocks), len(blocks))
            w.scroll.verticalScrollBar().setValue(w.scroll.verticalScrollBar().maximum())
            w.next.click()
        self.assertFalse(w.isVisible())


if __name__ == "__main__":
    unittest.main()
