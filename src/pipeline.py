from src.data.satellite import SatelliteDataCollector
from src.data.wildlife import WildlifeTradeMonitor
from src.data.literature import ScientificLiteratureProcessor
from src.data.vet_reports import VeterinaryReportCollector
from src.data.environment import EnvironmentalDataCollector
from src.ml.preprocess import DataPreprocessor
from src.ml.models import LSTMSpilloverModel, make_sequence
from src.ml.anomaly import AnomalyDetector
from src.ml.risk import RiskAssessor
from src.config import EARLY_WARNING_DAYS
from src.db import SessionLocal
 

class SpilloverPredictor:
    def __init__(self):
        self.collectors = [
            SatelliteDataCollector(),
            WildlifeTradeMonitor(),
            ScientificLiteratureProcessor(),
            VeterinaryReportCollector(),
            EnvironmentalDataCollector(),
        ]
        self.preprocessor = DataPreprocessor()
        self.model = None
        self.anomaly = AnomalyDetector()
        self.risk = RiskAssessor()
    def collect(self, days=EARLY_WARNING_DAYS):
        dfs = [c.fetch(days=days) for c in self.collectors]
        return dfs
    def persist_raw(self, dfs):
        with SessionLocal() as db:
            if db is None:
                return
            for df in dfs:
                for r in df:
                    try:
                        from src.db_models import RawMetric
                        db.add(RawMetric(timestamp=r["timestamp"], source=r["source"], metric=r["metric"], value=float(r["value"]), location_text=str(r.get("location", ""))))
                    except Exception:
                        pass
            db.commit()
    def fit(self, dfs):
        Xs, idx = self.preprocessor.fit_transform(dfs)
        seq = make_sequence(Xs, seq_len=28)
        input_dim = seq.shape[-1]
        self.model = LSTMSpilloverModel(input_dim)
        self.anomaly.fit(Xs)
    def predict(self, dfs):
        Xs, idx = self.preprocessor.transform(dfs)
        seq = make_sequence(Xs, seq_len=28)
        prob = float(self.model.predict(seq))
        anom = self.anomaly.score(Xs)
        score = self.risk.score(prob, anomaly=anom)
        level = self.risk.level(prob)
        ci = self.risk.interval(prob)
        res = {"probability": prob, "risk_score": score, "level": level, "confidence_interval": ci, "index": [str(i) for i in idx]}
        with SessionLocal() as db:
            if db is None:
                res["prediction_id"] = -1
                return res
            try:
                from src.db_models import Prediction
                pred = Prediction(probability=prob, risk_score=score, level=level, lower_ci=ci[0], upper_ci=ci[1])
                db.add(pred)
                db.commit()
                db.refresh(pred)
                res["prediction_id"] = pred.id
            except Exception:
                res["prediction_id"] = -1
        return res