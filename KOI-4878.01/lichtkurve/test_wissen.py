"""Navigation, Bilder und Datenbeispiele im Kepler-Wissensbereich."""
import csv
import os
from pathlib import Path
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from lichtkurve.app import create_app
from lichtkurve.daten import load_folder
from lichtkurve.globaltest import load_csv
from lichtkurve.lokal import evaluate, leave_one_out, local_test
from lichtkurve.wissen import (
    APERTURE, DEPTHS96, EINSTIEG, KAPITEL, KONTROLLEN96, PEAKS, PIXELS, POINTS96,
    MEHRSTUFIG, REIHENFOLGE, RUNDEN18, STERN_LADEN, TERMINE96, WINDOWS96, Wissen,
)


ROOT = Path(__file__).resolve().parents[1]


class Beispiele(unittest.TestCase):
    @unittest.skipUnless(len(list((ROOT / "originale").glob("*_llc.fits"))) == 15, "Archiv fehlt")
    def test_signal_example_from_kepler(self):
        with (ROOT / "lichtkurve/ergebnisse/bls.csv").open(encoding="utf-8-sig") as file:
            row = next(csv.DictReader(file, delimiter=";"))
        period, epoch, hours = (float(row[k].replace(",", "."))
                                for k in ("Periode_d", "Epoche_BKJD", "Dauer_h"))
        self.assertEqual((round(period, 5), hours, row["Termine"]), (96.04362, 12, "5"))
        data = load_folder(ROOT / "originale")
        for duration, depth in WINDOWS96:
            result = evaluate(data, period, epoch, hours, duration, 0, bin_hours=4)
            self.assertEqual((len(result.events), result.n), (15, 10))
            self.assertAlmostEqual(result.depth, depth, places=1)
            self.assertEqual(tuple(result.x), tuple(range(-22, 23, 4)))
            self.assertEqual(tuple(result.average.round(1)), POINTS96)
            if duration == 12:
                self.assertEqual(tuple(0 if not e.good else -1 if e.depth > 0 else 1
                                       for e in result.events), TERMINE96)
                self.assertEqual(tuple((e.q, round(e.depth, 1)) for e in result.events if e.good), DEPTHS96)
                depths = [d for d, e in zip(leave_one_out(result), result.events) if e.good]
                self.assertEqual((round(min(depths), 1), round(max(depths), 1)), (33.4, 44.3))
        control = local_test(data, period, epoch, hours, 12, 0)
        self.assertEqual((control.controls, control.runs, control.hits, control.best_hits),
                         (224, 100000, 2, 73))
        self.assertEqual(tuple(control.widths), (6, 8, 10, 12, 14, 16))
        self.assertEqual((round(control.fixed.mean(), 2), round(control.noise, 2),
                          round(control.snr, 2)), (2.39, 9.53, 3.87))

    def test_global_example_from_searches(self):
        controls = load_csv(ROOT / "lichtkurve/ergebnisse/global96.csv")
        self.assertEqual((controls.method, round(controls.original.period, 5)), ("rotate", 96.04362))
        rate = controls.stats()
        self.assertEqual((rate.hits, rate.n, rate.fap), (62, 99, .63))
        self.assertEqual((rate.hits, rate.n), KONTROLLEN96)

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
        w.topics.button(EINSTIEG).click()
        self.assertFalse(w.back.isEnabled())
        self.assertCountEqual(REIHENFOLGE, range(len(KAPITEL)))
        for index in REIHENFOLGE:
            _, question, _, alternative, blocks = KAPITEL[index]
            # Scrollfläche und umbrechende Texte passen sich nacheinander an.
            for _ in range(5):
                self.app.processEvents()
            self.assertEqual(w.topics.checkedId(), index)
            self.assertEqual(w.menu.horizontalScrollBar().maximum(), 0)
            self.assertFalse(w.topics.checkedButton().visibleRegion().isEmpty())
            self.assertEqual(w.question.text(), question)
            self.assertEqual(w.image.accessibleDescription(), alternative)
            self.assertFalse(w.image.grab().isNull())
            self.assertEqual(w.scroll.horizontalScrollBar().maximum(), 0)
            self.assertEqual(w.scroll.verticalScrollBar().value(), 0)
            self.assertEqual(sum(block.isVisible() for block, _, _ in w.blocks), len(blocks))
            self.assertGreater(w.blocks[0][0].y(), w.image.geometry().bottom())
            for block, heading, body in w.blocks:
                if block.isVisible():
                    self.assertGreaterEqual(body.height(), body.heightForWidth(body.width()), heading.text())
            w.scroll.verticalScrollBar().setValue(w.scroll.verticalScrollBar().maximum())
            w.next.click()
        self.assertFalse(w.isVisible())

    def test_auto_intro_small_window(self):
        w = Wissen(kapitel=10)
        self.addCleanup(w.close)
        w.resize(780, 470)
        w.show()
        for _ in range(3):
            self.app.processEvents()
        self.assertEqual((w.width(), w.height()), (780, 470))
        self.assertEqual(w.kapitel, EINSTIEG)
        self.assertEqual(w.topics.checkedButton().text(), "Automatische Suche")
        self.assertIn("Suche starten", w.intro.text())
        self.assertIn("62 von 99", w.image.accessibleDescription())
        self.assertFalse(w.demo.isVisible())
        self.assertEqual(w.count.text(), "Einstieg")
        self.assertTrue(all(b.height() >= 22 for b in w.topics.buttons()))
        self.assertFalse(w.back.isEnabled())
        first = w.image.grab().toImage()
        w.next.click()
        self.assertEqual(w.kapitel, MEHRSTUFIG)
        self.assertNotEqual(first, w.image.grab().toImage())
        w.back.click()
        self.assertEqual(w.kapitel, 10)
        self.assertEqual(w.image.grab().toImage(), first)

    def test_rounds_reveal_fainter_dips(self):
        w = self.w
        w.show_topic(MEHRSTUFIG)
        self.assertTrue(w.demo.isVisible())
        self.assertEqual(w.offsets.checkedId(), 0)
        self.assertIn("Platz 627", w.blocks[0][2].text())
        self.assertEqual([(name, round(period, 3)) for name, period, _, _ in RUNDEN18],
                         [("c", 7.642), ("d", 14.859), ("b", 3.505)])
        images = []
        for i, caption in enumerate(("7,64 Tage", "15 Tage", "3,5 Tagen")):
            w.offsets.button(i).click()
            self.assertEqual(w.image.round_index, i)
            self.assertIn(caption, w.effect.text())
            picture = w.image.grab().toImage()
            self.assertNotIn(picture, images)
            images.append(picture)
        w.next.click()
        self.assertEqual(w.kapitel, STERN_LADEN)
        self.assertFalse(w.demo.isVisible())
        self.assertNotIn(w.image.grab().toImage(), images)
        self.assertIn("8644288", w.blocks[0][2].text())
        self.assertIn("KepID", w.blocks[1][2].text())
        self.assertTrue(w.blocks[1][2].openExternalLinks())
        w.next.click()
        self.assertEqual(w.kapitel, 0)
        self.assertFalse(w.blocks[1][2].openExternalLinks())
        w.back.click()
        w.back.click()
        self.assertEqual(w.image.grab().toImage(), images[0])

    def test_selected_topic_stays_visible_when_window_shrinks(self):
        w = self.w
        w.show_topic(9)
        w.resize(780, 470)
        for _ in range(5):
            self.app.processEvents()
        self.assertFalse(w.topics.checkedButton().visibleRegion().isEmpty())
        self.assertEqual(w.count.text(), "Kapitel 10 von 10")
        w.show_topic(EINSTIEG)
        self.assertEqual(w.menu.verticalScrollBar().value(), 0)

    def test_signal_demo_and_navigation(self):
        w = Wissen(kapitel=3)
        self.addCleanup(w.close)
        w.resize(780, 600)
        w.show()
        self.app.processEvents()
        self.assertEqual(w.kapitel, 3)
        self.assertEqual(w.image.duration, 12)
        self.assertTrue(w.demo.isVisible())
        self.assertIn("39,3 ppm", w.effect.text())
        normal = w.image.grab().toImage()
        for choice, fragment in ((0, "außerhalb"), (2, "ganz innerhalb")):
            w.offsets.button(choice).click()
            self.assertEqual(w.image.duration, WINDOWS96[choice][0])
            self.assertIn(fragment, w.effect.text())
            self.assertNotEqual(w.image.grab().toImage(), normal)
        w.back.click()
        self.assertEqual(w.offsets.button(1).text(), "Passende Periode")
        self.assertEqual(w.image.shift, 0)
        w.next.click()
        self.assertEqual(w.offsets.button(1).text(), "12 h")
        self.assertEqual(w.image.grab().toImage(), normal)
        for index in (4, 5, 6):
            w.next.click()
            self.assertFalse(w.demo.isVisible())
            self.assertEqual(w.kapitel, index)
            self.assertTrue(w.image.accessibleDescription())


if __name__ == "__main__":
    unittest.main()
