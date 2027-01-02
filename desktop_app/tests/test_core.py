import tempfile
from pathlib import Path
import pytest
from desktop_app.core.risk import RiskProfile,evaluate_account,position_size,trade_pnl
from desktop_app.core.signals import analyze_closes,ema,rsi
from desktop_app.core.storage import Store

def test_ema_and_rsi():
    assert ema(list(range(1,11)),3)>8
    assert rsi(list(range(1,20)))==100

def test_signal_requires_enough_data():
    assert analyze_closes([1,2,3])["direction"]=="WAIT"

def test_risk_blocks_daily_loss():
    p=RiskProfile(starting_balance=10000,daily_loss_pct=5)
    result=evaluate_account(p,9400,9400,10000,10000)
    assert not result["allowed"] and "Daily loss limit reached; new entries are blocked." in result["reasons"]

def test_drawdown_floors():
    p=RiskProfile(drawdown_mode="trailing",max_loss_pct=10)
    assert evaluate_account(p,12000,12000,12000,12000)["max_floor"]==10800
    p.drawdown_mode="static"
    assert evaluate_account(p,12000,12000,12000,12000)["max_floor"]==9000

def test_profit_target_and_position_limit():
    p=RiskProfile(starting_balance=10000,profit_target_pct=10,max_positions=1)
    assert not evaluate_account(p,11000,11000,10000,11000)["allowed"]
    assert "Maximum open positions reached." in evaluate_account(p,10000,10000,10000,10000,1)["reasons"]

def test_position_size_precision_and_lot_step():
    result=position_size(10000,.5,1.1,1.095)
    assert result["risk_cash"]==50 and result["quantity"]==pytest.approx(10000)
    assert position_size(10000,.5,1.1,1.095,quantity_step=1000,minimum_quantity=1000)["quantity"]==10000

def test_contract_sizing_and_conversion():
    result=position_size(10000,.5,5000,4999,point_value=50,quantity_step=1,minimum_quantity=1)
    assert result["risk_cash"]==50 and result["quantity"]==1
    jpy=position_size(10000,.5,150,149.5,quote_to_account_rate=1/150,quantity_step=1000,minimum_quantity=1000)
    assert jpy["quantity"]==14000
    assert jpy["quantity"]*0.5*(1/150)<=50

def test_pnl_long_short():
    assert trade_pnl("BUY",100,1.1,1.11)==pytest.approx(1)
    assert trade_pnl("SELL",100,1.1,1.09)==pytest.approx(1)

def test_invalid_profile_rejected():
    with pytest.raises(ValueError): RiskProfile(starting_balance=-1).validate()
    with pytest.raises(ValueError): RiskProfile(drawdown_mode="invalid").validate()

def test_storage_roundtrip_and_close():
    with tempfile.TemporaryDirectory() as d:
        s=Store(Path(d)/"test.db"); s.set_setting("profile",{"balance":123})
        assert s.get_setting("profile")=={"balance":123}
        trade=s.open_trade("EURUSD=X","BUY",1000,1.1,1.09,1.12)
        assert s.list_trades(status="OPEN")[0]["id"]==trade
        pnl=s.close_trade(trade,1.11)
        assert pnl==pytest.approx(10)
        assert s.account_metrics(10000)["balance"]==pytest.approx(10010)

def test_automatic_stop_target_and_conservative_intrabar():
    with tempfile.TemporaryDirectory() as d:
        s=Store(Path(d)/"test.db")
        tid=s.open_trade("EURUSD=X","BUY",1000,1.1,1.09,1.12)
        closed=s.mark_symbol("EURUSD=X",1.115,low=1.085,high=1.125)
        assert closed[0]["id"]==tid and closed[0]["reason"]=="STOP"
        assert s.list_trades()[0]["status"]=="CLOSED"

def test_quote_currency_conversion_is_used():
    with tempfile.TemporaryDirectory() as d:
        s=Store(Path(d)/"test.db")
        tid=s.open_trade("JPY=X","BUY",1000,150,149,152,1,1/150)
        pnl=s.close_trade(tid,151,1/151)
        assert pnl==pytest.approx(1000/151)


def test_ema_crossover_signal_values():
    import pandas as pd
    from desktop_app.core.backtest import ema_crossover_signals
    frame=pd.DataFrame({"Close":[float(x) for x in range(1,101)]})
    signals=ema_crossover_signals(frame,5,20)
    assert set(signals.unique()).issubset({0,1,-1})
    assert signals.iloc[-1]==1

def test_account_metrics_include_complete_history():
    with tempfile.TemporaryDirectory() as d:
        s=Store(Path(d)/"history.db")
        for _ in range(505):
            tid=s.open_trade("EURUSD=X","BUY",1000,1.1,1.09,1.12)
            s.close_trade(tid,1.101)
        metrics=s.account_metrics(10000)
        assert metrics["closed_trades"]==505
        assert metrics["realized_pnl"]==pytest.approx(505)

