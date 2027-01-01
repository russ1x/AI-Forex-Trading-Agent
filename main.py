
from data.market_data import get_market_data
from analysis.technical_analysis import analyse_market


def run_agent():

    print("=" * 45)
    print("       AI FOREX TRADING AGENT")
    print("=" * 45)

    symbol = "EURUSD=X"

    # 1. Collect market data
    print("\n[1] Collecting market data...")

    market_data = get_market_data(
        symbol=symbol,
        period="1mo",
        interval="15m"
    )

    if market_data is None or market_data.empty:
        print("ERROR: Unable to retrieve market data.")
        return

    # 2. Analyse market
    print("\n[2] Analysing market conditions...")

    results = analyse_market(market_data)

    if results is None:
        print("ERROR: Market analysis failed.")
        return

    # 3. Display market report
    print("\n[3] MARKET ANALYSIS REPORT")
    print("-" * 45)

    print(f"Pair:       EUR/USD")
    print(f"Price:      {results['price']:.5f}")
    print(f"EMA 20:     {results['ema_20']:.5f}")
    print(f"EMA 50:     {results['ema_50']:.5f}")
    print(f"EMA 200:    {results['ema_200']:.5f}")
    print(f"RSI:        {results['rsi']:.2f}")
    print(f"ATR:        {results['atr']:.5f}")

    print("-" * 45)

    print(f"Market trend: {results['trend']}")

    print("\n[4] Preliminary assessment")

    if results["trend"] == "BULLISH":
        print("Market structure: Bullish EMA alignment")
    elif results["trend"] == "BEARISH":
        print("Market structure: Bearish EMA alignment")
    else:
        print("Market structure: Mixed conditions")

    print("\nNo trades executed.")
    print("Trading mode: Analysis only")

    print("\nAgent completed successfully.")


if __name__ == "__main__":
    run_agent()
