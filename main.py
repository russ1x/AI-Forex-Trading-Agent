from __future__ import annotations
import argparse
import logging
import time
from datetime import datetime, timezone
from argparse import Namespace

from config import settings
from config.instruments import get_instrument_spec
from data.provider import YahooFinanceProvider, DataUnavailableError
from analysis.engine import analyze_market
from strategies.confluence import score_setup
from news.provider import NewsProvider
from news.filter import news_allows_trade
from risk.position_sizing import calculate_position_size
from risk.guards import check_portfolio_guards
from execution.paper_broker import PaperBroker
from portfolio.store import PaperLedger


def configure_logging():
    settings.LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[logging.FileHandler(settings.LOG_PATH), logging.StreamHandler()],
    )


def symbols_for_market(market: str) -> list[str]:
    if market == "all":
        return settings.ALL_SYMBOLS
    if market not in settings.MARKETS:
        raise ValueError(f"Unknown market {market}; choose from {', '.join(settings.MARKETS)} or all.")
    return settings.MARKETS[market]


def scan(args):
    provider = YahooFinanceProvider()
    news_provider = NewsProvider()
    ledger = PaperLedger()
    broker = PaperBroker(ledger)
    symbols = args.symbols or symbols_for_market(args.market)
    print("\n" + "=" * 68)
    print(f" {settings.PROJECT_NAME} | SCANNER | PAPER-ONLY")
    print("=" * 68)
    print(f"Market group: {args.market if not args.symbols else 'custom'} | Timeframe: {settings.ENTRY_TIMEFRAME}")
    print(f"News filter: {'ON (fail-closed)' if settings.NEWS_FILTER_ENABLED else 'OFF (not screened)'}")
    print("Live trading: DISABLED\n")
    for symbol in symbols:
        print(f"--- {symbol} ---")
        try:
            candles = provider.fetch_ohlcv(symbol, settings.ENTRY_TIMEFRAME)
            analysis = analyze_market(candles)
            setup = score_setup(analysis)
            news_status = news_provider.get_status(symbol)
            news_ok, news_reason = news_allows_trade(news_status)
            direction = setup["direction"]
            reason = list(setup["reasons"])
            if direction in {"LONG", "SHORT"} and settings.REQUIRE_MULTI_TIMEFRAME_CONFIRMATION:
                try:
                    confirmation = analyze_market(provider.fetch_ohlcv(symbol, settings.CONFIRMATION_TIMEFRAME))
                    trend = analyze_market(provider.fetch_ohlcv(symbol, settings.TREND_TIMEFRAME))
                    expected = "BULLISH" if direction == "LONG" else "BEARISH"
                    confirmation_ok = confirmation["ema_trend"] == expected and trend["ema_trend"] == expected
                    print(f"MTF: 1h={confirmation['ema_trend']} | 4h={trend['ema_trend']}")
                    if not confirmation_ok:
                        direction = "WAIT"
                        reason.append("1h and 4h EMA alignment did not both confirm the 15m direction.")
                except DataUnavailableError as exc:
                    direction = "WAIT"
                    reason.append(f"WAIT: higher-timeframe data unavailable: {exc}")
            if not news_ok and direction != "WAIT":
                direction = "WAIT"
                reason.append(news_reason)
            elif not news_ok:
                reason.append(news_reason)
            elif not settings.NEWS_FILTER_ENABLED:
                reason.append(news_reason)
            print(f"Price: {analysis['price']:.6f} | RSI: {analysis['rsi']:.1f} | ATR: {analysis['atr']:.6f}")
            print(f"EMA trend: {analysis['ema_trend']} | Structure: {analysis['structure']['trend']}")
            print(f"Liquidity sweep: {analysis['ict']['liquidity_sweep']} | Profile POC: {analysis['profile'].get('poc', 'unavailable')}")
            print("Order flow: UNAVAILABLE (no exchange-grade bid/ask feed) | Macro: UNAVAILABLE (no verified feed)")
            print(f"Confluence: {setup['score']:.0f}/100 (not a probability)")
            print(f"Decision: {direction}")
            for item in reason:
                print(f"  - {item}")
            if args.paper_execute and direction in {"LONG", "SHORT"}:
                spec = get_instrument_spec(symbol)
                if spec is None:
                    print("Paper execution rejected: instrument specification is missing.")
                    continue
                quote_rate = 1.0
                if spec.quote_currency != "USD":
                    if symbol == "JPY=X":
                        quote_rate = 1.0 / analysis["price"]
                    else:
                        print("Paper execution rejected: quote-to-account conversion is unavailable.")
                        continue
                state = broker.status()
                today = datetime.now(timezone.utc).date()
                todays_realized = sum(
                    trade["realized_pnl"] for trade in state["closed_trades"]
                    if datetime.fromisoformat(trade["closed_at"]).date() == today
                )
                start_of_day_equity = state["balance"] - todays_realized
                running_balance = state["starting_balance"]
                peak_balance = running_balance
                for trade in state["closed_trades"]:
                    running_balance += trade["realized_pnl"]
                    peak_balance = max(peak_balance, running_balance)
                allowed, guard_reason = check_portfolio_guards(
                    state["open_positions"], todays_realized, start_of_day_equity,
                    state["balance"], peak_balance,
                )
                if not allowed:
                    print(f"Paper execution blocked: {guard_reason}")
                    continue
                distance = analysis["atr"] * 1.5
                if distance <= 0:
                    print("Paper execution rejected: ATR is invalid.")
                    continue
                entry = analysis["price"]
                stop = entry - distance if direction == "LONG" else entry + distance
                target_distance = distance * settings.MIN_RISK_REWARD
                target = entry + target_distance if direction == "LONG" else entry - target_distance
                try:
                    sizing = calculate_position_size(
                        equity=state["balance"], risk_fraction=settings.RISK_PER_TRADE,
                        entry=entry, stop=stop, point_value=spec.point_value,
                        quote_to_account_rate=quote_rate,
                        quantity_step=spec.quantity_step, minimum_quantity=spec.minimum_quantity,
                    )
                    broker.open_position(
                        symbol=symbol, side=direction, quantity=sizing.quantity,
                        entry=entry, stop=stop, target=target,
                        point_value=spec.point_value, quote_to_account_rate=quote_rate,
                    )
                    print(f"PAPER POSITION OPENED: {direction} {sizing.quantity} | risk budget ${sizing.risk_amount:.2f}")
                    print("Costs, slippage, margin and liquidity are not fully modelled.")
                except (ValueError, RuntimeError) as exc:
                    print(f"Paper execution rejected: {exc}")
        except (DataUnavailableError, ValueError, KeyError) as exc:
            logging.warning("%s skipped: %s", symbol, exc)
            print(f"Skipped: {exc}")
        print()
    print("Scan complete. No live orders were sent.\n")


