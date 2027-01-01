"""Position sizing using explicit instrument point values and conversion rates."""
import math
from dataclasses import dataclass

@dataclass
class PositionSize:
    quantity: float
    risk_amount: float
    risk_per_unit: float
    notional_note: str

def calculate_position_size(
    equity: float,
    risk_fraction: float,
    entry: float,
    stop: float,
    point_value: float,
    quote_to_account_rate: float = 1.0,
    quantity_step: float = 1.0,
    minimum_quantity: float = 1.0,
) -> PositionSize:
    distance = abs(entry - stop)
    if equity <= 0 or not 0 < risk_fraction < 1:
        raise ValueError("Equity must be positive and risk_fraction must be between 0 and 1.")
    if distance <= 0 or point_value <= 0 or quote_to_account_rate <= 0 or quantity_step <= 0:
        raise ValueError("Stop distance, point value, conversion rate and quantity step must be positive.")
    risk_amount = equity * risk_fraction
    risk_per_unit = distance * point_value * quote_to_account_rate
    raw_quantity = risk_amount / risk_per_unit
    quantity = math.floor((raw_quantity / quantity_step) + 1e-10) * quantity_step
    if quantity < minimum_quantity:
        raise ValueError("Calculated quantity is below the instrument minimum; trade rejected.")
    # Rounded precision suitable for fractional crypto/base-unit sizing.
    quantity = round(quantity, 8)
    return PositionSize(quantity, risk_amount, risk_per_unit,
                        "Risk estimate excludes spread, slippage, fees, funding and margin requirements.")
