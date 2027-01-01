"""Paper-only broker facade. It cannot send orders to a live broker."""
from datetime import datetime, timezone
from config import settings
from portfolio.store import PaperLedger

class PaperBroker:
    def __init__(self, ledger: PaperLedger | None = None):
        if settings.LIVE_TRADING_ENABLED:
            raise RuntimeError("Live trading is not supported by this project.")
        self.ledger = ledger or PaperLedger()

    def open_position(self, *, symbol, side, quantity, entry, stop, target,
                      point_value=1.0, quote_to_account_rate=1.0):
        if side not in {"LONG", "SHORT"}:
            raise ValueError("side must be LONG or SHORT")
        if quantity <= 0 or point_value <= 0 or quote_to_account_rate <= 0:
            raise ValueError("quantity and multipliers must be positive")
        if side == "LONG" and not stop < entry < target:
            raise ValueError("LONG trade requires stop < entry < target")
        if side == "SHORT" and not target < entry < stop:
            raise ValueError("SHORT trade requires target < entry < stop")
        state = self.ledger.snapshot()
        if len(state["open_positions"]) >= settings.MAX_OPEN_POSITIONS:
            raise ValueError("Maximum number of open paper positions reached")
        position = {
            "symbol": symbol, "side": side, "quantity": quantity,
            "entry_price": entry, "last_price": entry,
            "stop_loss": stop, "take_profit": target,
            "point_value": point_value, "quote_to_account_rate": quote_to_account_rate,
            "opened_at": datetime.now(timezone.utc).isoformat(),
            "mode": "PAPER",
        }
        self.ledger.add_position(position)
        return position

    def status(self) -> dict:
        return self.ledger.snapshot()

    def monitor(self, candles: dict[str, dict]) -> list[dict]:
        return self.ledger.update_positions(candles)