def test_storage_rejects_non_finite_trade_values():
    with tempfile.TemporaryDirectory() as d:
        s=Store(Path(d)/"finite.db")
        with pytest.raises(ValueError):
            s.open_trade("EURUSD=X","BUY",float("inf"),1.1,1.09,1.12)
        with pytest.raises(ValueError):
            s.close_trade(999,float("nan"))

def test_profile_minimum_days_and_timezone_validation():
    with pytest.raises(ValueError):RiskProfile(minimum_trading_days=-1).validate()
    with pytest.raises(ValueError):RiskProfile(reset_timezone="Not/A_Real_Zone").validate()
    p=RiskProfile(minimum_trading_days=5,reset_timezone="Asia/Tashkent")
    p.validate()
    state=evaluate_account(p,10000,10000,10000,10000,0,3)
    assert state["trading_days"]==3 and not state["minimum_trading_days_met"]

def test_trading_days_use_selected_timezone():
    with tempfile.TemporaryDirectory() as d:
        s=Store(Path(d)/"days.db")
        first=s.open_trade("EURUSD=X","BUY",1000,1.1,1.09,1.12)
        second=s.open_trade("GBPUSD=X","BUY",1000,1.25,1.24,1.27)
        with s.connect() as db:
            db.execute("UPDATE trades SET created_at='2027-01-01 20:00:00' WHERE id=?",(first,))
            db.execute("UPDATE trades SET created_at='2027-01-02 02:00:00' WHERE id=?",(second,))
        assert s.trading_days("UTC")==2
        assert s.trading_days("Asia/Tashkent")==1


def test_position_size_rejects_zero_stop_distance():
    with pytest.raises(ValueError,match="Stop price must differ"):
        position_size(10000,.5,1.1,1.1)

def test_close_trade_rejects_invalid_conversion_rate():
    with tempfile.TemporaryDirectory() as d:
        s=Store(Path(d)/"bad-rate.db")
        tid=s.open_trade("EURUSD=X","BUY",1000,1.1,1.09,1.12)
        with pytest.raises(ValueError,match="conversion rate"):
            s.close_trade(tid,1.11,float("nan"))
        assert s.list_trades("OPEN")[0]["id"]==tid

def test_mark_symbol_rejects_invalid_conversion_rate():
    with tempfile.TemporaryDirectory() as d:
        s=Store(Path(d)/"bad-mark.db")
        s.open_trade("EURUSD=X","BUY",1000,1.1,1.09,1.12)
        with pytest.raises(ValueError,match="conversion rate"):
            s.mark_symbol("EURUSD=X",1.11,quote_to_account_rate=float("inf"))

def test_update_protection_levels_and_validate_direction():
    with tempfile.TemporaryDirectory() as d:
        s=Store(Path(d)/"protection.db")
        tid=s.open_trade("EURUSD=X","BUY",1000,1.1,1.09,1.12)
        s.update_protection_levels(tid,1.095,1.13)
        row=s.list_trades("OPEN")[0]
        assert row["stop"]==pytest.approx(1.095) and row["target"]==pytest.approx(1.13)
        with pytest.raises(ValueError,match="For BUY"):
            s.update_protection_levels(tid,1.11,1.13)

def test_closed_trade_day_counts_toward_trading_days():
    with tempfile.TemporaryDirectory() as d:
        s=Store(Path(d)/"days-closed.db")
        tid=s.open_trade("EURUSD=X","BUY",1000,1.1,1.09,1.12)
        with s.connect() as db:
            db.execute("UPDATE trades SET created_at='2027-01-01 20:00:00', closed_at='2027-01-02 10:00:00' WHERE id=?",(tid,))
        assert s.trading_days("UTC")==2
        assert s.trading_days("Asia/Tashkent")==1


def test_auto_usdjpy_stop_converts_at_exit_price():
    with tempfile.TemporaryDirectory() as d:
        s=Store(Path(d)/"jpy-exit.db")
        tid=s.open_trade("JPY=X","BUY",1000,150,149,152,1,1/150)
        closed=s.mark_symbol("JPY=X",150.5,148.5,151,1/150.5,open_price=150)
        assert closed[0]["id"]==tid
        assert closed[0]["pnl"]==pytest.approx(-1000/149)

def test_stop_gap_fills_at_worse_open():
    with tempfile.TemporaryDirectory() as d:
        s=Store(Path(d)/"gap.db")
        tid=s.open_trade("EURUSD=X","BUY",1000,1.1,1.09,1.12)
        closed=s.mark_symbol("EURUSD=X",1.095,1.08,1.105,open_price=1.085)
        assert closed[0]["id"]==tid
        assert closed[0]["exit"]==pytest.approx(1.085)
        assert closed[0]["pnl"]==pytest.approx(-15)


