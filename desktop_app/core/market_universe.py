"""Curated multi-asset universe and transparent opportunity ranking."""
from __future__ import annotations

MARKET_GROUPS = {
    "Forex": ["EURUSD=X", "GBPUSD=X", "JPY=X", "AUDUSD=X", "NZDUSD=X", "CAD=X", "CHF=X"],
    "Metals": ["GC=F", "SI=F", "XAUUSD", "XAGUSD"],
    "Energy": ["CL=F", "BZ=F", "NG=F", "USOIL", "UKOIL"],
    "Indices": ["NQ=F", "ES=F", "YM=F", "RTY=F", "^NDX", "^GSPC", "^DJI", "^GDAXI", "NAS100", "US500", "US30"],
    "Crypto": ["BTC-USD", "ETH-USD", "SOL-USD"],
}
MARKET_LABELS = {
    "EURUSD=X":"EUR/USD","GBPUSD=X":"GBP/USD","JPY=X":"USD/JPY","AUDUSD=X":"AUD/USD",
    "NZDUSD=X":"NZD/USD","CAD=X":"USD/CAD","CHF=X":"USD/CHF","GC=F":"Gold futures",
    "SI=F":"Silver futures","XAUUSD":"Gold spot (MT5)","XAGUSD":"Silver spot (MT5)",
    "CL=F":"WTI crude futures","BZ=F":"Brent crude futures","NG=F":"Natural gas futures",
    "USOIL":"WTI CFD (MT5)","UKOIL":"Brent CFD (MT5)","NQ=F":"E-mini Nasdaq-100",
    "ES=F":"E-mini S&P 500","YM=F":"E-mini Dow","RTY=F":"E-mini Russell 2000",
    "^NDX":"Nasdaq-100 index","^GSPC":"S&P 500 index","^DJI":"Dow Jones index",
    "^GDAXI":"DAX index","NAS100":"Nasdaq-100 CFD (MT5)","US500":"S&P 500 CFD (MT5)",
    "US30":"Dow CFD (MT5)","BTC-USD":"Bitcoin","ETH-USD":"Ethereum","SOL-USD":"Solana",
}
SYMBOL_GROUP = {symbol: group for group, symbols in MARKET_GROUPS.items() for symbol in symbols}
MT5_ONLY_SYMBOLS = {"XAUUSD", "XAGUSD", "USOIL", "UKOIL", "NAS100", "US500", "US30"}

def symbols_for_group(group: str) -> list[str]:
    if group == "All markets":
        return list(dict.fromkeys(symbol for symbols in MARKET_GROUPS.values() for symbol in symbols))
    if group not in MARKET_GROUPS:
        raise ValueError(f"Unknown market group: {group}")
    return list(MARKET_GROUPS[group])

def market_group(symbol: str) -> str:
    return SYMBOL_GROUP.get(symbol, "Custom")

def rank_opportunities(results, minimum_score: float = 70.0) -> list[dict]:
    """Rank only unblocked LONG/SHORT candidates; scores are confluence points."""
    ranked = [dict(item) for item in results]
    candidates = [
        item for item in ranked
        if not item.get("error") and item.get("action") in {"LONG", "SHORT"}
        and float(item.get("score", 0)) >= float(minimum_score)
    ]
    candidates.sort(key=lambda item: (
        float(item.get("score", 0)),
        bool(item.get("order_flow", {}).get("available")),
        item.get("symbol", ""),
    ), reverse=True)
    ranks = {item["symbol"]: index for index, item in enumerate(candidates, start=1)}
    for item in ranked:
        item["opportunity_rank"] = ranks.get(item.get("symbol"))
        item["rank_status"] = (
            f"Candidate #{item['opportunity_rank']}" if item["opportunity_rank"] is not None
            else "Not qualified / blocked"
        )
    return sorted(ranked, key=lambda item: (
        item.get("opportunity_rank") is None,
        item.get("opportunity_rank") or 9999,
        item.get("symbol", ""),
    ))
