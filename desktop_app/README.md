# AI Trading Desk — Desktop MVP

A Windows-friendly PySide6 desktop interface for the existing AI Multi-Market Trading Agent. It is a research workstation with a live-data fetch button, explainable EMA/RSI signal summary, configurable prop-style risk profile, and a persistent local paper-trade journal.

## Run

From the repository root on Python 3.11:

```powershell
py -3.11 -m venv .venv
.venv\\Scripts\\activate
python -m pip install -r desktop_app/requirements.txt
python -m desktop_app.app
```

Or double-click `desktop_app/run_windows.bat`.

## What it does

- Uses the repository's Yahoo Finance OHLCV provider for market data; Yahoo may delay, omit, revise or rate-limit data.
- Computes transparent EMA 20/50 and RSI context. BUY/SELL/WAIT is a simple rules-based research label, not an AI prediction or probability.
- Stores profile settings and paper trades in a local SQLite database under your user home directory.
- Includes daily-loss, static/trailing maximum-drawdown, profit-target and open-position guardrails for the displayed account profile.
- Allows paper-trade entries only; there is no live broker connection or live order route.

## Limitations

This is an MVP, not a verified prop-firm compliance engine. Firm rules differ on balance/equity basis, reset timezone, commissions, floating loss, news, weekend holding and trailing calculations. Confirm every setting against your firm's official rules. No real-time feed, order book, footprint, CVD or profitability claim is included. The desktop UI has not been packaged or tested on your Windows machine yet.
