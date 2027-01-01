from config import settings

def check_portfolio_guards(
    open_positions: list,
    daily_pnl: float,
    start_of_day_equity: float,
    current_balance: float,
    peak_balance: float,
) -> tuple[bool, str]:
    if len(open_positions) >= settings.MAX_OPEN_POSITIONS:
        return False, "Maximum open-position count reached."
    if start_of_day_equity > 0 and daily_pnl <= -(start_of_day_equity * settings.MAX_DAILY_LOSS):
        return False, "Daily realized-loss limit reached; new paper entries blocked."
    if peak_balance > 0 and (peak_balance - current_balance) / peak_balance >= settings.MAX_DRAWDOWN:
        return False, "Maximum realized-equity drawdown reached; new paper entries blocked."
    return True, "Portfolio guards passed (realized P/L basis)."
