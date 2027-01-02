"""Main PySide6 workstation. Execution is paper-only."""
from __future__ import annotations
from datetime import date,datetime
from zoneinfo import ZoneInfo
import csv
import sys
import math
from PySide6.QtCore import Qt,QThread,Signal,QEasingCurve,QPropertyAnimation,QAbstractAnimation
from PySide6.QtGui import QColor,QFont
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QFrame,QLabel,QPushButton,QVBoxLayout,QHBoxLayout,
 QStackedWidget,QComboBox,QDoubleSpinBox,QSpinBox,QLineEdit,QTableWidget,QTableWidgetItem,QMessageBox,QDialog,QDialogButtonBox,
 QHeaderView,QFormLayout,QListWidget,QListWidgetItem,QAbstractItemView,QProgressBar,QFileDialog,QScrollArea,QGraphicsOpacityEffect)
from desktop_app.core.market_data import fetch_market_data,fetch_frame
from desktop_app.core.risk import RiskProfile,evaluate_account,position_size
from desktop_app.core.storage import Store
from desktop_app.core.market_universe import MARKET_GROUPS, MARKET_LABELS, symbols_for_group, market_group, rank_opportunities
from desktop_app.ui.chart import CandleChart,EquityCurve
from desktop_app.ui.mt5_worker import MT5StreamWorker

STYLE = """
QWidget{
 background:#09111d;color:#e8eef7;
 font-family:'Segoe UI Variable','Inter','Segoe UI';font-size:12px;
 selection-background-color:#285b91;selection-color:#ffffff;
}
QMainWindow{background:#080e18}
QFrame#Sidebar{
 background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #101b2b,stop:1 #0a1320);
 border-right:1px solid #203047;
}
QLabel#Brand{color:#f5f8fd;font-size:19px;font-weight:850;letter-spacing:1px}
QLabel#Muted{color:#8294ab}
QLabel#PageTitle{color:#f4f7fc;font-size:25px;font-weight:800}
QLabel#MetricValue{color:#f5f8fd;font-size:23px;font-weight:800}
QLabel#MetricTitle{color:#8fa1b8;font-size:10px;font-weight:800;letter-spacing:1.2px}
QFrame#Panel{
 background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #121e2e,stop:1 #0f1927);
 border:1px solid #26384d;border-radius:14px;
}
QFrame#MetricCard{
 background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #17273a,stop:1 #101d2c);
 border:1px solid #2a405a;border-radius:13px;
}
QFrame#MetricCard:hover{border:1px solid #4772a2;background:#1a2d43}
QFrame#Topbar{
 background:#101b2a;border:1px solid #26384d;border-radius:13px;
}
QPushButton{
 background:#19283a;border:1px solid #31465f;border-radius:9px;
 padding:9px 14px;color:#e2ebf6;font-weight:700;
}
QPushButton:hover{background:#223750;border-color:#52779e}
QPushButton:pressed{background:#142235}
QPushButton:disabled{color:#596b82;background:#121c29;border-color:#202e40}
QPushButton#Primary{
 background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #3685f6,stop:1 #2865d6);
 border:1px solid #438dfb;color:white;font-weight:800;
}
QPushButton#Primary:hover{
 background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #4c98ff,stop:1 #3477eb);
 border-color:#75b1ff;
}
QPushButton#Nav{
 text-align:left;background:transparent;border:1px solid transparent;
 border-left:3px solid transparent;border-radius:9px;padding:12px 12px;
 color:#91a4bc;font-weight:700;
}
QPushButton#Nav:hover{background:#17273a;color:#f0f5fc;border-color:#253b55}
QPushButton#Nav:checked{
 background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #1b3551,stop:1 #14263b);
 color:#ffffff;border:1px solid #294768;border-left:3px solid #63a4ff;
}
QLineEdit,QComboBox,QDoubleSpinBox,QSpinBox,QListWidget{
 background:#0c1623;border:1px solid #2a3d53;border-radius:8px;
 padding:8px 10px;color:#e6eef8;selection-background-color:#286ed1;
}
QLineEdit:focus,QComboBox:focus,QDoubleSpinBox:focus,QSpinBox:focus{
 border:1px solid #5a9af2;background:#0f1c2c;
}
QComboBox QAbstractItemView{
 background:#111e2e;color:#e6eef8;selection-background-color:#286ed1;
 border:1px solid #304760;
}
QTableWidget{
 background:#0c1622;alternate-background-color:#101d2b;
 border:1px solid #26394f;gridline-color:transparent;
 border-radius:10px;color:#dce6f2;
}
QTableWidget::item{padding:8px;border-bottom:1px solid #1d2d40}
QTableWidget::item:selected{background:#1c3b5d;color:#ffffff}
QHeaderView::section{
 background:#162539;color:#9db0c8;padding:11px 9px;border:0;
 border-bottom:1px solid #31465e;font-size:10px;font-weight:800;
}
QProgressBar{background:#0b1521;border:1px solid #23364c;border-radius:6px;height:10px;text-align:center;color:transparent}
QProgressBar::chunk{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #338af5,stop:1 #31c7b0);border-radius:5px}
QScrollArea{border:0;background:transparent}
QScrollBar:vertical{background:#0a1320;width:9px;margin:2px 0}
QScrollBar::handle:vertical{background:#314963;min-height:28px;border-radius:4px}
QScrollBar::handle:vertical:hover{background:#4c6c8e}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0}
QScrollBar:horizontal{background:#0a1320;height:9px;margin:0 2px}
QScrollBar::handle:horizontal{background:#314963;min-width:28px;border-radius:4px}
QScrollBar::add-line:horizontal,QScrollBar::sub-line:horizontal{width:0}
QToolTip{background:#1a2a3c;color:#f1f6fc;border:1px solid #3c5878;padding:6px;border-radius:5px}
"""

DEFAULT_WATCHLIST=["EURUSD=X","GBPUSD=X","JPY=X","AUDUSD=X","NZDUSD=X","CAD=X","CHF=X","GC=F","SI=F","CL=F","BZ=F","NG=F","ES=F","NQ=F","YM=F","RTY=F","BTC-USD","ETH-USD","SOL-USD"]
DEFAULT_MT5_SYMBOLS={"EURUSD=X":"EURUSD","GBPUSD=X":"GBPUSD","JPY=X":"USDJPY",
    "XAUUSD":"XAUUSD","XAGUSD":"XAGUSD","USOIL":"USOIL","UKOIL":"UKOIL",
    "NAS100":"NAS100","US500":"US500","US30":"US30","BTC-USD":"BTCUSD","ETH-USD":"ETHUSD","SOL-USD":"SOLUSD"}
LABELS={"EURUSD=X":"EUR/USD","GBPUSD=X":"GBP/USD","JPY=X":"USD/JPY","GC=F":"Gold Futures","CL=F":"Crude Oil",
"ES=F":"S&P 500 Futures","NQ=F":"Nasdaq Futures","YM=F":"Dow Futures","BTC-USD":"Bitcoin","ETH-USD":"Ethereum","SOL-USD":"Solana"}
LABELS.update(MARKET_LABELS)

class MarketWorker(QThread):
    completed=Signal(object,object)
    def __init__(self,symbol,timeframe,market_payload=None):
        super().__init__(); self.symbol=symbol; self.timeframe=timeframe; self.market_payload=market_payload
    def run(self):
        try:
            from analysis.engine import analyze_market
            from strategies.confluence import score_setup
            from news.provider import NewsProvider
            from news.filter import news_allows_trade
            from config import settings
            snap=self.market_payload if self.market_payload is not None else fetch_market_data(self.symbol,self.timeframe)
            analysis=analyze_market(snap["frame"])
            if snap.get("order_flow") is not None: analysis["order_flow"]=snap["order_flow"]
            setup=score_setup(analysis)
            bias=setup["direction"]; action=bias; reasons=list(setup["reasons"]); mtf="Not required"
            if bias in {"LONG","SHORT"} and settings.REQUIRE_MULTI_TIMEFRAME_CONFIRMATION:
                try:
                    if self.market_payload is not None:
                        higher=self.market_payload.get("mtf",{})
                        one_frame=higher.get(settings.CONFIRMATION_TIMEFRAME)
                        four_frame=higher.get(settings.TREND_TIMEFRAME)
                        if one_frame is None or four_frame is None:
                            raise RuntimeError("MT5 higher-timeframe candles are not ready; signal held at WAIT.")
                        one=analyze_market(one_frame); four=analyze_market(four_frame)
                    else:
                        one=analyze_market(fetch_frame(self.symbol,settings.CONFIRMATION_TIMEFRAME))
                        four=analyze_market(fetch_frame(self.symbol,settings.TREND_TIMEFRAME))
                    expected="BULLISH" if bias=="LONG" else "BEARISH"
                    mtf=f"1h {one['ema_trend']} · 4h {four['ema_trend']}"
                    if one["ema_trend"]!=expected or four["ema_trend"]!=expected:
                        action="WAIT"; reasons.append("Higher-timeframe EMA alignment does not confirm the setup.")
                except Exception as exc:
                    action="WAIT"; mtf="Unavailable"; reasons.append(f"Higher-timeframe data unavailable: {exc}")
            status=NewsProvider().get_status(self.symbol); news_ok,news_reason=news_allows_trade(status)
            if not news_ok: action="WAIT"; reasons.append(news_reason)
            self.completed.emit({"symbol":self.symbol,"timeframe":self.timeframe,"bars":snap["bars"],
                "timestamp":snap["timestamp"],"frame":snap["frame"],"analysis":analysis,"setup":setup,
                "bias":bias,"action":action,"reasons":reasons,"mtf":mtf,"news":status.message,
                "order_flow":analysis.get("order_flow",{})},None)
        except Exception as exc:self.completed.emit(None,str(exc))

