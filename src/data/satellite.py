import json
from datetime import datetime, timedelta

from src.config import SENTINEL_CLIENT_ID, SENTINEL_CLIENT_SECRET, SENTINEL_OAUTH_URL, SENTINEL_STAT_API, DEFAULT_BBOX, EARLY_WARNING_DAYS

class SatelliteDataCollector:
    def __init__(self, bbox=None):
        self.bbox = bbox or DEFAULT_BBOX
    def _token(self):
        if not (SENTINEL_CLIENT_ID and SENTINEL_CLIENT_SECRET):
            return None
        try:
            import requests
        except Exception:
            return None
        r = requests.post(SENTINEL_OAUTH_URL, data={"grant_type": "client_credentials", "client_id": SENTINEL_CLIENT_ID, "client_secret": SENTINEL_CLIENT_SECRET}, timeout=30)
        r.raise_for_status()
        return r.json().get("access_token")
    def _payload(self, days):
        end = datetime.utcnow().date()
        start = end - timedelta(days=days - 1)
        evalscript = "return [index(NDVI, 0.0, 1.0)];"
        return {
            "input": {
                "bounds": {"bbox": self.bbox, "properties": {"crs": "http://www.opengis.net/def/crs/EPSG/0/4326"}},
                "data": [{"type": "sentinel-2-l2a"}],
            },
            "aggregation": {"timeRange": {"from": f"{start}T00:00:00Z", "to": f"{end}T23:59:59Z"}, "aggregationInterval": {"of": "P1D"}, "resx": 10, "resy": 10, "evalscript": evalscript},
        }
    def fetch(self, days=EARLY_WARNING_DAYS):
        token = self._token()
        if not token:
            now = datetime.utcnow()
            rows = []
            for i in range(days):
                ts = now - timedelta(days=i)
                rows.append({"timestamp": ts, "source": "satellite", "metric": "ndvi", "value": 0.5, "location": str(self.bbox)})
            return rows
        payload = self._payload(days)
        import requests
        r = requests.post(SENTINEL_STAT_API, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}, data=json.dumps(payload), timeout=60)
        r.raise_for_status()
        data = r.json()
        rows = []
        for b in data.get("data", []):
            ts = b.get("interval", {}).get("from", "")
            v = b.get("outputs", {}).get("data", [{}])[0].get("bands", [{}])[0].get("stats", {}).get("mean", None)
            if ts and v is not None:
                rows.append({"timestamp": datetime.fromisoformat(ts.replace("Z", "+00:00")), "source": "satellite", "metric": "ndvi", "value": float(v), "location": str(self.bbox)})
        # add derived deforestation index
        for i in range(1, len(rows)):
            diff = rows[i-1]["value"] - rows[i]["value"]
            defo = max(0.0, diff)
            rows.append({"timestamp": rows[i]["timestamp"], "source": "satellite", "metric": "deforestation_index", "value": float(defo), "location": str(self.bbox)})
        return rows