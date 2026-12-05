FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --shell /bin/bash appuser

COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

COPY pyproject.toml /app/pyproject.toml
COPY backend /app/backend
COPY src /app/src
COPY tests /app/tests
COPY sample_data /app/sample_data
COPY benchmarks /app/benchmarks

RUN chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

CMD ["sh", "-c", "python -m src.cli seed --file sample_data/sample_conversations.json && uvicorn backend.app.main:app --host 0.0.0.0 --port 8000"]
