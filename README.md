# AI Multi-Market Trading Agent

A free-first research and **paper-trading-only** Python project for scanning Forex, futures, commodities and crypto. It is designed to prefer `WAIT` when evidence is weak or required safety information is missing.

> **Important:** This is a research prototype, not a profitable strategy, financial advice, or production trading system. A confluence score is a rule-based points score, not a probability. Live broker execution is deliberately not implemented or enabled.


## Desktop workstation (Windows)

The repository includes a PySide6 desktop application with a dark multi-page interface, OHLC candlestick chart, market watchlist scanner, configurable prop-style risk dashboard, paper positions, trade journal, CSV export and historical EMA-crossover backtesting. It reuses the repository analysis, confluence, risk and OHLC backtesting modules. Live broker execution is not implemented.

To run locally with Python 3.11:

```powershell
py -3.11 -m venv .venv
.venv\\Scripts\\activate
python -m pip install -r requirements.txt -r desktop_app/requirements.txt
python -m desktop_app.app
```

For the prebuilt Windows portable application, open the [GitHub Actions workflow](https://github.com/russ1x/AI-Forex-Trading-Agent/actions/workflows/desktop-mvp-tests.yml), select the latest successful run for the `desktop-mvp` branch, and download the `AITradingDesk-Windows-Portable` artifact. GitHub keeps these build artifacts for a limited period; they are not permanent releases.

See [desktop_app/README.md](desktop_app/README.md) for build and setup details, and the limitations below before relying on any simulated results.

## Included

- Yahoo Finance OHLCV adapter for a starter set of FX, futures and crypto tickers.
- EMA, RSI and ATR indicators.
- Basic swing structure, BOS, three-candle FVG, liquidity-sweep and premium/discount approximations.
- Approximate volume profile using candle volume.
- Weighted confluence scoring with visible bullish and bearish points.
- News fail-safe: by default, a missing verified news feed blocks new signals from becoming actionable.
- Position sizing with explicit instrument multipliers and currency conversion checks.
- JSON paper ledger, paper-position monitoring and a repeating scanner/paper loop.
- A basic next-bar backtest harness and unit tests for core calculations and paper-ledger behaviour.
- Explicit unavailable-status interfaces for macro fundamentals and real order-flow data; missing data is not fabricated.

## Desktop workstation

The `desktop-mvp` branch also includes a PySide6 desktop application with a dark multi-page workspace, candlestick chart, watchlist, existing analysis-engine integration, prop-style risk dashboard, paper positions, trade journal and an EMA crossover backtest screen.

On Windows, from the repository root:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\activate
pip install -r desktop_app/requirements.txt
python -m desktop_app.app
```

See [desktop_app/README.md](desktop_app/README.md) for setup and packaging notes. The desktop app remains paper-only, uses Yahoo Finance data on request, and keeps the existing fail-closed news gate.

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
