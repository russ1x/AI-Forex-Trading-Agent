"""Yahoo Finance OHLCV adapter. Not a consolidated institutional feed."""
from __future__ import annotations
import logging
import pandas as pd
from config import settings

LOGGER = logging.getLogger(__name__)
REQUIRED_COLUMNS = ["Open", "High", "Low", "Close", "Volume"]

class DataUnavailableError(RuntimeError):
    pass

class YahooFinanceProvider:
    def fetch_ohlcv(self, symbol: str, timeframe: str = "15m") -> pd.DataFrame:
        if timeframe not in settings.YAHOO_PERIODS:
            raise ValueError(f"Unsupported timeframe: {timeframe}")
        interval = settings.YAHOO_INTERVALS[timeframe]
        period = settings.YAHOO_PERIODS[timeframe]
        try:
            import yfinance as yf
        except ImportError as exc:
            raise DataUnavailableError("yfinance is not installed. Run: python -m pip install -r requirements.txt") from exc
        try:
            frame = yf.download(
                tickers=symbol,
                period=period,
                interval=interval,
                auto_adjust=False,
                progress=False,
                threads=False,
                group_by="column",
            )
        except Exception as exc:
            raise DataUnavailableError(f"Yahoo Finance request failed for {symbol}: {exc}") from exc
        if frame is None or frame.empty:
            raise DataUnavailableError(f"No market data returned for {symbol} ({timeframe}).")
        if isinstance(frame.columns, pd.MultiIndex):
            frame.columns = frame.columns.get_level_values(0)
        frame = frame.rename_axis("Timestamp")
        missing = [column for column in REQUIRED_COLUMNS if column not in frame.columns]
        if missing:
            raise DataUnavailableError(f"Missing OHLCV columns for {symbol}: {missing}")
        frame = frame[REQUIRED_COLUMNS].copy()
        for column in REQUIRED_COLUMNS:
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
        frame = frame.dropna(subset=["Open", "High", "Low", "Close"])
        frame = frame[~frame.index.duplicated(keep="last")].sort_index()
        if not isinstance(frame.index, pd.DatetimeIndex):
            raise DataUnavailableError(f"Unexpected timestamp format for {symbol}.")
        if frame.index.tz is None:
            # Yahoo often supplies exchange-local timestamps; localize to UTC only
            # when timezone metadata is absent, and disclose this limitation.
            frame.index = frame.index.tz_localize("UTC")
        else:
            frame.index = frame.index.tz_convert("UTC")
        frame["Volume"] = frame["Volume"].fillna(0).clip(lower=0)
        if timeframe == "4h":
            frame = frame.resample("4h", label="right", closed="right").agg({
                "Open": "first", "High": "max", "Low": "min",
                "Close": "last", "Volume": "sum",
            }).dropna(subset=["Open", "High", "Low", "Close"])
        if len(frame) < 210:
            raise DataUnavailableError(
                f"Only {len(frame)} candles available for {symbol}; at least 210 are required."
            )
        return frame
