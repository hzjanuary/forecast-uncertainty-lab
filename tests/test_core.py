import math
import unittest

from forecast_uncertainty.core import evaluate, conformal_radius, metrics, Prediction
from forecast_uncertainty.data import series


class CoreTests(unittest.TestCase):
    def test_finite_sample_quantile(self):
        self.assertEqual(conformal_radius(list(range(1, 10)), .1), 9)
        with self.assertRaises(ValueError):
            conformal_radius([1, 2], .1)

    def test_future_perturbation(self):
        y = series(5, "variance_jump", 100, 70, 4)
        params = dict(train_end=20, test_start=50, window=20, alpha=.1, lag=4)
        a = evaluate(y, **params)["rows"]
        y[65:] = [v + 100 for v in y[65:]]
        b = evaluate(y, **params)["rows"]
        for method in a:
            for x, z in zip(a[method], b[method]):
                if x.origin <= 65:
                    self.assertEqual((x.point, x.lower, x.upper), (z.point, z.lower, z.upper))

    def test_rolling_update_after_reveal(self):
        y = [0.] * 25 + [20., 0.] * 6
        params = dict(train_end=10, test_start=25, window=10, alpha=.2, lag=1)
        rows = evaluate(y, **params)["rows"]
        self.assertEqual(rows["rolling_conformal"][0].lower, 0)
        self.assertEqual(rows["rolling_conformal"][1].upper - rows["rolling_conformal"][1].lower, 0)
        self.assertEqual(rows["rolling_conformal"][2].upper - rows["rolling_conformal"][2].lower, 40)
        self.assertTrue(all(r.upper - r.lower == 0 for r in rows["fixed_conformal"]))

    def test_nonfinite(self):
        with self.assertRaises(ValueError):
            evaluate([0.] * 100 + [math.nan], train_end=20, test_start=50, window=20, alpha=.1, lag=4)
        with self.assertRaises(ValueError):
            metrics([Prediction(1, 0, 0, 0, math.inf)], alpha=.1, scale=0)

    def test_scale_zero(self):
        result = evaluate([0.] * 100, train_end=20, test_start=50, window=20, alpha=.1, lag=4)
        self.assertIsNone(result["summaries"]["rolling_conformal"]["overall"]["mase"])

    def test_interval_score(self):
        stats = metrics([Prediction(0, 3, 0, -1, 1)], alpha=.2, scale=2)
        self.assertEqual(stats["interval_score"], 22)
        self.assertEqual(stats["coverage"], 0)
        self.assertEqual(stats["mase"], 1.5)

    def test_bad_boundaries(self):
        with self.assertRaises(ValueError):
            evaluate([0.] * 100, train_end=20, test_start=30, window=20, alpha=.1, lag=4)


if __name__ == "__main__":
    unittest.main()
