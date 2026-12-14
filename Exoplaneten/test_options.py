"""Rechengrößen, Farbzuordnung und persistente Einstellungen ohne Netzwerk prüfen."""
from dataclasses import replace
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtGui import QColor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QColorDialog

from options import PALETTE, Settings, SettingsPage, load_settings, save_settings


class SettingsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "Optionen für Exoplaneten.json"

    def test_roundtrip(self):
        defaults = load_settings(self.path)
        self.assertAlmostEqual(defaults.factor, 71_492 / 6_378.1)
        self.assertEqual((defaults.center-defaults.width, defaults.center+defaults.width), (273, 283))
        custom = replace(defaults, colors=PALETTE[::-1], lj_per_pc=3.26156378,
                         min_radius=.95, max_radius=1.5, width=17, delta=43)
        save_settings(self.path, custom)
        self.assertEqual(load_settings(self.path), custom)
        self.assertIsInstance(load_settings(self.path).colors, tuple)

    def test_mass_factor_uses_iau_mass_parameters_independently_of_radii(self):
        fixed = 1.2668653e17 / 3.986004e14
        for settings in (Settings(), Settings(earth_km=6371, jupiter_km=69911)):
            self.assertEqual(settings.mass_factor, fixed)
            self.assertAlmostEqual(settings.mass_factor, 317.828406594675, places=10)
            save_settings(self.path, settings)
            self.assertNotIn("mass_factor", self.path.read_text(encoding="utf-8"))
            self.assertEqual(load_settings(self.path).mass_factor, fixed)

    def test_error_does_not_replace_old_settings(self):
        save_settings(self.path, Settings())
        with patch("options.os.replace", side_effect=PermissionError("Keine Schreibrechte")):
            with self.assertRaises(PermissionError):
                save_settings(self.path, Settings(center=295))
        self.assertEqual(load_settings(self.path), Settings())
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_invalid_settings(self):
        for value in ('{"cold": -270}', '{"earth_km": 0}', '{"colors": ["red"]}', '{"hi": 9}',
                      '{"center": 0}', '{"width": -2}', '{"width": false}', '{"hot": 270}',
                      '{"min_radius": 1.5, "max_radius": 0.3}', '{"lj_per_pc": NaN}',
                      '[]', '{}x'):
            with self.subTest(value=value):
                self.path.write_text(value, encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_settings(self.path)
                self.assertEqual(self.path.read_text(encoding="utf-8"), value)


class SettingsPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from app import application
        cls.app = application()

    def setUp(self):
        self.page = SettingsPage(Settings())
        self.addCleanup(self.page.close)
        self.page.resize(904, 460)
        self.page.show()
        self.app.processEvents()

    def test_preset_manual_input_and_undo(self):
        p = self.page
        self.assertEqual(p.scroll.horizontalScrollBar().maximum(), 0)
        self.assertFalse(p.controls["earth_km"].isEnabled())
        p.mode.setCurrentIndex(1)
        self.assertAlmostEqual(p.draft.factor, 69911 / 6371)
        p.mode.setCurrentIndex(2)
        field = p.controls["earth_km"]
        field.selectAll()
        QTest.keyClicks(field, "6372,5")
        self.assertEqual(p.draft.earth_km, 6372.5)
        p.mode.setCurrentIndex(0)
        p.mode.setCurrentIndex(2)
        self.assertEqual(p.draft.earth_km, 6372.5)
        p.cancel.click()
        self.assertEqual(p.draft, Settings())

    def test_mass_conversion_in_options(self):
        p = self.page
        text = p.mass.text()
        self.assertIn("M⊕", text)
        self.assertIn("Mp × 317,82841", text)
        p.mode.setCurrentIndex(1)
        self.app.processEvents()
        self.assertEqual(p.mass.text(), text)
        self.assertEqual(p.scroll.horizontalScrollBar().maximum(), 0)
        self.assertTrue(p.mass.isVisible())
        self.assertGreaterEqual(p.mass.height(), p.mass.heightForWidth(p.mass.width()))

    def test_picker_cancel_and_save(self):
        p = self.page
        events = []
        p.applied.connect(events.append)
        with patch.object(QColorDialog, "getColor", return_value=QColor()):
            p.pickers[3].click()
        self.assertEqual(p.draft.colors, PALETTE)
        with patch.object(QColorDialog, "getColor", return_value=QColor("#8431be")):
            p.pickers[3].click()
        p.apply.click()
        self.assertEqual(events[0].colors[3], "#8431be")
        self.assertEqual(p.saved.colors, PALETTE)
        p.set_saved(events[0])
        self.assertFalse(p.apply.isEnabled())
        p.reset.click()
        self.assertEqual(p.draft, Settings())
        p.cancel.click()
        self.assertEqual(p.draft, events[0])

    def test_validation_and_independent_windows(self):
        p = self.page
        p.controls["cold"].setValue(400)
        self.assertIsNone(p.draft)
        self.assertFalse(p.apply.isEnabled())
        p.controls["cold"].setValue(260)
        p.controls["center"].setValue(280)
        p.controls["width"].setValue(21)
        self.assertEqual(p.ranges[3].text(), "259–301 K")
        self.assertIn("250–310 K", p.earth.text())
        p.controls["max_radius"].setValue(.6)
        self.assertFalse(p.apply.isEnabled())
        p.controls["max_radius"].setValue(.8)
        self.assertTrue(p.apply.isEnabled())
        self.assertEqual(p.draft.min_radius, p.draft.max_radius)
