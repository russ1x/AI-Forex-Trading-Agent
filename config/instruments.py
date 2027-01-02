"""Instrument metadata for conservative paper sizing.

Futures point values refer to standard contracts and must be checked against
the broker's actual contract specification. CFDs and broker symbols are not
assumed to share exchange contract sizes.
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
    "EURUSD=X": InstrumentSpec("EURUSD=X","EUR/USD","forex","USD",1.0,1000.0,1000.0),
    "GBPUSD=X": InstrumentSpec("GBPUSD=X","GBP/USD","forex","USD",1.0,1000.0,1000.0),
    "JPY=X": InstrumentSpec("JPY=X","USD/JPY","forex","JPY",1.0,1000.0,1000.0),
    "GC=F": InstrumentSpec("GC=F","Gold futures (standard)","metals","USD",100.0,1.0,1.0),
    "SI=F": InstrumentSpec("SI=F","Silver futures (standard)","metals","USD",5000.0,1.0,1.0),
    "CL=F": InstrumentSpec("CL=F","WTI crude futures (standard)","energy","USD",1000.0,1.0,1.0),
    "BZ=F": InstrumentSpec("BZ=F","Brent crude futures (standard)","energy","USD",1000.0,1.0,1.0),
    "NG=F": InstrumentSpec("NG=F","Natural gas futures (standard)","energy","USD",10000.0,1.0,1.0),
    "ES=F": InstrumentSpec("ES=F","E-mini S&P 500","indices","USD",50.0,1.0,1.0),
    "NQ=F": InstrumentSpec("NQ=F","E-mini Nasdaq-100","indices","USD",20.0,1.0,1.0),
    "YM=F": InstrumentSpec("YM=F","E-mini Dow","indices","USD",5.0,1.0,1.0),
    "RTY=F": InstrumentSpec("RTY=F","E-mini Russell 2000","indices","USD",50.0,1.0,1.0),
    "BTC-USD": InstrumentSpec("BTC-USD","Bitcoin","crypto","USD",1.0,0.0001,0.0001),
    "ETH-USD": InstrumentSpec("ETH-USD","Ethereum","crypto","USD",1.0,0.001,0.001),
    "SOL-USD": InstrumentSpec("SOL-USD","Solana","crypto","USD",1.0,0.01,0.01),
}

def get_instrument_spec(symbol: str) -> InstrumentSpec | None:
    return SPECS.get(symbol)
