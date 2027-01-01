# AI Trading Desk — Desktop Workstation

A PySide6 research desktop for the AI Multi-Market Trading Agent. The desktop is connected to the repository's existing OHLCV provider, analysis engine, confluence scoring, instrument metadata and fail-closed news filter.

## Run on Windows

From the repository root:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r desktop_app/requirements.txt
python -m desktop_app.app
```

Or double-click `desktop_app/run_windows.bat`.

## Desktop features

- Multi-page dark desktop terminal: overview, watchlist, open positions, prop-style account controls, trade journal and data settings.
- Custom OHLC candlestick chart with EMA 20 and EMA 50 overlays.
- Existing project analysis engine and weighted confluence, with higher-timeframe confirmation when configured.
- Fail-closed news gate: a missing verified economic-calendar provider keeps a directional setup at WAIT.
- Manual paper-ticket workflow with contract metadata and risk-based sizing.
- SQLite persistence for profiles, open positions and closed-trade journal.
- Mark-to-market floating P/L and OHLC-based simulated stop/target handling. If both levels appear inside one candle, stop is assumed first.
- Static or trailing maximum-drawdown model, daily loss cap, profit target and maximum open positions.

## Data and risk limitations

Yahoo Finance can delay, omit, revise or rate-limit data. The interface only fetches data when requested; it is not a streaming execution terminal. Spot FX has no consolidated global order book. Footprint, bid/ask delta, CVD, consolidated volume and verified economic-calendar data are not connected.

Instrument contract metadata is starter data and must be checked against the actual broker contract. P/L is gross and does not fully model commissions, spreads, swaps, financing, margin, liquidation, latency, slippage, currency conversions or execution quality. The prop-style account controls are configurable simulations, not official prop-firm compliance engines.

This is a research and paper-trading application. Live broker execution is not implemented or enabled. No profitability or predictive-accuracy claim is made.
