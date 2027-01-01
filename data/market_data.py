"""Download and normalize Forex market data using Yahoo Finance."""

import pandas as pd
import yfinance as yf


def _normalize_yfinance_columns(data: pd.DataFrame, symbol: str) -> pd.DataFrame:
    """Flatten yfinance MultiIndex columns into standard OHLCV column names."""
    if not isinstance(data.columns, pd.MultiIndex):
        return data

    # Recent yfinance versions may return either (Price, Ticker) or
    # (Ticker, Price). Select the requested ticker level when possible.
    for level in range(data.columns.nlevels):
        level_values = data.columns.get_level_values(level)
        if symbol in level_values:
            data = data.xs(symbol, axis=1, level=level, drop_level=True)
            break

    if isinstance(data.columns, pd.MultiIndex):
        # If a MultiIndex remains, keep the level containing OHLCV names.
        expected = {"Open", "High", "Low", "Close", "Adj Close", "Volume"}
        for level in range(data.columns.nlevels):
            values = set(map(str, data.columns.get_level_values(level)))
            if values.intersection(expected):
                data.columns = data.columns.get_level_values(level)
                break

    return data


def get_market_data(symbol: str = "EURUSD=X", period: str = "1mo", interval: str = "15m"):
    """Return a cleaned OHLCV DataFrame, or None if the download fails."""
    try:
        data = yf.download(
            tickers=symbol,
            period=period,
            interval=interval,
            auto_adjust=False,
            progress=False,
            threads=False,
        )

        if data is None or data.empty:
            print("No market data available. Yahoo Finance returned an empty dataset.")
            return None

        data = _normalize_yfinance_columns(data, symbol)
        data.columns = [str(column) for column in data.columns]

        required_columns = ["High", "Low", "Close"]
        missing_columns = [column for column in required_columns if column not in data.columns]
        if missing_columns:
            print(f"Market data is missing required columns: {', '.join(missing_columns)}")
            return None

        # Convert relevant fields to numeric values and remove incomplete rows.
        for column in ["Open", "High", "Low", "Close", "Volume"]:
            if column in data.columns:
                data[column] = pd.to_numeric(data[column], errors="coerce")

        data = data.dropna(subset=required_columns)
        if data.empty:
            print("No valid candles remained after cleaning the downloaded data.")
            return None

        data = data.sort_index()
        print(f"Successfully collected market data for {symbol}.")
        return data

    except Exception as error:
        print(f"Market data error: {error}")
        return None


if __name__ == "__main__":
    sample = get_market_data()
    if sample is not None:
        print(sample.tail())