class WatchlistScanWorker(QThread):
    progress=Signal(int,int,str)
    completed=Signal(object)
    def __init__(self,symbols,timeframe="15m",market_payloads=None,order_flow=None):
        super().__init__(); self.symbols=list(symbols); self.timeframe=timeframe
        self.market_payloads=dict(market_payloads or {}); self.order_flow=dict(order_flow or {})

    def scan_one(self,symbol):
        from analysis.engine import analyze_market
        from strategies.confluence import score_setup
        from news.provider import NewsProvider
        from news.filter import news_allows_trade
        from config import settings
        try:
            from desktop_app.core.market_universe import MT5_ONLY_SYMBOLS
            if symbol in MT5_ONLY_SYMBOLS and symbol not in self.market_payloads:
                return {"symbol":symbol,"error":"Broker-specific CFD symbol. Select MT5 · live and map the exact symbol from your broker."}
            snap=self.market_payloads.get(symbol) or fetch_market_data(symbol,self.timeframe)
            analysis=analyze_market(snap["frame"])
            flow=snap.get("order_flow") or self.order_flow.get(symbol)
            if flow is not None: analysis["order_flow"]=flow
            setup=score_setup(analysis)
            bias=setup["direction"]; action=bias; reasons=list(setup["reasons"]); mtf="Not required"
            if bias in {"LONG","SHORT"} and settings.REQUIRE_MULTI_TIMEFRAME_CONFIRMATION:
                try:
                    if symbol in self.market_payloads:
                        higher=snap.get("mtf",{})
                        one_frame=higher.get(settings.CONFIRMATION_TIMEFRAME)
                        four_frame=higher.get(settings.TREND_TIMEFRAME)
                        if one_frame is None or four_frame is None:
                            raise RuntimeError("MT5 higher-timeframe candles are not ready; signal held at WAIT.")
                        one=analyze_market(one_frame); four=analyze_market(four_frame)
                    else:
                        one=analyze_market(fetch_frame(symbol,settings.CONFIRMATION_TIMEFRAME))
                        four=analyze_market(fetch_frame(symbol,settings.TREND_TIMEFRAME))
                    expected="BULLISH" if bias=="LONG" else "BEARISH"
                    mtf=f"1h {one['ema_trend']} · 4h {four['ema_trend']}"
                    if one["ema_trend"]!=expected or four["ema_trend"]!=expected:
                        action="WAIT"; reasons.append("Higher-timeframe EMA alignment does not confirm.")
                except Exception as exc:
                    action="WAIT"; mtf="Unavailable"; reasons.append(f"Higher-timeframe data unavailable: {exc}")
            news=NewsProvider().get_status(symbol)
            news_ok,news_reason=news_allows_trade(news)
            if not news_ok:
                action="WAIT"; reasons.append(news_reason)
            return {"symbol":symbol,"price":analysis["price"],"rsi":analysis["rsi"],
                "score":setup["score"],"bias":bias,"action":action,"timestamp":snap["timestamp"],
                "mtf":mtf,"news":news.message,"reason":"\n".join(reasons),
                "order_flow":analysis.get("order_flow",{}),"error":None}
        except Exception as exc:
            return {"symbol":symbol,"error":str(exc)}

    def run(self):
        from concurrent.futures import ThreadPoolExecutor,as_completed
        results={}; total=len(self.symbols)
        with ThreadPoolExecutor(max_workers=min(5,max(1,total))) as pool:
            futures={pool.submit(self.scan_one,symbol):symbol for symbol in self.symbols}
            completed=0
            for future in as_completed(futures):
                symbol=futures[future]; results[symbol]=future.result(); completed+=1
                self.progress.emit(completed,total,symbol)
        self.completed.emit([results[s] for s in self.symbols if s in results])

class BacktestWorker(QThread):
    completed=Signal(object,object)
    def __init__(self,config):
        super().__init__(); self.config=config
    def run(self):
        try:
            from desktop_app.core.backtest import ema_crossover_signals,chronological_split
            from backtesting.engine import run_signal_backtest
            c=self.config
            frame=fetch_frame(c["symbol"],c["timeframe"])
            minimum=max(int((c["slow"]+1)/0.70)+1,30)
            if len(frame)<minimum:
                raise ValueError(
                    f"Only {len(frame)} candles were returned. At least {minimum} are required "
                    "for the selected slow EMA and a meaningful 70/30 hold-out test."
                )
            signals=ema_crossover_signals(frame,c["fast"],c["slow"])
            train_frame,train_signals,validation_frame,validation_signals,split=chronological_split(
                frame,signals,0.70,minimum_train_bars=c["slow"]+1,minimum_validation_bars=3)
            args=dict(starting_cash=c["cash"],fee_bps=c["fee"],
                slippage_bps=c["slippage"],spread_bps=c["spread"],exposure_fraction=c["exposure"],
                stop_loss_pct=c["stop"]/100 if c["stop"]>0 else None,
                take_profit_pct=c["target"]/100 if c["target"]>0 else None)
            result=run_signal_backtest(frame,signals,**args)
            in_sample=run_signal_backtest(train_frame,train_signals,**args)
            # chronological_split keeps the last training candle as signal context.
            validation=run_signal_backtest(validation_frame,validation_signals,**args)
            def compact(item):
                return {key:item[key] for key in (
                    "starting_cash","ending_equity","total_return_pct","max_drawdown_pct",
                    "trades_count","winning_trades","losing_trades","win_rate_pct",
                    "profit_factor","total_fees","average_trade_pnl","max_drawdown_cash"
                )}
            result["in_sample"]=compact(in_sample)
            result["validation"]=compact(validation)
            result["training_start"]=str(train_frame.index[0])
            result["training_end"]=str(train_frame.index[-1])
            result["validation_start"]=str(frame.index[split])
            result["total_bars"]=len(frame)
            result["split_index"]=split
            result["equity_curve"]=result["equity_curve"].tolist()
            result["trades"]=result["trades"][-100:]
            self.completed.emit(result,None)
        except Exception as exc:
            self.completed.emit(None,str(exc))

class PositionRefreshWorker(QThread):
    progress=Signal(int,int,str)
    completed=Signal(object)
    def __init__(self,symbols):
        super().__init__(); self.symbols=list(symbols)
    def run(self):
        results=[]; total=len(self.symbols)
        for index,symbol in enumerate(self.symbols,1):
            try:
                snap=fetch_market_data(symbol,"15m")
                results.append({"symbol":symbol,"bars":snap["bars"],"timestamp":snap["timestamp"],"error":None})
            except Exception as exc:
                results.append({"symbol":symbol,"error":str(exc)})
            self.progress.emit(index,total,symbol)
        self.completed.emit(results)


