import xml.etree.ElementTree as ET
from datetime import datetime, timedelta

from src.config import EARLY_WARNING_DAYS

class ScientificLiteratureProcessor:
    def __init__(self, pubmed_base="https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi", arxiv_base="http://export.arxiv.org/api/query"):
        self.pubmed_base = pubmed_base
        self.arxiv_base = arxiv_base
    def _pubmed_count(self, day):
        try:
            import requests
        except Exception:
            return 0
        params = {"db": "pubmed", "term": "(zoonosis OR zoonotic OR spillover OR veterinary outbreak)", "retmode": "json", "datetype": "pdat", "mindate": day, "maxdate": day}
        r = requests.get(self.pubmed_base, params=params, timeout=30)
        r.raise_for_status()
        return int(r.json().get("esearchresult", {}).get("count", 0))
    def _arxiv_counts(self, start_date, end_date):
        q = "search_query=all:(zoonosis OR spillover OR pandemic OR veterinary)&sortBy=submittedDate&sortOrder=descending&start=0&max_results=200"
        try:
            import requests
            r = requests.get(f"{self.arxiv_base}?{q}", timeout=30)
            r.raise_for_status()
            root = ET.fromstring(r.text)
        except Exception:
            root = ET.Element("feed")
        ns = {"a": "http://www.w3.org/2005/Atom"}
        rows = []
        for entry in root.findall("a:entry", ns):
            pub = entry.find("a:published", ns).text
            day = datetime.fromisoformat(pub.replace("Z", "+00:00")).date().isoformat()
            rows.append(day)
        # return simple histogram
        counts = {}
        for day in rows:
            counts[day] = counts.get(day, 0) + 1
        return counts
    def fetch(self, days=EARLY_WARNING_DAYS):
        end = datetime.utcnow().date()
        start = end - timedelta(days=days - 1)
        arxiv_map = self._arxiv_counts(start, end)
        rows = []
        for i in range(days):
            day = (start + timedelta(days=i)).isoformat()
            pubmed = self._pubmed_count(day)
            arxiv = arxiv_map.get(day, 0)
            rows.append({"timestamp": datetime.fromisoformat(f"{day}T12:00:00"), "source": "literature", "metric": "zoonosis_publications", "value": float(pubmed + arxiv), "location": "global"})
            rows.append({"timestamp": datetime.fromisoformat(f"{day}T12:00:00"), "source": "literature", "metric": "veterinary_reports", "value": float(pubmed), "location": "global"})
        return rows