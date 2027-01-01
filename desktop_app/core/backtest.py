"""Reproducible signal generation helpers for the repository backtester."""
import pandas as pd

def ema_crossover_signals(frame,fast_period=20,slow_period=50):
    if not isinstance(frame,pd.DataFrame) or "Close" not in frame:
        raise ValueError("A DataFrame with a Close column is required.")
    if isinstance(fast_period,bool) or isinstance(slow_period,bool) or fast_period<2 or slow_period<=fast_period:
        raise ValueError("Periods must satisfy 2 <= fast_period < slow_period.")
    close=pd.to_numeric(frame["Close"],errors="coerce")
    fast=close.ewm(span=fast_period,adjust=False,min_periods=fast_period).mean()
    slow=close.ewm(span=slow_period,adjust=False,min_periods=slow_period).mean()
    signals=pd.Series(0,index=frame.index,dtype="int64")
    valid=fast.notna() & slow.notna()
    signals.loc[valid]=(fast.loc[valid]>slow.loc[valid]).astype(int)*2-1
    return signals
