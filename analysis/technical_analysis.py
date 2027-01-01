"""Calculate common technical indicators and create a basic signal."""

import numpy as np
import pandas as pd


EMA_FAST = 20
EMA_MEDIUM = 50
EMA_SLOW = 200
RSI_PERIOD = 14
ATR_PERIOD = 14


def analyse_market(data: pd.DataFrame):
    """Calculate EMA, RSI, ATR and the current EMA-alignment trend.

    Returns a dictionary of the latest values, or None if the data is invalid.
    At least 200 valid closing prices are required for the EMA 200 analysis.
    """
    if data is None or data.empty:
        print("Analysis error: market data is empty.")
        return None

    required = {"High", "Low", "Close"}
    missing = required.difference(data.columns)
    if missing:
        print(f"Analysis error: missing columns: {', '.join(sorted(missing))}")
        return None

    close = pd.to_numeric(data["Close"], errors="coerce").dropna()
    high = pd.to_numeric(data["High"], errors="coerce").reindex(close.index)
    low = pd.to_numeric(data["Low"], errors="coerce").reindex(close.index)

    valid = pd.concat([close.rename("Close"), high.rename("High"), low.rename("Low")], axis=1).dropna()
    if len(valid) < EMA_SLOW:
        print(
            f"Analysis error: need at least {EMA_SLOW} valid candles; "
            f"received {len(valid)}."
        )
        return None

    close = valid["Close"]
    high = valid["High"]
    low = valid["Low"]

    ema_20 = close.ewm(span=EMA_FAST, adjust=False).mean()
    ema_50 = close.ewm(span=EMA_MEDIUM, adjust=False).mean()
    ema_200 = close.ewm(span=EMA_SLOW, adjust=False).mean()

    # Wilder-style smoothed RSI.
    change = close.diff()
    gain = change.clip(lower=0)
    loss = -change.clip(upper=0)
    average_gain = gain.ewm(alpha=1 / RSI_PERIOD, adjust=False, min_periods=RSI_PERIOD).mean()
    average_loss = loss.ewm(alpha=1 / RSI_PERIOD, adjust=False, min_periods=RSI_PERIOD).mean()

    relative_strength = average_gain / average_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + relative_strength))
    rsi = rsi.mask((average_loss == 0) & (average_gain > 0), 100.0)
    rsi = rsi.mask((average_loss == 0) & (average_gain == 0), 50.0)

    # Average True Range (ATR).
    previous_close = close.shift(1)
    true_range = pd.concat(
        [
            high - low,
            (high - previous_close).abs(),
            (low - previous_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    atr = true_range.ewm(alpha=1 / ATR_PERIOD, adjust=False, min_periods=ATR_PERIOD).mean()

    latest_values = {
        "price": float(close.iloc[-1]),
        "ema_20": float(ema_20.iloc[-1]),
        "ema_50": float(ema_50.iloc[-1]),
        "ema_200": float(ema_200.iloc[-1]),
        "rsi": float(rsi.iloc[-1]),
        "atr": float(atr.iloc[-1]),
    }

    if not all(np.isfinite(value) for value in latest_values.values()):
        print("Analysis error: one or more latest indicator values are not valid numbers.")
        return None

    if latest_values["ema_20"] > latest_values["ema_50"] > latest_values["ema_200"]:
        trend = "BULLISH"
    elif latest_values["ema_20"] < latest_values["ema_50"] < latest_values["ema_200"]:
        trend = "BEARISH"
    else:
        trend = "MIXED"

    latest_values["trend"] = trend
    return latest_values


def generate_signal(analysis: dict) -> str:
    """Return BUY, SELL or WAIT using simple EMA-trend and RSI rules.

    This is an educational rule set, not a trained AI model or a validated
    trading strategy. It must not be treated as a standalone trading system.
    """
    if not analysis:
        return "WAIT"

    trend = analysis.get("trend")
    rsi = analysis.get("rsi")

    if not isinstance(rsi, (int, float)) or not np.isfinite(rsi):
        return "WAIT"

    if trend == "BULLISH" and rsi < 70:
        return "BUY"
    if trend == "BEARISH" and rsi > 30:
        return "SELL"
    return "WAIT"


if __name__ == "__main__":
    print("Technical Analysis Engine ready.")
