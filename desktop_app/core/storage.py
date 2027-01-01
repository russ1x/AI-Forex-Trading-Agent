"""Small SQLite store for local profiles and paper trades."""
import json, sqlite3
from pathlib import Path

class Store:
    def __init__(self, path=None):
        self.path=Path(path or Path.home()/".aifx_trading_desk"/"desk.sqlite3")
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS trades (id INTEGER PRIMARY KEY AUTOINCREMENT, symbol TEXT, side TEXT, quantity REAL, entry REAL, stop REAL, target REAL, status TEXT DEFAULT 'OPEN', created_at TEXT DEFAULT CURRENT_TIMESTAMP, closed_at TEXT, exit REAL, pnl REAL)")
    def connect(self): return sqlite3.connect(self.path)
    def get_setting(self,key,default=None):
        with self.connect() as db:
            row=db.execute("SELECT value FROM settings WHERE key=?",(key,)).fetchone()
        return json.loads(row[0]) if row else default
    def set_setting(self,key,value):
        with self.connect() as db: db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)",(key,json.dumps(value)))
    def open_trade(self,symbol,side,quantity,entry,stop,target):
        if side not in {"BUY","SELL"} or min(quantity,entry,stop,target)<=0: raise ValueError("Invalid paper trade parameters")
        with self.connect() as db:
            cur=db.execute("INSERT INTO trades(symbol,side,quantity,entry,stop,target) VALUES(?,?,?,?,?,?)",(symbol,side,quantity,entry,stop,target))
            return cur.lastrowid
    def trades(self,limit=100):
        with self.connect() as db: rows=db.execute("SELECT id,symbol,side,quantity,entry,stop,target,status,created_at,exit,pnl FROM trades ORDER BY id DESC LIMIT ?",(limit,)).fetchall()
        return rows
    def close_trade(self,trade_id,exit_price,pnl):
        with self.connect() as db: db.execute("UPDATE trades SET status='CLOSED',closed_at=CURRENT_TIMESTAMP,exit=?,pnl=? WHERE id=? AND status='OPEN'",(exit_price,pnl,trade_id))
