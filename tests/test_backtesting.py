import unittest
import pandas as pd

from backtesting.engine import run_signal_backtest


class BacktestingTests(unittest.TestCase):

    def make_frame(self, opens, highs, lows, closes):
        return pd.DataFrame({
            "Open": opens,
            "High": highs,
            "Low": lows,
            "Close": closes,
        })

    def test_no_signals_preserves_starting_cash(self):
        frame = self.make_frame(
            [100, 101, 102, 103],
            [101, 102, 103, 104],
            [99, 100, 101, 102],
            [100, 101, 102, 103],
        )
        result = run_signal_backtest(
            frame, pd.Series([0, 0, 0, 0]),
            starting_cash=10_000, fee_bps=0, slippage_bps=0,
        )
        self.assertAlmostEqual(result["ending_equity"], 10_000)
        self.assertEqual(result["trades_count"], 0)
        self.assertEqual(result["total_return_pct"], 0)

    def test_profitable_long_trade(self):
        frame = self.make_frame(
            [100, 100, 110, 120],
            [101, 111, 121, 121],
            [99, 99, 109, 119],
            [100, 110, 120, 120],
        )
        result = run_signal_backtest(
            frame, pd.Series([1, 1, 1, 0]),
            fee_bps=0, slippage_bps=0, spread_bps=0,
        )
        self.assertGreater(result["ending_equity"], 10_000)
        self.assertEqual(result["trades_count"], 1)
        self.assertEqual(result["trades"][0]["direction"], "long")

    def test_profitable_short_trade(self):
        frame = self.make_frame(
            [100, 100, 90, 80],
            [101, 101, 91, 81],
            [99, 89, 79, 79],
            [100, 90, 80, 80],
        )
        result = run_signal_backtest(
            frame, pd.Series([-1, -1, -1, 0]),
            fee_bps=0, slippage_bps=0, spread_bps=0,
        )
        self.assertGreater(result["ending_equity"], 10_000)
        self.assertEqual(result["trades_count"], 1)
        self.assertEqual(result["trades"][0]["direction"], "short")

    def test_fees_reduce_profit(self):
        frame = self.make_frame(
            [100, 100, 110, 110],
            [101, 111, 111, 111],
            [99, 99, 109, 109],
            [100, 110, 110, 110],
        )
        signals = pd.Series([1, 1, 1, 0])
        free = run_signal_backtest(
            frame, signals, fee_bps=0, slippage_bps=0, spread_bps=0,
        )
        costly = run_signal_backtest(
            frame, signals, fee_bps=10, slippage_bps=0, spread_bps=0,
        )
        self.assertGreater(free["ending_equity"], costly["ending_equity"])

    def test_stop_loss_closes_long(self):
        frame = self.make_frame(
            [100, 100, 100, 100],
            [101, 101, 101, 101],
            [99, 94, 99, 99],
            [100, 95, 100, 100],
        )
        result = run_signal_backtest(
            frame, pd.Series([1, 1, 1, 1]),
            fee_bps=0, slippage_bps=0, spread_bps=0,
            stop_loss_pct=0.05,
        )
        self.assertEqual(result["trades_count"], 1)
        self.assertEqual(result["trades"][0]["exit_reason"], "stop_loss")
        self.assertLess(result["ending_equity"], 10_000)

    def test_take_profit_closes_long(self):
        frame = self.make_frame(
            [100, 100, 100, 100],
            [101, 106, 101, 101],
            [99, 99, 99, 99],
            [100, 105, 100, 100],
        )
        result = run_signal_backtest(
            frame, pd.Series([1, 1, 1, 1]),
            fee_bps=0, slippage_bps=0, spread_bps=0,
            take_profit_pct=0.05,
        )
        self.assertEqual(result["trades_count"], 1)
        self.assertEqual(result["trades"][0]["exit_reason"], "take_profit")
        self.assertGreater(result["ending_equity"], 10_000)

    def test_invalid_signal_is_rejected(self):
        frame = self.make_frame(
            [100, 100, 100], [101, 101, 101],
            [99, 99, 99], [100, 100, 100],
        )
        with self.assertRaises(ValueError):
            run_signal_backtest(frame, pd.Series([0, 2, 0]))

    def test_invalid_exposure_is_rejected(self):
        frame = self.make_frame(
            [100, 100, 100], [101, 101, 101],
            [99, 99, 99], [100, 100, 100],
        )
        with self.assertRaises(ValueError):
            run_signal_backtest(
                frame, pd.Series([0, 0, 0]), exposure_fraction=1.5,
            )

    def test_stop_wins_when_stop_and_target_are_both_touched(self):
        frame = self.make_frame(
            [100, 100, 100],
            [101, 106, 101],
            [99, 94, 99],
            [100, 100, 100],
        )
        result = run_signal_backtest(
            frame, pd.Series([1, 1, 1]),
            fee_bps=0, slippage_bps=0, spread_bps=0,
            stop_loss_pct=0.05, take_profit_pct=0.05,
        )
        self.assertEqual(result["trades_count"], 1)
        self.assertEqual(result["trades"][0]["exit_reason"], "stop_loss")
        self.assertLess(result["ending_equity"], 10_000)


if __name__ == "__main__":
    unittest.main()
