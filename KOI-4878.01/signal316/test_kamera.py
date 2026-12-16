"""Kontrollfälle für Messfenster, Pixelgewichtung und echte Kepler-Produkte."""

import unittest

import numpy as np

from .kamera import DATA, analyze, control_centers, depth, filename, pointing_test, spatial, window


class WindowTests(unittest.TestCase):
    def test_interpolation_with_missing_cadences(self):
        h = np.arange(-18., 18.1, .5)
        h = h[(h > -14) & (h != .5)]
        w = window(h, .5)
        trend = (500 + h)[:, None] * np.array([3, 1])
        values = trend.copy()
        values[w.inside] *= 1 - 100e-6
        base, loss = w.images(values)
        np.testing.assert_allclose(base, trend[w.inside].mean(axis=0))
        self.assertAlmostEqual(depth(base, loss), 100)

    def test_missing_data_never_produces_a_zero_depth(self):
        h = np.arange(-18., 18.1, .5)
        for subset in (h[abs(h) > 4], h[h < 10], h[h > -10]):
            self.assertIsNone(window(subset, .5))

    def test_control_window_separation(self):
        t = np.arange(0., 20., .02)
        centers = list(control_centers(t[(t < 12.5) | (t > 13.5)], 7))
        self.assertEqual(centers, [1, 2, 3, 4, 5, 9, 10, 11, 15, 16, 17, 18, 19])


class SpatialTests(unittest.TestCase):
    def test_proportional_loss_has_no_centroid_shift(self):
        base = np.array([40, 35, 25])
        position, residual, moment, shift = spatial(base, .0001 * base, np.eye(3, 2))
        np.testing.assert_allclose(position, [.4, .35])
        for a in (residual, moment, shift):
            np.testing.assert_allclose(a, 0, atol=1e-12)

    def test_single_pixel_loss_moves_center_in_opposite_direction(self):
        xy = np.array([[0, 0], [1, 0], [1, 1]])
        reference = np.array([60., 30., 10.])
        loss = np.array([0., 0., 1.])
        center, residual, moment, shift = spatial(reference, loss, xy)
        self.assertAlmostEqual(residual.sum(), 0)
        np.testing.assert_allclose(center + moment / loss.sum(), xy[-1])
        np.testing.assert_allclose(center + shift, (reference - loss) @ xy / 99)
        self.assertTrue((shift < 0).all())

    def test_motion_fit_uses_only_comparisons(self):
        def obs(x, y, added=0):
            return dict(pointing_x_mpix=x, pointing_y_mpix=y, pixels_ppm=3*x - y + added)

        result = pointing_test(obs(2, 1, 70), [obs(0, -2), obs(1, 1), obs(-1, 1)])
        self.assertAlmostEqual(result["motion_prediction_ppm"], 5)
        self.assertAlmostEqual(result["motion_adjusted_ppm"], 70)


@unittest.skipUnless(all((DATA / filename(q, pixels)).exists() for q in (3, 7, 10, 14)
                         for pixels in (True, False)), "Kepler-FITS separat über archiv.py laden")
class KeplerTests(unittest.TestCase):
    def test_summed_pixels_and_sap(self):
        for q, center, n, ppm in [
            (3, 335.76134607714954, 16, 50.0564),
            (7, 652.5946794104829, 15, 116.4914),
            (14, 1286.3169016327051, 15, 96.0851),
        ]:
            with self.subTest(q=q):
                result, controls, pixels, _ = analyze(q, center)
                self.assertEqual(result["n_inside"], n)
                self.assertAlmostEqual(result["sap_ppm"], ppm, places=3)
                self.assertAlmostEqual(result["pixels_ppm"], ppm, delta=.02)
                self.assertGreater(len(controls), 60)
                self.assertEqual(sum(p["core"] for p in pixels), 4)
                self.assertLess(result["peak_catalog_pix"], .7)
                if q == 14:
                    self.assertEqual((result["rb_inside"], result["rb_flanks"]), (1, 2))
                    self.assertAlmostEqual(result["rb_pad_1h_ppm"], 91.7, places=1)
                    self.assertNotIn("rb_pad_2h_ppm", result)

    def test_q10_gap(self):
        result, _, pixels, images = analyze(10, 969.4835682993718)
        self.assertEqual(result["n_inside"], 0)
        self.assertAlmostEqual(result["max_gap_h"], 20.60, places=2)
        self.assertNotIn("pixels_ppm", result)
        self.assertFalse(pixels)
        self.assertIsNone(images)


if __name__ == "__main__":
    unittest.main()
