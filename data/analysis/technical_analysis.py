
import pandas as pd
import numpy as np


def analyse_market(data):

    if data is None or data.empty:
        return None

    close = data["Close"].squeeze()
    high = data["High"].squeeze()
    low = data["Low"].squeeze()

    # Exponential Moving Averages
    ema_20 = close.ewm(span=20, adjust=False).mean()
    ema_50 = close.ewm(span=50, adjust=False).mean()
    ema_200 = close.ewm(span=200, adjust=False).mean()

    # RSI
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(
        alpha=1/14, adjust=False, min_periods=14
    ).mean()

    avg_loss = loss.ewm(
        alpha=1/14, adjust=False, min_periods=14
    ).mean()

    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))

    # Average True Range
    previous_close = close.shift(1)

    true_range = pd.concat([
        high - low,
        (high - previous_close).abs(),
        (low - previous_close).abs()
    ], axis=1).max(axis=1)

    atr = true_range.ewm(
        alpha=1/14, adjust=False, min_periods=14
    ).mean()

    # Latest values
    latest = {
        "price": float(close.iloc[-1]),
        "ema_20": float(ema_20.iloc[-1]),
        "ema_50": float(ema_50.iloc[-1]),
        "ema_200": float(ema_200.iloc[-1]),
        "rsi": float(rsi.iloc[-1]),
        "atr": float(atr.iloc[-1])
    }

    # Basic trend classification
    if latest["ema_20"] > latest["ema_50"] > latest["ema_200"]:
        trend = "BULLISH"
    elif latest["ema_20"] < latest["ema_50"] < latest["ema_200"]:
        trend = "BEARISH"
    else:
        trend = "MIXED"

    latest["trend"] = trend

    return latest


if __name__ == "__main__":
    print("Technical Analysis Engine initialized.")
