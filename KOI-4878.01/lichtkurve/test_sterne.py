"""Sternwechsel und Download ohne Netzzugriff testen."""
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch

from lichtkurve.app import AUTO, BASE, Window, create_app
from lichtkurve.sterne import Stars


class Sternauswahl(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.window = Window()
        self.addCleanup(self.window.close)
        self.dialog = Stars(self.window, self.root, self.root)
        self.addCleanup(self.dialog.close)
        self.dialog.show()
        self.app.processEvents()

    def finish(self):
        self.assertTrue(self.dialog.worker.wait(30_000))
        for _ in range(3):
            self.app.processEvents()
        self.assertIsNone(self.dialog.worker)

    def test_invalid_and_error(self):
        s = self.dialog
        with patch("lichtkurve.sterne.download", side_effect=ValueError("Nicht gefunden")) as fetch:
            for entry in ("0", "Kepler-18", "../3", "1234567890", ""):
                s.kic.setText(entry)
                s.fetch.click()
            fetch.assert_not_called()
            s.kic.setText("123456")
            s.fetch.click()
            self.finish()
            self.assertIn("Nicht gefunden", s.status.text())
            self.assertTrue(s.fetch.isEnabled())
            self.assertIsNone(self.window.data)

    def test_close_cancels(self):
        def wait(kic, root, progress, cancelled):
            for _ in range(200):
                if cancelled():
                    raise InterruptedError()
                time.sleep(.005)
            raise TimeoutError()

        with patch("lichtkurve.sterne.download", side_effect=wait):
            self.dialog.kic.setText("123")
            self.dialog.fetch.click()
            self.dialog.close()
            self.finish()
            self.assertIn("abgebrochen", self.dialog.status.text())
            self.assertIsNone(self.window.data)

    @unittest.skipUnless((BASE/"originale").is_dir(), "Kepler-Dateien fehlen")
    def test_download_auto_load_and_wrong_target(self):
        w, s = self.window, self.dialog
        with patch("lichtkurve.sterne.download", return_value=BASE/"originale"):
            s.kic.setText("8644288")
            s.fetch.click()
            self.finish()
            self.assertIsNone(w.data)
            self.assertTrue(s.isVisible())
            s.kic.setText("11804437")
            s.fetch.click()
            self.finish()
            self.assertEqual(w.data.kic, 11804437)
            self.assertFalse(s.isVisible())
            self.assertEqual(w.pages.currentIndex(), AUTO)
            self.assertTrue(w.auto.start.isEnabled())

    @unittest.skipUnless((BASE/"beispiele"/"8644288").is_dir(), "Kepler-18 fehlt")
    def test_example_without_network(self):
        w = self.window
        s = Stars(w, BASE, self.root)
        self.addCleanup(s.close)
        s.kic.setText("8644288")
        with patch("lichtkurve.sterne.download") as fetch:
            s.fetch.click()
            fetch.assert_not_called()
        self.assertEqual(w.data.kic, 8644288)
        self.assertFalse(w.chart.events)
        self.assertFalse(w.lab.archive)
        self.assertFalse(w.source.model().item(2).isEnabled())
        self.assertTrue(w.auto.start.isEnabled())
