"""Pure helpers for the optional MetaTrader 5 bridge.

The MetaTrader5 package is imported only by the Windows runtime worker. No
credentials are persisted by this module.
"""
from __future__ import annotations
from datetime import datetime, timezone

TIMEFRAME_NAMES = {
    "1m": "TIMEFRAME_M1", "5m": "TIMEFRAME_M5", "15m": "TIMEFRAME_M15",
    "30m": "TIMEFRAME_M30", "1h": "TIMEFRAME_H1", "4h": "TIMEFRAME_H4",
    "1d": "TIMEFRAME_D1",
}

def timeframe_constant(mt5, timeframe: str):
    name = TIMEFRAME_NAMES.get(str(timeframe).lower())
    if not name or not hasattr(mt5, name):
        raise ValueError(f"Unsupported MT5 timeframe: {timeframe}")
    return getattr(mt5, name)

def normalize_tick(symbol: str, tick) -> dict:
    if tick is None:
        raise ValueError(f"No MT5 tick is available for {symbol}.")
    bid, ask = float(tick.bid), float(tick.ask)
    if bid <= 0 or ask <= 0 or ask < bid:
        raise ValueError(f"MT5 returned an invalid bid/ask for {symbol}.")
    stamp_ms = int(getattr(tick, "time_msc", 0) or 0)
    stamp = datetime.fromtimestamp(stamp_ms / 1000 if stamp_ms else float(tick.time),
                                   tz=timezone.utc).isoformat()
    return {"symbol": symbol, "bid": bid, "ask": ask, "mid": (bid + ask) / 2,
            "spread": ask - bid, "time": stamp, "time_msc": stamp_ms}

def normalize_rates(rates) -> list[dict]:
    if rates is None:
        return []
    output = []
    for row in rates:
        stamp = int(row["time"])
        output.append({
            "time": datetime.fromtimestamp(stamp, tz=timezone.utc).isoformat(),
            "time_epoch": stamp,
            "open": float(row["open"]), "high": float(row["high"]),
            "low": float(row["low"]), "close": float(row["close"]),
            "volume": float(row["tick_volume"]),
        })
    return output

def normalize_account(info, positions=()) -> dict:
    if info is None:
        raise ValueError("MT5 did not return account information.")
    trade_mode = int(getattr(info, "trade_mode", -1))
    mode = {0: "DEMO", 1: "CONTEST / PROP", 2: "LIVE"}.get(trade_mode, "CONNECTED")
    return {
        "login": int(info.login), "server": str(info.server), "company": str(info.company),
        "name": str(getattr(info, "name", "")), "currency": str(info.currency),
        "trade_mode": trade_mode, "mode": mode,
        "balance": float(info.balance), "equity": float(info.equity),
        "profit": float(info.profit), "margin": float(info.margin),
        "free_margin": float(info.margin_free), "leverage": int(info.leverage),
        "positions": list(positions),
    }

def normalize_position(position) -> dict:
    return {
        "ticket": int(position.ticket), "symbol": str(position.symbol),
        "side": "BUY" if int(position.type) == 0 else "SELL",
        "volume": float(position.volume), "entry": float(position.price_open),
        "mark": float(position.price_current), "stop": float(position.sl),
        "target": float(position.tp), "profit": float(position.profit),
        "swap": float(position.swap),
    }
