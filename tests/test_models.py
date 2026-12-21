import math
import unittest

import numpy as np

from python.blindbox_models import (
    _exchange_transition,
    exact_summary,
    exact_distribution,
    simulate,
)


class BlindBoxModelTests(unittest.TestCase):
    def test_k_one_all_rules(self):
        for rule in ("random", "exchange", "box"):
            result = exact_summary(1, rule)
            self.assertEqual(result["mean"], 1.0)
            self.assertEqual(result["q95"], 1)
            self.assertEqual(result["q99"], 1)

    def test_random_coupon_collector_k6(self):
        result = exact_summary(6, "random")
        self.assertAlmostEqual(result["mean"], 14.7, places=10)
        self.assertEqual(result["q95"], 27)
        self.assertEqual(result["q99"], 36)

    def test_exchange_k6(self):
        result = exact_summary(6, "exchange")
        self.assertAlmostEqual(result["mean"], 9.036132641605555, places=9)
        self.assertEqual(result["q95"], 12)
        self.assertEqual(result["q99"], 12)

    def test_box_is_deterministic(self):
        pmf, summary = exact_distribution(6, "box")
        self.assertEqual(pmf[6], 1.0)
        self.assertEqual(summary["mean"], 6.0)
        self.assertEqual(summary["sd"], 0.0)

    def test_exchange_transition_rows_sum_to_one(self):
        _states, q, absorb, _alpha = _exchange_transition(6)
        self.assertTrue(np.allclose(q.sum(axis=1) + absorb, 1.0))

    def test_seed_reproducibility(self):
        first = simulate(6, "exchange", 1000, seed=12345)
        second = simulate(6, "exchange", 1000, seed=12345)
        np.testing.assert_array_equal(first, second)

    def test_invalid_k_rejected(self):
        with self.assertRaises(ValueError):
            exact_summary(0, "random")


if __name__ == "__main__":
    unittest.main()
