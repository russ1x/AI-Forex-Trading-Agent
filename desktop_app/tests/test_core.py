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

def test_trailing_floor():
    p=RiskProfile(drawdown_mode="trailing",max_loss_pct=10)
    result=evaluate_account(p,12000,12000,12000,12000)
    assert result["max_floor"]==10800

def test_static_floor_does_not_move_with_peak():
    p=RiskProfile(drawdown_mode="static",max_loss_pct=10)
    assert evaluate_account(p,12000,12000,12000,12000)["max_floor"]==9000

def test_position_size():
    result=position_size(10000,.5,1.1,1.095)
    assert result["risk_cash"]==50
    assert result["quantity"]==pytest.approx(10000)

def test_pnl_long_short():
    assert trade_pnl("BUY",100,1.1,1.11)==pytest.approx(1)
    assert trade_pnl("SELL",100,1.1,1.09)==pytest.approx(1)

def test_invalid_profile_rejected():
    with pytest.raises(ValueError): RiskProfile(starting_balance=-1).validate()
    with pytest.raises(ValueError): RiskProfile(drawdown_mode="random").validate()

def test_storage_roundtrip_and_close():
    with tempfile.TemporaryDirectory() as d:
        s=Store(Path(d)/"test.db")
        s.set_setting("profile",{"balance":123})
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
