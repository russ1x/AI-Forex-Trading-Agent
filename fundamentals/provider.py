"""Fundamental-data capability status. No values are guessed or hard-coded."""
from dataclasses import dataclass

@dataclass
class FundamentalStatus:
    available: bool
    interest_rate_data: dict | None
    inflation_data: dict | None
    central_bank_events: list | None
    reason: str

class FundamentalDataProvider:
    def get_status(self, symbol: str) -> FundamentalStatus:
        return FundamentalStatus(
            available=False,
            interest_rate_data=None,
            inflation_data=None,
            central_bank_events=None,
            reason=("No verified macroeconomic data adapter is configured; "
                    "interest rates, inflation and central-bank events are not assessed."),
        )
