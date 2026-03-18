# ---------- Stage 1: Builder ----------
FROM python:3.12-slim AS builder

WORKDIR /app

# Install build dependencies only
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        gcc \
        libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements early for caching
COPY backend/requirements.txt .

# Install Python deps into a dedicated directory
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# Install Playwright browsers + deps (into builder layer)
RUN pip install --no-cache-dir playwright \
    && playwright install chromium \
    && playwright install-deps chromium

# ---------- Stage 2: Runtime ----------
FROM python:3.12-slim

WORKDIR /app

# Install only runtime system dependencies (NO gcc)
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libpq5 \
    && rm -rf /var/lib/apt/lists/*

# Copy installed Python packages
COPY --from=builder /install /usr/local

# Copy Playwright browser binaries + cache
COPY --from=builder /root/.cache/ms-playwright /root/.cache/ms-playwright

# Copy app source
COPY backend /app

ENV PYTHONUNBUFFERED=1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]