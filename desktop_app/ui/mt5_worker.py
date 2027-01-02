"""Dedicated background thread for MT5 quotes, candles and classified trade flow."""
from __future__ import annotations
import time
from datetime import datetime, timezone, timedelta
from PySide6.QtCore import QThread, Signal
from analysis.order_flow import summarize_mt5_ticks
from desktop_app.core.mt5_bridge import normalize_tick, normalize_rates, normalize_account, normalize_position, timeframe_constant

class MT5StreamWorker(QThread):
    connected = Signal(object)
    quotes = Signal(object)
    bars = Signal(object)
    order_flow = Signal(object)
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
                raise RuntimeError("MetaTrader 5 bridge is not installed. Install the Windows MT5 package and use a 64-bit terminal.") from exc
            self._mt5 = mt5
            path = self.credentials.get("path", "").strip()
            kwargs = {"login":int(self.credentials["login"]), "password":self.credentials["password"],
                      "server":self.credentials["server"].strip(), "timeout":30000}
            ok = mt5.initialize(path, **kwargs) if path else mt5.initialize(**kwargs)
            if not ok: raise RuntimeError(f"MT5 initialization failed: {mt5.last_error()}")
            info = mt5.account_info()
            if info is None: raise RuntimeError(f"MT5 account information unavailable: {mt5.last_error()}")
            for broker_symbol in self.symbol_map.values(): mt5.symbol_select(broker_symbol, True)
            self.connected.emit({
                "login":int(info.login),"server":str(info.server),"company":str(info.company),
                "name":str(getattr(info,"name","")),
                "mode":{0:"DEMO",1:"CONTEST / PROP",2:"LIVE"}.get(int(info.trade_mode),"CONNECTED"),
                "currency":str(info.currency),
            })
            last_bars = last_account = last_flow = 0.0
            flow_history = {symbol:[] for symbol in self.symbol_map}
            flow_seen = {symbol:set() for symbol in self.symbol_map}
            while not self.isInterruptionRequested():
                now = time.monotonic()
                quote_batch = {}
                for symbol,broker_symbol in self.symbol_map.items():
                    try:
                        tick = mt5.symbol_info_tick(broker_symbol)
                        if tick is not None: quote_batch[symbol] = normalize_tick(symbol,tick)
                    except Exception: continue
                if quote_batch: self.quotes.emit(quote_batch)
                if now-last_bars >= 4.0:
                    for symbol,broker_symbol in self.symbol_map.items():
                        for tf_name in self.timeframes:
                            try:
                                rates = mt5.copy_rates_from_pos(broker_symbol,timeframe_constant(mt5,tf_name),0,220)
                                normalized = normalize_rates(rates)
                                if normalized:
                                    self.bars.emit({"symbol":symbol,"broker_symbol":broker_symbol,
                                        "timeframe":tf_name,"bars":normalized,"received_at":time.time()})
                            except Exception: continue
                    last_bars = now
                if now-last_flow >= 2.0:
                    flow_batch = {}
                    buy_flag = int(getattr(mt5,"TICK_FLAG_BUY",32))
                    sell_flag = int(getattr(mt5,"TICK_FLAG_SELL",64))
                    for symbol,broker_symbol in self.symbol_map.items():
                        try:
                            latest_ms = max((int(x["time_msc"]) for x in flow_history[symbol]),default=0)
                            start = (datetime.fromtimestamp(max(0,latest_ms-1)/1000,tz=timezone.utc)
                                     if latest_ms else datetime.now(timezone.utc)-timedelta(seconds=60))
                            raw = mt5.copy_ticks_from(broker_symbol,start,200,mt5.COPY_TICKS_ALL)
                            history, seen = flow_history[symbol], flow_seen[symbol]
                            for row in (() if raw is None else raw):
                                try:
                                    key=(int(row["time_msc"]),int(row["flags"]),float(row["last"]),
                                         float(row["bid"]),float(row["ask"]),float(row["volume_real"]))
                                except (KeyError,TypeError,ValueError):
                                    continue
                                if key in seen: continue
                                history.append(row); seen.add(key)
                            if len(history)>500:
                                history[:] = history[-500:]
                                seen.clear()
                                for row in history:
                                    seen.add((int(row["time_msc"]),int(row["flags"]),float(row["last"]),
                                              float(row["bid"]),float(row["ask"]),float(row["volume_real"])))
                            flow_batch[symbol]=summarize_mt5_ticks(history,buy_flag,sell_flag)
                        except Exception as exc:
                            flow_batch[symbol]={"available":False,"buy_volume":None,"sell_volume":None,
                                "delta":None,"imbalance":None,"classified_ticks":0,
                                "reason":f"MT5 tick-flow data unavailable: {exc}"}
                    if flow_batch: self.order_flow.emit(flow_batch)
                    last_flow = now
                if now-last_account >= 2.0:
                    try:
                        info=mt5.account_info(); raw_positions=mt5.positions_get()
                        positions=[normalize_position(p) for p in (raw_positions or ())]
                        self.account.emit(normalize_account(info,positions))
                    except Exception as exc: self.failed.emit(f"MT5 account refresh: {exc}")
                    last_account = now
                self.msleep(350)
        except Exception as exc:
            self.failed.emit(str(exc))
        finally:
            if mt5 is not None:
                try: mt5.shutdown()
                except Exception: pass
            self.disconnected.emit()

    def stop(self):
        self.requestInterruption()
        if self.isRunning(): self.wait(5000)
