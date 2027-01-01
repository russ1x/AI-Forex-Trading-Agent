"""Conservative OHLC backtesting engine.

Signals:
    1  = long
    0  = flat
   -1  = short

Signals are executed at the next bar's open.
This is a research simulator, not a live execution system.
"""

import math
import pandas as pd


def _finite_float(name, value):
    """Return a finite float or raise a user-facing validation error."""
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a finite number.")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must be a finite number.") from exc
    if not math.isfinite(result):
        raise ValueError(f"{name} must be a finite number.")
    return result


def run_signal_backtest(
    frame: pd.DataFrame,
    signals: pd.Series,
    starting_cash: float = 10_000.0,
    fee_bps: float = 1.0,
    slippage_bps: float = 1.0,
    spread_bps: float = 0.0,
    exposure_fraction: float = 1.0,
    stop_loss_pct: float | None = None,
    take_profit_pct: float | None = None,
) -> dict:

    required = {"Open", "High", "Low", "Close"}

    if not isinstance(frame, pd.DataFrame):
        raise TypeError("frame must be a pandas DataFrame.")

    if not required.issubset(frame.columns):
        raise ValueError("Frame must contain Open, High, Low and Close columns.")

    if len(frame) < 3:
        raise ValueError("At least three bars are required.")

    if not frame.index.is_unique:
        raise ValueError("Frame index must be unique.")

    if not frame.index.is_monotonic_increasing:
        raise ValueError("Frame index must be sorted.")

    if not isinstance(signals, pd.Series):
        raise TypeError("signals must be a pandas Series.")

    starting_cash = _finite_float("starting_cash", starting_cash)
    if starting_cash <= 0:
        raise ValueError("starting_cash must be positive.")

    fee_bps = _finite_float("fee_bps", fee_bps)
    slippage_bps = _finite_float("slippage_bps", slippage_bps)
    spread_bps = _finite_float("spread_bps", spread_bps)
    if min(fee_bps, slippage_bps, spread_bps) < 0:
        raise ValueError("Fees, slippage and spread must be non-negative.")

    exposure_fraction = _finite_float("exposure_fraction", exposure_fraction)
    if not 0 < exposure_fraction <= 1:
        raise ValueError("exposure_fraction must be greater than 0 and at most 1.")

    if stop_loss_pct is not None:
        stop_loss_pct = _finite_float("stop_loss_pct", stop_loss_pct)
        if not 0 < stop_loss_pct < 1:
            raise ValueError("stop_loss_pct must be between 0 and 1.")
    if take_profit_pct is not None:
        take_profit_pct = _finite_float("take_profit_pct", take_profit_pct)
        if not 0 < take_profit_pct < 1:
            raise ValueError("take_profit_pct must be between 0 and 1.")

    data = frame[["Open", "High", "Low", "Close"]].astype(float)

    if not data.apply(lambda col: col.map(math.isfinite)).all().all():
        raise ValueError("OHLC data must contain only finite numbers.")

    if (data <= 0).any().any():
        raise ValueError("OHLC prices must be positive.")

    if (data["High"] < data[["Open", "Close", "Low"]].max(axis=1)).any():
        raise ValueError("High prices are inconsistent with OHLC data.")

    if (data["Low"] > data[["Open", "Close", "High"]].min(axis=1)).any():
        raise ValueError("Low prices are inconsistent with OHLC data.")

    if not signals.index.is_unique:
        raise ValueError("Signal index must be unique.")

    signals = signals.reindex(frame.index).fillna(0)

    if not signals.isin([-1, 0, 1]).all():
        raise ValueError("Signals must contain only -1, 0 or 1.")

    signals = signals.astype(int)

    cash = float(starting_cash)
    position = 0
    units = 0.0
    entry_price = 0.0
    stop_price = None
    target_price = None
    entry_fee = 0.0

    equity_points = []
    completed_trades = []
    total_fees = 0.0

    # Each side pays half the spread plus slippage.
    execution_cost = (spread_bps / 2 + slippage_bps) / 10_000
    fee_rate = fee_bps / 10_000

    def execute_price(raw_price, direction, entering):
        if entering:
            return raw_price * (1 + direction * execution_cost)
        return raw_price * (1 - direction * execution_cost)

    def close_position(raw_price, reason):
        nonlocal cash, position, units, entry_price
        nonlocal stop_price, target_price, entry_fee, total_fees

        exit_price = execute_price(raw_price, position, False)
        gross_pnl = units * position * (exit_price - entry_price)
        exit_fee = abs(units * exit_price) * fee_rate

        cash += gross_pnl - exit_fee
        total_fees += exit_fee

        net_pnl = gross_pnl - entry_fee - exit_fee

        completed_trades.append({
            "direction": "long" if position == 1 else "short",
            "entry_price": entry_price,
            "exit_price": exit_price,
            "units": units,
            "gross_pnl": gross_pnl,
            "fees": entry_fee + exit_fee,
            "net_pnl": net_pnl,
            "exit_reason": reason,
        })

        position = 0
        units = 0.0
        entry_price = 0.0
        stop_price = None
        target_price = None
        entry_fee = 0.0

    def open_position(direction, raw_price):
        nonlocal cash, position, units, entry_price
        nonlocal stop_price, target_price, entry_fee, total_fees

        entry_price = execute_price(raw_price, direction, True)
        notional = max(cash, 0.0) * exposure_fraction

        if notional <= 0:
            position = 0
            return

        units = notional / entry_price
        entry_fee = notional * fee_rate
        cash -= entry_fee
        total_fees += entry_fee
        position = direction

        if stop_loss_pct is not None:
            stop_price = entry_price * (
                1 - direction * stop_loss_pct
            )

        if take_profit_pct is not None:
            target_price = entry_price * (
                1 + direction * take_profit_pct
            )

    previous_signal = 0

    for i in range(1, len(data)):
        bar = data.iloc[i]
        desired = int(signals.iloc[i - 1])

        # Execute signal changes at the next bar's open.
        if desired != previous_signal:
            if position != 0:
                close_position(float(bar["Open"]), "signal")

            if desired != 0:
                open_position(desired, float(bar["Open"]))

            previous_signal = desired

        # Check stop-loss and take-profit using this bar's range.
        if position != 0:
            hit_stop = False
            hit_target = False

            if position == 1:
                hit_stop = (
                    stop_price is not None and bar["Low"] <= stop_price
                )
                hit_target = (
                    target_price is not None and bar["High"] >= target_price
                )
            else:
                hit_stop = (
                    stop_price is not None and bar["High"] >= stop_price
                )
                hit_target = (
                    target_price is not None and bar["Low"] <= target_price
                )

            if hit_stop:
                # Conservative policy: stop wins if both levels are touched.
                raw_exit = (
                    min(float(bar["Open"]), stop_price)
                    if position == 1
                    else max(float(bar["Open"]), stop_price)
                )
                close_position(raw_exit, "stop_loss")

            elif hit_target:
                # Account for gaps through the target.
                raw_exit = (
                    max(float(bar["Open"]), target_price)
                    if position == 1
                    else min(float(bar["Open"]), target_price)
                )
                close_position(raw_exit, "take_profit")

        unrealized = (
            units * position * (float(bar["Close"]) - entry_price)
            if position != 0 else 0.0
        )

        equity_points.append(cash + unrealized)

    # Close any remaining position at the final available close.
    if position != 0:
        close_position(float(data["Close"].iloc[-1]), "end_of_test")
        equity_points[-1] = cash

    equity_curve = pd.Series(
        equity_points,
        index=data.index[1:],
        name="equity",
    )

    ending_equity = float(equity_curve.iloc[-1])
    total_return = (ending_equity / starting_cash - 1) * 100

    peaks = equity_curve.cummax().clip(lower=starting_cash)
    drawdown = (equity_curve / peaks) - 1
    max_drawdown = float(drawdown.min() * 100)
    max_drawdown_cash = float((peaks - equity_curve).max())

    wins = [t["net_pnl"] for t in completed_trades if t["net_pnl"] > 0]
    losses = [t["net_pnl"] for t in completed_trades if t["net_pnl"] < 0]
    net_trade_results = [float(t["net_pnl"]) for t in completed_trades]

    gross_profit = sum(wins)
    gross_loss = abs(sum(losses))
    average_win = sum(wins) / len(wins) if wins else 0.0
    average_loss = sum(losses) / len(losses) if losses else 0.0
    expectancy = sum(net_trade_results) / len(net_trade_results) if net_trade_results else 0.0
    max_consecutive_losses = 0
    consecutive_losses = 0
    for trade_result in net_trade_results:
        if trade_result < 0:
            consecutive_losses += 1
            max_consecutive_losses = max(max_consecutive_losses, consecutive_losses)
        else:
            consecutive_losses = 0
    profit_factor = (
        gross_profit / gross_loss if gross_loss > 0
        else (float("inf") if gross_profit > 0 else 0.0)
    )

    trade_count = len(completed_trades)

    return {
        "starting_cash": float(starting_cash),
        "ending_equity": ending_equity,
        "total_return_pct": float(total_return),
        "max_drawdown_pct": max_drawdown,
        "trades_count": trade_count,
        "winning_trades": len(wins),
        "losing_trades": len(losses),
        "win_rate_pct": (
            len(wins) / trade_count * 100 if trade_count else 0.0
        ),
        "profit_factor": profit_factor,
        "total_fees": float(total_fees),
        "average_trade_pnl": float(expectancy),
        "average_win": float(average_win),
        "average_loss": float(average_loss),
        "max_consecutive_losses": int(max_consecutive_losses),
        "max_drawdown_cash": max_drawdown_cash,
        "bars": len(equity_curve),
        "start_time": str(frame.index[0]),
        "end_time": str(frame.index[-1]),
        "equity_curve": equity_curve,
        "trades": completed_trades,
        "note": (
            "Next-bar OHLC simulation with estimated spread, slippage and fees. "
            "Maximum drawdown is measured on bar closes, not intrabar equity. "
            "When stop and target are both touched, stop is assumed first. "
            "Not tick-level execution and not a guarantee of future results."
        ),
    }
