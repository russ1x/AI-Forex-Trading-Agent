"""Transparent prop-style risk calculations for paper trading only."""
from dataclasses import dataclass

@dataclass
class RiskProfile:
    starting_balance: float = 10000.0
    daily_loss_pct: float = 5.0
    max_loss_pct: float = 10.0
    profit_target_pct: float = 10.0
    risk_per_trade_pct: float = 0.5
    max_positions: int = 3
    drawdown_mode: str = "static"  # static or trailing

    def validate(self):
        if self.starting_balance <= 0: raise ValueError("Starting balance must be positive")
        for name in ("daily_loss_pct", "max_loss_pct", "profit_target_pct", "risk_per_trade_pct"):
            value = getattr(self, name)
            if not 0 < value <= 100: raise ValueError(f"{name} must be between 0 and 100")
        if self.max_positions < 1: raise ValueError("At least one position is required")
        if self.drawdown_mode not in {"static", "trailing"}: raise ValueError("Invalid drawdown mode")

def evaluate_account(profile, balance, equity, day_start_equity, peak_equity, open_positions=0):
    profile.validate()
    daily_floor = day_start_equity * (1 - profile.daily_loss_pct / 100)
    max_floor = profile.starting_balance * (1 - profile.max_loss_pct / 100)
    if profile.drawdown_mode == "trailing": max_floor = max(max_floor, peak_equity * (1 - profile.max_loss_pct / 100))
    target = profile.starting_balance * (1 + profile.profit_target_pct / 100)
    reasons=[]
    if equity <= daily_floor: reasons.append("Daily loss limit reached")
    if equity <= max_floor: reasons.append("Maximum drawdown limit reached")
    if open_positions >= profile.max_positions: reasons.append("Maximum open positions reached")
    if equity >= target: reasons.append("Profit target reached")
    return {"allowed": not reasons, "reasons": reasons, "daily_floor": daily_floor, "max_floor": max_floor, "target": target,
            "daily_drawdown_pct": max(0.0, (day_start_equity-equity)/day_start_equity*100) if day_start_equity else 0.0,
            "total_drawdown_pct": max(0.0, (profile.starting_balance-equity)/profile.starting_balance*100)}

def position_size(balance, risk_pct, entry, stop, point_value=1.0):
    if min(balance, risk_pct, entry, stop, point_value) <= 0: raise ValueError("All sizing inputs must be positive")
    distance=abs(entry-stop)
    if distance == 0: raise ValueError("Stop distance cannot be zero")
    risk_cash=balance*risk_pct/100
    return {"quantity": risk_cash/(distance*point_value), "risk_cash": risk_cash, "stop_distance": distance}
