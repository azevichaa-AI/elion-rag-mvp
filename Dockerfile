FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV SEED_DATA_PATH=/app/data/seed_documents.json
ENV SOURCES_PATH=/app/data/sources.yaml
ENV DOCUMENTS_MANIFEST_PATH=/app/data/documents_manifest.json
ENV DATABASE_URL=sqlite:///./storage/elion.db

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential curl \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/app ./app
COPY backend/storage ./storage
COPY data ./data

EXPOSE 8000

CMD sh -c "python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"
