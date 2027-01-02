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


def chronological_split(frame, signals, train_fraction=0.70,
                        minimum_train_bars=3, minimum_validation_bars=3):
    """Split time-ordered candles; retain one training bar as OOS signal context.

    The validation engine starts flat and can only execute the last training
    bar's already-closed signal at the first validation bar's open.
    """
    if not isinstance(frame, pd.DataFrame) or not isinstance(signals, pd.Series):
        raise TypeError("frame must be a DataFrame and signals must be a Series.")
    if not frame.index.is_unique or not frame.index.is_monotonic_increasing:
        raise ValueError("Frame index must be unique and sorted before splitting.")
    if not signals.index.is_unique:
        raise ValueError("Signal index must be unique before splitting.")
    try:
        fraction = float(train_fraction)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("train_fraction must be between 0 and 1.") from exc
    if not 0 < fraction < 1:
        raise ValueError("train_fraction must be between 0 and 1.")
    if isinstance(minimum_train_bars, bool) or int(minimum_train_bars) < 3:
        raise ValueError("minimum_train_bars must be at least 3.")
    if isinstance(minimum_validation_bars, bool) or int(minimum_validation_bars) < 3:
        raise ValueError("minimum_validation_bars must be at least 3.")
    if not signals.index.equals(frame.index):
        signals = signals.reindex(frame.index)
    split = int(len(frame) * fraction)
    if split < int(minimum_train_bars) or len(frame) - split < int(minimum_validation_bars):
        raise ValueError("Not enough candles for the requested chronological train/validation split.")
    return (
        frame.iloc[:split],
        signals.iloc[:split],
        frame.iloc[split - 1:],
        signals.iloc[split - 1:],
        split,
    )
