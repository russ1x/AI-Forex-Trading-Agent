# AI Multi-Market Trading Agent

A free-first research and **paper-trading-only** Python project for scanning Forex, futures, commodities and crypto. It is designed to prefer `WAIT` when evidence is weak or required safety information is missing.

> **Important:** This is a research prototype, not a profitable strategy, financial advice, or production trading system. A confluence score is a rule-based points score, not a probability. Live broker execution is deliberately not implemented or enabled.


## Desktop workstation (Windows)

The `desktop-mvp` branch includes a PySide6 desktop application with a dark multi-page workspace, OHLC candlestick chart, watchlist scanner, existing analysis-engine integration, prop-style risk dashboard, paper positions, protective stop/target management, trade journal with CSV export and an EMA crossover backtest screen.

Run locally on Windows with Python 3.11 from the repository root:

```powershell
py -3.11 -m venv .venv
.venv\\Scripts\\activate
python -m pip install -r requirements.txt -r desktop_app/requirements.txt
python -m desktop_app.app
```

A portable Windows build is produced by the [GitHub Actions workflow](https://github.com/russ1x/AI-Forex-Trading-Agent/actions/workflows/desktop-mvp-tests.yml). Open the latest successful run on `desktop-mvp` and download either `AITradingDesk-Windows-Installer` (the install wizard) or `AITradingDesk-Windows-Portable` (the application folder). CI artifacts expire after a limited retention period; they are not permanent releases. For a local build or optional installer, see [desktop_app/README.md](desktop_app/README.md).

The desktop application is paper-only. It uses Yahoo Finance OHLCV on request, and its prop-style settings are configurable simulations rather than certified copies of any firm's rules. Live broker execution is not implemented or enabled.

## Important data limitations

- Yahoo data may be delayed, incomplete, rate-limited or revised. It is not a guaranteed real-time execution feed.
- Spot Forex is decentralized. Yahoo volume is not global traded volume and must not be described as consolidated bid/ask volume.
- This build does **not** have exchange-grade footprint, bid/ask delta, CVD, absorption or a consolidated order book.
- The volume profile allocates each candle's reported volume to its typical price. It is an approximation, not tick-level Market Profile.
- The ICT/SMC routines are transparent mechanical approximations. They do not reproduce a discretionary institutional methodology.
- The scanner uses 1h and 4h EMA alignment as a hard confirmation gate when the 15m setup is otherwise actionable. It is a simple alignment check, not a complete multi-timeframe strategy.
- Futures point values are included as starter metadata. Verify current contract specifications, roll behaviour, trading hours and margin requirements before relying on any futures simulation.
- Paper results omit some real-world costs and execution effects. They cannot establish live profitability.

## Setup in GitHub Codespaces

Open the repository terminal at the project root and run:

```bash
python -m pip install -r requirements.txt
```

Run the unit tests:

```bash
python -m pytest -q
```

Scan Forex (default):

```bash
python main.py scan
```

Scan another market group:

```bash
python main.py scan --market commodities
python main.py scan --market indices
python main.py scan --market crypto
python main.py scan --market all
```

Scan selected Yahoo tickers:

```bash
python main.py scan --symbols EURUSD=X BTC-USD GC=F
```

Run the repeating scanner and paper-position monitor every 15 minutes (stop with Ctrl+C):

```bash
python main.py run --market forex --interval-minutes 15
```

Show the paper ledger:

```bash
python main.py paper-status
```

Update any existing paper positions from the latest downloaded candles:

```bash
python main.py paper-monitor
```

To request paper execution from a scan, add `--paper-execute`:

```bash
python main.py scan --market forex --paper-execute
```

**By default the news filter is enabled and fail-closed.** No verified economic-calendar adapter is included yet, so actionable setups are held at `WAIT`. This is intentional. Do not disable the news filter merely to make trades appear. For research-only signal inspection without the news gate, you can set `export NEWS_FILTER_ENABLED=false` in the Codespaces terminal; the output will state that event risk was not screened. Do not do this for unattended paper execution. Paper execution is always simulated. The repeating `run` command requests paper execution internally, but all score, multi-timeframe, news and risk gates must pass first.

## Current scanner logic

The initial score is built from five rule-based components: swing trend (25), EMA alignment (25), liquidity sweep (20), RSI context (15), and approximate volume-profile location (15). The highest directional point total must meet `MINIMUM_SIGNAL_SCORE`. Opposing points are shown separately. This score has not been statistically calibrated.

## Roadmap before any live-trading discussion

1. Add independently verified multi-timeframe confirmation and data-quality checks.
2. Integrate a reliable economic calendar and macro-event classifier; retain fail-closed behaviour.
3. Add a real futures data adapter and clearly scoped exchange order-flow data.
4. Add order blocks, session logic and robust instrument-specific execution specifications.
5. Build walk-forward and out-of-sample backtests with realistic spread, fees, slippage, funding, roll and latency assumptions.
6. Paper trade over a meaningful sample and compare results against simple benchmarks.
7. Audit risk limits, failure modes and operational monitoring.

No stage guarantees profitability. Do not connect this prototype to a live account.