def paper_status(_args):
    state = PaperLedger().snapshot()
    unrealized = 0.0
    for position in state["open_positions"]:
        direction = 1 if position["side"] == "LONG" else -1
        unrealized += direction * (position["last_price"] - position["entry_price"]) * position["quantity"] * position["point_value"] * position["quote_to_account_rate"]
    print("PAPER PORTFOLIO")
    print(f"Balance: ${state['balance']:,.2f}")
    print(f"Unrealized P/L (last monitored price): ${unrealized:,.2f}")
    print(f"Estimated equity: ${state['balance'] + unrealized:,.2f}")
    print(f"Open positions: {len(state['open_positions'])}")
    print(f"Closed trades: {len(state['closed_trades'])}")
    for position in state["open_positions"]:
        print(f"{position['symbol']} {position['side']} qty={position['quantity']} entry={position['entry_price']} stop={position['stop_loss']} target={position['take_profit']}")
    if state["closed_trades"]:
        realized = sum(t["realized_pnl"] for t in state["closed_trades"])
        print(f"Total realized P/L: ${realized:,.2f}")


def paper_monitor(_args):
    provider = YahooFinanceProvider()
    broker = PaperBroker()
    state = broker.status()
    if not state["open_positions"]:
        print("No open paper positions to monitor.")
        return
    candles = {}
    for position in state["open_positions"]:
        try:
            frame = provider.fetch_ohlcv(position["symbol"], settings.ENTRY_TIMEFRAME)
            last = frame.iloc[-1]
            candles[position["symbol"]] = {
                "open": float(last["Open"]), "high": float(last["High"]),
                "low": float(last["Low"]), "close": float(last["Close"]),
            }
        except DataUnavailableError as exc:
            print(f"Could not update {position['symbol']}: {exc}")
    closed = broker.monitor(candles)
    for trade in closed:
        print(f"Closed {trade['symbol']} at {trade['exit_price']} ({trade['exit_reason']}), P/L ${trade['realized_pnl']:.2f}")
    print(f"Monitor finished. Closed {len(closed)} position(s).")


def autonomous_run(args):
    if args.interval_minutes < 1:
        raise ValueError("--interval-minutes must be at least 1.")
    print("Autonomous paper loop started. Press Ctrl+C to stop.")
    print("Live trading is disabled. The news filter remains fail-closed by default.")
    try:
        while True:
            print(f"\nCycle started: {datetime.now(timezone.utc).isoformat()}")
            paper_monitor(None)
            scan(Namespace(market=args.market, symbols=None, paper_execute=True))
            print(f"Next cycle in {args.interval_minutes} minute(s).")
            time.sleep(args.interval_minutes * 60)
    except KeyboardInterrupt:
        print("\nAutonomous paper loop stopped by user.")


def build_parser():
    parser = argparse.ArgumentParser(description="Free-first AI Multi-Market Trading Agent (paper only)")
    sub = parser.add_subparsers(dest="command", required=True)
    scan_parser = sub.add_parser("scan", help="Scan one market group or all supported markets")
    scan_parser.add_argument("--market", choices=[*settings.MARKETS.keys(), "all"], default="forex")
    scan_parser.add_argument("--symbols", nargs="+", help="Optional Yahoo Finance tickers")
    scan_parser.add_argument("--paper-execute", action="store_true", help="Open paper positions when all configured gates pass")
    scan_parser.set_defaults(func=scan)
    status_parser = sub.add_parser("paper-status", help="Show the local paper ledger")
    status_parser.set_defaults(func=paper_status)
    monitor_parser = sub.add_parser("paper-monitor", help="Update open paper positions from latest candles")
    monitor_parser.set_defaults(func=paper_monitor)
    run_parser = sub.add_parser("run", help="Run the repeating scanner and paper-position monitor")
    run_parser.add_argument("--market", choices=[*settings.MARKETS.keys(), "all"], default="forex")
    run_parser.add_argument("--interval-minutes", type=int, default=15)
    run_parser.set_defaults(func=autonomous_run)
    return parser

if __name__ == "__main__":
    configure_logging()
    arguments = build_parser().parse_args()
    arguments.func(arguments)
