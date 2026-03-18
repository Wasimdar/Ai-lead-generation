FROM python:3.12-slim

WORKDIR /app

COPY backend/requirements.txt /app/requirements.txt

# System deps (gcc, libpq for psycopg2), pip install, then Playwright Chromium + its system deps
RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc libpq-dev \
    && pip install --no-cache-dir -r /app/requirements.txt \
    && playwright install-deps chromium \
    && playwright install chromium \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

COPY backend /app

ENV PYTHONUNBUFFERED=1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
