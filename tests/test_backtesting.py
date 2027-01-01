import unittest
import pandas as pd

from backtesting.engine import run_signal_backtest


class BacktestingTests(unittest.TestCase):

    def test_no_signals_preserves_starting_cash(self):
        frame = pd.DataFrame({
            "Open": [100, 101, 102, 103],
            "High": [101, 102, 103, 104],
            "Low": [99, 100, 101, 102],
            "Close": [100, 101, 102, 103],
        })

        signals = pd.Series([0, 0, 0, 0])

        result = run_signal_backtest(
            frame,
            signals,
            starting_cash=10_000,
            fee_bps=0,
            slippage_bps=0,
        )

        self.assertAlmostEqual(result["ending_equity"], 10_000)
        self.assertEqual(result["trades_count"], 0)
        self.assertAlmostEqual(result["total_return_pct"], 0)


if __name__ == "__main__":
    unittest.main()
