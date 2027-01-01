"""SQLite persistence for profiles, paper positions and the local journal."""
import json, sqlite3, math
from pathlib import Path
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

class Store:
    def __init__(self,path=None):
        self.path=Path(path or Path.home()/".aifx_trading_desk"/"desk.sqlite3")
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY,value TEXT NOT NULL)")
            db.execute("""CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,symbol TEXT NOT NULL,side TEXT NOT NULL,
                quantity REAL NOT NULL,entry REAL NOT NULL,stop REAL NOT NULL,target REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'OPEN',created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                closed_at TEXT,exit REAL,pnl REAL,last_price REAL,point_value REAL NOT NULL DEFAULT 1.0,
                quote_to_account_rate REAL NOT NULL DEFAULT 1.0)""")
            columns={r[1] for r in db.execute("PRAGMA table_info(trades)")}
            migrations=[("last_price","ALTER TABLE trades ADD COLUMN last_price REAL"),
                        ("point_value","ALTER TABLE trades ADD COLUMN point_value REAL NOT NULL DEFAULT 1.0"),
                        ("quote_to_account_rate","ALTER TABLE trades ADD COLUMN quote_to_account_rate REAL NOT NULL DEFAULT 1.0")]
            for name,sql in migrations:
                if name not in columns: db.execute(sql)
            db.execute("CREATE INDEX IF NOT EXISTS idx_trades_status ON trades(status)")
            db.execute("CREATE INDEX IF NOT EXISTS idx_trades_symbol ON trades(symbol)")

    def connect(self):
        db=sqlite3.connect(self.path,timeout=10); db.row_factory=sqlite3.Row; return db

    def get_setting(self,key,default=None):
        with self.connect() as db: row=db.execute("SELECT value FROM settings WHERE key=?",(key,)).fetchone()
        return json.loads(row["value"]) if row else default

    def set_setting(self,key,value):
        with self.connect() as db:
            db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)",(key,json.dumps(value)))

    def open_trade(self,symbol,side,quantity,entry,stop,target,point_value=1.0,quote_to_account_rate=1.0):
        if not symbol or side not in {"BUY","SELL"}: raise ValueError("A symbol and BUY/SELL side are required.")
        values=(quantity,entry,stop,target,point_value,quote_to_account_rate)
        if not all(isinstance(x,(int,float)) and math.isfinite(float(x)) and x>0 for x in values):
            raise ValueError("Trade values and multipliers must be finite positive numbers.")
        if side=="BUY" and not stop<entry<target: raise ValueError("BUY requires stop < entry < target.")
        if side=="SELL" and not target<entry<stop: raise ValueError("SELL requires target < entry < stop.")
        with self.connect() as db:
            cur=db.execute("""INSERT INTO trades(symbol,side,quantity,entry,stop,target,last_price,point_value,quote_to_account_rate)
                VALUES(?,?,?,?,?,?,?,?,?)""",(symbol,side,quantity,entry,stop,target,entry,point_value,quote_to_account_rate))
            return cur.lastrowid

    def list_trades(self,status=None,limit=None):
        sql="SELECT * FROM trades"; args=[]
        if status: sql+=" WHERE status=?"; args.append(status)
        sql+=" ORDER BY id DESC"
        if limit is not None:
            if isinstance(limit,bool) or int(limit)<1: raise ValueError("Limit must be a positive integer or None.")
            sql+=" LIMIT ?"; args.append(int(limit))
        with self.connect() as db: return [dict(r) for r in db.execute(sql,args).fetchall()]

    def trades(self,limit=100):
        return [tuple(r[k] for k in ("id","symbol","side","quantity","entry","stop","target","status","created_at","exit","pnl"))
                for r in self.list_trades(limit=limit)]

    def close_trade(self,trade_id,exit_price,quote_to_account_rate=None):
        if not math.isfinite(float(exit_price)) or exit_price<=0: raise ValueError("Exit price must be finite and positive.")
        with self.connect() as db:
            row=db.execute("SELECT * FROM trades WHERE id=? AND status='OPEN'",(trade_id,)).fetchone()
            if row is None: raise ValueError("Open paper trade not found.")
            rate=float(row["quote_to_account_rate"] or 1.0) if quote_to_account_rate is None else float(quote_to_account_rate)
            if not math.isfinite(rate) or rate<=0:
                raise ValueError("Quote-to-account conversion rate must be finite and positive.")
            direction=1 if row["side"]=="BUY" else -1
            pnl=direction*(exit_price-row["entry"])*row["quantity"]*row["point_value"]*rate
            db.execute("UPDATE trades SET status='CLOSED',closed_at=?,exit=?,last_price=?,pnl=?,quote_to_account_rate=? WHERE id=?",
                       (datetime.now(timezone.utc).isoformat(),exit_price,exit_price,pnl,rate,trade_id))
            return float(pnl)

    def mark_symbol(self,symbol,last_price,low=None,high=None,quote_to_account_rate=None,open_price=None,bar_time=None):
        if not math.isfinite(float(last_price)) or last_price<=0: raise ValueError("Mark price must be finite and positive.")
        for value in (low,high):
            if value is not None and (not math.isfinite(float(value)) or value<=0):
                raise ValueError("Candle low/high must be finite and positive.")
        if low is not None and high is not None and low>high:
            raise ValueError("Candle low cannot exceed candle high.")
        if open_price is not None and (not math.isfinite(float(open_price)) or float(open_price)<=0):
            raise ValueError("Candle open must be finite and positive.")
        if low is not None and high is not None:
            if not float(low)<=float(last_price)<=float(high):
                raise ValueError("Last price must be inside the candle low/high range.")
            if open_price is not None and not float(low)<=float(open_price)<=float(high):
                raise ValueError("Candle open must be inside the low/high range.")
        if quote_to_account_rate is not None and (not math.isfinite(float(quote_to_account_rate)) or float(quote_to_account_rate)<=0):
            raise ValueError("Quote-to-account conversion rate must be finite and positive.")
        parsed_bar_time=None
        if bar_time is not None:
            try:
                parsed_bar_time=datetime.fromisoformat(str(bar_time).replace("Z","+00:00"))
                if parsed_bar_time.tzinfo is None: parsed_bar_time=parsed_bar_time.replace(tzinfo=timezone.utc)
                else: parsed_bar_time=parsed_bar_time.astimezone(timezone.utc)
            except (TypeError,ValueError) as exc:
                raise ValueError("Candle timestamp must be a valid ISO date/time.") from exc
        closed=[]
        with self.connect() as db:
            rows=db.execute("SELECT * FROM trades WHERE symbol=? AND status='OPEN'",(symbol,)).fetchall()
            for row in rows:
                side=row["side"]
                candle_after_entry=True
                if parsed_bar_time is not None:
                    entry_stamp=datetime.fromisoformat(str(row["created_at"]).replace("Z","+00:00"))
                    if entry_stamp.tzinfo is None: entry_stamp=entry_stamp.replace(tzinfo=timezone.utc)
                    else: entry_stamp=entry_stamp.astimezone(timezone.utc)
                    # Ignore earlier parts of a candle that was already in progress when the trade was opened.
                    candle_after_entry=parsed_bar_time>entry_stamp
                range_low=low if candle_after_entry else None
                range_high=high if candle_after_entry else None
                stop_hit=(range_low is not None and range_low<=row["stop"]) if side=="BUY" else (range_high is not None and range_high>=row["stop"])
                target_hit=(range_high is not None and range_high>=row["target"]) if side=="BUY" else (range_low is not None and range_low<=row["target"])
                # Conservative candle simulation: stop wins if both levels trade.
                # A gap through a stop fills at the candle open, not the stale stop price.
                exit_price=None
                if stop_hit:
                    if open_price is None:
                        exit_price=float(row["stop"])
                    elif side=="BUY":
                        exit_price=min(float(open_price),float(row["stop"]))
                    else:
                        exit_price=max(float(open_price),float(row["stop"]))
                elif target_hit:
                    if open_price is None:
                        exit_price=float(row["target"])
                    elif side=="BUY":
                        exit_price=max(float(open_price),float(row["target"]))
                    else:
                        exit_price=min(float(open_price),float(row["target"]))
                rate=float(quote_to_account_rate if quote_to_account_rate is not None else (row["quote_to_account_rate"] or 1.0))
                if exit_price is not None:
                    # USD/JPY P/L is denominated in JPY and must be converted at the actual exit price.
                    if row["symbol"]=="JPY=X": rate=1.0/exit_price
                    direction=1 if side=="BUY" else -1
                    pnl=direction*(exit_price-row["entry"])*row["quantity"]*row["point_value"]*rate
                    db.execute("""UPDATE trades SET status='CLOSED',closed_at=?,exit=?,last_price=?,pnl=?,quote_to_account_rate=? WHERE id=?""",
                        (datetime.now(timezone.utc).isoformat(),exit_price,exit_price,pnl,rate,row["id"]))
                    closed.append({"id":row["id"],"exit":exit_price,"pnl":pnl,"reason":"STOP" if stop_hit else "TARGET"})
                else:
                    db.execute("UPDATE trades SET last_price=?,quote_to_account_rate=? WHERE id=?",
                               (last_price,rate,row["id"]))
        return closed

    def update_protection_levels(self,trade_id,stop,target):
        """Update stop/target for an open paper position without changing its entry."""
        if not all(math.isfinite(float(x)) and float(x)>0 for x in (stop,target)):
            raise ValueError("Stop and target must be finite positive prices.")
        with self.connect() as db:
            row=db.execute("SELECT * FROM trades WHERE id=? AND status='OPEN'",(trade_id,)).fetchone()
            if row is None: raise ValueError("Open paper trade not found.")
            if row["side"]=="BUY" and not float(stop)<float(row["entry"])<float(target):
                raise ValueError("For BUY, stop must be below entry and target above entry.")
            if row["side"]=="SELL" and not float(target)<float(row["entry"])<float(stop):
                raise ValueError("For SELL, target must be below entry and stop above entry.")
            db.execute("UPDATE trades SET stop=?,target=? WHERE id=?",
                       (float(stop),float(target),trade_id))

    def trading_days(self,timezone_name="UTC"):
        """Count distinct calendar days on which at least one paper trade was opened."""
        zone=ZoneInfo(timezone_name)
        with self.connect() as db:
            rows=db.execute("""SELECT created_at AS stamp FROM trades
                UNION SELECT closed_at AS stamp FROM trades WHERE closed_at IS NOT NULL""").fetchall()
        days=set()
        for row in rows:
            stamp=datetime.fromisoformat(str(row["stamp"]))
            if stamp.tzinfo is None:
                stamp=stamp.replace(tzinfo=timezone.utc)
            days.add(stamp.astimezone(zone).date().isoformat())
        return len(days)

    def account_metrics(self,starting_balance):
        rows=self.list_trades()
        # Older app builds could leave non-finite values in SQLite. Keep those
        # malformed records from poisoning the account snapshot and crashing startup.
        realized=0.0
        unrealized=0.0
        for r in rows:
            if r["status"]=="CLOSED":
                try: pnl=float(r["pnl"] or 0.0)
                except (TypeError,ValueError): continue
                if math.isfinite(pnl): realized+=pnl
            elif r["status"]=="OPEN" and r["last_price"] is not None:
                try:
                    last_price,entry,quantity,point_value,rate=map(float,(
                        r["last_price"],r["entry"],r["quantity"],r["point_value"],
                        r["quote_to_account_rate"] or 1.0))
                except (TypeError,ValueError): continue
                values=(last_price,entry,quantity,point_value,rate)
                if not all(math.isfinite(value) for value in values): continue
                if min(values)<=0: continue
                direction=1 if r["side"]=="BUY" else -1
                unrealized+=direction*(last_price-entry)*quantity*point_value*rate
        try: starting_balance=float(starting_balance)
        except (TypeError,ValueError): starting_balance=10000.0
        if not math.isfinite(starting_balance) or starting_balance<=0: starting_balance=10000.0
        balance=starting_balance+realized
        equity=balance+unrealized
        if not math.isfinite(balance): balance=starting_balance; realized=0.0
        if not math.isfinite(equity): equity=balance; unrealized=0.0
        return {"starting_balance":starting_balance,"realized_pnl":realized,"unrealized_pnl":unrealized,
                "balance":balance,"equity":equity,
                "open_positions":sum(1 for r in rows if r["status"]=="OPEN"),
                "closed_trades":sum(1 for r in rows if r["status"]=="CLOSED")}
