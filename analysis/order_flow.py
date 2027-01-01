"""Order-flow capability status; no synthetic delta or footprint is fabricated."""

def order_flow_status() -> dict:
    return {
        "available": False,
        "cvd": None,
        "bid_ask_delta": None,
        "footprint": None,
        "reason": "No exchange-grade tick/bid-ask data adapter is configured.",
    }
