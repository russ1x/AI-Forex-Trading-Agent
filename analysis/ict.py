"""Basic, transparent ICT/SMC-style pattern approximations."""
import pandas as pd

def analyze_ict(frame: pd.DataFrame, swing_high: float | None, swing_low: float | None) -> dict:
    data = frame.tail(250)
    bullish_fvg = None
    bearish_fvg = None
    # Three-candle imbalance definition: candle 1 high < candle 3 low, or vice versa.
    for i in range(2, len(data)):
        first = data.iloc[i-2]
        third = data.iloc[i]
        if float(first["High"]) < float(third["Low"]):
            bullish_fvg = {"low": float(first["High"]), "high": float(third["Low"])}
        if float(first["Low"]) > float(third["High"]):
            bearish_fvg = {"low": float(third["High"]), "high": float(first["Low"])}
    last = data.iloc[-1]
    sweep = "NONE"
    if swing_low is not None and float(last["Low"]) < swing_low and float(last["Close"]) > swing_low:
        sweep = "BULLISH"
    elif swing_high is not None and float(last["High"]) > swing_high and float(last["Close"]) < swing_high:
        sweep = "BEARISH"
    highest = float(data["High"].tail(50).max())
    lowest = float(data["Low"].tail(50).min())
    midpoint = (highest + lowest) / 2
    price = float(last["Close"])
    location = "PREMIUM" if price > midpoint else "DISCOUNT"
    return {
        "latest_bullish_fvg": bullish_fvg,
        "latest_bearish_fvg": bearish_fvg,
        "liquidity_sweep": sweep,
        "premium_discount": location,
        "dealing_range_midpoint": midpoint,
    }
