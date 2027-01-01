"""Market-data adapter using the repository's validated Yahoo provider."""
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))

def fetch_frame(symbol,timeframe="15m"):
    try:
        from data.provider import YahooFinanceProvider
        return YahooFinanceProvider().fetch_ohlcv(symbol,timeframe)
    except Exception as exc:
        raise RuntimeError(str(exc)) from exc

def fetch_market_data(symbol,timeframe="15m"):
    frame=fetch_frame(symbol,timeframe)
    bars=[]
    for stamp,row in frame.tail(160).iterrows():
        bars.append({"time":str(stamp),"open":float(row["Open"]),"high":float(row["High"]),
                     "low":float(row["Low"]),"close":float(row["Close"]),
                     "volume":float(row.get("Volume",0) or 0)})
    if not bars: raise RuntimeError(f"No candles received for {symbol}.")
    return {"symbol":symbol,"timeframe":timeframe,"bars":bars,
            "timestamp":str(frame.index[-1]),"frame":frame}

def fetch_closes(symbol,timeframe="15m"):
    payload=fetch_market_data(symbol,timeframe)
    return [x["close"] for x in payload["bars"]],payload["timestamp"]
