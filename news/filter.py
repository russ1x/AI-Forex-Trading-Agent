from config import settings

def news_allows_trade(status) -> tuple[bool, str]:
    if not settings.NEWS_FILTER_ENABLED:
        return True, "News filter disabled by configuration; event risk is not screened."
    if not status.available:
        return False, settings.NEWS_DATA_UNAVAILABLE_ACTION + ": " + status.message
    if status.high_impact_event_nearby:
        return False, "High-impact event is inside the configured no-trade window."
    return True, "News provider reports no high-impact event inside the configured window."
