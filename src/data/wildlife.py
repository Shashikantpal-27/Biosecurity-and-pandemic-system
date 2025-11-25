from datetime import datetime, timedelta
from src.config import EARLY_WARNING_DAYS

class WildlifeTradeMonitor:
    def __init__(self, sources=None):
        self.sources = sources or ["https://example.org/market"]
    def fetch(self, days=EARLY_WARNING_DAYS):
        now = datetime.utcnow()
        rows = []
        for i in range(days):
            ts = now - timedelta(days=i)
            rows.append({"timestamp": ts, "source": "wildlife", "metric": "trade_activity_score", "value": 0.1, "location": "global"})
            rows.append({"timestamp": ts, "source": "wildlife", "metric": "species_of_concern_count", "value": 5, "location": "global"})
        return rows