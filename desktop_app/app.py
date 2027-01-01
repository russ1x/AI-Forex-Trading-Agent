"""PySide6 desktop workstation for the AI Trading Desk MVP."""
from __future__ import annotations
import sys
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QFont
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QFrame, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QGridLayout, QStackedWidget, QComboBox, QDoubleSpinBox,
    QSpinBox, QLineEdit, QTableWidget, QTableWidgetItem, QMessageBox, QHeaderView,
    QProgressBar, QFormLayout, QGroupBox)

from desktop_app.core.market_data import fetch_closes
from desktop_app.core.signals import analyze_closes
from desktop_app.core.risk import RiskProfile, evaluate_account, position_size
from desktop_app.core.storage import Store

DARK = """
QWidget { background:#0b1020; color:#e8edf7; font-family:'Segoe UI'; font-size:13px; }
QFrame#Sidebar { background:#10182b; border-right:1px solid #202b43; }
QLabel#Brand { color:#ffffff; font-size:18px; font-weight:700; }
QLabel#Muted { color:#8996ad; }
QLabel#Metric { color:#ffffff; font-size:25px; font-weight:700; }
QLabel#PageTitle { color:#ffffff; font-size:24px; font-weight:700; }
QFrame#Panel, QGroupBox { background:#111a2e; border:1px solid #24314b; border-radius:12px; }
QGroupBox { margin-top:12px; padding:14px; font-weight:600; }
QGroupBox::title { subcontrol-origin:margin; left:12px; padding:0 5px; color:#a9b7d0; }
QPushButton { background:#1b2943; border:1px solid #2b3b5b; border-radius:8px; padding:10px 14px; color:#e8edf7; }
QPushButton:hover { background:#263958; }
QPushButton#Primary { background:#3868f5; border-color:#3868f5; color:white; font-weight:600; }
QPushButton#Primary:hover { background:#4c79ff; }
QPushButton#Nav { text-align:left; background:transparent; border:0; padding:12px; color:#9eacc4; }
QPushButton#Nav:checked { background:#1c2a45; color:#ffffff; border-left:3px solid #5b82ff; }
QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox { background:#0c1426; border:1px solid #2a3854; border-radius:7px; padding:8px; min-height:20px; }
QTableWidget { background:#0e1729; border:1px solid #24314b; border-radius:8px; gridline-color:#24314b; }
QHeaderView::section { background:#17233a; color:#9eacc4; padding:8px; border:0; }
QProgressBar { background:#0b1222; border:0; border-radius:5px; text-align:center; height:9px; }
QProgressBar::chunk { background:#4b79ff; border-radius:5px; }
"""

class PriceChart(QWidget):
    def __init__(self):
        super().__init__(); self.values=[]; self.setMinimumHeight(220)
    def set_values(self, values): self.values=list(values[-80:]); self.update()
    def paintEvent(self, event):
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect=self.rect().adjusted(18,16,-18,-22)
        p.setPen(QPen(QColor("#24314b"),1))
        for i in range(5):
            y=rect.top()+i*rect.height()/4; p.drawLine(rect.left(),int(y),rect.right(),int(y))
        if len(self.values)<2:
            p.setPen(QColor("#8996ad")); p.drawText(rect,Qt.AlignmentFlag.AlignCenter,"Fetch market data to display price history")
            return
        lo=min(self.values); hi=max(self.values); span=max(hi-lo,1e-9)
        pts=[]
        for i,v in enumerate(self.values):
            x=rect.left()+i*rect.width()/(len(self.values)-1)
            y=rect.bottom()-(v-lo)/span*rect.height()
            pts.append((int(x),int(y)))
        p.setPen(QPen(QColor("#5d8bff"),2))
        for a,b in zip(pts,pts[1:]): p.drawLine(a[0],a[1],b[0],b[1])
        p.setPen(QColor("#8996ad")); p.drawText(rect.left(),rect.bottom()+18,f"{lo:.5f}")
        p.drawText(rect.right()-85,rect.bottom()+18,f"{hi:.5f}")

