# AI Trading Terminal — Desktop Workstation

**Current desktop release: 0.5.0**

A PySide6 desktop research application integrated with this repository's market-data provider, analysis engine, confluence scoring, risk metadata and backtesting engine.

## Install and run on Windows

Open the repository folder in PowerShell:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r desktop_app/requirements.txt
pip install -r desktop_app/requirements-mt5.txt
python -m desktop_app.app
```

Or double-click `desktop_app/run_windows.bat` for the standard desktop app. The MT5 bridge is optional and Windows-only.

## Connect a broker or prop-firm MT5 account

1. Install and open the official MetaTrader 5 desktop terminal from your broker or prop firm.
2. Log in to the account inside MT5 once and confirm the exact server name and symbols in Market Watch.
3. In AI Trading Desk, open **Settings & data** and enter the MT5 login, trading password and exact server name.
4. Edit **Broker symbol map** so the left side is the app's symbol and the right side is the exact broker symbol. Example: `EURUSD=X:EURUSD.a`.
5. Click **Connect MT5**. Select **MT5 · live** as the data source. Live bid/ask, candles and account positions update in the background.

The password is held in memory for the active connection only; it is not written to the app's SQLite settings. The initial MT5 integration is read-only: it does not submit, modify or close broker orders. The local paper account remains separate.

MT5 account balances and equity are shown in the prop-challenge monitor. Set the profile starting balance and limits in the same currency as the connected account. Minimum trading-day history is not yet synchronized from MT5, so that condition is treated conservatively as pending.

If your prop firm uses cTrader or its own platform rather than MT5, this connector will not work for that account. A separate connector is required.

## Included

- Refined dark terminal with a stronger visual hierarchy, elevated metric cards, clearer navigation, smooth page transitions and scroll-safe workspaces.
- Interactive candlestick chart with a hover crosshair and OHLC/time details.
- Optional Windows MetaTrader 5 bridge for live bid/ask quotes, current and higher-timeframe OHLC candles, account equity/balance/margin and broker/prop-firm open-position monitoring. Credentials are not written to the app database.
- Curated multi-market universe with selectable Forex, Metals, Energy, Indices and Crypto groups; load an entire group into the scanner watchlist.
- Candidate ranking shows only unblocked LONG/SHORT setups above the confluence threshold; rankings are points, not probabilities.
- Optional MT5 classified trade-tick flow: buy/sell volume, delta and imbalance are included only when the broker feed exposes explicit BUY/SELL flags.
- Parallel watchlist analysis and lazy page refreshes to reduce interface stalls and unnecessary table redraws.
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
- EMA 20/50 trend-regime backtest using next-bar OHLC execution, configurable fees, slippage, spread, exposure and stop/target assumptions.
- Chronological 70/30 training and out-of-sample report, with expectancy, average trade result, loss streak and drawdown diagnostics.
- Windows build script for a PyInstaller application folder and an optional Inno Setup installer definition.

## Build a Windows application

Run `desktop_app/build_windows.bat` after the Python environment is installed. The PyInstaller output is placed under `dist/AITradingDesk`.

For an installer, open `desktop_app/installer.iss` in Inno Setup after building the PyInstaller folder. The GitHub Actions Windows job builds an Inno Setup installer as a separate artifact on pushes to `desktop-mvp`. The installer is unsigned; Windows SmartScreen may show a publisher warning.

## Important limitations

MetaTrader 5 is the preferred live source when a supported MT5 terminal/account is connected. The MT5 link is currently read-only: it does not submit, modify or close broker orders. It supports prop-firm accounts only when the firm provides MT5 access; cTrader and proprietary platforms need separate adapters. Yahoo Finance remains a delayed-data fallback. Position refresh uses the most recent available candle for each open symbol; it cannot guarantee tick-by-tick stop monitoring or reconstruct every missed candle while the application was closed. Yahoo candle data does not contain true bid/ask trade delta. MT5 order-flow metrics use only explicit MqlTick BUY/SELL trade flags and are a rolling classified-tick sample, not a full-session footprint or CVD. Many OTC FX/CFD symbols do not expose classified trade volume; for those instruments order flow correctly remains unavailable. A dedicated exchange feed with aggressor-side trades and market depth is required for full footprint, depth-of-market and session CVD. No verified economic calendar or consolidated global spot-FX order book is connected.

Starter instrument specifications must be checked against the actual broker's contract terms. Paper P/L is gross and does not fully account for commissions, spread, financing, swaps, margin, liquidation, slippage, latency, roll effects or execution quality. The prop-style account page is configurable but is not a certified copy of any firm's rules.

The EMA trend-regime backtest is a basic research benchmark, not evidence of a profitable strategy. Its fixed 70/30 hold-out is a single chronological validation, not walk-forward optimization. Maximum drawdown is measured on bar-close equity and may miss intrabar drawdown; OHLC simulation cannot reproduce tick ordering, liquidity, queue position or live execution. Historical outcomes do not predict future performance. Live broker order execution is deliberately not implemented in this connection release. Local paper trades remain separate from broker positions.
