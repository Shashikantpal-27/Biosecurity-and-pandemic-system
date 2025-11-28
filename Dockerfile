FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y build-essential && rm -rf /var/lib/apt/lists/*

COPY src /app/src
COPY dashboard /app/dashboard
COPY Dockerfile /app/Dockerfile

RUN pip install --no-cache-dir fastapi uvicorn pydantic numpy requests sqlalchemy psycopg2-binary celery redis twilio

ENV DISABLE_DB=true \
    API_KEY="" \
    RATE_LIMIT_PER_MIN=60

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "src.services.api:app", "--host", "0.0.0.0", "--port", "8000"]