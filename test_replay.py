import json
import unittest
from copy import deepcopy
from pathlib import Path

from replay import Candle, inventory_per_unit, load_candles, run_replay


class PositionRangeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parent / "data/orca-sol-usdc.json"
        cls.snapshot = json.loads(path.read_text(encoding="utf-8"))
        cls.candles = load_candles(cls.snapshot)

    def test_outside_lower_is_all_sol_and_continuous(self):
        expected = inventory_per_unit(69, 69, 79)
        self.assertEqual(inventory_per_unit(65, 69, 79), expected)
        self.assertEqual(expected[1], 0)
        near = inventory_per_unit(69.0000001, 69, 79)
        for amount, limit in zip(near, expected):
            self.assertAlmostEqual(amount, limit)

    def test_above_upper_is_all_usdc_and_continuous(self):
        expected = inventory_per_unit(79, 69, 79)
        self.assertEqual(inventory_per_unit(82, 69, 79), expected)
        self.assertEqual(expected[0], 0)
        near = inventory_per_unit(78.9999999, 69, 79)
        for amount, limit in zip(near, expected):
            self.assertAlmostEqual(amount, limit)

    def test_same_budget_at_entry_and_outside_composition(self):
        report, totals = run_replay(self.candles, 69, 79, 1000, 0)
        self.assertEqual(report["complete_bars"], 168)
        self.assertEqual(report["elapsed_hours"], 167)
        self.assertAlmostEqual(totals[0]["lp_usdc_ex_fees"], 1000)
        self.assertAlmostEqual(totals[0]["hold_usdc"], 1000)
        self.assertAlmostEqual(totals[-1]["quote_usdc"], 0)
        self.assertGreater(report["fees_needed_to_match_hold_usdc"], 0)
        self.assertIsNone(report["fees_earned_usdc"])

    def test_crosses_both_edges_without_rebalancing(self):
        data = [Candle(i * 3600, p, p, p) for i, p in enumerate((75, 65, 85, 75))]
        result, ledger = run_replay(data, 69, 79, 1000, 2)
        self.assertEqual([row["range_at_close"] for row in ledger], ["IN", "BELOW", "ABOVE", "IN"])
        self.assertAlmostEqual(ledger[-1]["lp_usdc_ex_fees"], 1000)
        self.assertAlmostEqual(result["fees_needed_to_match_hold_usdc"], 2)

    def test_held_reference_uses_entry_amounts_when_outside(self):
        data = [Candle(i * 3600, p, p, p) for i, p in enumerate((75, 60))]
        result, ledger = run_replay(data, 69, 79, 1000, 0)
        self.assertAlmostEqual(ledger[-1]["hold_usdc"], 60 * result["initial_sol"] + result["initial_usdc"])

    def test_rejects_gap_and_unclosed_last_hour(self):
        for ix, shift in ((38, 3600), (-1, 3600)):
            with self.subTest(ix=ix):
                snapshot = deepcopy(self.snapshot)
                snapshot["candles"][ix][0] += shift
                with self.assertRaisesRegex(ValueError, "contiguous"):
                    load_candles(snapshot)

    def test_wrong_orientation_rejected(self):
        snapshot = deepcopy(self.snapshot)
        snapshot["base_mint"], snapshot["quote_mint"] = snapshot["quote_mint"], snapshot["base_mint"]
        with self.assertRaisesRegex(ValueError, "orientation"):
            load_candles(snapshot)

    def test_rejects_range_outside_entry_and_nonfinite_budget(self):
        with self.assertRaisesRegex(ValueError, "inside"):
            run_replay(self.candles, 76, 80, 1000, 0)
        with self.assertRaisesRegex(ValueError, "finite"):
            run_replay(self.candles, 69, 79, float("inf"), 0)


if __name__ == "__main__":
    unittest.main()
