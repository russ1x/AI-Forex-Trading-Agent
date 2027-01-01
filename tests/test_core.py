import unittest
import pandas as pd
import numpy as np
from analysis.indicators import add_indicators
from risk.position_sizing import calculate_position_size
from execution.paper_broker import PaperBroker
from portfolio.store import PaperLedger
from pathlib import Path
import tempfile

class CoreTests(unittest.TestCase):
    def test_indicators_are_added(self):
        close = np.linspace(1.0, 2.0, 250)
        frame = pd.DataFrame({"Open": close, "High": close + .01,
                              "Low": close - .01, "Close": close,
                              "Volume": np.ones(250)})
        result = add_indicators(frame)
        self.assertIn("EMA_200", result.columns)
        self.assertTrue(np.isfinite(result["ATR_14"].iloc[-1]))

    def test_position_size_respects_risk_formula(self):
        result = calculate_position_size(10_000, .01, 1.1, 1.095, 1, 1, 1000, 1000)
        self.assertEqual(result.quantity, 20_000)
        self.assertAlmostEqual(result.quantity * result.risk_per_unit, 100)

    def test_paper_trade_closes_at_stop(self):
        with tempfile.TemporaryDirectory() as temp:
            ledger = PaperLedger(Path(temp) / "ledger.json")
            broker = PaperBroker(ledger)
            broker.open_position(symbol="TEST", side="LONG", quantity=1,
                                 entry=100, stop=95, target=110)
            closed = broker.monitor({"TEST": {"high": 106, "low": 94, "close": 100}})
            self.assertEqual(len(closed), 1)
            self.assertEqual(closed[0]["exit_reason"], "STOP_LOSS")
            self.assertEqual(ledger.snapshot()["balance"], 9995)

if __name__ == "__main__":
    unittest.main()
