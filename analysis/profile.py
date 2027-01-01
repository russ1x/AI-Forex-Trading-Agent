"""Approximate candle-volume profile, not exchange tick/footprint data."""
import numpy as np
import pandas as pd

def calculate_volume_profile(frame: pd.DataFrame, bins: int = 24) -> dict:
    data = frame.tail(300)
    volume = data["Volume"].fillna(0).to_numpy(dtype=float)
    if len(data) == 0 or volume.sum() <= 0:
        return {"available": False, "reason": "No usable candle volume."}
    typical = ((data["High"] + data["Low"] + data["Close"]) / 3).to_numpy(dtype=float)
    low, high = float(typical.min()), float(typical.max())
    if high <= low:
        return {"available": False, "reason": "Price range is too narrow."}
    hist, edges = np.histogram(typical, bins=bins, range=(low, high), weights=volume)
    centers = (edges[:-1] + edges[1:]) / 2
    poc_index = int(hist.argmax())
    target = hist.sum() * 0.70
    selected = {poc_index}
    accumulated = float(hist[poc_index])
    left, right = poc_index - 1, poc_index + 1
    while accumulated < target and (left >= 0 or right < len(hist)):
        left_vol = hist[left] if left >= 0 else -1
        right_vol = hist[right] if right < len(hist) else -1
        if right_vol > left_vol:
            selected.add(right); accumulated += float(right_vol); right += 1
        else:
            selected.add(left); accumulated += float(left_vol); left -= 1
    return {
        "available": True,
        "poc": float(centers[poc_index]),
        "vah": float(edges[max(selected) + 1]),
        "val": float(edges[min(selected)]),
        "method": "Approximate typical-price allocation from candle volume",
    }
