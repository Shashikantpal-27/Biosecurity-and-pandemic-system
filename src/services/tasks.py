from celery import Celery
from datetime import datetime

from src.config import REDIS_URL, EARLY_WARNING_DAYS
from src.pipeline import SpilloverPredictor
from src.db import init_db
from src.services.alerts import maybe_alert

celery_app = Celery("tasks", broker=REDIS_URL, backend=REDIS_URL)
predictor = SpilloverPredictor()

@celery_app.on_after_configure.connect
def setup_periodic_tasks(sender, **kwargs):
    sender.add_periodic_task(3600.0, refresh_data.s(), name="refresh_data_hourly")
    sender.add_periodic_task(1800.0, run_predictions.s(), name="run_predictions_half_hour")

@celery_app.task
def refresh_data():
    init_db()
    dfs = predictor.collect(days=EARLY_WARNING_DAYS)
    predictor.persist_raw(dfs)
    predictor.fit(dfs)
    return {"status": "refreshed", "time": datetime.utcnow().isoformat()}

@celery_app.task
def run_predictions(days=EARLY_WARNING_DAYS):
    dfs = predictor.collect(days=days)
    res = predictor.predict(dfs)
    maybe_alert(res)
    return res