def test_open_position_ignores_candle_that_started_before_entry():
    with tempfile.TemporaryDirectory() as d:
        s=Store(Path(d)/"entry-candle.db")
        tid=s.open_trade("EURUSD=X","BUY",1000,1.1,1.09,1.12)
        with s.connect() as db:
            db.execute("UPDATE trades SET created_at='2027-01-02 12:10:00' WHERE id=?",(tid,))
        events=s.mark_symbol("EURUSD=X",1.095,1.08,1.105,open_price=1.1,
                             bar_time="2027-01-02T12:00:00+00:00")
        assert events==[]
        assert s.list_trades("OPEN")[0]["id"]==tid


def test_account_metrics_ignore_legacy_non_finite_trade_values():
    with tempfile.TemporaryDirectory() as d:
        s=Store(Path(d)/"legacy-nan.db")
        tid=s.open_trade("EURUSD=X","BUY",1000,1.1,1.09,1.12)
        with s.connect() as db:
            db.execute("UPDATE trades SET last_price=? WHERE id=?",(float("nan"),tid))
            db.execute("INSERT INTO trades(symbol,side,quantity,entry,stop,target,status,pnl) VALUES(?,?,?,?,?,?,?,?)",
                       ("GBPUSD=X","BUY",1000,1.25,1.24,1.27,"CLOSED",float("nan")))
        metrics=s.account_metrics(10000)
        assert metrics["balance"]==pytest.approx(10000)
        assert metrics["equity"]==pytest.approx(10000)
        assert metrics["open_positions"]==1
        assert metrics["closed_trades"]==1
        assert all(__import__("math").isfinite(metrics[k]) for k in
                   ("starting_balance","realized_pnl","unrealized_pnl","balance","equity"))


def test_backtester_rejects_non_finite_inputs():
    import pandas as pd
    from backtesting.engine import run_signal_backtest
    index = pd.date_range("2025-01-01", periods=4, freq="h", tz="UTC")
    frame = pd.DataFrame({
        "Open": [10.0, 10.5, 11.0, 12.0],
        "High": [10.5, 11.0, 12.0, 13.0],
        "Low": [9.5, 10.0, 10.5, 11.5],
        "Close": [10.0, 10.8, 11.5, 12.8],
    }, index=index)
    signals = pd.Series([0, 1, 1, 1], index=index)
    with pytest.raises(ValueError, match="starting_cash"):
        run_signal_backtest(frame, signals, starting_cash=float("nan"))
    with pytest.raises(ValueError, match="fee_bps"):
        run_signal_backtest(frame, signals, fee_bps=float("inf"))
    with pytest.raises(ValueError, match="exposure_fraction"):
        run_signal_backtest(frame, signals, exposure_fraction=float("nan"))


def test_backtester_uses_previous_bar_signal_and_reports_risk_metrics():
    import pandas as pd
    from backtesting.engine import run_signal_backtest
    index = pd.date_range("2025-01-01", periods=4, freq="h", tz="UTC")
    frame = pd.DataFrame({
        "Open": [10.0, 10.5, 11.0, 12.0],
        "High": [10.5, 11.0, 12.0, 13.0],
        "Low": [9.5, 10.0, 10.5, 11.5],
        "Close": [10.0, 10.8, 11.5, 12.8],
    }, index=index)
    signals = pd.Series([0, 1, 1, 1], index=index)
    result = run_signal_backtest(
        frame, signals, starting_cash=10000, fee_bps=0,
        slippage_bps=0, spread_bps=0, exposure_fraction=0.5,
    )
    assert result["trades_count"] == 1
    assert result["trades"][0]["entry_price"] == pytest.approx(11.0)
    assert result["trades"][0]["exit_reason"] == "end_of_test"
    assert result["ending_equity"] > result["starting_cash"]
    assert result["average_trade_pnl"] == pytest.approx(result["trades"][0]["net_pnl"])
    assert result["average_win"] == pytest.approx(result["trades"][0]["net_pnl"])
    assert result["average_loss"] == 0
    assert result["max_consecutive_losses"] == 0
    assert result["start_time"] == str(index[0])
    assert result["end_time"] == str(index[-1])


def test_chronological_backtest_split_preserves_only_prior_signal_context():
    import pandas as pd
    from desktop_app.core.backtest import chronological_split
    index = pd.date_range("2025-01-01", periods=10, freq="h", tz="UTC")
    frame = pd.DataFrame({"Close": list(range(10))}, index=index)
    signals = pd.Series([0, 0, 1, 1, 1, -1, -1, -1, 0, 0], index=index)
    train, train_signals, test, test_signals, split = chronological_split(
        frame, signals, train_fraction=0.70, minimum_train_bars=6)
    assert split == 7
    assert train.index[-1] == index[6]
    assert test.index[0] == index[6]
    assert test.index[1] == index[7]
    assert train_signals.iloc[-1] == test_signals.iloc[0] == -1
    assert test.index[-1] == index[-1]


