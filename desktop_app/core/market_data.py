"""Market data adapter using the repository's Yahoo provider when available."""
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))

def fetch_closes(symbol, timeframe="15m"):
    try:
        from data.provider import YahooFinanceProvider
        frame=YahooFinanceProvider().fetch_ohlcv(symbol,timeframe)
        return [float(x) for x in frame["Close"].dropna().tolist()], str(frame.index[-1])
    except Exception as exc:
        raise RuntimeError(str(exc)) from exc
