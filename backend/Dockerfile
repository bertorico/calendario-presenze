# Calendario - Multi-stage production ready Dockerfile
FROM python:3.11-slim AS base

# Variabili di ambiente per Python
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONHASHSEED=random \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Stage di build per dipendenze
FROM base AS builder

WORKDIR /app

# Installa dipendenze di sistema per build (incluse per WeasyPrint)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    gcc \
    libffi-dev \
    libcairo2-dev \
    libpango1.0-dev \
    libgdk-pixbuf-2.0-dev \
    && rm -rf /var/lib/apt/lists/*

# Installa dipendenze Python in un virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

# Stage finale per runtime
FROM base AS runtime

# Installa solo dipendenze runtime necessarie (incluse librerie per WeasyPrint)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    netcat-traditional \
    curl \
    libpango-1.0-0 \
    libpangoft2-1.0-0 \
    libharfbuzz0b \
    libffi8 \
    libgdk-pixbuf-2.0-0 \
    libcairo2 \
    libpangocairo-1.0-0 \
    shared-mime-info \
    fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Copia virtual environment dal builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Imposta workdir
WORKDIR /app

# Copia il codice dell'applicazione
COPY . .

# Crea directory necessarie
RUN mkdir -p logs media staticfiles

# Rende eseguibile l'entrypoint
RUN chmod +x entrypoint.sh

# Rimangono come root per evitare problemi di permessi con volumi

# Health check per container
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health/ 2>/dev/null || exit 1

# Espone porta
EXPOSE 8000

# Entrypoint e comando di default
ENTRYPOINT ["./entrypoint.sh"]