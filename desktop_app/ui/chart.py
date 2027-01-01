"""Custom Qt candle chart with optional EMA overlays."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor,QPainter,QPen,QFont
from PySide6.QtWidgets import QWidget

class CandleChart(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.bars=[]; self.ema20=[]; self.ema50=[]; self.crosshair=None
        self.setMinimumHeight(300); self.setMouseTracking(True)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent,True)
        self.setAutoFillBackground(False)

    def set_data(self,bars,ema20=None,ema50=None):
        self.bars=list(bars or [])[-100:]
        self.ema20=list(ema20 or [])[-100:]
        self.ema50=list(ema50 or [])[-100:]
        self.update()

    def set_live_price(self,price):
        if not self.bars or price<=0:return
        last=self.bars[-1]
        last["close"]=float(price)
        last["high"]=max(float(last["high"]),float(price))
        last["low"]=min(float(last["low"]),float(price))
        self.update()

    def paintEvent(self,event):
        p=QPainter(self)
        p.fillRect(self.rect(),QColor("#0c131b"))
        r=self.rect().adjusted(54,18,-18,-34)
        if len(self.bars)<2:
            p.setPen(QColor("#8996ad"))
            p.drawText(r,Qt.AlignmentFlag.AlignCenter,"Waiting for validated OHLC candles")
            return
        lo=min(float(x["low"]) for x in self.bars)
        hi=max(float(x["high"]) for x in self.bars)
        span=max(hi-lo,1e-12); pad=span*.08; lo-=pad; hi+=pad; span=hi-lo
        def y(v): return int(r.bottom()-(float(v)-lo)/span*r.height())
        p.setPen(QPen(QColor("#1e2a36"),1))
        p.setFont(QFont("Segoe UI",8))
        for i in range(5):
            val=hi-i*span/4; yy=y(val)
            p.drawLine(r.left(),yy,r.right(),yy)
            p.setPen(QColor("#8795ad")); p.drawText(4,yy+4, f"{val:.5f}")
            p.setPen(QPen(QColor("#24314b"),1))
        n=len(self.bars); step=r.width()/n; body=max(3,min(10,int(step*.58)))
        for i,b in enumerate(self.bars):
            x=int(r.left()+(i+.5)*step)
            up=float(b["close"])>=float(b["open"])
            color=QColor("#22c995") if up else QColor("#f06473")
            p.setPen(QPen(color,1.2)); p.drawLine(x,y(b["high"]),x,y(b["low"]))
            top=min(y(b["open"]),y(b["close"])); height=max(2,abs(y(b["open"])-y(b["close"])))
            p.fillRect(x-body//2,top,body,height,color)
        for vals,color in ((self.ema20,QColor("#5f91ff")),(self.ema50,QColor("#e6b85c"))):
            if len(vals)<2: continue
            p.setPen(QPen(color,1.7))
            points=[]
            # Overlay arrays align to the latest candles even when EMA warm-up is incomplete.
            tail=vals[-n:]
            offset=n-len(tail)
            for j,v in enumerate(tail):
                x=int(r.left()+(offset+j+.5)*step); points.append((x,y(v)))
            for a,b in zip(points,points[1:]): p.drawLine(a[0],a[1],b[0],b[1])
        if self.crosshair is not None:
            cx,cy=self.crosshair
            if r.contains(cx,cy):
                p.setPen(QPen(QColor("#7890ad"),1,Qt.PenStyle.DashLine))
                p.drawLine(cx,r.top(),cx,r.bottom()); p.drawLine(r.left(),cy,r.right(),cy)
                cross_value=hi-(cy-r.top())/max(1,r.height())*span
                p.fillRect(r.right()-76,cy-10,76,20,QColor("#263d58"))
                p.setPen(QColor("#f2f6fb")); p.setFont(QFont("Segoe UI",8,QFont.Weight.Bold))
                p.drawText(r.right()-72,cy+4,f"{cross_value:.5f}")
        p.setPen(QColor("#8795ad"))
        for i,label in enumerate(("EMA 20","EMA 50")):
            color=QColor("#5f91ff") if i==0 else QColor("#e6b85c")
            p.setPen(QPen(color,2)); p.drawLine(r.left()+i*85,r.bottom()+20,r.left()+i*85+18,r.bottom()+20)
            p.setPen(QColor("#8795ad")); p.drawText(r.left()+i*85+24,r.bottom()+24,label)
        p.setPen(QColor("#6f7f99")); p.drawText(r.right()-100,r.bottom()+24,f"{n} candles")

    def mouseMoveEvent(self,event):
        point=event.position().toPoint()
        plot=self.rect().adjusted(54,18,-18,-34)
        if len(self.bars)>=2 and plot.contains(point):
            self.crosshair=(point.x(),point.y())
            index=min(len(self.bars)-1,max(0,int((point.x()-plot.left())/max(1,plot.width())*len(self.bars))))
            bar=self.bars[index]
            self.setToolTip(
                f"{bar.get('time','')}\\n"
                f"O {float(bar['open']):.6f}  H {float(bar['high']):.6f}\\n"
                f"L {float(bar['low']):.6f}  C {float(bar['close']):.6f}"
            )
        else:
            self.crosshair=None; self.setToolTip("")
        self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self,event):
        self.crosshair=None; self.setToolTip(""); self.update()
        super().leaveEvent(event)

class EquityCurve(QWidget):
    """Compact equity curve chart for historical simulations."""
    def __init__(self,parent=None):
        super().__init__(parent); self.values=[]; self.setMinimumHeight(210)
    def set_values(self,values):
        self.values=[float(v) for v in values]; self.update()
    def paintEvent(self,event):
        p=QPainter(self)
        p.fillRect(self.rect(),QColor("#0c131b"))
        r=self.rect().adjusted(54,15,-18,-25)
        if len(self.values)<2:
            p.setPen(QColor("#8996ad")); p.drawText(r,Qt.AlignmentFlag.AlignCenter,"Run a backtest to view the equity curve"); return
        lo=min(self.values); hi=max(self.values); pad=max((hi-lo)*.12,abs(hi)*.001,1e-8); lo-=pad; hi+=pad; span=hi-lo
        p.setPen(QPen(QColor("#24314b"),1))
        for i in range(5):
            yy=int(r.top()+i*r.height()/4); val=hi-i*span/4
            p.drawLine(r.left(),yy,r.right(),yy); p.setPen(QColor("#8795ad")); p.drawText(3,yy+4,f"{val:,.0f}"); p.setPen(QPen(QColor("#24314b"),1))
        pts=[]
        for i,value in enumerate(self.values):
            x=int(r.left()+i*r.width()/(len(self.values)-1)); y=int(r.bottom()-(value-lo)/span*r.height()); pts.append((x,y))
        p.setPen(QPen(QColor("#5c8cff"),2))
        for a,b in zip(pts,pts[1:]):p.drawLine(a[0],a[1],b[0],b[1])
        p.setPen(QColor("#9baac2")); p.drawText(r.left(),r.bottom()+18,f"{self.values[0]:,.2f}")
        p.drawText(r.right()-90,r.bottom()+18,f"{self.values[-1]:,.2f}")