class FetchWorker(QThread):
    done=Signal(object,object)
    def __init__(self,symbol): super().__init__(); self.symbol=symbol
    def run(self):
        try:
            values, stamp=fetch_closes(self.symbol)
            self.done.emit((values,stamp),None)
        except Exception as exc: self.done.emit(None,str(exc))

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("AI Trading Desk"); self.resize(1440,900)
        self.store=Store(); self.values=[]; self.analysis=None; self.profile=self.load_profile()
        self.balance=float(self.store.get_setting("paper_balance",self.profile.starting_balance))
        self.peak=float(self.store.get_setting("paper_peak",self.balance))
        self.day_start=float(self.store.get_setting("paper_day_start",self.balance))
        self.build()
        self.refresh_journal(); self.refresh_risk()

    def load_profile(self):
        raw=self.store.get_setting("risk_profile",{})
        try: return RiskProfile(**raw)
        except Exception: return RiskProfile()

    def save_profile(self):
        p=RiskProfile(self.starting.value(),self.daily.value(),self.maxloss.value(),self.target.value(),
                      self.risk.value(),self.maxpos.value(),self.drawmode.currentText().lower())
        try: p.validate()
        except ValueError as exc: QMessageBox.warning(self,"Invalid profile",str(exc)); return
        self.profile=p; self.store.set_setting("risk_profile",p.__dict__)
        QMessageBox.information(self,"Saved","Risk profile saved locally.")
        self.refresh_risk()

    def build(self):
        root=QWidget(); layout=QHBoxLayout(root); layout.setContentsMargins(0,0,0,0); layout.setSpacing(0)
        side=QFrame(); side.setObjectName("Sidebar"); side.setFixedWidth(220); sv=QVBoxLayout(side); sv.setContentsMargins(16,24,16,16)
        brand=QLabel("◈  AI TRADING DESK"); brand.setObjectName("Brand"); sv.addWidget(brand)
        sub=QLabel("RESEARCH TERMINAL  •  PAPER"); sub.setObjectName("Muted"); sv.addWidget(sub); sv.addSpacing(28)
        self.stack=QStackedWidget()
        self.nav=[]
        for label,index in [("Overview",0),("Risk profile",1),("Paper journal",2),("Settings",3)]:
            b=QPushButton(label); b.setObjectName("Nav"); b.setCheckable(True); b.clicked.connect(lambda checked=False,i=index:self.navigate(i))
            self.nav.append(b); sv.addWidget(b)
        sv.addStretch()
        safe=QLabel("● LIVE TRADING DISABLED\nAll orders are simulated."); safe.setStyleSheet("color:#6bd6a4; line-height:1.5;"); sv.addWidget(safe)
        layout.addWidget(side); content=QWidget(); cv=QVBoxLayout(content); cv.setContentsMargins(28,24,28,24); cv.setSpacing(18)
        top=QHBoxLayout(); title=QLabel("Trading workspace"); title.setObjectName("PageTitle"); top.addWidget(title); top.addStretch()
        self.clock=QLabel("PAPER ENVIRONMENT"); self.clock.setObjectName("Muted"); top.addWidget(self.clock); cv.addLayout(top)
        self.pages=[self.dashboard_page(),self.profile_page(),self.journal_page(),self.settings_page()]
        for page in self.pages:self.stack.addWidget(page)
        cv.addWidget(self.stack); layout.addWidget(content,1); self.setCentralWidget(root); self.setStyleSheet(DARK); self.navigate(0)

    def panel(self,title,subtitle=None):
        f=QFrame(); f.setObjectName("Panel"); v=QVBoxLayout(f); v.setContentsMargins(18,16,18,16)
        h=QLabel(title); h.setStyleSheet("font-size:15px;font-weight:650;color:#f2f5fb"); v.addWidget(h)
        if subtitle:
            s=QLabel(subtitle); s.setObjectName("Muted"); v.addWidget(s)
        return f,v

    def metric(self,caption,value):
        f,v=self.panel(caption); x=QLabel(value); x.setObjectName("Metric"); v.addWidget(x); return f,x

    def dashboard_page(self):
        page=QWidget(); v=QVBoxLayout(page); v.setContentsMargins(0,0,0,0); v.setSpacing(16)
        bar=QHBoxLayout(); self.symbol=QComboBox(); self.symbol.addItems(["EURUSD=X","GBPUSD=X","JPY=X","GC=F","CL=F","ES=F","NQ=F","BTC-USD","ETH-USD"])
        self.timeframe=QComboBox(); self.timeframe.addItems(["15m","1h","4h","1d"])
        fetch=QPushButton("Fetch market data"); fetch.setObjectName("Primary"); fetch.clicked.connect(self.fetch_market)
        bar.addWidget(QLabel("Market")); bar.addWidget(self.symbol); bar.addWidget(QLabel("Timeframe")); bar.addWidget(self.timeframe); bar.addStretch(); bar.addWidget(fetch); v.addLayout(bar)
        cards=QHBoxLayout()
        self.price_card,self.price_value=self.metric("LAST PRICE","—")
        self.signal_card,self.signal_value=self.metric("RULE SIGNAL","WAIT")
        self.rsi_card,self.rsi_value=self.metric("RSI (14)","—")
        self.score_card,self.score_value=self.metric("RULE SCORE","—")
        for c in [self.price_card,self.signal_card,self.rsi_card,self.score_card]: cards.addWidget(c)
        v.addLayout(cards)
        chart,chartv=self.panel("Price overview","Recent closes from the selected provider. Not a tick chart.")
        self.chart=PriceChart(); chartv.addWidget(self.chart); v.addWidget(chart,2)
        bottom=QHBoxLayout(); reasons,rv=self.panel("Signal reasoning","Transparent indicator conditions")
        self.reasons=QLabel("Fetch data to calculate the current rule-based signal."); self.reasons.setWordWrap(True); self.reasons.setObjectName("Muted"); rv.addWidget(self.reasons); bottom.addWidget(reasons,2)
        trade,tv=self.panel("Paper order ticket","No broker connection. Entries are saved to your local journal.")
        form=QFormLayout(); self.qty=QDoubleSpinBox(); self.qty.setRange(.000001,100000000); self.qty.setDecimals(4); self.qty.setValue(1000)
        self.stop=QDoubleSpinBox(); self.stop.setRange(.000001,100000000); self.stop.setDecimals(6); self.stop.setValue(1.08)
        self.take=QDoubleSpinBox(); self.take.setRange(.000001,100000000); self.take.setDecimals(6); self.take.setValue(1.12)
        form.addRow("Quantity",self.qty); form.addRow("Stop price",self.stop); form.addRow("Target price",self.take); tv.addLayout(form)
        self.open_btn=QPushButton("Open paper position"); self.open_btn.setObjectName("Primary"); self.open_btn.clicked.connect(self.open_paper_trade); tv.addWidget(self.open_btn)
        bottom.addWidget(trade,1); v.addLayout(bottom)
        self.market_status=QLabel("Data not loaded. Yahoo Finance may be delayed or unavailable."); self.market_status.setObjectName("Muted"); v.addWidget(self.market_status)
        return page

    def profile_page(self):
        page=QWidget(); v=QVBoxLayout(page); v.setContentsMargins(0,0,0,0)
        panel,pv=self.panel("Prop-style account profile","These are configurable simulation limits, not an official prop-firm rule preset.")
        form=QFormLayout()
        self.starting=QDoubleSpinBox(); self.starting.setRange(100,100000000); self.starting.setDecimals(2); self.starting.setValue(self.profile.starting_balance)
        self.daily=QDoubleSpinBox(); self.daily.setRange(.1,50); self.daily.setValue(self.profile.daily_loss_pct)
        self.maxloss=QDoubleSpinBox(); self.maxloss.setRange(.1,50); self.maxloss.setValue(self.profile.max_loss_pct)
        self.target=QDoubleSpinBox(); self.target.setRange(.1,100); self.target.setValue(self.profile.profit_target_pct)
        self.risk=QDoubleSpinBox(); self.risk.setRange(.01,5); self.risk.setSingleStep(.05); self.risk.setValue(self.profile.risk_per_trade_pct)
        self.maxpos=QSpinBox(); self.maxpos.setRange(1,50); self.maxpos.setValue(self.profile.max_positions)
        self.drawmode=QComboBox(); self.drawmode.addItems(["Static","Trailing"]); self.drawmode.setCurrentText(self.profile.drawdown_mode.title())
        for label,widget in [("Starting balance (USD)",self.starting),("Daily loss limit (%)",self.daily),("Maximum loss (%)",self.maxloss),("Profit target (%)",self.target),("Risk per trade (%)",self.risk),("Maximum open positions",self.maxpos),("Maximum drawdown model",self.drawmode)]: form.addRow(label,widget)
        pv.addLayout(form); save=QPushButton("Save risk profile"); save.setObjectName("Primary"); save.clicked.connect(self.save_profile); pv.addWidget(save); v.addWidget(panel)
        self.risk_summary=QLabel(); self.risk_summary.setWordWrap(True); self.risk_summary.setStyleSheet("color:#9eacc4;padding:12px"); v.addWidget(self.risk_summary); v.addStretch(); return page

    def journal_page(self):
        page=QWidget(); v=QVBoxLayout(page); v.setContentsMargins(0,0,0,0)
        p,pv=self.panel("Paper trading journal","Trades are stored locally in SQLite on this computer.")
        self.table=QTableWidget(0,10); self.table.setHorizontalHeaderLabels(["ID","Symbol","Side","Qty","Entry","Stop","Target","Status","Exit","P/L"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch); self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers); pv.addWidget(self.table)
        refresh=QPushButton("Refresh journal"); refresh.clicked.connect(self.refresh_journal); pv.addWidget(refresh); v.addWidget(p); return page

    def settings_page(self):
        page=QWidget(); v=QVBoxLayout(page); v.setContentsMargins(0,0,0,0)
        p,pv=self.panel("Application settings")
        info=QLabel("Data source: repository Yahoo Finance adapter\nStorage: local SQLite database\nExecution: paper only\nLive trading: permanently disabled in this desktop MVP\n\nMarket data can be delayed, incomplete or rate-limited. Spot FX has no consolidated global order book. This application does not provide footprint, CVD or institutional order flow.")
        info.setWordWrap(True); info.setStyleSheet("color:#a9b7d0;line-height:1.6"); pv.addWidget(info)
        v.addWidget(p); v.addStretch(); return page

    def navigate(self,index):
        self.stack.setCurrentIndex(index)
        for i,b in enumerate(self.nav): b.setChecked(i==index)
        self.clock.setText(["MARKET OVERVIEW","ACCOUNT CONTROLS","LOCAL TRADE HISTORY","SYSTEM INFORMATION"][index])

    def fetch_market(self):
        self.market_status.setText("Connecting to Yahoo Finance…")
        self.worker=FetchWorker(self.symbol.currentText()); self.worker.done.connect(self.on_market_data); self.worker.start()

    def on_market_data(self,result,error):
        if error:
            self.market_status.setText("Market data unavailable: "+error)
            QMessageBox.warning(self,"Market data unavailable",error); return
        self.values,stamp=result; self.analysis=analyze_closes(self.values); a=self.analysis
        self.chart.set_values(self.values)
        self.price_value.setText(f"{a['price']:.5f}"); self.signal_value.setText(a["direction"])
        self.signal_value.setStyleSheet("color:#6bd6a4" if a["direction"]=="BUY" else "color:#ff777e" if a["direction"]=="SELL" else "color:#f3c969")
        self.rsi_value.setText(f"{a.get('rsi'):.1f}" if a.get("rsi") is not None else "—")
        self.score_value.setText(f"{a['score']}/100")
        self.reasons.setText("\n".join("• "+x for x in a["reasons"])+ "\n\n"+a["disclaimer"])
        self.market_status.setText(f"Updated from Yahoo Finance • {stamp} • {len(self.values)} closes • data may be delayed")
        self.stop.setValue(max(.000001,a["price"]*.995)); self.take.setValue(a["price"]*1.01)

    def open_paper_trade(self):
        if not self.analysis: QMessageBox.information(self,"No market data","Fetch market data before opening a paper position."); return
        side=self.analysis["direction"]
        if side not in {"BUY","SELL"}: QMessageBox.warning(self,"No entry","The current rule signal is WAIT. No paper position was opened."); return
        entry=self.analysis["price"]; stop=self.stop.value(); target=self.take.value()
        if side=="BUY" and not (stop<entry<target): QMessageBox.warning(self,"Invalid levels","For BUY: stop must be below entry and target above entry."); return
        if side=="SELL" and not (target<entry<stop): QMessageBox.warning(self,"Invalid levels","For SELL: target must be below entry and stop above entry."); return
        state=evaluate_account(self.profile,self.balance,self.balance,self.day_start,self.peak,len([r for r in self.store.trades() if r[7]=="OPEN"]))
        if not state["allowed"]: QMessageBox.warning(self,"Risk guard blocked", "\n".join(state["reasons"])); return
        try:
            self.store.open_trade(self.symbol.currentText(),side,self.qty.value(),entry,stop,target)
            self.refresh_journal(); QMessageBox.information(self,"Paper trade saved","Simulated position saved to the local journal. No broker order was sent.")
        except Exception as exc: QMessageBox.warning(self,"Could not save trade",str(exc))

    def refresh_journal(self):
        if not hasattr(self,"table"): return
        rows=self.store.trades(); self.table.setRowCount(len(rows))
        for r,row in enumerate(rows):
            for c,value in enumerate(row):
                if c==9 and value is not None: value=f"{value:.2f}"
                elif isinstance(value,float): value=f"{value:.5f}"
                self.table.setItem(r,c,QTableWidgetItem(str(value if value is not None else "—")))
        self.table.resizeRowsToContents()

    def refresh_risk(self):
        if not hasattr(self,"risk_summary"): return
        state=evaluate_account(self.profile,self.balance,self.balance,self.day_start,self.peak,0)
        self.risk_summary.setText(f"Current simulated balance: ${self.balance:,.2f}\nDaily loss floor: ${state['daily_floor']:,.2f}\nMaximum loss floor: ${state['max_floor']:,.2f}\nProfit target: ${state['target']:,.2f}\nMode: {self.profile.drawdown_mode.title()}")

def main():
    app=QApplication(sys.argv); app.setStyle("Fusion"); window=MainWindow(); window.show(); return app.exec()

if __name__=="__main__": raise SystemExit(main())
