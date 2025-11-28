from fastapi import FastAPI, Query, HTTPException, Request, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import Optional

from src.pipeline import SpilloverPredictor
from src.config import EARLY_WARNING_DAYS, DEFAULT_BBOX, API_KEY, RATE_LIMIT_PER_MIN
from src.db import init_db
from src.services.alerts import maybe_alert

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)
predictor = SpilloverPredictor()

_RATE_BUCKETS = {}
def require_api_key(request: Request):
    if API_KEY:
        key = request.headers.get("x-api-key") or request.query_params.get("api_key")
        if key != API_KEY:
            raise HTTPException(status_code=401, detail="invalid api key")
def rate_limit(request: Request):
    import time
    ident = request.client.host or "local"
    now = int(time.time())
    win = now // 60
    bucket = _RATE_BUCKETS.get(ident)
    if not bucket or bucket[0] != win:
        _RATE_BUCKETS[ident] = (win, 1)
    else:
        count = bucket[1] + 1
        if count > RATE_LIMIT_PER_MIN:
            raise HTTPException(status_code=429, detail="rate limit exceeded")
        _RATE_BUCKETS[ident] = (win, count)

class PredictResponse(BaseModel):
    probability: float
    risk_score: float
    level: str
    confidence_interval: list
    index: list
    prediction_id: int

class RiskPoint(BaseModel):
    lat: float
    lon: float
    score: float
    level: str

@app.on_event("startup")
def startup_event():
    init_db()
    dfs = predictor.collect(days=EARLY_WARNING_DAYS)
    predictor.persist_raw(dfs)
    predictor.fit(dfs)

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/")
def root():
    return {
        "message": "AI Biosecurity API",
        "endpoints": ["/health", "/predict", "/risk_map", "/docs"],
    }

@app.get("/predict", response_model=PredictResponse, dependencies=[Depends(require_api_key), Depends(rate_limit)])
def predict(days: Optional[int] = Query(default=EARLY_WARNING_DAYS, ge=7, le=60)):
    try:
        dfs = predictor.collect(days=days)
        res = predictor.predict(dfs)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    maybe_alert(res)
    return res

@app.get("/risk_map", response_model=list[RiskPoint], dependencies=[Depends(require_api_key), Depends(rate_limit)])
def risk_map():
    try:
        dfs = predictor.collect(days=EARLY_WARNING_DAYS)
        res = predictor.predict(dfs)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    minx, miny, maxx, maxy = DEFAULT_BBOX
    lat = (miny + maxy) / 2.0
    lon = (minx + maxx) / 2.0
    return [{"lat": lat, "lon": lon, "score": res["risk_score"], "level": res["level"]}]

@app.get("/metrics", dependencies=[Depends(require_api_key), Depends(rate_limit)])
def metrics(days: Optional[int] = Query(default=EARLY_WARNING_DAYS, ge=7, le=60)):
    dfs = predictor.collect(days=days)
    series: dict[str, list] = {}
    for df in dfs:
        for r in df:
            key = f"{r['source']}.{r['metric']}"
            series.setdefault(key, []).append({"t": r["timestamp"].isoformat(), "v": float(r["value"])})
    return {"series": series}

