"""Transparent weighted confluence score. Score is NOT a probability."""
from config import settings

WEIGHTS = {
    "market_structure": 25,
    "ema_alignment": 25,
    "liquidity_sweep": 20,
    "rsi_context": 15,
    "volume_profile": 15,
}

def score_setup(analysis: dict) -> dict:
    bullish = 0.0
    bearish = 0.0
    structure = analysis["structure"]["trend"]
    ema = analysis["ema_trend"]
    sweep = analysis["ict"]["liquidity_sweep"]
    rsi = analysis["rsi"]
    profile = analysis["profile"]
    if structure == "BULLISH": bullish += WEIGHTS["market_structure"]
    elif structure == "BEARISH": bearish += WEIGHTS["market_structure"]
    if ema == "BULLISH": bullish += WEIGHTS["ema_alignment"]
    elif ema == "BEARISH": bearish += WEIGHTS["ema_alignment"]
    if sweep == "BULLISH": bullish += WEIGHTS["liquidity_sweep"]
    elif sweep == "BEARISH": bearish += WEIGHTS["liquidity_sweep"]
    if rsi <= 40: bullish += WEIGHTS["rsi_context"]
    elif rsi >= 60: bearish += WEIGHTS["rsi_context"]
    if profile.get("available"):
        if analysis["price"] > profile["poc"]: bullish += WEIGHTS["volume_profile"]
        elif analysis["price"] < profile["poc"]: bearish += WEIGHTS["volume_profile"]
    if bullish == bearish:
        direction, score = "WAIT", max(bullish, bearish)
    elif bullish > bearish:
        direction, score = "LONG", bullish
    else:
        direction, score = "SHORT", bearish
    reasons = [f"Bullish points: {bullish:.0f}/100", f"Bearish points: {bearish:.0f}/100"]
    if score < settings.MINIMUM_SIGNAL_SCORE:
        direction = "WAIT"
        reasons.append(f"Best side score is below the {settings.MINIMUM_SIGNAL_SCORE:.0f}-point threshold.")
    if bullish > 0 and bearish > 0:
        reasons.append("Conflicting evidence exists; opposing points are shown separately.")
    return {
        "direction": direction,
        "score": float(score),
        "bullish_points": bullish,
        "bearish_points": bearish,
        "reasons": reasons,
        "score_type": "Rule-based confluence points; not a probability or proven edge.",
    }
