"""Mehrstufige Suche, unveränderte Ausgangsdaten und getrennte Vergleiche."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from lichtkurve.app import BASE, Window, create_app
from lichtkurve.automatik import run, write_csv
from lichtkurve.daten import load_folder
from lichtkurve.einstieg import catalog_overlap
from lichtkurve.globaltest import Calibration, SEED, load_csv
from lichtkurve.stufen import comparison, fingerprint, remaining, search_input
from lichtkurve.suche import Peak, detrend
from lichtkurve.test_suche_gui import example


class Runden(unittest.TestCase):
    def test_exact_mask_and_flags(self):
        data = example()
        peak = Peak(4, 121.5, 3, 10, 5, 1)
        values = detrend(data)
        old = values.copy()
        flags = data.quality.copy()
        later, ppm = remaining(data, values, peak)
        inside = abs((data.time-121.5+2) % 4-2)*24 <= 2
        self.assertTrue(np.all(later.quality[inside] != 0))
        self.assertTrue(np.isnan(ppm[inside]).all())
        np.testing.assert_equal(later.quality[~inside], flags[~inside])
        np.testing.assert_equal(later.quality[flags != 0], flags[flags != 0])
        np.testing.assert_equal(ppm[~inside], values[~inside])
        np.testing.assert_equal(values, old)
        np.testing.assert_equal(data.quality, flags)
        self.assertIs(data.time, later.time)
        self.assertNotEqual(fingerprint(data, values), fingerprint(later, ppm))

    def test_separate_series_and_export(self):
        d = example()
        # Schwaches zweites Signal ohne Eingabe der beiden Perioden an die Suche.
        d.pdc[abs((d.time-122.7+5.413/2) % 5.413-5.413/2) < 1.5/24] -= 29.
        ppm = detrend(d)
        r = run(d, ppm, rounds=2)
        self.assertEqual(len(r.rounds), 2)
        second = r.later[0]
        self.assertAlmostEqual(r.peaks[0].period, 3.2719, delta=.005)
        self.assertAlmostEqual(second.peaks[0].period, 5.413, delta=.01)
        self.assertLess(second.measurements, r.measurements)
        self.assertEqual(second.bounds, search_input(second.data, second.ppm)[2])
        self.assertIsNone(second.controls)
        self.assertIsNone(second.findings[0].rate)
        self.assertFalse(second.findings[0].follow_up)
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"runden.csv"
            write_csv(path, r, d.kic)
            with path.open(encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.DictReader(stream, delimiter=";"))
            self.assertEqual(len(rows), len(r.findings)+1)
            self.assertEqual(rows[-1]["Suchrunde"], "2")
            self.assertEqual(rows[-1]["Kontrollen"], "")
            self.assertEqual(rows[-1]["Messwerte"], str(second.measurements))
            self.assertEqual(rows[-1]["Ausgeblendet_Perioden_d"], rows[0]["Periode_d"])

    def test_early_stop_and_cancellation(self):
        d = example()
        values = detrend(d)
        for invalid in (0, 6, 2.5):
            with self.assertRaises(ValueError):
                run(d, values, rounds=invalid)
        pk = Peak(3.2719, 121.5, 4., 25., 11, 1)
        control = Calibration(pk, (None,)*19, SEED, *search_input(d, values)[2])
        with patch("lichtkurve.automatik.search", side_effect=[[pk], []]), \
                patch("lichtkurve.automatik.calibrate", return_value=control):
            r = run(d, values)
            self.assertEqual(len(r.rounds), 1)
            self.assertIn("kein Muster", r.empty_reason)
        stages = []
        with patch("lichtkurve.automatik.search", return_value=[pk]), \
                patch("lichtkurve.automatik.calibrate", return_value=control):
            self.assertIsNone(run(d, values, stage=stages.append,
                                  cancelled=lambda: any("Runde 2" in s for s in stages)))


@unittest.skipUnless((BASE/"originale").is_dir(), "Kepler-Dateien fehlen")
class Navigation(unittest.TestCase):
    def test_control_inputs_are_exact(self):
        data = load_folder(BASE/"originale")
        controls = BASE/"lichtkurve"/"ergebnisse"
        peak = load_csv(controls/"global96.csv").original
        data, values = remaining(data, detrend(data), peak)
        p = load_csv(controls/"kontrollen"/"11804437-2.csv").original
        count, _, bounds = search_input(data, values)
        self.assertEqual(count, 33623)
        self.assertEqual(comparison(controls, data, values, bounds, p, 2).stats().hits, 12)
        self.assertIsNone(comparison(controls, data, values, bounds, p, 3))
        self.assertIsNone(comparison(controls, data, values, (1., 400.), p, 2))
        self.assertIsNone(comparison(controls, data, values+1, bounds, p, 2))
        self.assertIsNone(comparison(controls, data, values, bounds, peak, 2))

    def test_round_switch(self):
        app = create_app()
        w = Window()
        self.addCleanup(w.close)
        w.load(BASE/"originale")
        w.show()
        auto, lab = w.auto, w.lab
        initial = lab.reference_bls
        second = Peak(165.90615796902972, 154.84292335903106, 12, 7.385881336334755, 4, 1)
        with patch("lichtkurve.automatik.search", side_effect=[initial, [second]]), \
                patch("lichtkurve.automatik.comparison", return_value=None):
            auto.rounds.setValue(2)
            auto.start.click()
            self.assertFalse(w.stars.isEnabled())
            self.assertTrue(auto.worker.wait(60_000))
            for _ in range(3):
                app.processEvents()
        self.assertIsNotNone(auto.report, auto.alert.text())
        self.assertEqual(auto.view.currentIndex(), 0)
        self.assertIn("eines von 3", catalog_overlap(auto.report.findings[3]))
        self.assertIn("3 von 3", catalog_overlap(auto.report.findings[6]))
        self.assertFalse(catalog_overlap(auto.report.findings[0]))
        auto.round_choices[1].click()
        self.assertIs(lab.data, auto.current.data)
        self.assertIsNot(lab.data, w.data)
        self.assertEqual(lab.peak, second)
        self.assertTrue(auto.control_bar.isHidden())
        self.assertIsNone(w.check.calibration())
        auto.open_details.click()
        self.assertEqual(w.check.result.n, auto.current.findings[0].folded.n)
        self.assertFalse(lab.use_catalog.isEnabled())
        w.check.calibrated.emit(Calibration(second, (None,)*19, SEED, *auto.current.bounds))
        self.assertIsNotNone(auto.current.controls)
        w.home.click()
        auto.round_choices[0].click()
        self.assertIs(lab.data, w.data)
        self.assertEqual(w.check.calibration().stats().n, 99)
        auto.round_choices[1].click()
        self.assertEqual(w.check.calibration().stats().n, 19)
        auto.all.click()
        lab.unmask.click()
        self.assertIs(lab.data, w.data)
        self.assertEqual(lab.round_index, 0)
        w.home.click()
        auto.view.setCurrentIndex(1)
        auto.choices[6].click()
        self.assertEqual(lab.peak.rank, 66)
        w.load(BASE/"originale")
        self.assertIsNone(auto.report)
        self.assertIsNone(lab.residual)
        self.assertFalse(w.check.cached)


@unittest.skipUnless((BASE/"beispiele"/"8644288").is_dir(), "Beispieldaten fehlen")
class Kontrollen(unittest.TestCase):
    def test_replay_presets(self):
        root = BASE/"lichtkurve"/"ergebnisse"
        for kic in (8644288, 11904151, 11442793):
            folder = BASE/"beispiele"/str(kic)
            if not folder.is_dir():
                continue
            data = load_folder(folder)
            y = detrend(data)
            for step in (1, 2, 3):
                with self.subTest(kic=kic, step=step):
                    best = load_csv(root/"kontrollen"/f"{kic}-{step}.csv").original
                    result = comparison(root, data, y, search_input(data, y)[2], best, step)
                    self.assertIsNotNone(result)
                    self.assertEqual(result.stats().n, 19)
                    data, y = remaining(data, y, best)
