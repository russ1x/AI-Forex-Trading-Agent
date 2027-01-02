"""Transparent weighted confluence score. Points are not probabilities."""
from config import settings

WEIGHTS = {
    "market_structure": 23, "ema_alignment": 23, "liquidity_sweep": 18,
    "rsi_context": 12, "volume_profile": 14, "order_flow": 10,
}

def score_setup(analysis: dict) -> dict:
    bullish = bearish = 0.0
    reasons = []
    structure = analysis["structure"]["trend"]
    ema = analysis["ema_trend"]
    sweep = analysis["ict"]["liquidity_sweep"]
    rsi = analysis["rsi"]
    profile = analysis["profile"]
    flow = analysis.get("order_flow", {})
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
    if flow.get("available"):
        imbalance = float(flow.get("imbalance") or 0)
        if imbalance >= 0.10:
            bullish += WEIGHTS["order_flow"]
            reasons.append(f"Classified trade flow supports buyers (imbalance {imbalance:+.2f}).")
        elif imbalance <= -0.10:
            bearish += WEIGHTS["order_flow"]
            reasons.append(f"Classified trade flow supports sellers (imbalance {imbalance:+.2f}).")
        else:
            reasons.append("Classified trade flow is relatively balanced.")
    else:
        reasons.append("Order flow unavailable; no delta points awarded.")
    if bullish == bearish:
        direction, score = "WAIT", max(bullish, bearish)
    elif bullish > bearish:
        direction, score = "LONG", bullish
    else:
        direction, score = "SHORT", bearish
    reasons.extend([f"Bullish points: {bullish:.0f}/100", f"Bearish points: {bearish:.0f}/100"])
    if score < settings.MINIMUM_SIGNAL_SCORE:
        direction = "WAIT"
        reasons.append(f"Best side score is below the {settings.MINIMUM_SIGNAL_SCORE:.0f}-point threshold.")
    if bullish > 0 and bearish > 0:
        reasons.append("Conflicting evidence exists; opposing points are shown separately.")
    return {
        "direction": direction, "score": float(score),
        "bullish_points": bullish, "bearish_points": bearish,
        "reasons": reasons,
        "score_type": "Rule-based confluence points; not a probability or proven edge.",
        "order_flow_used": bool(flow.get("available") and abs(float(flow.get("imbalance") or 0)) >= 0.10),
    }