class MetricCard(QFrame):
    def __init__(self,title):
        super().__init__(); self.setObjectName("MetricCard"); self.setMinimumHeight(94)
        v=QVBoxLayout(self); v.setContentsMargins(14,10,14,10); v.setSpacing(4)
        self.t=QLabel(title.upper()); self.t.setObjectName("MetricTitle"); v.addWidget(self.t)
        self.val=QLabel("—"); self.val.setObjectName("MetricValue"); v.addWidget(self.val)
        self.note=QLabel(""); self.note.setObjectName("Muted"); v.addWidget(self.note)
    def set_value(self,value,note="",color=None):
        self.val.setText(str(value)); self.note.setText(str(note))
        self.val.setStyleSheet(f"color:{color};" if color else "")

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("AI Trading Terminal"); self.resize(1440,900); self.setMinimumSize(1080,680)
        self.store=Store(); self.profile=self.load_profile()
        self.watchlist=self.store.get_setting("watchlist",DEFAULT_WATCHLIST)
        if not isinstance(self.watchlist,list): self.watchlist=list(DEFAULT_WATCHLIST)
        self.snapshot=None; self.analysis=None; self.setup=None; self.worker=None; self.bt_worker=None; self.scan_worker=None; self.position_worker=None
        self.mt5_worker=None; self.mt5_account=None; self.mt5_quotes={}; self.mt5_market_data={}; self.mt5_order_flow={}
        self.mt5_credentials=None; self.mt5_symbol_map={}
        self.initialize_day(); self.build_ui(); self.refresh_all(); self.refresh_challenge()

    def load_profile(self):
        try:
            p=RiskProfile(**self.store.get_setting("risk_profile",{})); p.validate(); return p
        except Exception:return RiskProfile()

    def initialize_day(self):
        metrics=self.store.account_metrics(self.profile.starting_balance)
        equity=float(metrics.get("equity",self.profile.starting_balance))
        if not math.isfinite(equity) or equity<0:
            equity=float(self.profile.starting_balance)
        today=datetime.now(ZoneInfo(self.profile.reset_timezone)).date().isoformat()
        if self.store.get_setting("risk_day")!=today:
            self.day_start=equity
            self.store.set_setting("risk_day",today)
        else:
            saved_day_start=self.store.get_setting("day_start_equity",equity)
            try: saved_day_start=float(saved_day_start)
            except (TypeError,ValueError): saved_day_start=float("nan")
            self.day_start=saved_day_start if math.isfinite(saved_day_start) and saved_day_start>=0 else equity
        self.store.set_setting("day_start_equity",self.day_start)
        saved_peak=self.store.get_setting("peak_equity",self.profile.starting_balance)
        try: saved_peak=float(saved_peak)
        except (TypeError,ValueError): saved_peak=float("nan")
        if not math.isfinite(saved_peak) or saved_peak<0:
            saved_peak=float(self.profile.starting_balance)
        self.peak=max(saved_peak,equity)
        self.store.set_setting("peak_equity",self.peak)

    def account(self):
        m=self.store.account_metrics(self.profile.starting_balance)
        if m["equity"]>self.peak:self.peak=m["equity"]; self.store.set_setting("peak_equity",self.peak)
        return m

    def risk_state(self,m):
        days=self.store.trading_days(self.profile.reset_timezone)
        return evaluate_account(self.profile,m["balance"],m["equity"],self.day_start,self.peak,m["open_positions"],days)

    def panel(self,title,subtitle=None):
        f=QFrame(); f.setObjectName("Panel"); v=QVBoxLayout(f); v.setContentsMargins(15,13,15,13); v.setSpacing(9)
        h=QLabel(title); h.setStyleSheet("font-size:14px;font-weight:700;color:#f0f3fa"); v.addWidget(h)
        if subtitle:
            s=QLabel(subtitle); s.setObjectName("Muted"); s.setWordWrap(True); v.addWidget(s)
        return f,v

    def table(self,headers):
        t=QTableWidget(0,len(headers)); t.setHorizontalHeaderLabels(headers)
        t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        t.verticalHeader().setVisible(False); t.verticalHeader().setDefaultSectionSize(36)
        t.setAlternatingRowColors(True); t.setShowGrid(False); t.setWordWrap(False)
        t.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        t.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        return t

    def build_ui(self):
        root=QWidget(); outer=QHBoxLayout(root); outer.setContentsMargins(0,0,0,0); outer.setSpacing(0)
        side=QFrame(); side.setObjectName("Sidebar"); side.setFixedWidth(210); sv=QVBoxLayout(side); sv.setContentsMargins(15,23,15,15)
        brand=QLabel("◈  AI TRADING"); brand.setObjectName("Brand"); sv.addWidget(brand)
        tag=QLabel("RESEARCH  ·  RISK  ·  JOURNAL"); tag.setObjectName("Muted"); tag.setStyleSheet("font-size:9px;font-weight:800;letter-spacing:1px"); sv.addWidget(tag); sv.addSpacing(26)
        self.stack=QStackedWidget(); self.nav=[]
        for label,i in [("⌂   Dashboard",0),("◫   Markets",1),("▤   Positions",2),("◎   Prop challenge",3),("≡   Journal",4),("◴   Backtesting",5),("⚙   Connections",6)]:
            b=QPushButton(label); b.setObjectName("Nav"); b.setCheckable(True); b.clicked.connect(lambda checked=False,n=i:self.navigate(n))
            self.nav.append(b); sv.addWidget(b)
        sv.addStretch()
        safe=QLabel("● PAPER ENVIRONMENT"); safe.setStyleSheet("color:#65d7a9;font-size:11px;font-weight:700"); sv.addWidget(safe)
        foot=QLabel("No live broker connection\nNo live orders can be sent"); foot.setObjectName("Muted"); sv.addWidget(foot)
        outer.addWidget(side)
        content=QWidget(); cv=QVBoxLayout(content); cv.setContentsMargins(26,21,26,18); cv.setSpacing(15)
        topbar=QFrame(); topbar.setObjectName("Topbar")
        head=QHBoxLayout(topbar); head.setContentsMargins(16,10,16,10); head.setSpacing(14)
        self.page_title=QLabel("Overview"); self.page_title.setObjectName("PageTitle"); head.addWidget(self.page_title); head.addStretch()
        self.connection_badge=QLabel("●  PAPER · LOCAL"); self.connection_badge.setStyleSheet("color:#77dcb4;background:#10251f;padding:8px 12px;border-radius:8px;font-size:10px;font-weight:800"); head.addWidget(self.connection_badge)
        self.mt5_equity_label=QLabel(""); self.mt5_equity_label.setObjectName("Muted"); head.addWidget(self.mt5_equity_label)
        self.header_clock=QLabel("LIVE FEED OFF"); self.header_clock.setObjectName("Muted"); head.addWidget(self.header_clock); cv.addWidget(topbar)
        self.pages=[self.make_overview(),self.make_markets(),self.make_positions(),self.make_challenge(),self.make_journal(),self.make_backtesting(),self.make_settings()]
        self.page_containers=[]
        for page in self.pages:
            scroll=QScrollArea(); scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            scroll.setWidget(page)
            self.page_containers.append(scroll); self.stack.addWidget(scroll)
        cv.addWidget(self.stack,1)
        self.footer=QLabel("Ready · Market data is fetched only when requested."); self.footer.setObjectName("Muted"); cv.addWidget(self.footer)
        outer.addWidget(content,1); self.setCentralWidget(root); self.setStyleSheet(STYLE)
        self.page_animation=None; self.page_effect=None; self.page_animated_widget=None
        self.navigate(0)

    def make_overview(self):
        page=QWidget(); v=QVBoxLayout(page); v.setContentsMargins(0,0,0,0); v.setSpacing(12)
        row=QHBoxLayout(); self.cards=[]
        for name in ["Balance","Equity","Today's P/L","Floating P/L","Open positions"]:
            c=MetricCard(name); self.cards.append(c); row.addWidget(c)
        v.addLayout(row)
        bar=QHBoxLayout(); self.symbol=QComboBox(); self.symbol.addItems(self.watchlist); self.symbol.setMinimumWidth(150)
        self.tf=QComboBox(); self.tf.addItems(["15m","1h","4h","1d"])
        self.tf.currentTextChanged.connect(self.mt5_timeframe_changed)
        self.data_source=QComboBox(); self.data_source.addItems(["Yahoo · delayed","MT5 · live"]); self.data_source.setMinimumWidth(145)
        self.live_quote_label=QLabel("No live quote"); self.live_quote_label.setObjectName("Muted")
        self.fetch_button=QPushButton("↻  Analyse market"); self.fetch_button.setObjectName("Primary"); self.fetch_button.clicked.connect(self.fetch_selected)
        bar.addWidget(QLabel("Instrument")); bar.addWidget(self.symbol); bar.addWidget(QLabel("Timeframe")); bar.addWidget(self.tf)
        bar.addWidget(self.data_source); bar.addStretch(); bar.addWidget(self.live_quote_label); bar.addWidget(self.fetch_button); v.addLayout(bar)
        upper=QHBoxLayout()
        ch,chl=self.panel("Price action","OHLC candles with EMA 20 / EMA 50 overlays")
        self.chart=CandleChart(); chl.addWidget(self.chart); upper.addWidget(ch,3)
        sig,sg=self.panel("Signal intelligence","Weighted confluence is points, not a probability")
        self.bias=QLabel("WAITING FOR DATA"); self.bias.setStyleSheet("font-size:19px;font-weight:750;color:#e7c36d"); sg.addWidget(self.bias)
        self.score=QLabel("Confluence: —"); self.score.setObjectName("Muted"); sg.addWidget(self.score)
        self.mtf=QLabel("Higher timeframe: —"); self.mtf.setObjectName("Muted"); sg.addWidget(self.mtf)
        self.flow_label=QLabel("ORDER FLOW · Waiting for a classified trade-tick feed"); self.flow_label.setObjectName("Muted"); self.flow_label.setWordWrap(True); sg.addWidget(self.flow_label)
        self.reasons=QLabel("Fetch a market to view the existing analysis engine's evidence and safety gates.")
        self.reasons.setWordWrap(True); self.reasons.setMinimumHeight(140); self.reasons.setStyleSheet("color:#b6c3d7"); sg.addWidget(self.reasons)
        self.news=QLabel("News gate: not checked"); self.news.setWordWrap(True); self.news.setStyleSheet("color:#e6bd71;font-size:11px"); sg.addWidget(self.news)
        upper.addWidget(sig,2); v.addLayout(upper,4)
        lower=QHBoxLayout()
        order,ov=self.panel("Manual paper ticket","A manual simulation only; this does not follow or execute the signal.")
        form=QFormLayout()
        self.side=QComboBox(); self.side.addItems(["BUY / LONG","SELL / SHORT"]); self.side.currentIndexChanged.connect(self.update_order_levels)
        self.quantity=QDoubleSpinBox(); self.quantity.setRange(.000001,100000000); self.quantity.setDecimals(6); self.quantity.setValue(1000)
        self.stop=QDoubleSpinBox(); self.stop.setRange(.000001,100000000); self.stop.setDecimals(6); self.stop.setValue(1.0)
        self.target=QDoubleSpinBox(); self.target.setRange(.000001,100000000); self.target.setDecimals(6); self.target.setValue(1.01)
        form.addRow("Side",self.side); form.addRow("Quantity",self.quantity); form.addRow("Stop",self.stop); form.addRow("Target",self.target); ov.addLayout(form)
        buttons=QHBoxLayout(); size=QPushButton("Size from risk"); size.clicked.connect(self.size_order)
        openb=QPushButton("Open paper trade"); openb.setObjectName("Primary"); openb.clicked.connect(self.open_trade)
        buttons.addWidget(size); buttons.addWidget(openb); ov.addLayout(buttons)
        self.order_note=QLabel("Verify instrument metadata; estimated P/L excludes costs and margin."); self.order_note.setObjectName("Muted"); self.order_note.setWordWrap(True); ov.addWidget(self.order_note)
        lower.addWidget(order,2)
        pos,pv=self.panel("Open positions","Latest locally marked exposure")
        self.overview_table=self.table(["Symbol","Side","Quantity","Entry","Mark","Floating P/L"]); self.overview_table.setMaximumHeight(190); pv.addWidget(self.overview_table)
        goto=QPushButton("Manage positions →"); goto.clicked.connect(lambda:self.navigate(2)); pv.addWidget(goto)
        lower.addWidget(pos,3); v.addLayout(lower,2)
        self.data_status=QLabel("Choose a data source. MT5 live feed is available after connecting a supported terminal."); self.data_status.setObjectName("Muted"); v.addWidget(self.data_status)
        return page

    def make_markets(self):
        page=QWidget(); h=QHBoxLayout(page); h.setContentsMargins(0,0,0,0)
        left,lv=self.panel("Watchlist","Add Yahoo Finance symbols or choose a saved instrument.")
        self.watch=QListWidget()
        for symbol in self.watchlist:self.watch.addItem(f"{LABELS.get(symbol,symbol)} · {symbol}")
        self.watch.currentRowChanged.connect(self.watch_selected); lv.addWidget(self.watch,1)
        self.symbol_entry=QLineEdit(); self.symbol_entry.setPlaceholderText("Add symbol, e.g. EURUSD=X"); lv.addWidget(self.symbol_entry)
        buttons=QHBoxLayout(); add=QPushButton("Add"); add.clicked.connect(self.add_watch)
        rem=QPushButton("Remove"); rem.clicked.connect(self.remove_watch)
        buttons.addWidget(add); buttons.addWidget(rem); lv.addLayout(buttons); h.addWidget(left,1)
        right,rv=self.panel("Market scanner","Parallel background analysis. Select MT5 Live for connected terminal candles; Yahoo remains the fallback history source.")
        self.market_table=self.table(["Symbol","Description","Asset","Last price","RSI 14","Points","Bias","Action","Order flow","Rank"])
        for symbol in self.watchlist:self.add_market_row(symbol)
        rv.addWidget(self.market_table,1)
        controls=QHBoxLayout()
        self.universe_combo=QComboBox(); self.universe_combo.addItems(["All markets"]+list(MARKET_GROUPS))
        load_group=QPushButton("Load market group"); load_group.clicked.connect(self.load_market_group)
        lv.addWidget(QLabel("Add a complete market universe")); lv.addWidget(self.universe_combo); lv.addWidget(load_group)
        self.scan_button=QPushButton("Scan watchlist"); self.scan_button.setObjectName("Primary"); self.scan_button.clicked.connect(self.scan_watchlist)
        analyse=QPushButton("Analyse selected"); analyse.clicked.connect(self.analyse_selected)
        controls.addWidget(self.scan_button); controls.addStretch(); controls.addWidget(analyse); rv.addLayout(controls)
        self.scan_status=QLabel("No scan run yet. Parallel background scanning keeps the interface responsive.")
        self.scan_status.setObjectName("Muted"); self.scan_status.setWordWrap(True); rv.addWidget(self.scan_status)
        note=QLabel("Yahoo candles do not provide true bid/ask delta. Order flow is scored only when MT5 supplies classified BUY/SELL trade ticks. XAUUSD/XAGUSD and broker CFDs require exact broker symbols in Connections; futures and CFDs have different contract sizes.")
        note.setWordWrap(True); note.setObjectName("Muted"); rv.addWidget(note)
        h.addWidget(right,3); return page

    def make_positions(self):
        page=QWidget(); v=QVBoxLayout(page); v.setContentsMargins(0,0,0,0)
        p,pv=self.panel("Open paper positions","Refresh prices fetches the latest available 15-minute candle for each open symbol. If one candle touches both stop and target, the stop is assumed first.")
        self.positions=self.table(["ID","Symbol","Side","Qty","Entry","Mark","Stop","Target","Floating P/L"])
        self.positions.setMinimumHeight(220); pv.addWidget(self.positions,1)
        row=QHBoxLayout(); refresh=QPushButton("Refresh prices · 15m"); refresh.setObjectName("Primary")
        self.position_refresh_button=refresh; refresh.clicked.connect(self.refresh_positions_from_market)
        display=QPushButton("Refresh display"); display.clicked.connect(self.refresh_all)
        modify=QPushButton("Modify stop / target"); modify.clicked.connect(self.modify_position)
        close=QPushButton("Close at last mark"); close.clicked.connect(self.close_position)
        row.addWidget(refresh); row.addWidget(display); row.addWidget(modify); row.addStretch(); row.addWidget(close); pv.addLayout(row); v.addWidget(p)
        live,lv=self.panel("Connected MT5 positions","Broker and prop-firm positions are mirrored here as read-only data. Manage them in your MT5 terminal.")
        self.mt5_positions_overview=self.table(["Ticket","Symbol","Side","Volume","Entry","Current","SL","TP","Floating P/L"])
        self.mt5_positions_overview.setMinimumHeight(150); lv.addWidget(self.mt5_positions_overview,1); v.addWidget(live)
        return page

    def make_challenge(self):
        page=QWidget(); v=QVBoxLayout(page); v.setContentsMargins(0,0,0,0)
        p,pv=self.panel("Prop-style account profile","Configurable simulation limits; not a certified model of any firm's rules.")
        form=QFormLayout()
        self.start=QDoubleSpinBox(); self.start.setRange(100,100000000); self.start.setDecimals(2)
        self.daily=QDoubleSpinBox(); self.daily.setRange(.1,50); self.daily.setDecimals(2)
        self.maxloss=QDoubleSpinBox(); self.maxloss.setRange(.1,50); self.maxloss.setDecimals(2)
        self.goal=QDoubleSpinBox(); self.goal.setRange(.1,100); self.goal.setDecimals(2)
        self.risk=QDoubleSpinBox(); self.risk.setRange(.01,5); self.risk.setDecimals(2); self.risk.setSingleStep(.05)
        self.maxpos=QSpinBox(); self.maxpos.setRange(1,50)
        self.mode=QComboBox(); self.mode.addItems(["Static","Trailing"])
        self.min_days=QSpinBox(); self.min_days.setRange(0,100)
        self.reset_tz=QComboBox(); self.reset_tz.setEditable(True)
        self.reset_tz.addItems(["UTC","Asia/Tashkent","Europe/Moscow","Europe/London","America/New_York"])
        for label,w in [("Starting balance (USD)",self.start),("Daily loss limit (%)",self.daily),
            ("Maximum loss (%)",self.maxloss),("Profit target (%)",self.goal),("Risk per trade (%)",self.risk),
            ("Maximum open positions",self.maxpos),("Maximum drawdown model",self.mode),
            ("Minimum trading days",self.min_days),("Daily reset timezone",self.reset_tz)]:form.addRow(label,w)
        policy=QLabel("News-event safety: FAIL-CLOSED. If the economic-calendar feed is unavailable or unverified, directional signals remain WAIT.")
        policy.setWordWrap(True); policy.setStyleSheet("color:#e6bd71;padding:7px 2px;"); pv.addWidget(policy)
        pv.addLayout(form); save=QPushButton("Save account rules"); save.setObjectName("Primary"); save.clicked.connect(self.save_profile); pv.addWidget(save)
        v.addWidget(p)
        status,sv=self.panel("Account status","Calculated from closed and floating paper P/L.")
        self.challenge=QLabel("Account metrics will appear here."); self.challenge.setWordWrap(True); self.challenge.setStyleSheet("font-size:14px;color:#bdc9da"); sv.addWidget(self.challenge)
        self.progress=QProgressBar(); self.progress.setRange(0,100); sv.addWidget(self.progress); v.addWidget(status); v.addStretch()
        self.populate_profile(); return page

    def make_journal(self):
        page=QWidget(); v=QVBoxLayout(page); v.setContentsMargins(0,0,0,0); v.setSpacing(12)
        row=QHBoxLayout(); self.journal_cards=[]
        for title in ["Net P/L","Closed trades","Win rate","Profit factor"]:
            card=MetricCard(title); self.journal_cards.append(card); row.addWidget(card)
        v.addLayout(row)
        p,pv=self.panel("Closed trade journal","Gross simulated P/L excludes spread, fees, swaps, slippage and financing.")
        bar=QHBoxLayout(); bar.addStretch()
        export=QPushButton("Export CSV"); export.clicked.connect(self.export_journal_csv); bar.addWidget(export); pv.addLayout(bar)
        self.journal=self.table(["ID","Opened","Closed","Symbol","Side","Quantity","Entry","Exit","P/L"]); pv.addWidget(self.journal,1)
        v.addWidget(p); return page

    def make_backtesting(self):
        page=QWidget(); v=QVBoxLayout(page); v.setContentsMargins(0,0,0,0); v.setSpacing(13)
        p,pv=self.panel("Backtest lab","EMA trend-following benchmark · signals are generated from closed candles and filled at the next bar open.")
        form=QFormLayout()
        self.bt_symbol=QComboBox(); self.bt_symbol.addItems(self.watchlist)
        self.bt_tf=QComboBox(); self.bt_tf.addItems(["15m","1h","4h","1d"]); self.bt_tf.setCurrentText("1h")
        self.bt_fast=QSpinBox(); self.bt_fast.setRange(2,200); self.bt_fast.setValue(20)
        self.bt_slow=QSpinBox(); self.bt_slow.setRange(3,400); self.bt_slow.setValue(50)
        self.bt_cash=QDoubleSpinBox(); self.bt_cash.setRange(100,100000000); self.bt_cash.setDecimals(2); self.bt_cash.setValue(10000)
        self.bt_fee=QDoubleSpinBox(); self.bt_fee.setRange(0,100); self.bt_fee.setDecimals(2); self.bt_fee.setValue(1)
        self.bt_slippage=QDoubleSpinBox(); self.bt_slippage.setRange(0,100); self.bt_slippage.setDecimals(2); self.bt_slippage.setValue(1)
        self.bt_spread=QDoubleSpinBox(); self.bt_spread.setRange(0,100); self.bt_spread.setDecimals(2); self.bt_spread.setValue(1)
        self.bt_exposure=QDoubleSpinBox(); self.bt_exposure.setRange(1,100); self.bt_exposure.setDecimals(1); self.bt_exposure.setValue(50)
        self.bt_stop=QDoubleSpinBox(); self.bt_stop.setRange(0,50); self.bt_stop.setDecimals(2); self.bt_stop.setValue(.5)
        self.bt_target=QDoubleSpinBox(); self.bt_target.setRange(0,100); self.bt_target.setDecimals(2); self.bt_target.setValue(1.0)
        left=QFormLayout(); right=QFormLayout()
        left_fields=[("Instrument",self.bt_symbol),("Timeframe",self.bt_tf),("Fast EMA",self.bt_fast),
                     ("Slow EMA",self.bt_slow),("Starting cash (USD)",self.bt_cash)]
        right_fields=[("Fee per side (bps)",self.bt_fee),("Slippage per side (bps)",self.bt_slippage),
                      ("Spread (bps)",self.bt_spread),("Exposure (% of equity)",self.bt_exposure),
                      ("Stop loss (%) · 0 disables",self.bt_stop),("Take profit (%) · 0 disables",self.bt_target)]
        for label,w in left_fields:left.addRow(label,w)
        for label,w in right_fields:right.addRow(label,w)
        columns=QHBoxLayout(); columns.setSpacing(28); columns.addLayout(left,1); columns.addLayout(right,1)
        pv.addLayout(columns)
        self.bt_run=QPushButton("Run backtest"); self.bt_run.setObjectName("Primary")
        self.bt_run.clicked.connect(self.run_backtest); pv.addWidget(self.bt_run)
        v.addWidget(p)
        caption=QLabel("FULL HISTORY · research summary")
        caption.setStyleSheet("color:#8fa4be;font-size:10px;font-weight:850;letter-spacing:1.2px;padding:2px 1px")
        v.addWidget(caption)
        summary=QHBoxLayout(); self.bt_cards=[]
        for name in ["Net return","Max drawdown","Trades","Win rate","Profit factor"]:
            card=MetricCard(name); self.bt_cards.append(card); summary.addWidget(card)
        v.addLayout(summary)
        validation,vl=self.panel("Out-of-sample validation · final 30%","Chronological hold-out. The strategy is not re-optimized on this period; training and validation each start from the configured cash balance.")
        self.bt_validation=QLabel("Run a test to compare the first 70% of history with the untouched final 30%.")
        self.bt_validation.setWordWrap(True); self.bt_validation.setStyleSheet("color:#c4d1e1;font-size:12px;line-height:1.5")
        vl.addWidget(self.bt_validation); v.addWidget(validation)
        chart,cv=self.panel("Equity curve","Full-history simulated equity at each bar close.")
        self.bt_chart=EquityCurve(); cv.addWidget(self.bt_chart); v.addWidget(chart,2)
        trades,tv=self.panel("Trade ledger · latest 100","Individual simulated fills with modeled costs.")
        self.bt_table=self.table(["Direction","Entry","Exit","Units","Net P/L","Exit reason"])
        tv.addWidget(self.bt_table,1); v.addWidget(trades,2)
        self.bt_status=QLabel("No backtest has been run. Historical results do not predict future performance.")
        self.bt_status.setObjectName("Muted"); self.bt_status.setWordWrap(True); v.addWidget(self.bt_status)
        return page

    def make_settings(self):
        page=QWidget(); v=QVBoxLayout(page); v.setContentsMargins(0,0,0,0); v.setSpacing(12)
        p,pv=self.panel("Broker & prop-firm connection","Connect a MetaTrader 5 terminal for live bid/ask quotes, account equity and open-position monitoring. The password is used only in memory and is never saved by the app.")
        form=QFormLayout()
        self.mt5_account_type=QComboBox(); self.mt5_account_type.addItems(["Broker account","Prop-firm account","Demo account"])
        self.mt5_login=QLineEdit(); self.mt5_login.setPlaceholderText("MT5 account number")
        self.mt5_password=QLineEdit(); self.mt5_password.setEchoMode(QLineEdit.EchoMode.Password); self.mt5_password.setPlaceholderText("Trading or investor password")
        self.mt5_server=QLineEdit(); self.mt5_server.setPlaceholderText("Exact server name shown in MT5")
        self.mt5_path=QLineEdit(); self.mt5_path.setPlaceholderText("Optional terminal64.exe path")
        self.mt5_symbols=QLineEdit()
        self.mt5_symbols.setText(", ".join(f"{k}:{v}" for k,v in DEFAULT_MT5_SYMBOLS.items()))
        self.mt5_symbols.setPlaceholderText("Yahoo symbol:broker symbol, e.g. EURUSD=X:EURUSD")
        form.addRow("Connection type",self.mt5_account_type); form.addRow("Account login",self.mt5_login)
        form.addRow("Password",self.mt5_password); form.addRow("Server",self.mt5_server); form.addRow("Terminal path",self.mt5_path)
        form.addRow("Broker symbol map",self.mt5_symbols)
        pv.addLayout(form)
        actions=QHBoxLayout(); self.mt5_connect_button=QPushButton("Connect MT5"); self.mt5_connect_button.setObjectName("Primary")
        self.mt5_connect_button.clicked.connect(self.connect_mt5)
        self.mt5_disconnect_button=QPushButton("Disconnect"); self.mt5_disconnect_button.clicked.connect(self.disconnect_mt5); self.mt5_disconnect_button.setEnabled(False)
        actions.addWidget(self.mt5_connect_button); actions.addWidget(self.mt5_disconnect_button); actions.addStretch(); pv.addLayout(actions)
        self.mt5_status=QLabel("Not connected · Install MetaTrader 5 desktop terminal and the optional MT5 bridge."); self.mt5_status.setObjectName("Muted"); self.mt5_status.setWordWrap(True); pv.addWidget(self.mt5_status)
        self.mt5_account_detail=QLabel("Account balance, equity, margin and positions will appear here after connection.")
        self.mt5_account_detail.setWordWrap(True); self.mt5_account_detail.setStyleSheet("color:#b8c7d8"); pv.addWidget(self.mt5_account_detail)
        self.mt5_positions_table=self.table(["Ticket","Symbol","Side","Volume","Entry","Current","SL","TP","Floating P/L"])
        self.mt5_positions_table.setMinimumHeight(180); pv.addWidget(self.mt5_positions_table)
        v.addWidget(p)
        info,iv=self.panel("Data modes & safety")
        note=QLabel("LOCAL PAPER: trades stay in this app's SQLite journal and never reach a broker.\n\n"
            "MT5 LIVE DATA: quotes and candles come from your connected terminal; account metrics and open positions are read-only. "
            "This first connection does not send, modify or close broker orders.\n\n"
            "BROKER SYMBOL MAP: map each app symbol to the exact name shown in your MT5 Market Watch. Broker suffixes such as .a, _pro or m are common; edit the mapping before connecting.\n\n"
            "PROP FIRMS: connect using the MT5 login/server issued by your firm. The firm must actually support MT5; "
            "cTrader and proprietary platforms require separate adapters. Configure the firm's exact daily loss, overall drawdown, "
            "trailing rules and reset timezone in Prop challenge.\n\n"
            "YAHOO: fallback historical data may be delayed and is not an execution-grade feed. Higher-timeframe and news checks "
            "must identify their own source; a live quote does not make an unverified news calendar live.")
        note.setWordWrap(True); note.setStyleSheet("color:#9eafc2"); iv.addWidget(note); v.addWidget(info); v.addStretch()
        return page

    def connect_mt5(self):
        if self.mt5_worker and self.mt5_worker.isRunning(): return
        login=self.mt5_login.text().strip(); password=self.mt5_password.text(); server=self.mt5_server.text().strip()
        if not login.isdigit() or not password or not server:
            QMessageBox.warning(self,"Connection details required","Enter the MT5 account number, trading password and exact server name.")
            return
        credentials={"login":login,"password":password,"server":server,"path":self.mt5_path.text().strip()}
        symbol_map={}
        for entry in self.mt5_symbols.text().split(","):
            if ":" not in entry: continue
            local,broker=entry.split(":",1)
            if local.strip() and broker.strip(): symbol_map[local.strip()]=broker.strip()
        if not symbol_map:
            QMessageBox.warning(self,"Broker symbol map required","Add at least one local-symbol:broker-symbol mapping."); return
        self.mt5_symbol_map=symbol_map
        self.mt5_credentials=credentials
        self.mt5_account_type_label=self.mt5_account_type.currentText()
        self.mt5_connect_button.setEnabled(False); self.mt5_connect_button.setText("Connecting…")
        self.mt5_status.setText("Starting MT5 terminal connection…")
        self.start_mt5_worker()
        self.mt5_password.clear()

    def start_mt5_worker(self):
        if not getattr(self,"mt5_credentials",None): return
        self.mt5_worker=MT5StreamWorker(self.mt5_credentials,self.mt5_symbol_map,self.tf.currentText(),self)
        self.mt5_worker.connected.connect(self.mt5_connected)
        self.mt5_worker.quotes.connect(self.mt5_quotes_received)
        self.mt5_worker.bars.connect(self.mt5_bars_received)
        self.mt5_worker.order_flow.connect(self.mt5_order_flow_received)
        self.mt5_worker.account.connect(self.mt5_account_received)
        self.mt5_worker.failed.connect(self.mt5_error)
        self.mt5_worker.disconnected.connect(self.mt5_disconnected)
        self.mt5_worker.start()

    def mt5_timeframe_changed(self,value):
        if self.mt5_worker and self.mt5_worker.isRunning() and getattr(self,"mt5_credentials",None):
            self.mt5_status.setText(f"Switching MT5 live candle stream to {value}…")
            self.mt5_worker.stop()
            self.mt5_market_data.clear()
            self.start_mt5_worker()

    def mt5_connected(self,details):
        self.mt5_connect_button.setEnabled(False); self.mt5_disconnect_button.setEnabled(True)
        self.mt5_status.setText(f"Connected · {details['company']} · {details['server']} · {details['mode']}")
        self.connection_badge.setText(f"●  MT5 · {details['mode']}")
        self.connection_badge.setStyleSheet("color:#7ce0b2;background:#102a23;padding:8px 12px;border-radius:8px;font-size:10px;font-weight:800")
        self.header_clock.setText("LIVE FEED CONNECTED")
        self.data_source.setCurrentText("MT5 · live")
        self.data_status.setText("MT5 connected. Waiting for first live candle snapshot…")

    def mt5_quotes_received(self,quotes):
        self.mt5_quotes.update(quotes)
        symbol=self.symbol.currentText() if hasattr(self,"symbol") else ""
        q=self.mt5_quotes.get(symbol)
        if q:
            self.live_quote_label.setText(f"● {symbol}  {q['bid']:.5f} / {q['ask']:.5f}")
            self.live_quote_label.setStyleSheet("color:#65d9a7;font-weight:750")
            self.header_clock.setText("LIVE · "+q["time"][11:19]+" UTC")
            row_by_symbol={self.market_table.item(i,0).text():i for i in range(self.market_table.rowCount())}
            row=row_by_symbol.get(symbol)
            if row is not None and self.market_table.item(row,3):
                self.market_table.item(row,3).setText(f"{q['mid']:.6f}")
            payload=self.mt5_market_data.get(symbol,{}).get(self.tf.currentText())
            if payload and payload.get("bars"):
                last=payload["bars"][-1]
                last["close"]=q["mid"]; last["high"]=max(last["high"],q["mid"]); last["low"]=min(last["low"],q["mid"])
            if getattr(self,"chart_symbol",None)==symbol and self.chart.bars:
                self.chart.set_live_price(q["mid"])

    def mt5_order_flow_received(self,batch):
        self.mt5_order_flow.update(batch)

    def mt5_bars_received(self,payload):
        symbol=payload["symbol"]; bars=payload["bars"]
        self.mt5_market_data.setdefault(symbol,{})[payload["timeframe"]]=payload
        if symbol!=self.symbol.currentText() or self.data_source.currentText()!="MT5 · live" or payload["timeframe"]!=self.tf.currentText(): return
        closes=[b["close"] for b in bars]
        import pandas as pd
        s=pd.Series(closes,dtype=float)
        e20=s.ewm(span=20,adjust=False).mean().tolist()
        e50=s.ewm(span=50,adjust=False).mean().tolist()
        self.chart_symbol=symbol
        self.chart.set_data(bars,e20,e50)
        self.data_status.setText(f"MT5 LIVE · {symbol} · {payload['timeframe']} · {len(bars)} candles · terminal feed")
        q=self.mt5_quotes.get(symbol)
        if q:self.live_quote_label.setText(f"● {symbol}  {q['bid']:.5f} / {q['ask']:.5f}")

    def track_mt5_account_baseline(self,account):
        login=str(account["login"])
        key="mt5_profile_"+login+"_"+account["server"].replace(" ","_")
        today_key=datetime.now(ZoneInfo(self.profile.reset_timezone)).date().isoformat()
        if self.store.get_setting(key+"_date")!=today_key:
            self.store.set_setting(key+"_date",today_key)
            self.store.set_setting(key+"_day_start",account["equity"])
        old_peak=self.store.get_setting(key+"_peak")
        if old_peak is None or account["equity"]>float(old_peak):
            self.store.set_setting(key+"_peak",account["equity"])

    def mt5_account_received(self,account):
        self.mt5_account=account
        self.track_mt5_account_baseline(account)
        self.connection_badge.setText(f"●  MT5 · {account['mode']}")
        self.mt5_equity_label.setText(f"{account['currency']} {account['equity']:,.2f} equity")
        if self.stack.currentIndex() in (2,6):self.render_mt5_account()
        if self.stack.currentIndex()==3:self.refresh_challenge()

    def render_mt5_account(self):
        if not self.mt5_account:return
        account=self.mt5_account; positions=account["positions"]
        self.mt5_account_detail.setText(
            f"{account['name']} · {account['company']} · {account['server']} · {account['mode']} · {self.mt5_account_type_label}\n"
            f"Login {account['login']} · {account['currency']} · Leverage 1:{account['leverage']}\n"
            f"Balance {account['currency']} {account['balance']:,.2f}   Equity {account['currency']} {account['equity']:,.2f}   "
            f"Floating P/L {account['currency']} {account['profit']:+,.2f}   Free margin {account['currency']} {account['free_margin']:,.2f}")
        signature=tuple(tuple(p[k] for k in ("ticket","symbol","side","volume","entry","mark","stop","target","profit")) for p in positions)
        if signature!=getattr(self,"_mt5_position_signature",None):
            self._mt5_position_signature=signature
            for table in (self.mt5_positions_table,self.mt5_positions_overview):
                table.setRowCount(len(positions))
                for i,p in enumerate(positions):
                    values=[p["ticket"],p["symbol"],p["side"],p["volume"],p["entry"],p["mark"],p["stop"],p["target"],p["profit"]]
                    for j,value in enumerate(values): table.setItem(i,j,QTableWidgetItem(str(value)))

    def mt5_error(self,message):
        self.mt5_status.setText("MT5: "+message)
        self.footer.setText("MT5 connection warning: "+message)

    def disconnect_mt5(self):
        if self.mt5_worker and self.mt5_worker.isRunning():
            self.mt5_worker.stop()
        self.mt5_worker=None; self.mt5_account=None; self.mt5_quotes.clear(); self.mt5_market_data.clear()
        self.mt5_credentials=None; self.mt5_symbol_map={}
        self.mt5_connect_button.setEnabled(True); self.mt5_connect_button.setText("Connect MT5")
        self.mt5_disconnect_button.setEnabled(False)
        self.mt5_status.setText("Disconnected.")
        self.connection_badge.setText("●  PAPER · LOCAL")
        self.connection_badge.setStyleSheet("color:#77dcb4;background:#10251f;padding:8px 12px;border-radius:8px;font-size:10px;font-weight:800")
        self.header_clock.setText("LIVE FEED OFF")
        self.mt5_equity_label.setText("")
        self.live_quote_label.setText("No live quote"); self.live_quote_label.setStyleSheet("")
        self.data_source.setCurrentText("Yahoo · delayed")

    def mt5_disconnected(self):
        if self.mt5_worker and not self.mt5_worker.isRunning():
            self.mt5_connect_button.setEnabled(True); self.mt5_connect_button.setText("Connect MT5")
            self.mt5_disconnect_button.setEnabled(False)
            if self.mt5_account is None:
                self.connection_badge.setText("●  PAPER · LOCAL")
                self.header_clock.setText("LIVE FEED OFF")

    def closeEvent(self,event):
        if self.mt5_worker and self.mt5_worker.isRunning():
            self.mt5_worker.stop()
        for worker in (self.worker,self.bt_worker,self.scan_worker,self.position_worker):
            if worker and worker.isRunning():
                worker.requestInterruption(); worker.wait(1500)
        event.accept()

    def navigate(self,i):
        if not 0 <= i < self.stack.count():
            return
        if self.page_animation and self.page_animation.state()==QAbstractAnimation.State.Running:
            self.page_animation.stop()
        if self.page_animated_widget is not None:
            self.page_animated_widget.setGraphicsEffect(None)
        target=self.page_containers[i]
        self.stack.setCurrentIndex(i)
        effect=QGraphicsOpacityEffect(target); effect.setOpacity(0.72); target.setGraphicsEffect(effect)
        animation=QPropertyAnimation(effect,b"opacity",self)
        animation.setDuration(155)
        animation.setStartValue(0.72); animation.setEndValue(1.0)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        def finish():
            if self.page_animated_widget is target:
                target.setGraphicsEffect(None)
                self.page_animated_widget=None; self.page_effect=None; self.page_animation=None
        animation.finished.connect(finish)
        self.page_effect=effect; self.page_animation=animation; self.page_animated_widget=target
        animation.start()
        names=["Dashboard","Markets","Positions","Prop challenge","Journal","Backtesting","Connections"]
        self.page_title.setText(names[i])
        for j,b in enumerate(self.nav): b.setChecked(i==j)
        if i==0:self.refresh_overview()
        elif i==2:
            self.refresh_positions()
            self.render_mt5_account()
        elif i==3:self.refresh_challenge()
        elif i==4:self.refresh_journal()
        elif i==6:self.render_mt5_account()

    def run_backtest(self):
        if self.bt_worker and self.bt_worker.isRunning():return
        if self.bt_slow.value()<=self.bt_fast.value():
            QMessageBox.warning(self,"Invalid EMA periods","Slow EMA must be greater than fast EMA."); return
        config={"symbol":self.bt_symbol.currentText(),"timeframe":self.bt_tf.currentText(),
            "fast":self.bt_fast.value(),"slow":self.bt_slow.value(),"cash":self.bt_cash.value(),
            "fee":self.bt_fee.value(),"slippage":self.bt_slippage.value(),"spread":self.bt_spread.value(),
            "exposure":self.bt_exposure.value()/100,"stop":self.bt_stop.value(),"target":self.bt_target.value()}
        self.bt_run.setEnabled(False); self.bt_run.setText("Testing…")
        self.bt_status.setText("Loading historical OHLC data, calculating closed-bar EMA signals, then testing the 70/30 chronological split…")
        self.bt_worker=BacktestWorker(config); self.bt_worker.completed.connect(self.backtest_complete); self.bt_worker.start()

    def backtest_complete(self,result,error):
        self.bt_run.setEnabled(True); self.bt_run.setText("Run backtest")
        if error:
            self.bt_status.setText("Backtest failed: "+error)
            QMessageBox.warning(self,"Backtest failed",error); return
        pf=result["profit_factor"]
        self.bt_cards[0].set_value(f'{result["total_return_pct"]:+.2f}%',"Full-history net return",
            "#58d3a1" if result["total_return_pct"]>=0 else "#f07883")
        self.bt_cards[1].set_value(f'{result["max_drawdown_pct"]:.2f}%',"Close-to-close peak drawdown")
        self.bt_cards[2].set_value(str(result["trades_count"]),
            f'{result["winning_trades"]} wins · {result["losing_trades"]} losses')
        self.bt_cards[3].set_value(f'{result["win_rate_pct"]:.1f}%',"Winning closed trades")
        self.bt_cards[4].set_value("∞" if pf==float("inf") else f"{pf:.2f}","Gross profit / gross loss")
        self.bt_chart.set_values(result["equity_curve"])
        def line(label,item):
            factor=item["profit_factor"]
            pf_text="∞" if factor==float("inf") else f"{factor:.2f}"
            return (f"{label}  ·  Return {item['total_return_pct']:+.2f}%  ·  "
                    f"Drawdown {item['max_drawdown_pct']:.2f}%  ·  Trades {item['trades_count']}  ·  "
                    f"Win rate {item['win_rate_pct']:.1f}%  ·  PF {pf_text}  ·  "
                    f"Avg trade USD {item['average_trade_pnl']:+,.2f}  ·  Costs USD {item['total_fees']:,.2f}")
        train=line("TRAINING · first 70%",result["in_sample"])
        valid=line("OUT-OF-SAMPLE · final 30%",result["validation"])
        self.bt_validation.setText(train+"\n\n"+valid+
            f"\n\nTraining window: {result['training_start']} → {result['training_end']}"+
            f"\nValidation begins: {result['validation_start']}")
        rows=result["trades"]; self.bt_table.setRowCount(len(rows))
        for i,t in enumerate(rows):
            vals=[t["direction"],f'{t["entry_price"]:.6f}',f'{t["exit_price"]:.6f}',f'{t["units"]:.4f}',
                f'USD {t["net_pnl"]:+,.2f}',t["exit_reason"]]
            for j,x in enumerate(vals):self.bt_table.setItem(i,j,QTableWidgetItem(str(x)))
        self.bt_status.setText(
            f'Completed · {result["total_bars"]:,} candles · {result["start_time"]} → {result["end_time"]} · '
            f'start USD {result["starting_cash"]:,.2f} · end USD {result["ending_equity"]:,.2f} · '
            f'modeled costs USD {result["total_fees"]:,.2f}. {result["note"]}'
        )

    def fetch_selected(self):
        if self.worker and self.worker.isRunning():return
        symbol=self.symbol.currentText(); timeframe=self.tf.currentText(); payload=None
        if self.data_source.currentText()=="MT5 · live":
            payload=self.mt5_market_data.get(symbol,{}).get(timeframe)
            if not self.mt5_worker or not self.mt5_worker.isRunning():
                QMessageBox.warning(self,"MT5 is not connected","Connect an MT5 terminal in Settings & data first."); return
            if payload is None:
                self.data_status.setText("Waiting for MT5 history snapshot for "+symbol); return
            if payload["timeframe"]!=timeframe:
                self.data_status.setText(f"MT5 stream currently uses {payload['timeframe']}. Reconnect after selecting {timeframe}."); return
            higher={}
            for tf_name in ("1h","4h"):
                higher_payload=self.mt5_market_data.get(symbol,{}).get(tf_name)
                if higher_payload:higher[tf_name]=self.mt5_frame(higher_payload["bars"])
            payload={"symbol":symbol,"timeframe":timeframe,"bars":payload["bars"],
                "timestamp":payload["bars"][-1]["time"],"frame":self.mt5_frame(payload["bars"]),"mtf":higher,
                "order_flow":self.mt5_order_flow.get(symbol)}
        self.fetch_button.setEnabled(False); self.fetch_button.setText("Analysing…")
        self.data_status.setText("Running analysis and safety checks in background…")
        self.worker=MarketWorker(symbol,timeframe,payload)
        self.worker.completed.connect(self.market_complete); self.worker.start()

    @staticmethod
    def mt5_frame(bars):
        import pandas as pd
        frame=pd.DataFrame({"Open":[x["open"] for x in bars],"High":[x["high"] for x in bars],
            "Low":[x["low"] for x in bars],"Close":[x["close"] for x in bars],
            "Volume":[x["volume"] for x in bars]},
            index=pd.to_datetime([x["time"] for x in bars],utc=True))
        return frame

    def market_complete(self,result,error):
        self.fetch_button.setEnabled(True); self.fetch_button.setText("↻  Fetch & analyse")
        if error:
            self.data_status.setText("Data unavailable: "+error); self.footer.setText("Analysis stopped; no paper order was placed.")
            QMessageBox.warning(self,"Market data unavailable",error); return
        self.snapshot=result; self.analysis=result["analysis"]; self.setup=result["setup"]
        self.chart_symbol=result["symbol"]
        frame=result["frame"]; bars=result["bars"]
        closes=frame["Close"].astype(float)
        self.chart.set_data(bars,closes.ewm(span=20,adjust=False).mean().tail(len(bars)).tolist(),
                            closes.ewm(span=50,adjust=False).mean().tail(len(bars)).tolist())
        a=result["analysis"]; bias=result["bias"]; action=result["action"]
        color="#55d4a3" if action=="LONG" else "#f07883" if action=="SHORT" else "#e8c36d"
        self.bias.setText(f"BIAS: {bias}    ·    ACTION: {action}"); self.bias.setStyleSheet(f"font-size:18px;font-weight:750;color:{color}")
        self.score.setText(f"Confluence {result['setup']['score']:.0f}/100 · Bull {result['setup']['bullish_points']:.0f} · Bear {result['setup']['bearish_points']:.0f}")
        self.mtf.setText("Higher timeframe: "+result["mtf"])
        flow=a.get("order_flow",{})
        if flow.get("available"):
            self.flow_label.setText("ORDER FLOW · Buy {:.2f} · Sell {:.2f} · Delta {:+.2f} · Imbalance {:+.0%}".format(flow["buy_volume"],flow["sell_volume"],flow["delta"],flow["imbalance"]))
        else:
            self.flow_label.setText("ORDER FLOW · Unavailable · "+flow.get("reason","No classified trade ticks."))
        self.reasons.setText("\n".join("• "+x for x in result["reasons"]))
        self.news.setText("NEWS GATE: "+result["news"])
        rate=self.quote_rate(result["symbol"],a["price"])
        closed=self.store.mark_symbol(result["symbol"],bars[-1]["close"],bars[-1]["low"],bars[-1]["high"],
                                      quote_to_account_rate=rate,open_price=bars[-1]["open"],bar_time=bars[-1]["time"])
        source_note="MT5 terminal live feed" if self.data_source.currentText()=="MT5 · live" else "Yahoo feed may be delayed"
        self.data_status.setText(f"{result['symbol']} · {result['timeframe']} · {result['timestamp']} · {len(frame)} candles · {source_note}")
        if closed:self.data_status.setText(self.data_status.text()+f" · {len(closed)} paper position(s) closed by stop/target")
        self.update_order_levels()
        self.footer.setText("Analysis complete · no live order route exists · confluence points are not probability.")
        self.refresh_all()

    def update_order_levels(self):
        if not self.snapshot or not self.analysis:return
        price=float(self.analysis["price"])
        distance=max(float(self.analysis.get("atr") or 0)*1.5,price*.0001)
        if self.side.currentIndex()==0:
            self.stop.setValue(max(.000001,price-distance)); self.target.setValue(price+distance*2)
        else:
            self.stop.setValue(price+distance); self.target.setValue(max(.000001,price-distance*2))

    def quote_rate(self,symbol,price):
        return 1.0/price if symbol=="JPY=X" and price>0 else 1.0

    def size_order(self):
        if not self.snapshot:QMessageBox.information(self,"No price","Fetch market data first."); return
        from config.instruments import get_instrument_spec
        spec=get_instrument_spec(self.symbol.currentText())
        if spec is None:QMessageBox.warning(self,"No instrument metadata","Add verified point-value and quantity rules before sizing this symbol."); return
        m=self.account(); entry=self.analysis["price"]; rate=self.quote_rate(self.symbol.currentText(),self.stop.value())
        try:
            result=position_size(m["equity"],self.profile.risk_per_trade_pct,entry,self.stop.value(),
                spec.point_value,rate,spec.quantity_step,spec.minimum_quantity)
            self.quantity.setValue(result["quantity"])
            self.order_note.setText(f"Risk budget USD {result['risk_cash']:,.2f} · {result['quantity']:,.6f} units/contracts · costs excluded.")
        except ValueError as exc:QMessageBox.warning(self,"Sizing rejected",str(exc))

    def open_trade(self):
        if not self.snapshot:QMessageBox.information(self,"No price","Fetch market data before opening a paper trade."); return
        from config.instruments import get_instrument_spec
        symbol=self.symbol.currentText(); spec=get_instrument_spec(symbol)
        if spec is None:QMessageBox.warning(self,"Unknown instrument","No point-value metadata exists for this symbol."); return
        side="BUY" if self.side.currentIndex()==0 else "SELL"
        entry=float(self.analysis["price"]); stop=float(self.stop.value()); target=float(self.target.value()); qty=float(self.quantity.value())
        if side=="BUY" and not stop<entry<target:QMessageBox.warning(self,"Invalid levels","BUY requires stop < entry < target."); return
        if side=="SELL" and not target<entry<stop:QMessageBox.warning(self,"Invalid levels","SELL requires target < entry < stop."); return
        if qty<spec.minimum_quantity:QMessageBox.warning(self,"Quantity too small",f"Minimum quantity is {spec.minimum_quantity}."); return
        steps=qty/spec.quantity_step
        if abs(steps-round(steps))>1e-7:
            QMessageBox.warning(self,"Invalid quantity increment",f"Quantity must be a multiple of {spec.quantity_step}."); return
        m=self.account(); state=self.risk_state(m)
        if not state["allowed"]:QMessageBox.warning(self,"Risk guard blocked","\n".join(state["reasons"])); return
        rate=self.quote_rate(symbol,entry); risk_rate=self.quote_rate(symbol,stop)
        cash_risk=abs(entry-stop)*qty*spec.point_value*risk_rate
        budget=m["equity"]*self.profile.risk_per_trade_pct/100
        if cash_risk>budget*1.001:
            QMessageBox.warning(self,"Risk budget exceeded",
                f"Estimated stop risk is USD {cash_risk:,.2f}, above the configured per-trade budget of USD {budget:,.2f}.\n"
                "The paper order was rejected. Use 'Size from risk' or adjust your risk profile before retrying.")
            return
        try:
            trade_id=self.store.open_trade(symbol,side,qty,entry,stop,target,spec.point_value,rate)
            self.refresh_all(); QMessageBox.information(self,"Paper position created",f"Position #{trade_id} saved locally. No broker order was sent.")
        except Exception as exc:QMessageBox.warning(self,"Trade rejected",str(exc))

    def modify_position(self):
        row=self.positions.currentRow()
        if row<0:
            QMessageBox.information(self,"Select a position","Select an open position first.")
            return
        trade_id=int(self.positions.item(row,0).text())
        trade=next((x for x in self.store.list_trades("OPEN") if x["id"]==trade_id),None)
        if trade is None:
            QMessageBox.warning(self,"Position unavailable","This paper position is no longer open.")
            self.refresh_all()
            return
        dialog=QDialog(self)
        dialog.setWindowTitle(f"Modify protection · Position #{trade_id}")
        dialog.setMinimumWidth(380)
        layout=QVBoxLayout(dialog)
        note=QLabel(f'{trade["symbol"]} · {trade["side"]} · Entry {trade["entry"]:.6f}\n'
                    "Only the stop and target are changed. Quantity and entry remain unchanged.")
        note.setWordWrap(True)
        layout.addWidget(note)
        form=QFormLayout()
        stop=QDoubleSpinBox(); stop.setRange(0.00000001,1000000000000); stop.setDecimals(8); stop.setValue(float(trade["stop"]))
        target=QDoubleSpinBox(); target.setRange(0.00000001,1000000000000); target.setDecimals(8); target.setValue(float(trade["target"]))
        form.addRow("New stop price",stop); form.addRow("New target price",target)
        layout.addLayout(form)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject); layout.addWidget(buttons)
        if dialog.exec()!=QDialog.DialogCode.Accepted:return
        try:
            self.store.update_protection_levels(trade_id,stop.value(),target.value())
            self.refresh_all()
            QMessageBox.information(self,"Protection updated","Stop and target were updated in the local paper ledger.")
        except ValueError as exc:
            QMessageBox.warning(self,"Invalid protection levels",str(exc))

    def close_position(self):
        row=self.positions.currentRow()
        if row<0:QMessageBox.information(self,"Select a position","Select an open position first."); return
        trade_id=int(self.positions.item(row,0).text())
        trade=next((x for x in self.store.list_trades("OPEN") if x["id"]==trade_id),None)
        if not trade:return
        price=float(trade["last_price"] or trade["entry"])
        answer=QMessageBox.question(self,"Close paper position",
            f"Close position #{trade_id} at last mark {price:.6f}? This is simulated only.",
            QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No)
        if answer!=QMessageBox.StandardButton.Yes:return
        rate=self.quote_rate(trade["symbol"],price)
        try:
            pnl=self.store.close_trade(trade_id,price,rate); self.refresh_all()
            QMessageBox.information(self,"Position closed",f"Estimated gross P/L: USD {pnl:+,.2f}")
        except Exception as exc:QMessageBox.warning(self,"Close failed",str(exc))

    def save_profile(self):
        p=RiskProfile(self.start.value(),self.daily.value(),self.maxloss.value(),self.goal.value(),
                      self.risk.value(),self.maxpos.value(),self.mode.currentText().lower(),
                      self.min_days.value(),self.reset_tz.currentText().strip())
        try:p.validate()
        except ValueError as exc:QMessageBox.warning(self,"Invalid profile",str(exc)); return
        previous=self.profile
        if self.store.list_trades(limit=1) and (
            p.starting_balance!=previous.starting_balance or p.reset_timezone!=previous.reset_timezone
        ):
            QMessageBox.warning(self,"Challenge basis locked",
                "The account has trading history. Starting balance and daily-reset timezone are locked for this challenge "
                "so its historical P/L and daily-loss baseline remain consistent.")
            self.start.setValue(previous.starting_balance)
            self.reset_tz.setCurrentText(previous.reset_timezone)
            return
        self.profile=p; self.store.set_setting("risk_profile",p.to_dict())
        if (p.starting_balance!=previous.starting_balance or p.reset_timezone!=previous.reset_timezone):
            metrics=self.store.account_metrics(p.starting_balance)
            self.day_start=metrics["equity"]; self.peak=metrics["equity"]
            today=datetime.now(ZoneInfo(p.reset_timezone)).date().isoformat()
            self.store.set_setting("risk_day",today)
            self.store.set_setting("day_start_equity",self.day_start)
            self.store.set_setting("peak_equity",self.peak)
        else:
            self.initialize_day()
        self.refresh_all()
        QMessageBox.information(self,"Saved","Account rules saved. The daily loss reset now follows the selected timezone.")

    def populate_profile(self):
        self.start.setValue(self.profile.starting_balance); self.daily.setValue(self.profile.daily_loss_pct)
        self.maxloss.setValue(self.profile.max_loss_pct); self.goal.setValue(self.profile.profit_target_pct)
        self.risk.setValue(self.profile.risk_per_trade_pct); self.maxpos.setValue(self.profile.max_positions)
        self.mode.setCurrentText(self.profile.drawdown_mode.title())
        self.min_days.setValue(self.profile.minimum_trading_days)
        if self.reset_tz.findText(self.profile.reset_timezone)<0:self.reset_tz.addItem(self.profile.reset_timezone)
        self.reset_tz.setCurrentText(self.profile.reset_timezone)

    def refresh_all(self):
        m=self.account(); today=m["equity"]-self.day_start
        vals=[f"USD {m['balance']:,.2f}",f"USD {m['equity']:,.2f}",f"USD {today:+,.2f}",
              f"USD {m['unrealized_pnl']:+,.2f}",str(m["open_positions"])]
        colors=[None,None,"#58d3a1" if today>=0 else "#f07883",
                "#58d3a1" if m["unrealized_pnl"]>=0 else "#f07883",None]
        for c,val,col in zip(self.cards,vals,colors):c.set_value(val,color=col)
        page=self.stack.currentIndex() if hasattr(self,"stack") else 0
        if page==0:self.refresh_overview()
        elif page==2:self.refresh_positions()
        elif page==3:self.refresh_challenge()
        elif page==4:self.refresh_journal()

    def floating(self,r):
        mark=float(r["last_price"] or r["entry"]); direction=1 if r["side"]=="BUY" else -1
        return direction*(mark-r["entry"])*r["quantity"]*r["point_value"]*r["quote_to_account_rate"]

    def refresh_positions_from_market(self):
        if self.position_worker and self.position_worker.isRunning():return
        symbols=sorted({r["symbol"] for r in self.store.list_trades("OPEN")})
        if not symbols:
            QMessageBox.information(self,"No open positions","There are no open paper positions to refresh.")
            return
        self.position_refresh_button.setEnabled(False)
        self.position_refresh_button.setText("Refreshing prices…")
        self.footer.setText(f"Fetching latest 15-minute candles for {len(symbols)} open symbol(s)…")
        self.position_worker=PositionRefreshWorker(symbols)
        self.position_worker.progress.connect(self.position_refresh_progress)
        self.position_worker.completed.connect(self.positions_refreshed)
        self.position_worker.start()

    def position_refresh_progress(self,completed,total,symbol):
        self.footer.setText(f"Refreshing open positions · {completed}/{total} · {symbol}")

    def positions_refreshed(self,results):
        self.position_refresh_button.setEnabled(True)
        self.position_refresh_button.setText("Refresh prices · 15m")
        updated=0; closed=[]; errors=[]
        for result in results:
            if result.get("error"):
                errors.append(f'{result["symbol"]}: {result["error"]}')
                continue
            bars=result.get("bars") or []
            if not bars:
                errors.append(f'{result["symbol"]}: no candle returned')
                continue
            bar=bars[-1]; price=float(bar["close"])
            try:
                events=self.store.mark_symbol(result["symbol"],price,float(bar["low"]),float(bar["high"]),
                    quote_to_account_rate=self.quote_rate(result["symbol"],price),open_price=float(bar["open"]),
                    bar_time=bar["time"])
                updated+=1
                closed.extend((result["symbol"],event) for event in events)
            except (TypeError,ValueError) as exc:
                errors.append(f'{result["symbol"]}: {exc}')
        self.refresh_all()
        details=[f"Updated {updated} symbol(s)."]
        if closed:
            details.append(f"Automatically closed {len(closed)} position(s) at protective levels.")
        if errors:
            details.append(f"{len(errors)} symbol(s) could not be refreshed: "+"; ".join(errors[:3]))
        self.footer.setText(" · ".join(details))
        if closed:
            QMessageBox.information(self,"Paper protection triggered",
                "\n".join(f"{symbol} · position #{event['id']} · {event['reason']} · P/L USD {event['pnl']:+,.2f}"
                             for symbol,event in closed))

    def refresh_positions(self):
        if not hasattr(self,"positions"):return
        rows=self.store.list_trades("OPEN"); self.positions.setRowCount(len(rows))
        for i,r in enumerate(rows):
            vals=[r["id"],r["symbol"],r["side"],f'{r["quantity"]:,.6f}',f'{r["entry"]:.6f}',
                f'{(r["last_price"] or r["entry"]):.6f}',f'{r["stop"]:.6f}',f'{r["target"]:.6f}',f'USD {self.floating(r):+,.2f}']
            for j,x in enumerate(vals):self.positions.setItem(i,j,QTableWidgetItem(str(x)))

    def refresh_overview(self):
        if not hasattr(self,"overview_table"):return
        rows=self.store.list_trades("OPEN")[:5]; self.overview_table.setRowCount(len(rows))
        for i,r in enumerate(rows):
            vals=[r["symbol"],r["side"],f'{r["quantity"]:,.4f}',f'{r["entry"]:.5f}',
                f'{(r["last_price"] or r["entry"]):.5f}',f'USD {self.floating(r):+,.2f}']
            for j,x in enumerate(vals):self.overview_table.setItem(i,j,QTableWidgetItem(str(x)))

    def refresh_journal(self):
        if not hasattr(self,"journal"):return
        rows=self.store.list_trades("CLOSED")
        pnls=[float(r["pnl"] or 0) for r in rows]
        wins=[x for x in pnls if x>0]; losses=[x for x in pnls if x<0]
        net=sum(pnls); pf=(sum(wins)/abs(sum(losses))) if losses else (float("inf") if wins else 0.0)
        win_rate=(len(wins)/len(pnls)*100) if pnls else 0.0
        self.journal_cards[0].set_value(f"USD {net:+,.2f}",color="#58d3a1" if net>=0 else "#f07883")
        self.journal_cards[1].set_value(str(len(rows)),"Closed paper trades")
        self.journal_cards[2].set_value(f"{win_rate:.1f}%",f"{len(wins)} wins · {len(losses)} losses")
        self.journal_cards[3].set_value("∞" if pf==float("inf") else f"{pf:.2f}","Gross profit / gross loss")
        self.journal.setRowCount(len(rows))
        for i,r in enumerate(rows):
            vals=[r["id"],r["created_at"],r["closed_at"],r["symbol"],r["side"],f'{r["quantity"]:,.6f}',
                f'{r["entry"]:.6f}',f'{r["exit"]:.6f}',f'USD {r["pnl"]:+,.2f}']
            for j,x in enumerate(vals):self.journal.setItem(i,j,QTableWidgetItem(str(x)))

    def export_journal_csv(self):
        rows=self.store.list_trades("CLOSED",limit=100000)
        if not rows:
            QMessageBox.information(self,"No closed trades","The journal has no closed trades to export yet."); return
        path,_=QFileDialog.getSaveFileName(self,"Export paper-trade journal","paper_trade_journal.csv","CSV files (*.csv)")
        if not path:return
        fields=["id","created_at","closed_at","symbol","side","quantity","entry","stop","target","exit","pnl","point_value","quote_to_account_rate"]
        try:
            with open(path,"w",newline="",encoding="utf-8-sig") as handle:
                writer=csv.DictWriter(handle,fieldnames=fields,extrasaction="ignore")
                writer.writeheader()
                for trade in rows:writer.writerow(trade)
            QMessageBox.information(self,"Export complete",f"Exported {len(rows)} closed trades.")
        except OSError as exc:QMessageBox.warning(self,"Export failed",str(exc))

    def refresh_challenge(self):
        if not hasattr(self,"challenge"):return
        source="LOCAL PAPER"
        if self.mt5_account:
            account=self.mt5_account; login=str(account["login"])
            key="mt5_profile_"+login+"_"+account["server"].replace(" ","_")
            today_key=datetime.now(ZoneInfo(self.profile.reset_timezone)).date().isoformat()
            if self.store.get_setting(key+"_date")!=today_key:
                self.store.set_setting(key+"_date",today_key)
                self.store.set_setting(key+"_day_start",account["equity"])
            day_start=float(self.store.get_setting(key+"_day_start",account["equity"]))
            old_peak=float(self.store.get_setting(key+"_peak",account["equity"]))
            peak=max(old_peak,account["equity"])
            if peak>old_peak:self.store.set_setting(key+"_peak",peak)
            m={"balance":account["balance"],"equity":account["equity"],"open_positions":len(account["positions"])}
            s=evaluate_account(self.profile,m["balance"],m["equity"],day_start,peak,m["open_positions"],0)
            today=m["equity"]-day_start; source="MT5 READ-ONLY"
            days_text=f"Minimum trading days: not yet synced · configured minimum {s['minimum_trading_days']} (conservative)"
        else:
            m=self.account(); s=self.risk_state(m); today=m["equity"]-self.day_start
            days_text=f"Minimum trading days: {s['trading_days']} / {s['minimum_trading_days']} · {'MET' if s['minimum_trading_days_met'] else 'PENDING'}"
        progress=max(0,min(100,(m["equity"]-self.profile.starting_balance)/
            max(.000001,s["target"]-self.profile.starting_balance)*100))
        status="ENTRY PERMITTED" if s["allowed"] else "ENTRY BLOCKED"
        reasons="\n".join(s["reasons"]) if s["reasons"] else "No account-level guardrail has been breached."
        currency=self.mt5_account["currency"] if self.mt5_account and source=="MT5 READ-ONLY" else "USD"
        self.challenge.setText(f"{status} · {source}\nBalance {currency} {m['balance']:,.2f} · Equity {currency} {m['equity']:,.2f}\n"
            f"Today's P/L {currency} {today:+,.2f} · Daily drawdown {s['daily_drawdown_pct']:.2f}%\n"
            f"Daily floor {currency} {s['daily_floor']:,.2f} · Max loss floor {currency} {s['max_floor']:,.2f}\n"
            f"Profit target {currency} {s['target']:,.2f} · Peak drawdown {s['peak_drawdown_pct']:.2f}%\n"
            f"{days_text} · Reset: {self.profile.reset_timezone}\n\n{reasons}")
        self.progress.setValue(int(progress)); self.progress.setFormat(f"Profit-target progress · {progress:.1f}%")

    def scan_watchlist(self):
        if self.scan_worker and self.scan_worker.isRunning():return
        if not self.watchlist:
            QMessageBox.information(self,"Empty watchlist","Add at least one market before scanning."); return
        timeframe=self.tf.currentText(); payloads={}; symbols_to_scan=list(self.watchlist); self.scan_skipped_symbols=[]
        if self.data_source.currentText()=="MT5 · live":
            if not self.mt5_worker or not self.mt5_worker.isRunning():
                self.scan_status.setText("Connect MT5 before scanning the live feed."); return
            missing=[s for s in self.watchlist if timeframe not in self.mt5_market_data.get(s,{})]
            symbols_to_scan=[s for s in self.watchlist if s not in missing]
            self.scan_skipped_symbols=missing
            if not symbols_to_scan:
                self.scan_status.setText("No mapped MT5 symbols have a ready candle snapshot. Check Connections → Broker symbol map."); return
            payloads={}
            for symbol in symbols_to_scan:
                current=self.mt5_market_data[symbol][timeframe]
                higher={}
                for tf_name in ("1h","4h"):
                    higher_payload=self.mt5_market_data.get(symbol,{}).get(tf_name)
                    if higher_payload:higher[tf_name]=self.mt5_frame(higher_payload["bars"])
                payloads[symbol]={"symbol":symbol,"timeframe":timeframe,"bars":current["bars"],
                    "timestamp":current["bars"][-1]["time"],"frame":self.mt5_frame(current["bars"]),"mtf":higher,
                    "order_flow":self.mt5_order_flow.get(symbol)}
        self.scan_button.setEnabled(False); self.scan_button.setText("Scanning…")
        self.scan_status.setText(f"Scanning {len(symbols_to_scan)} symbols in parallel on {timeframe} data…")
        scan_flow=self.mt5_order_flow if self.data_source.currentText()=="MT5 · live" else {}
        self.scan_worker=WatchlistScanWorker(symbols_to_scan,timeframe,payloads,scan_flow)
        self.scan_worker.progress.connect(self.scan_progress)
        self.scan_worker.completed.connect(self.scan_complete)
        self.scan_worker.start()

    def scan_progress(self,completed,total,symbol):
        self.scan_status.setText(f"Scanning {completed}/{total} · {symbol} · request is running in background.")

    def scan_complete(self,results):
        self.scan_button.setEnabled(True); self.scan_button.setText("Scan watchlist")
        successful=0; blocked=0; failed=0
        results=rank_opportunities(results,minimum_score=70)
        row_by_symbol={self.market_table.item(i,0).text():i for i in range(self.market_table.rowCount())}
        for result in results:
            row=row_by_symbol.get(result["symbol"])
            if row is None:continue
            if result.get("error"):
                failed+=1
                self.market_table.setItem(row,7,QTableWidgetItem("Error"))
                self.market_table.item(row,7).setToolTip(result["error"])
                self.market_table.item(row,7).setForeground(QColor("#e6bd71"))
                self.market_table.setItem(row,8,QTableWidgetItem("Unavailable"))
                self.market_table.setItem(row,9,QTableWidgetItem("—"))
                continue
            successful+=1
            if result["action"]=="WAIT":blocked+=1
            values=[f'{result["price"]:.6f}',f'{result["rsi"]:.1f}',f'{result["score"]:.0f}/100',
                    result["bias"],result["action"]]
            for column,value in zip(range(3,8),values):
                self.market_table.setItem(row,column,QTableWidgetItem(value))
            action_item=self.market_table.item(row,7)
            action_item.setToolTip("Higher-timeframe: "+result["mtf"]+"\nNews: "+result["news"]+"\n\n"+result["reason"])
            flow=result.get("order_flow",{})
            if flow.get("available"):
                flow_text="Δ {:+.2f} · {:+.0%}".format(float(flow.get("delta",0)),float(flow.get("imbalance",0)))
            else:
                flow_text="Unavailable"
            flow_item=QTableWidgetItem(flow_text); flow_item.setToolTip(flow.get("reason","No classified trade flow."))
            self.market_table.setItem(row,8,flow_item)
            rank=result.get("opportunity_rank")
            rank_item=QTableWidgetItem("#"+str(rank) if rank is not None else "—")
            rank_item.setToolTip(result.get("rank_status","Not qualified / blocked"))
            self.market_table.setItem(row,9,rank_item)
            color="#58d3a1" if result["action"]=="LONG" else "#f07883" if result["action"]=="SHORT" else "#e6bd71"
            action_item.setForeground(QColor(color))
        ranked_count=sum(1 for x in results if x.get("opportunity_rank") is not None)
        ready_count=sum(1 for x in results if x.get("opportunity_rank") is not None and x.get("action")==x.get("bias"))
        skipped=getattr(self,"scan_skipped_symbols",[])
        skipped_note=f" · {len(skipped)} symbols not mapped/ready in MT5" if skipped else ""
        self.scan_status.setText(f"Scan complete · {successful} analysed · {ranked_count} potential setups ranked · {ready_count} passed current safety gates · {blocked} held at WAIT · {failed} data errors{skipped_note}. Scores are confluence points, not probabilities.")
        self.footer.setText("Watchlist scan complete. A directional bias is not an instruction to trade.")

    def add_market_row(self,symbol):
        row=self.market_table.rowCount(); self.market_table.insertRow(row)
        from config.instruments import get_instrument_spec
        spec=get_instrument_spec(symbol); asset=spec.asset_class.title() if spec else market_group(symbol)
        values=[symbol,LABELS.get(symbol,symbol),asset,"—","—","—","—","Not scanned"]
        for j,value in enumerate(values):self.market_table.setItem(row,j,QTableWidgetItem(str(value)))

    def load_market_group(self):
        group=self.universe_combo.currentText()
        try:
            symbols=symbols_for_group(group)
        except ValueError as exc:
            QMessageBox.warning(self,"Unknown market group",str(exc)); return
        added=0
        for symbol in symbols:
            if symbol in self.watchlist: continue
            self.watchlist.append(symbol)
            self.watch.addItem(f"{LABELS.get(symbol,symbol)} · {symbol}")
            self.add_market_row(symbol); self.symbol.addItem(symbol); added+=1
        self.store.set_setting("watchlist",self.watchlist)
        self.scan_status.setText(f"Loaded {added} new symbols from {group}. Set the correct feed and broker symbol mapping before scanning.")

    def add_watch(self):
        symbol=self.symbol_entry.text().strip().upper()
        if not symbol or symbol in self.watchlist:return
        self.watchlist.append(symbol); self.store.set_setting("watchlist",self.watchlist)
        self.watch.addItem(f"{LABELS.get(symbol,symbol)} · {symbol}"); self.add_market_row(symbol); self.symbol.addItem(symbol); self.symbol_entry.clear()

    def remove_watch(self):
        row=self.watch.currentRow()
        if row<0:return
        symbol=self.watchlist.pop(row); self.watch.takeItem(row); self.market_table.removeRow(row)
        idx=self.symbol.findText(symbol)
        if idx>=0:self.symbol.removeItem(idx)
        self.store.set_setting("watchlist",self.watchlist)

    def watch_selected(self,row):
        if 0<=row<len(self.watchlist):
            idx=self.symbol.findText(self.watchlist[row])
            if idx>=0:self.symbol.setCurrentIndex(idx)

    def analyse_selected(self):
        row=self.market_table.currentRow()
        if row<0:return
        symbol=self.market_table.item(row,0).text(); idx=self.symbol.findText(symbol)
        if idx>=0:self.symbol.setCurrentIndex(idx)
        self.navigate(0); self.fetch_selected()

def main():
    app=QApplication(sys.argv); app.setStyle("Fusion"); app.setFont(QFont("Segoe UI",10))
    window=MainWindow(); window.show(); return app.exec()

if __name__=="__main__":raise SystemExit(main())
