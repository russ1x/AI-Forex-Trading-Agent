"""Order-flow helpers. Never infer aggressor delta from ordinary candle volume."""
from __future__ import annotations
from math import isfinite

def order_flow_status() -> dict:
    return {
        "available": False, "buy_volume": None, "sell_volume": None,
        "delta": None, "imbalance": None, "classified_ticks": 0,
        "reason": "No classified exchange/broker trade-tick feed is connected.",
    }

def _field(row, name, default=0):
    try: return row[name]
    except (KeyError, IndexError, TypeError, ValueError): return getattr(row, name, default)

def summarize_mt5_ticks(ticks, buy_flag: int = 32, sell_flag: int = 64) -> dict:
    """Summarize MT5 records with explicit BUY/SELL trade flags only."""
    buy_volume = sell_volume = 0.0
    buy_count = sell_count = unknown_count = 0
    iterable = () if ticks is None else ticks
    for tick in iterable:
        try:
            flags = int(_field(tick, "flags", 0))
            real_volume = float(_field(tick, "volume_real", 0) or 0)
            volume = real_volume if real_volume > 0 else float(_field(tick, "volume", 0) or 0)
        except (TypeError, ValueError, OverflowError):
            unknown_count += 1
            continue
        if not isfinite(volume) or volume <= 0:
            unknown_count += 1
            continue
        is_buy, is_sell = bool(flags & int(buy_flag)), bool(flags & int(sell_flag))
        if is_buy and not is_sell: buy_volume += volume; buy_count += 1
        elif is_sell and not is_buy: sell_volume += volume; sell_count += 1
        else: unknown_count += 1
    total = buy_volume + sell_volume
    base = {
        "buy_ticks": buy_count, "sell_ticks": sell_count, "unknown_ticks": unknown_count,
        "classified_ticks": buy_count + sell_count,
        "method": "MT5 MqlTick BUY/SELL flags; rolling sample",
    }
    if total <= 0:
        return {**base, "available": False, "buy_volume": None, "sell_volume": None,
                "delta": None, "imbalance": None,
                "reason": "MT5 did not expose usable classified buy/sell trade volume for this symbol."}
    delta = buy_volume - sell_volume
    return {**base, "available": True, "buy_volume": buy_volume, "sell_volume": sell_volume,
            "delta": delta, "imbalance": delta / total,
            "reason": "Classified trade ticks only; rolling sample, not full-session CVD."}
