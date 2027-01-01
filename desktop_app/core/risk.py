"""Transparent account, drawdown and position-sizing calculations.

All values are estimates for a local paper-trading simulator. Contract-specific
multipliers, FX conversion, financing and execution costs must be supplied by a
real broker adapter before the results can be treated as account P/L.
"""
from dataclasses import asdict, dataclass
from math import isfinite

@dataclass
class RiskProfile:
    starting_balance: float = 10000.0
    daily_loss_pct: float = 5.0
    max_loss_pct: float = 10.0
    profit_target_pct: float = 10.0
    risk_per_trade_pct: float = 0.5
    max_positions: int = 3
    drawdown_mode: str = "static"

    def validate(self):
        if not isfinite(float(self.starting_balance)) or self.starting_balance <= 0:
            raise ValueError("Starting balance must be a finite positive number.")
        for name in ("daily_loss_pct", "max_loss_pct", "profit_target_pct", "risk_per_trade_pct"):
            value = float(getattr(self, name))
            if not isfinite(value) or not 0 < value <= 100:
                raise ValueError(f"{name} must be greater than 0 and no more than 100.")
        if isinstance(self.max_positions, bool) or int(self.max_positions) < 1:
            raise ValueError("Maximum positions must be at least 1.")
        if self.drawdown_mode not in {"static", "trailing"}:
            raise ValueError("Drawdown mode must be static or trailing.")

    def to_dict(self):
        self.validate()
        return asdict(self)

def evaluate_account(profile, balance, equity, day_start_equity, peak_equity, open_positions=0):
    """Return limits and whether a new paper position may be opened."""
    profile.validate()
    numbers = (balance, equity, day_start_equity, peak_equity)
    if not all(isfinite(float(x)) for x in numbers):
        raise ValueError("Account values must be finite numbers.")
    if min(float(balance), float(equity), float(day_start_equity), float(peak_equity)) < 0:
        raise ValueError("Account values cannot be negative.")
    daily_floor = day_start_equity * (1 - profile.daily_loss_pct / 100)
    static_floor = profile.starting_balance * (1 - profile.max_loss_pct / 100)
    max_floor = static_floor
    if profile.drawdown_mode == "trailing":
        trailing_floor = peak_equity * (1 - profile.max_loss_pct / 100)
        max_floor = max(static_floor, trailing_floor)
    target = profile.starting_balance * (1 + profile.profit_target_pct / 100)
    reasons = []
    if equity <= daily_floor: reasons.append("Daily loss limit reached; new entries are blocked.")
    if equity <= max_floor: reasons.append("Maximum drawdown limit reached; new entries are blocked.")
    if open_positions >= profile.max_positions: reasons.append("Maximum open positions reached.")
    if equity >= target: reasons.append("Profit target reached; new entries are blocked.")
    daily_dd = max(0.0, (day_start_equity - equity) / day_start_equity * 100) if day_start_equity else 0.0
    total_dd = max(0.0, (profile.starting_balance - equity) / profile.starting_balance * 100)
    return {
        "allowed": not reasons, "reasons": reasons, "daily_floor": daily_floor,
        "max_floor": max_floor, "static_floor": static_floor, "target": target,
        "daily_drawdown_pct": daily_dd, "total_drawdown_pct": total_dd,
        "distance_to_target": max(0.0, target-equity),
    }

def position_size(balance, risk_pct, entry, stop, point_value=1.0):
    """Size in generic units; use point_value=1 only for simple quote-P/L simulation."""
    values = (balance, risk_pct, entry, stop, point_value)
    if not all(isfinite(float(x)) for x in values):
        raise ValueError("Sizing inputs must be finite numbers.")
    if balance <= 0 or not 0 < risk_pct <= 100 or entry <= 0 or stop <= 0 or point_value <= 0:
        raise ValueError("Balance, prices and multiplier must be positive; risk must be in (0, 100].")
    distance = abs(entry-stop)
    if distance <= 0: raise ValueError("Stop distance cannot be zero.")
    risk_cash = balance * risk_pct / 100
    return {"quantity": risk_cash/(distance*point_value), "risk_cash": risk_cash,
            "stop_distance": distance, "point_value": point_value}

def trade_pnl(side, quantity, entry, exit_price, point_value=1.0):
    if side not in {"BUY", "SELL"}: raise ValueError("Side must be BUY or SELL.")
    values=(quantity,entry,exit_price,point_value)
    if not all(isfinite(float(x)) for x in values): raise ValueError("Trade values must be finite.")
    if quantity <= 0 or entry <= 0 or exit_price <= 0 or point_value <= 0:
        raise ValueError("Trade values must be positive.")
    direction=1 if side=="BUY" else -1
    return direction*(exit_price-entry)*quantity*point_value
