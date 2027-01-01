
import yfinance as yf
import pandas as pd


def get_market_data(symbol="EURUSD=X", period="5d", interval="15m"):
    """
    Download Forex market data for analysis.
    """

    try:
        data = yf.download(
            symbol,
            period=period,
            interval=interval,
            progress=False
        )

        if data.empty:
            print("No market data available.")
            return None

        data = data.dropna()

        print(f"Successfully collected data for {symbol}")
        print(data.tail())

        return data

    except Exception as error:
        print(f"Market data error: {error}")
        return None


if __name__ == "__main__":
    get_market_data()
