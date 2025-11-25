from fastapi import FastAPI, Query
from pydantic import BaseModel
from typing import Optional

from src.pipeline import SpilloverPredictor
from src.config import EARLY_WARNING_DAYS, DEFAULT_BBOX
from src.db import init_db
from src.services.alerts import maybe_alert

app = FastAPI()
predictor = SpilloverPredictor()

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

@app.get("/predict", response_model=PredictResponse)
def predict(days: Optional[int] = Query(default=EARLY_WARNING_DAYS, ge=7, le=60)):
    dfs = predictor.collect(days=days)
    res = predictor.predict(dfs)
    maybe_alert(res)
    return res

@app.get("/risk_map", response_model=list[RiskPoint])
def risk_map():
    dfs = predictor.collect(days=EARLY_WARNING_DAYS)
    res = predictor.predict(dfs)
    minx, miny, maxx, maxy = DEFAULT_BBOX
    lat = (miny + maxy) / 2.0
    lon = (minx + maxx) / 2.0
    return [{"lat": lat, "lon": lon, "score": res["risk_score"], "level": res["level"]}]