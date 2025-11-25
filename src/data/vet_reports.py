from datetime import datetime, timedelta
from src.config import EARLY_WARNING_DAYS

class VeterinaryReportCollector:
    def __init__(self, feeds=None):
        self.feeds = feeds or ["https://example.org/vet_reports"]
    def fetch(self, days=EARLY_WARNING_DAYS):
        now = datetime.utcnow()
        rows = []
        for i in range(days):
            ts = now - timedelta(days=i)
            rows.append({"timestamp": ts, "source": "vet", "metric": "outbreak_reports", "value": 1, "location": "global"})
        return rows