import os
from src.config import DB_URL

DISABLE_DB = os.getenv("DISABLE_DB", "false").lower() == "true"

if not DISABLE_DB:
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    engine = create_engine(DB_URL, pool_pre_ping=True, future=True)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
else:
    engine = None
    class _DummySession:
        def __enter__(self):
            return None
        def __exit__(self, exc_type, exc, tb):
            return False
    def SessionLocal():
        return _DummySession()

def init_db():
    if DISABLE_DB:
        return
    from src.db_models import Base
    Base.metadata.create_all(bind=engine)