def test_ema_signal_generation_does_not_look_ahead():
    import pandas as pd
    from desktop_app.core.backtest import ema_crossover_signals
    index = pd.date_range("2025-01-01", periods=100, freq="h", tz="UTC")
    prices = [100 + i * 0.1 for i in range(100)]
    original = pd.DataFrame({"Close": prices}, index=index)
    altered = original.copy()
    altered.loc[index[70]:, "Close"] = list(reversed([80 + i * 0.2 for i in range(30)]))
    first = ema_crossover_signals(original, 5, 20)
    second = ema_crossover_signals(altered, 5, 20)
    assert first.iloc[:70].equals(second.iloc[:70])


def test_market_universe_groups_and_custom_symbols():
    from desktop_app.core.market_universe import MARKET_GROUPS, symbols_for_group, market_group
    assert "XAUUSD" in symbols_for_group("Metals")
    assert "CL=F" in symbols_for_group("Energy")
    assert "NQ=F" in symbols_for_group("Indices")
    assert "BTC-USD" in symbols_for_group("Crypto")
    all_symbols = symbols_for_group("All markets")
    assert len(all_symbols) == len(set(all_symbols))
    assert market_group("XAUUSD") == "Metals"
    with pytest.raises(ValueError):
        symbols_for_group("Not a real group")


def test_opportunity_ranking_only_ranks_unblocked_candidates():
    from desktop_app.core.market_universe import rank_opportunities
    results = [
        {"symbol":"EURUSD=X","bias":"LONG","action":"LONG","score":82,"order_flow":{"available":False}},
        {"symbol":"GC=F","bias":"SHORT","action":"SHORT","score":91,"order_flow":{"available":True}},
        {"symbol":"NQ=F","bias":"LONG","action":"WAIT","score":99,"order_flow":{"available":True}},
        {"symbol":"BTC-USD","bias":"LONG","action":"LONG","score":65,"order_flow":{"available":False}},
    ]
    ranked = rank_opportunities(results, minimum_score=70)
    assert ranked[0]["symbol"] == "GC=F" and ranked[0]["opportunity_rank"] == 1
    assert ranked[1]["symbol"] == "EURUSD=X" and ranked[1]["opportunity_rank"] == 2
    blocked = next(item for item in ranked if item["symbol"] == "NQ=F")
    assert blocked["opportunity_rank"] == 3
    assert "held at WAIT" in blocked["rank_status"]
    assert next(item for item in ranked if item["symbol"] == "BTC-USD")["opportunity_rank"] is None


def test_mt5_order_flow_uses_only_explicit_trade_flags():
    from analysis.order_flow import summarize_mt5_ticks
    ticks = [
        {"flags":32,"volume_real":2.0,"volume":2},
        {"flags":64,"volume_real":1.0,"volume":1},
        {"flags":2,"volume_real":50.0,"volume":50},
        {"flags":96,"volume_real":5.0,"volume":5},
    ]
    flow = summarize_mt5_ticks(ticks)
    assert flow["available"]
    assert flow["buy_volume"] == 2 and flow["sell_volume"] == 1
    assert flow["delta"] == 1 and flow["imbalance"] == pytest.approx(1/3)
    assert flow["classified_ticks"] == 2 and flow["unknown_ticks"] == 2


def test_mt5_order_flow_reports_unavailable_without_classified_ticks():
    from analysis.order_flow import summarize_mt5_ticks
    flow = summarize_mt5_ticks([{"flags":2,"volume_real":0,"volume":10}])
    assert not flow["available"] and flow["delta"] is None


def test_confluence_awards_order_flow_only_when_classified_flow_exists(monkeypatch):
    from config import settings
    from strategies.confluence import score_setup
    base = {
        "price": 110.0,
        "ema_trend": "BULLISH",
        "rsi": 35.0,
        "structure": {"trend": "BULLISH"},
        "ict": {"liquidity_sweep": "BULLISH"},
        "profile": {"available": True, "poc": 100.0},
    }
    monkeypatch.setattr(settings, "MINIMUM_SIGNAL_SCORE", 70.0)
    without_flow = score_setup({**base, "order_flow": {"available": False}})
    with_flow = score_setup({**base, "order_flow": {"available": True, "imbalance": 0.4}})
    assert without_flow["score"] == 90
    assert with_flow["score"] == 100
    assert not without_flow["order_flow_used"]
    assert with_flow["order_flow_used"]
