"""Central settings. Environment variables may override safe defaults."""
from __future__ import annotations
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROJECT_NAME = "AI Multi-Market Trading Agent"
VERSION = "1.0.0"

# Safety is deliberately hard-coded: this project has no live-broker execution.
TRADING_MODE = "PAPER"
LIVE_TRADING_ENABLED = False

INITIAL_CAPITAL = float(os.getenv("INITIAL_CAPITAL", "10000"))
RISK_PER_TRADE = float(os.getenv("RISK_PER_TRADE", "0.005"))  # 0.5% default
MAX_OPEN_POSITIONS = int(os.getenv("MAX_OPEN_POSITIONS", "3"))
MAX_DAILY_LOSS = float(os.getenv("MAX_DAILY_LOSS", "0.02"))  # 2% of start-of-day equity
MAX_DRAWDOWN = float(os.getenv("MAX_DRAWDOWN", "0.10"))
MIN_RISK_REWARD = float(os.getenv("MIN_RISK_REWARD", "2.0"))
MINIMUM_SIGNAL_SCORE = float(os.getenv("MINIMUM_SIGNAL_SCORE", "70"))

NEWS_FILTER_ENABLED = os.getenv("NEWS_FILTER_ENABLED", "true").lower() in {"1", "true", "yes"}
NEWS_BLOCK_BEFORE_MINUTES = int(os.getenv("NEWS_BLOCK_BEFORE_MINUTES", "30"))
NEWS_BLOCK_AFTER_MINUTES = int(os.getenv("NEWS_BLOCK_AFTER_MINUTES", "30"))
NEWS_DATA_UNAVAILABLE_ACTION = "WAIT"  # fail closed while a verified calendar feed is absent

ENTRY_TIMEFRAME = "15m"
CONFIRMATION_TIMEFRAME = "1h"
TREND_TIMEFRAME = "4h"
REQUIRE_MULTI_TIMEFRAME_CONFIRMATION = True
DATA_PROVIDER = "yfinance"
DATA_CACHE_ENABLED = False
DATA_DIR = PROJECT_ROOT / "data" / "cache"
PAPER_LEDGER_PATH = PROJECT_ROOT / "portfolio" / "paper_ledger.json"
LOG_PATH = PROJECT_ROOT / "logs" / "agent.log"

# Yahoo intraday history is limited and can be delayed. 4h is resampled from 1h.
YAHOO_PERIODS = {"15m": "60d", "1h": "730d", "4h": "730d", "1d": "max"}
YAHOO_INTERVALS = {"15m": "15m", "1h": "60m", "4h": "60m", "1d": "1d"}

MARKETS = {
    "forex": ["EURUSD=X", "GBPUSD=X", "JPY=X", "AUDUSD=X", "NZDUSD=X", "CAD=X", "CHF=X"],
    "metals": ["GC=F", "SI=F", "XAUUSD", "XAGUSD"],
    "energy": ["CL=F", "BZ=F", "NG=F", "USOIL", "UKOIL"],
    "indices": ["ES=F", "NQ=F", "YM=F", "RTY=F", "^NDX", "^GSPC", "^DJI", "^GDAXI", "NAS100", "US500", "US30"],
    "crypto": ["BTC-USD", "ETH-USD", "SOL-USD"],
}

ALL_SYMBOLS = [symbol for group in MARKETS.values() for symbol in group]
