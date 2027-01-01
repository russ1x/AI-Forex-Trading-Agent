import tempfile
from pathlib import Path
import pytest
from desktop_app.core.risk import RiskProfile,evaluate_account,position_size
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
    assert not result["allowed"] and "Daily loss limit reached" in result["reasons"]

def test_trailing_floor():
    p=RiskProfile(drawdown_mode="trailing",max_loss_pct=10)
    result=evaluate_account(p,9900,9900,10000,12000)
    assert result["max_floor"]==10800

def test_position_size():
    result=position_size(10000,.5,1.1,1.095)
    assert result["risk_cash"]==50
    assert result["quantity"]==pytest.approx(10000)

def test_storage_roundtrip():
    with tempfile.TemporaryDirectory() as d:
        s=Store(Path(d)/"test.db"); s.set_setting("profile",{"balance":123})
        assert s.get_setting("profile")=={"balance":123}
        trade=s.open_trade("EURUSD=X","BUY",1000,1.1,1.09,1.12)
        assert s.trades()[0][0]==trade
