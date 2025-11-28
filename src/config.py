import os

DB_URL = os.getenv("DB_URL", "postgresql+psycopg2://user:password@localhost:5432/biosecurity")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
SENTINEL_CLIENT_ID = os.getenv("SENTINEL_CLIENT_ID", "")
SENTINEL_CLIENT_SECRET = os.getenv("SENTINEL_CLIENT_SECRET", "")
SENTINEL_OAUTH_URL = os.getenv("SENTINEL_OAUTH_URL", "https://services.sentinel-hub.com/oauth/token")
SENTINEL_STAT_API = os.getenv("SENTINEL_STAT_API", "https://services.sentinel-hub.com/api/statistical/v1/process")
DEFAULT_BBOX = [float(x) for x in os.getenv("DEFAULT_BBOX", "-74.0,-10.0,-50.0,5.0").split(",")]
ACCURACY_THRESHOLD = 0.89
EARLY_WARNING_DAYS = 28
FALSE_POSITIVE_RATE_TARGET = 0.05
PROCESSING_LATENCY_TARGET_SECONDS = 3600
DATA_FRESHNESS_TARGET_SECONDS = 86400
ALERT_EMAIL = os.getenv("ALERT_EMAIL", "")
SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASS", "")
FROM_EMAIL = os.getenv("FROM_EMAIL", "")
TWILIO_SID = os.getenv("TWILIO_SID", "")
TWILIO_TOKEN = os.getenv("TWILIO_TOKEN", "")
TWILIO_FROM = os.getenv("TWILIO_FROM", "")
ALERT_SMS = os.getenv("ALERT_SMS", "")
API_KEY = os.getenv("API_KEY", "")
RATE_LIMIT_PER_MIN = int(os.getenv("RATE_LIMIT_PER_MIN", "60"))