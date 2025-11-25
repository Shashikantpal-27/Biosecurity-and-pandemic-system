from sqlalchemy.orm import declarative_base
from sqlalchemy import Column, Integer, Float, String, DateTime
from datetime import datetime

Base = declarative_base()

class RawMetric(Base):
    __tablename__ = "raw_metrics"
    id = Column(Integer, primary_key=True)
    timestamp = Column(DateTime, index=True, nullable=False)
    source = Column(String, index=True, nullable=False)
    metric = Column(String, index=True, nullable=False)
    value = Column(Float, nullable=False)
    location_text = Column(String, index=True, nullable=True)
    

class Prediction(Base):
    __tablename__ = "predictions"
    id = Column(Integer, primary_key=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True, nullable=False)
    probability = Column(Float, nullable=False)
    risk_score = Column(Float, nullable=False)
    level = Column(String, index=True, nullable=False)
    lower_ci = Column(Float, nullable=False)
    upper_ci = Column(Float, nullable=False)