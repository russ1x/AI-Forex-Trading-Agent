"""Combine indicator and price-action calculations into a research snapshot."""
from analysis.indicators import add_indicators
from analysis.structure import analyze_structure
from analysis.ict import analyze_ict
from analysis.profile import calculate_volume_profile
from analysis.order_flow import order_flow_status

def analyze_market(frame):
    enriched = add_indicators(frame)
    latest = enriched.iloc[-1]
    structure = analyze_structure(enriched)
    ict = analyze_ict(enriched, structure["last_swing_high"], structure["last_swing_low"])
    profile = calculate_volume_profile(enriched)
    ema_trend = "NEUTRAL"
    if latest["EMA_20"] > latest["EMA_50"] > latest["EMA_200"]:
        ema_trend = "BULLISH"
    elif latest["EMA_20"] < latest["EMA_50"] < latest["EMA_200"]:
        ema_trend = "BEARISH"
    return {
        "price": float(latest["Close"]),
        "ema_20": float(latest["EMA_20"]),
        "ema_50": float(latest["EMA_50"]),
        "ema_200": float(latest["EMA_200"]),
        "rsi": float(latest["RSI_14"]),
        "atr": float(latest["ATR_14"]),
        "ema_trend": ema_trend,
        "structure": structure,
        "ict": ict,
        "profile": profile,
        "order_flow": order_flow_status(),
        "candles": len(enriched),
        "latest_timestamp": enriched.index[-1].isoformat(),
        "data_warnings": [
            "Yahoo Finance data may be delayed, incomplete, or revised.",
            "Spot FX volume is not consolidated global traded volume.",
            "Order-flow footprint, bid/ask delta and CVD are not available in this build.",
            "Fundamental/macro data is not connected in this build.",
        ],
    }
