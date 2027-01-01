"""SQLite persistence for local settings and paper positions."""
import json
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

class Store:
    def __init__(self, path=None):
        self.path=Path(path or Path.home()/".aifx_trading_desk"/"desk.sqlite3")
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("""CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY, value TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT, symbol TEXT NOT NULL,
                side TEXT NOT NULL, quantity REAL NOT NULL, entry REAL NOT NULL,
                stop REAL NOT NULL, target REAL NOT NULL, status TEXT NOT NULL DEFAULT 'OPEN',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, closed_at TEXT,
                exit REAL, pnl REAL, last_price REAL, point_value REAL NOT NULL DEFAULT 1.0)""")
            # Upgrade databases created by the initial MVP without destroying user data.
            columns={row[1] for row in db.execute("PRAGMA table_info(trades)")}
            for name,sql in (("last_price","ALTER TABLE trades ADD COLUMN last_price REAL"),
                             ("point_value","ALTER TABLE trades ADD COLUMN point_value REAL NOT NULL DEFAULT 1.0")):
                if name not in columns: db.execute(sql)
            db.execute("CREATE INDEX IF NOT EXISTS idx_trades_status ON trades(status)")
            db.execute("CREATE INDEX IF NOT EXISTS idx_trades_symbol ON trades(symbol)")

    def connect(self):
        db=sqlite3.connect(self.path, timeout=10)
        db.row_factory=sqlite3.Row
        return db

    def get_setting(self,key,default=None):
        with self.connect() as db: row=db.execute("SELECT value FROM settings WHERE key=?",(key,)).fetchone()
        return json.loads(row["value"]) if row else default

    def set_setting(self,key,value):
        with self.connect() as db:
            db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)",(key,json.dumps(value)))

    def open_trade(self,symbol,side,quantity,entry,stop,target,point_value=1.0):
        if not symbol or side not in {"BUY","SELL"}: raise ValueError("A symbol and BUY/SELL side are required.")
        values=(quantity,entry,stop,target,point_value)
        if not all(isinstance(x,(int,float)) and x>0 for x in values):
            raise ValueError("Quantity, prices and point value must be positive.")
        if side=="BUY" and not stop<entry<target: raise ValueError("BUY requires stop < entry < target.")
        if side=="SELL" and not target<entry<stop: raise ValueError("SELL requires target < entry < stop.")
        with self.connect() as db:
            cur=db.execute("""INSERT INTO trades(symbol,side,quantity,entry,stop,target,last_price,point_value)
                VALUES(?,?,?,?,?,?,?,?)""",(symbol,side,quantity,entry,stop,target,entry,point_value))
            return cur.lastrowid

    def list_trades(self,status=None,limit=500):
        sql="SELECT * FROM trades"; args=[]
        if status:
            sql+=" WHERE status=?"; args.append(status)
        sql+=" ORDER BY id DESC LIMIT ?"; args.append(limit)
        with self.connect() as db: return [dict(r) for r in db.execute(sql,args).fetchall()]

    def trades(self,limit=100):
        """Legacy tuple view retained for compatibility with the first UI."""
        return [tuple(r[k] for k in ("id","symbol","side","quantity","entry","stop","target","status","created_at","exit","pnl"))
                for r in self.list_trades(limit=limit)]

    def update_mark(self,trade_id,price):
        if price<=0: raise ValueError("Mark price must be positive.")
        with self.connect() as db:
            db.execute("UPDATE trades SET last_price=? WHERE id=? AND status='OPEN'",(price,trade_id))

    def close_trade(self,trade_id,exit_price,pnl=None):
        if exit_price<=0: raise ValueError("Exit price must be positive.")
        with self.connect() as db:
            row=db.execute("SELECT * FROM trades WHERE id=? AND status='OPEN'",(trade_id,)).fetchone()
            if row is None: raise ValueError("Open paper trade not found.")
            if pnl is None:
                direction=1 if row["side"]=="BUY" else -1
                pnl=direction*(exit_price-row["entry"])*row["quantity"]*row["point_value"]
            now=datetime.now(timezone.utc).isoformat()
            db.execute("UPDATE trades SET status='CLOSED',closed_at=?,exit=?,last_price=?,pnl=? WHERE id=?",
                       (now,exit_price,exit_price,pnl,trade_id))
            return float(pnl)

    def mark_symbol(self,symbol,last_price,low=None,high=None):
        """Mark positions and conservatively simulate stop/target exits on a candle.

        When one candle touches both stop and target, the stop is assumed first.
        This is intentionally conservative because intrabar order is unknown.
        """
        if last_price<=0: return []
        closed=[]
        with self.connect() as db:
            rows=db.execute("SELECT * FROM trades WHERE symbol=? AND status='OPEN'",(symbol,)).fetchall()
            for row in rows:
                side=row["side"]; stop=row["stop"]; target=row["target"]
                stop_hit=(low is not None and low<=stop) if side=="BUY" else (high is not None and high>=stop)
                target_hit=(high is not None and high>=target) if side=="BUY" else (low is not None and low<=target)
                exit_price=stop if stop_hit else target if target_hit else None
                if exit_price is not None:
                    direction=1 if side=="BUY" else -1
                    pnl=direction*(exit_price-row["entry"])*row["quantity"]*row["point_value"]
                    now=datetime.now(timezone.utc).isoformat()
                    db.execute("UPDATE trades SET status='CLOSED',closed_at=?,exit=?,last_price=?,pnl=? WHERE id=?",
                               (now,exit_price,exit_price,pnl,row["id"]))
                    closed.append({"id":row["id"],"exit":exit_price,"pnl":pnl,"reason":"STOP" if stop_hit else "TARGET"})
                else:
                    db.execute("UPDATE trades SET last_price=? WHERE id=?",(last_price,row["id"]))
        return closed

    def account_metrics(self,starting_balance):
        rows=self.list_trades()
        realized=sum(float(r["pnl"] or 0) for r in rows if r["status"]=="CLOSED")
        unrealized=0.0
        for r in rows:
            if r["status"]=="OPEN" and r["last_price"] is not None:
                direction=1 if r["side"]=="BUY" else -1
                unrealized+=direction*(r["last_price"]-r["entry"])*r["quantity"]*r["point_value"]
        balance=float(starting_balance)+realized
        return {"starting_balance":float(starting_balance),"realized_pnl":realized,
                "unrealized_pnl":unrealized,"balance":balance,"equity":balance+unrealized,
                "open_positions":sum(1 for r in rows if r["status"]=="OPEN"),
                "closed_trades":sum(1 for r in rows if r["status"]=="CLOSED")}