@app.get("/ui", response_class=HTMLResponse)
def ui():
    return """
<!doctype html>
<html>
<head>
  <meta charset=\"utf-8\" />
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
  <title>AI Biosecurity Dashboard</title>
  <link rel=\"stylesheet\" href=\"https://unpkg.com/leaflet@1.9.4/dist/leaflet.css\" />
  <script src=\"https://unpkg.com/leaflet@1.9.4/dist/leaflet.js\"></script>
  <script src=\"https://cdn.jsdelivr.net/npm/chart.js\"></script>
  <style>
    :root { --bg1: #0f172a; --bg2: #1e293b; --accent: #06b6d4; --ok: #16a34a; --warn: #f59e0b; --high: #ef4444; --text: #f8fafc; }
    body { margin: 0; background: linear-gradient(135deg, var(--bg1), var(--bg2)); color: var(--text); font-family: Inter, system-ui, Arial; }
    .container { max-width: 1100px; margin: 0 auto; padding: 24px; }
    .header { display:flex; justify-content:space-between; align-items:center; }
    .title { font-size: 28px; letter-spacing: .5px; }
    .actions { display:flex; gap:10px; }
    button { background: var(--accent); color:#001; border:none; padding:10px 14px; border-radius:8px; font-weight:600; cursor:pointer; }
    button:hover { filter:brightness(1.1); }
    .grid { display:grid; grid-template-columns: repeat(4, 1fr); gap:12px; margin-top:14px; }
    .card { background:#0b1220; border:1px solid #233; border-radius:12px; padding:14px; }
    .label { font-size:12px; color:#a3b2c2; }
    .value { font-size:22px; margin-top:6px; }
    .badge { display:inline-block; padding:4px 8px; border-radius:999px; font-size:12px; font-weight:700; }
    .row { margin-top:18px; display:grid; grid-template-columns: 1fr 1fr; gap:14px; }
    canvas { background:#0b1220; border:1px solid #233; border-radius:12px; }
    #map { height: 360px; border: 1px solid #233; border-radius:12px; }
    .panel { background:#0b1220; border:1px solid #233; border-radius:12px; padding:12px; }
    input[type=number] { width:90px; padding:8px; border-radius:8px; border:1px solid #233; background:#0b1220; color:var(--text); }
    a.link { color: var(--accent); text-decoration: none; font-weight:600; }
  </style>
  <script>
    async function j(path) { const r = await fetch(path); return r.json(); }
    function levelColor(l) { if (l === 'Critical') return getComputedStyle(document.documentElement).getPropertyValue('--high'); if (l === 'High') return '#f87171'; if (l === 'Medium') return getComputedStyle(document.documentElement).getPropertyValue('--warn'); return getComputedStyle(document.documentElement).getPropertyValue('--ok'); }
    async function loadHealth() { const h = await j('/health'); document.getElementById('healthText').textContent = JSON.stringify(h); }
    async function runPredict() {
      const d = parseInt(document.getElementById('days').value || '28');
      const p = await j('/predict?days=' + d);
      document.getElementById('probVal').textContent = (p.probability * 100).toFixed(1) + '%';
      document.getElementById('riskVal').textContent = p.risk_score.toFixed(1);
      document.getElementById('levelVal').textContent = p.level;
      document.getElementById('levelVal').style.background = levelColor(p.level);
      document.getElementById('ciVal').textContent = '[' + p.confidence_interval[0].toFixed(2) + ', ' + p.confidence_interval[1].toFixed(2) + ']';
      document.getElementById('indexText').textContent = p.index.slice(-8).join('\n');
      const pc = window._probChart; const rc = window._riskChart;
      pc.data.datasets[0].data = [p.probability * 100, 100 - p.probability * 100];
      pc.data.datasets[0].backgroundColor = [levelColor(p.level), '#334155']; pc.update();
      rc.data.datasets[0].data = [p.risk_score]; rc.data.datasets[0].backgroundColor = [levelColor(p.level)]; rc.update();
    }
    async function loadRiskMap() {
      const js = await j('/risk_map');
      document.getElementById('riskText').textContent = JSON.stringify(js, null, 2);
      if (!window._map) {
        window._map = L.map('map').setView([js[0].lat, js[0].lon], 5);
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19 }).addTo(window._map);
      }
      if (window._marker) { window._map.removeLayer(window._marker); }
      window._marker = L.marker([js[0].lat, js[0].lon]).addTo(window._map);
      window._marker.bindPopup('Risk ' + js[0].score.toFixed(1) + ' (' + js[0].level + ')').openPopup();
    }
    async function loadMetrics() {
      const d = parseInt(document.getElementById('days').value || '28');
      const m = await j('/metrics?days=' + d);
      const keys = Object.keys(m.series);
      const pick = keys.slice(0, 3);
      const labels = (m.series[pick[0]]||[]).map(p => p.t);
      const colors = ['#06b6d4', '#22c55e', '#f59e0b'];
      const datasets = pick.map((k, i) => ({ label: k, data: (m.series[k]||[]).map(p => p.v), borderColor: colors[i%colors.length], backgroundColor: colors[i%colors.length] + '40', tension: 0.2 }));
      const ctx = document.getElementById('trendChart');
      if (!window._trendChart) {
        window._trendChart = new Chart(ctx, { type: 'line', data: { labels, datasets }, options: { plugins: { legend: { position: 'bottom' } }, scales: { x: { ticks: { color: '#a3b2c2' } }, y: { ticks: { color: '#a3b2c2' } } } } });
      } else {
        window._trendChart.data.labels = labels;
        window._trendChart.data.datasets = datasets;
        window._trendChart.update();
      }
    }
    function initCharts() {
      const pctx = document.getElementById('probChart');
      const rctx = document.getElementById('riskChart');
      window._probChart = new Chart(pctx, { type: 'doughnut', data: { labels: ['Probability', 'Remaining'], datasets: [{ data: [0, 100], backgroundColor: ['#22c55e', '#334155'] }] }, options: { plugins: { legend: { display: false } } } });
      window._riskChart = new Chart(rctx, { type: 'bar', data: { labels: ['Risk Score'], datasets: [{ data: [0], backgroundColor: ['#22c55e'] }] }, options: { plugins: { legend: { display: false } }, scales: { y: { min: 0, max: 100 } } } });
    }
    window.addEventListener('load', () => { initCharts(); loadHealth(); loadRiskMap(); loadMetrics(); });
  </script>
  </head>
<body>
  <div class=\"container\">
    <div class=\"header\">
      <div class=\"title\">AI Biosecurity Dashboard</div>
      <div class=\"actions\">
        <input id=\"days\" type=\"number\" min=\"7\" max=\"60\" value=\"28\" />
        <button onclick=\"runPredict()\">Run Prediction</button>
        <button onclick=\"loadRiskMap()\">Risk Map</button>
        <button onclick=\"loadMetrics()\">Metrics</button>
        <a class=\"link\" href=\"/docs\" target=\"_blank\">API Docs</a>
      </div>
    </div>
    <div class=\"grid\">
      <div class=\"card\"><div class=\"label\">Health</div><div class=\"value\" id=\"healthText\"></div></div>
      <div class=\"card\"><div class=\"label\">Probability</div><div class=\"value\" id=\"probVal\">0%</div></div>
      <div class=\"card\"><div class=\"label\">Risk Score</div><div class=\"value\" id=\"riskVal\">0.0</div></div>
      <div class=\"card\"><div class=\"label\">Level</div><div class=\"badge\" id=\"levelVal\">Low</div></div>
    </div>
    <div class=\"row\">
      <div class=\"panel\"><div class=\"label\">Confidence Interval</div><div class=\"value\" id=\"ciVal\">[0.00, 0.00]</div><div class=\"label\" style=\"margin-top:8px\">Index Tail</div><pre id=\"indexText\" style=\"margin-top:6px\"></pre></div>
      <div class=\"panel\"><canvas id=\"probChart\" height=\"180\"></canvas><canvas id=\"riskChart\" height=\"180\" style=\"margin-top:12px\"></canvas></div>
    </div>
    <div class=\"row\">
      <div class=\"panel\"><div class=\"label\">Risk Map Data</div><pre id=\"riskText\" style=\"margin-top:6px\"></pre></div>
      <div id=\"map\"></div>
    </div>
    <div class=\"row\">
      <div class=\"panel\" style=\"grid-column: 1 / -1\"><div class=\"label\">Metric Trends</div><canvas id=\"trendChart\" height=\"220\" style=\"margin-top:8px\"></canvas></div>
    </div>
  </div>
</body>
</html>
"""
