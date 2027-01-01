# AI Trading Desk — Desktop Workstation

A PySide6 desktop research application integrated with this repository's market-data provider, analysis engine, confluence scoring, risk metadata and backtesting engine.

## Install and run on Windows

Open the repository folder in PowerShell:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r desktop_app/requirements.txt
python -m desktop_app.app
```

Or double-click `desktop_app/run_windows.bat`.

## Included

- Reworked dark terminal interface with a compact live connection header, sharper typography, higher-contrast panels and streamlined data controls.
- Optional Windows MetaTrader 5 bridge for live bid/ask quotes, OHLC candles, account equity/balance/margin and broker/prop-firm open-position monitoring. Credentials are not written to the app database.
- Custom OHLC candlestick chart with EMA 20 and EMA 50 overlays.
- Existing repository indicator, structure, ICT-style approximation and weighted confluence analysis.
- Higher-timeframe EMA confirmation when enabled in project settings.
- Fail-closed news gate: without a verified calendar feed, directional setups remain WAIT.
- Manual paper tickets with instrument metadata, quantity steps and risk-based sizing.
- SQLite persistence for account profile, open trades, marks and closed-trade journal.
- Floating P/L, equity, realized P/L and account loss limits.
- On-demand refresh of every open position's latest 15-minute market mark, with protective stop/target simulation and position-level stop/target editing.
- Conservative candle fills: stops are assumed before targets when both are touched; gaps through stops fill at the candle open; a candle that began before a trade was opened is not used to trigger that new trade's protective levels.
- Candle-range stop/target simulation. If both levels are reached in one candle, the stop is assumed to happen first.
- Historical EMA 20/50 crossover backtest using the repository's next-bar OHLC backtesting engine. Fees, slippage, spread, exposure and stop/target assumptions can be configured.
- Windows build script for a PyInstaller application folder and an optional Inno Setup installer definition.

## Build a Windows application

Run `desktop_app/build_windows.bat` after the Python environment is installed. The PyInstaller output is placed under `dist/AITradingDesk`.

For an installer, open `desktop_app/installer.iss` in Inno Setup after building the PyInstaller folder. The GitHub Actions Windows job builds an Inno Setup installer as a separate artifact on pushes to `desktop-mvp`. The installer is unsigned; Windows SmartScreen may show a publisher warning.

## Important limitations

MetaTrader 5 is the preferred live source when a supported MT5 terminal/account is connected. The MT5 link is currently read-only: it does not submit, modify or close broker orders. It supports prop-firm accounts only when the firm provides MT5 access; cTrader and proprietary platforms need separate adapters. Yahoo Finance remains a delayed-data fallback. Position refresh uses the most recent available candle for each open symbol; it cannot guarantee tick-by-tick stop monitoring or reconstruct every missed candle while the application was closed. No verified economic calendar, exchange-grade futures feed, global spot-FX order book, footprint, bid/ask delta or CVD adapter is connected.

Starter instrument specifications must be checked against the actual broker's contract terms. Paper P/L is gross and does not fully account for commissions, spread, financing, swaps, margin, liquidation, slippage, latency, roll effects or execution quality. The prop-style account page is configurable but is not a certified copy of any firm's rules.

The EMA crossover backtest is a basic research benchmark, not evidence of a profitable strategy. Historical outcomes do not predict future performance. Live broker order execution is deliberately not implemented in this connection release. Local paper trades remain separate from broker positions.
