from datetime import datetime, timedelta
from src.config import EARLY_WARNING_DAYS

class EnvironmentalDataCollector:
    def __init__(self, climate_api="https://api.example.org/climate"):
        self.climate_api = climate_api
    def fetch(self, days=EARLY_WARNING_DAYS):
        now = datetime.utcnow()
        rows = []
        for i in range(days):
            ts = now - timedelta(days=i)
            rows.append({"timestamp": ts, "source": "environment", "metric": "rainfall_mm", "value": 5.0, "location": "global"})
            rows.append({"timestamp": ts, "source": "environment", "metric": "temp_c", "value": 22.0, "location": "global"})
        return rows