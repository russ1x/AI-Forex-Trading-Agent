"""Simple next-bar execution simulator for supplied -1/0/+1 signals.
This is a research harness, not a full portfolio or tick-level execution model.
"""
import pandas as pd

def run_signal_backtest(frame: pd.DataFrame, signals: pd.Series,
                        starting_cash: float = 10_000.0,
                        fee_bps: float = 1.0,
                        slippage_bps: float = 1.0) -> dict:
    if not frame.index.equals(signals.index):
        signals = signals.reindex(frame.index).fillna(0)
    if len(frame) < 3:
        raise ValueError("At least three bars are required.")
    position = 0
    cash = float(starting_cash)
    units = 0.0
    equity_points = []
    trades = 0
    previous_signal = 0
    for i in range(1, len(frame)):
        desired = int(signals.iloc[i-1])
        if desired not in (-1, 0, 1):
            desired = 0
        open_price = float(frame["Open"].iloc[i])
        close_price = float(frame["Close"].iloc[i])
        if desired != previous_signal:
            if position != 0:
                exit_price = open_price * (1 - position * slippage_bps / 10_000)
                cash += units * position * exit_price
                cash -= abs(units * exit_price) * fee_bps / 10_000
                units, position = 0.0, 0
                trades += 1
            if desired != 0:
                entry_price = open_price * (1 + desired * slippage_bps / 10_000)
                units = cash / entry_price
                cash -= units * entry_price * desired
                cash -= abs(units * entry_price) * fee_bps / 10_000
                position = desired
                trades += 1
            previous_signal = desired
        equity = cash + (units * position * close_price)
        equity_points.append(equity)
    series = pd.Series(equity_points, index=frame.index[1:])
    returns = series.pct_change().dropna()
    peak = series.cummax()
    drawdown = (series / peak) - 1
    return {
        "starting_cash": starting_cash,
        "ending_equity": float(series.iloc[-1]),
        "total_return_pct": float((series.iloc[-1] / starting_cash - 1) * 100),
        "max_drawdown_pct": float(drawdown.min() * 100),
        "trades_count": trades,
        "bars": len(series),
        "equity_curve": series,
        "note": "Uses next-bar open, simple fees/slippage and a single net position; no guarantee of future performance.",
    }
