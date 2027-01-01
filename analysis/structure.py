"""Swing structure approximations; these are rule-based, not discretionary ICT."""
import pandas as pd

def _pivots(series: pd.Series, left: int = 3, right: int = 3, is_high: bool = True):
    values = series.to_numpy()
    found = []
    for i in range(left, len(values) - right):
        window = values[i-left:i+right+1]
        value = values[i]
        if is_high and value == window.max() and (window == value).sum() == 1:
            found.append((i, float(value)))
        if not is_high and value == window.min() and (window == value).sum() == 1:
            found.append((i, float(value)))
    return found

def analyze_structure(frame: pd.DataFrame) -> dict:
    recent = frame.tail(300)
    highs = _pivots(recent["High"], is_high=True)
    lows = _pivots(recent["Low"], is_high=False)
    trend = "NEUTRAL"
    if len(highs) >= 2 and len(lows) >= 2:
        higher_highs = highs[-1][1] > highs[-2][1]
        higher_lows = lows[-1][1] > lows[-2][1]
        lower_highs = highs[-1][1] < highs[-2][1]
        lower_lows = lows[-1][1] < lows[-2][1]
        if higher_highs and higher_lows:
            trend = "BULLISH"
        elif lower_highs and lower_lows:
            trend = "BEARISH"
    last_close = float(recent["Close"].iloc[-1])
    last_high = highs[-1][1] if highs else None
    last_low = lows[-1][1] if lows else None
    bos = "NONE"
    if last_high is not None and last_close > last_high:
        bos = "BULLISH"
    elif last_low is not None and last_close < last_low:
        bos = "BEARISH"
    return {
        "trend": trend,
        "last_swing_high": last_high,
        "last_swing_low": last_low,
        "break_of_structure": bos,
        "pivot_high_count": len(highs),
        "pivot_low_count": len(lows),
    }
