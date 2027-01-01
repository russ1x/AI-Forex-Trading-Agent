"""Instrument metadata needed for conservative paper risk calculations.

For spot FX and crypto, quantity is expressed in base-asset units.
For futures, quantity is contracts and point_value is the USD value of a 1.0
price-point move for one contract. Verify contract specifications yourself
before using results for anything beyond research.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class InstrumentSpec:
    symbol: str
    name: str
    asset_class: str
    quote_currency: str = "USD"
    point_value: float = 1.0
    quantity_step: float = 1.0
    minimum_quantity: float = 1.0

SPECS = {
    "EURUSD=X": InstrumentSpec("EURUSD=X", "EUR/USD", "forex", "USD", 1.0, 1000.0, 1000.0),
    "GBPUSD=X": InstrumentSpec("GBPUSD=X", "GBP/USD", "forex", "USD", 1.0, 1000.0, 1000.0),
    "JPY=X": InstrumentSpec("JPY=X", "USD/JPY", "forex", "JPY", 1.0, 1000.0, 1000.0),
    "GC=F": InstrumentSpec("GC=F", "Gold futures", "futures", "USD", 100.0, 1.0, 1.0),
    "CL=F": InstrumentSpec("CL=F", "Crude oil futures", "futures", "USD", 1000.0, 1.0, 1.0),
    "ES=F": InstrumentSpec("ES=F", "E-mini S&P 500", "futures", "USD", 50.0, 1.0, 1.0),
    "NQ=F": InstrumentSpec("NQ=F", "E-mini Nasdaq-100", "futures", "USD", 20.0, 1.0, 1.0),
    "YM=F": InstrumentSpec("YM=F", "E-mini Dow", "futures", "USD", 5.0, 1.0, 1.0),
    "BTC-USD": InstrumentSpec("BTC-USD", "Bitcoin", "crypto", "USD", 1.0, 0.0001, 0.0001),
    "ETH-USD": InstrumentSpec("ETH-USD", "Ethereum", "crypto", "USD", 1.0, 0.001, 0.001),
    "SOL-USD": InstrumentSpec("SOL-USD", "Solana", "crypto", "USD", 1.0, 0.01, 0.01),
}

def get_instrument_spec(symbol: str) -> InstrumentSpec | None:
    return SPECS.get(symbol)
