"""News status provider placeholder with a safe unavailable state.

No paid or unverified news source is silently assumed. A real calendar adapter
can be added later and must return verified event timestamps and currencies.
"""
from dataclasses import dataclass
from datetime import datetime, timezone

@dataclass
class NewsStatus:
    available: bool
    high_impact_event_nearby: bool | None
    message: str
    checked_at: str

class NewsProvider:
    def get_status(self, symbol: str) -> NewsStatus:
        return NewsStatus(
            available=False,
            high_impact_event_nearby=None,
            message=("No verified economic-calendar feed is configured. News risk "
                     "has not been checked; do not treat this as an event-free market."),
            checked_at=datetime.now(timezone.utc).isoformat(),
        )
