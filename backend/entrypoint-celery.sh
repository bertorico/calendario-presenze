#!/bin/bash
set -e

# Funzione per logging
log() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') [CELERY-ENTRYPOINT] $1"
}

# Funzione per attendere servizio
wait_for_service() {
    local host=$1
    local port=$2
    local service_name=$3
    local max_attempts=30
    local attempt=1

    log "🔍 Attendo che $service_name sia disponibile su $host:$port..."
    
    while ! nc -z "$host" "$port"; do
        if [ $attempt -eq $max_attempts ]; then
            log "❌ $service_name non disponibile dopo $max_attempts tentativi"
            exit 1
        fi
        log "⏳ Tentativo $attempt/$max_attempts per $service_name..."
        sleep 2
        attempt=$((attempt + 1))
    done
    
    log "✅ $service_name è disponibile!"
}

log "🔄 Avvio servizio Celery..."

# 🔍 Attendo che i servizi esterni siano pronti
if [ -n "${DATABASE_HOST}" ]; then
    wait_for_service "${DATABASE_HOST}" "${DATABASE_PORT:-5432}" "Database"
fi

if [ -n "${REDIS_URL}" ]; then
    # Estrai host e porta da REDIS_URL (gestisce sia redis://redis:6379/0 che redis://:password@redis:6379/0)
    REDIS_HOST=$(echo $REDIS_URL | sed -E 's|redis://(.*@)?([^:/]+):([0-9]+).*|\2|')
    REDIS_PORT=$(echo $REDIS_URL | sed -E 's|redis://(.*@)?([^:/]+):([0-9]+).*|\3|')
    wait_for_service "$REDIS_HOST" "$REDIS_PORT" "Redis"
fi

# 🔧 Test connessione database (veloce)
log "🔍 Test connessione database..."
python manage.py check --database default

log "🚀 Eseguo comando Celery: $@"
exec "$@"