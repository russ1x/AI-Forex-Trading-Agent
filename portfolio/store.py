"""Small JSON-backed paper ledger with atomic file replacement."""
from __future__ import annotations
import json
import os
from pathlib import Path
from datetime import datetime, timezone
from config import settings

class PaperLedger:
    def __init__(self, path: Path | None = None):
        self.path = Path(path or settings.PAPER_LEDGER_PATH)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self._save({"starting_balance": settings.INITIAL_CAPITAL,
                        "balance": settings.INITIAL_CAPITAL,
                        "open_positions": [], "closed_trades": []})

    def _load(self) -> dict:
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"Cannot read paper ledger {self.path}: {exc}") from exc

    def _save(self, state: dict) -> None:
        temp = self.path.with_suffix(self.path.suffix + ".tmp")
        temp.write_text(json.dumps(state, indent=2), encoding="utf-8")
        os.replace(temp, self.path)

    def snapshot(self) -> dict:
        return self._load()

    def add_position(self, position: dict) -> None:
        state = self._load()
        if any(p["symbol"] == position["symbol"] for p in state["open_positions"]):
            raise ValueError(f"A paper position for {position['symbol']} is already open.")
        state["open_positions"].append(position)
        self._save(state)

    def update_positions(self, candles: dict[str, dict]) -> list[dict]:
        """Update marks and close positions when stop/target is touched.
        If both are touched in one candle, stop is assumed first (conservative).
        candles values require high, low and close.
        """
        state = self._load()
        still_open = []
        closed_now = []
        for position in state["open_positions"]:
            candle = candles.get(position["symbol"])
            if not candle:
                still_open.append(position)
                continue
            side = position["side"]
            stop = position["stop_loss"]
            target = position["take_profit"]
            exit_price = None
            exit_reason = None
            bar_open = candle.get("open")
            if side == "LONG":
                if candle["low"] <= stop:
                    exit_price = min(stop, bar_open) if bar_open is not None else stop
                    exit_reason = "STOP_LOSS"
                elif candle["high"] >= target:
                    exit_price, exit_reason = target, "TAKE_PROFIT"
            else:
                if candle["high"] >= stop:
                    exit_price = max(stop, bar_open) if bar_open is not None else stop
                    exit_reason = "STOP_LOSS"
                elif candle["low"] <= target:
                    exit_price, exit_reason = target, "TAKE_PROFIT"
            if exit_price is None:
                position["last_price"] = candle["close"]
                still_open.append(position)
            else:
                direction = 1 if side == "LONG" else -1
                pnl = direction * (exit_price - position["entry_price"]) * position["quantity"] * position["point_value"] * position["quote_to_account_rate"]
                state["balance"] += pnl
                trade = {**position, "exit_price": exit_price, "exit_reason": exit_reason,
                         "realized_pnl": pnl, "closed_at": datetime.now(timezone.utc).isoformat()}
                state["closed_trades"].append(trade)
                closed_now.append(trade)
        state["open_positions"] = still_open
        self._save(state)
        return closed_now
