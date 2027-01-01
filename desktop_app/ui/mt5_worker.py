"""Dedicated background thread for MT5 connection, quotes and account snapshots."""
from __future__ import annotations
import time
from PySide6.QtCore import QThread, Signal
from desktop_app.core.mt5_bridge import normalize_tick, normalize_rates, normalize_account, normalize_position, timeframe_constant

class MT5StreamWorker(QThread):
    connected = Signal(object)
    quotes = Signal(object)
    bars = Signal(object)
    account = Signal(object)
    failed = Signal(str)
    disconnected = Signal()

    def __init__(self, credentials, symbol_map, timeframe="15m", parent=None):
        super().__init__(parent)
        self.credentials = dict(credentials)
        self.symbol_map = {str(k):str(v).strip() for k,v in dict(symbol_map).items() if str(v).strip()}
        self.timeframe = timeframe
        self.timeframes = list(dict.fromkeys([timeframe,"1h","4h"]))
        self._mt5 = None

    def run(self):
        mt5 = None
        try:
            try:
                import MetaTrader5 as mt5
            except ImportError as exc:
                raise RuntimeError(
                    "MetaTrader 5 bridge is not installed. Install the Windows MT5 package "
                    "and use a 64-bit MetaTrader 5 terminal."
                ) from exc
            self._mt5 = mt5
            path = self.credentials.get("path", "").strip()
            kwargs = {
                "login": int(self.credentials["login"]),
                "password": self.credentials["password"],
                "server": self.credentials["server"].strip(),
                "timeout": 30000,
            }
            ok = mt5.initialize(path, **kwargs) if path else mt5.initialize(**kwargs)
            if not ok:
                raise RuntimeError(f"MT5 initialization failed: {mt5.last_error()}")
            info = mt5.account_info()
            if info is None:
                raise RuntimeError(f"MT5 account information unavailable: {mt5.last_error()}")
            for broker_symbol in self.symbol_map.values():
                mt5.symbol_select(broker_symbol, True)
            self.connected.emit({
                "login": int(info.login), "server": str(info.server),
                "company": str(info.company), "name": str(getattr(info, "name", "")),
                "mode": {0: "DEMO", 1: "CONTEST / PROP", 2: "LIVE"}.get(int(info.trade_mode), "CONNECTED"),
                "currency": str(info.currency),
            })
            timeframe = timeframe_constant(mt5, self.timeframe)
            last_bars = 0.0
            last_account = 0.0
            while not self.isInterruptionRequested():
                now = time.monotonic()
                quote_batch = {}
                for symbol,broker_symbol in self.symbol_map.items():
                    try:
                        tick = mt5.symbol_info_tick(broker_symbol)
                        if tick is not None:
                            quote_batch[symbol] = normalize_tick(symbol, tick)
                    except Exception:
                        continue
                if quote_batch:
                    self.quotes.emit(quote_batch)
                if now - last_bars >= 4.0:
                    for symbol,broker_symbol in self.symbol_map.items():
                        for tf_name in self.timeframes:
                            try:
                                tf_constant=timeframe_constant(mt5,tf_name)
                                rates = mt5.copy_rates_from_pos(broker_symbol, tf_constant, 0, 220)
                                normalized = normalize_rates(rates)
                                if normalized:
                                    self.bars.emit({"symbol": symbol, "broker_symbol":broker_symbol, "timeframe": tf_name,
                                                    "bars": normalized, "received_at": time.time()})
                            except Exception:
                                continue
                    last_bars = now
                if now - last_account >= 2.0:
                    try:
                        info = mt5.account_info()
                        raw_positions = mt5.positions_get()
                        positions = [normalize_position(p) for p in (raw_positions or ())]
                        self.account.emit(normalize_account(info, positions))
                    except Exception as exc:
                        self.failed.emit(f"MT5 account refresh: {exc}")
                    last_account = now
                self.msleep(350)
        except Exception as exc:
            self.failed.emit(str(exc))
        finally:
            if mt5 is not None:
                try:
                    mt5.shutdown()
                except Exception:
                    pass
            self.disconnected.emit()

    def stop(self):
        self.requestInterruption()
        if self.isRunning():
            self.wait(5000)
