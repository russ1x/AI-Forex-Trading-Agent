from types import SimpleNamespace
from datetime import datetime, timezone
import pytest
from desktop_app.core.mt5_bridge import timeframe_constant, normalize_tick, normalize_rates, normalize_account, normalize_position

def test_timeframe_mapping_and_validation():
    mt5=SimpleNamespace(TIMEFRAME_M15=15,TIMEFRAME_H1=60)
    assert timeframe_constant(mt5,"15m")==15
    assert timeframe_constant(mt5,"1h")==60
    with pytest.raises(ValueError): timeframe_constant(mt5,"2m")

def test_tick_normalization():
    tick=SimpleNamespace(bid=1.1,ask=1.1002,time=1700000000,time_msc=1700000000123)
    q=normalize_tick("EURUSD",tick)
    assert q["mid"]==pytest.approx(1.1001)
    assert q["spread"]==pytest.approx(.0002)
    assert q["time"].endswith("+00:00")
    with pytest.raises(ValueError):
        normalize_tick("EURUSD",SimpleNamespace(bid=2,ask=1,time=1,time_msc=1000))

def test_rates_normalization():
    rates=[{"time":1700000000,"open":1.1,"high":1.2,"low":1.0,"close":1.15,"tick_volume":50}]
    bars=normalize_rates(rates)
    assert bars[0]["close"]==1.15 and bars[0]["volume"]==50
    assert normalize_rates(None)==[]

def test_account_and_position_normalization():
    info=SimpleNamespace(login=123,server="Broker-Demo",company="Broker",name="Trader",
        currency="USD",trade_mode=0,balance=10000,equity=10020,profit=20,
        margin=100,margin_free=9900,leverage=100)
    pos=SimpleNamespace(ticket=9,symbol="EURUSD",type=0,volume=.1,price_open=1.1,
        price_current=1.102,sl=1.09,tp=1.12,profit=20,swap=0)
    result=normalize_account(info,[normalize_position(pos)])
    assert result["mode"]=="DEMO" and result["equity"]==10020
    assert result["positions"][0]["side"]=="BUY"
