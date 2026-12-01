FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

COPY pyproject.toml README.md ./
COPY app ./app
RUN pip install --no-cache-dir ".[llm]"

COPY alembic.ini ./
COPY migrations ./migrations

RUN useradd --create-home appuser && mkdir -p /data/storage && chown appuser /data/storage
USER appuser
ENV STORAGE_DIR=/data/storage

EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
