#!/bin/bash
set -e

# Funzione per logging
log() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') [ENTRYPOINT] $1"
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

# Verifica e crea directory necessarie
log "📁 Verifico directory necessarie..."
mkdir -p logs media staticfiles
log "✅ Directory create"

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

# 🆕 CREA IL PROGETTO DJANGO SE NON ESISTE (solo in development)
if [ ! -f manage.py ]; then
    if [ "$DEBUG" = "True" ]; then
        log "⚙️ Nessun progetto Django trovato. Creo un nuovo progetto..."
        django-admin startproject app .
    else
        log "❌ Progetto Django non trovato. Aborting in produzione."
        exit 1
    fi
fi

# 🆕 CREA L'APP SE NON ESISTE (solo in development)
if [ ! -d calendario/ ]; then
    if [ "$DEBUG" = "True" ]; then
        log "🧱 Creo l'app Django 'calendario'..."
        python manage.py startapp calendario
    else
        log "❌ App calendario non trovata. Aborting in produzione."
        exit 1
    fi
fi

# 🔧 Test connessione database
log "🔍 Test connessione database..."
python manage.py check --database default

# 📦 Applico migrazioni
log "🔧 Applico migrazioni..."
python manage.py makemigrations --noinput
python manage.py migrate --noinput

# 🔍 Test connessione Redis (se disponibile)
if [ -n "${REDIS_URL}" ]; then
    log "🔍 Test connessione Redis..."
    python -c "
import django
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app.settings')
django.setup()
from django.core.cache import cache
try:
    cache.set('test_key', 'test_value', 30)
    result = cache.get('test_key')
    if result == 'test_value':
        print('✅ Redis connesso correttamente')
    else:
        print('⚠️  Redis raggiungibile ma cache non funziona')
except Exception as e:
    print(f'❌ Errore Redis: {e}')
"
fi

# 📁 Raccolgo statici (solo per il servizio web, non per Celery)
if [[ "${CONTAINER_TYPE}" != "celery" ]]; then
    log "📂 Raccolgo file statici..."
    python manage.py collectstatic --noinput --clear
fi

# 👤 Crea superuser se non esiste (solo in development e solo per il servizio web)
if [ "$DEBUG" = "True" ] && [[ "${CONTAINER_TYPE}" != "celery" ]]; then
    log "👤 Verifica superuser..."
    python manage.py shell -c "
from django.contrib.auth.models import User
if not User.objects.filter(is_superuser=True).exists():
    User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
    print('✅ Superuser creato: admin/admin123')
else:
    print('ℹ️  Superuser già esistente')
"
fi

# 🚀 Avvia applicazione o servizio Celery
if [ $# -eq 0 ]; then
    # Nessun argomento: avvia il server web Gunicorn
    WORKERS=${GUNICORN_WORKERS:-4}
    MAX_REQUESTS=${GUNICORN_MAX_REQUESTS:-1000}
    MAX_REQUESTS_JITTER=${GUNICORN_MAX_REQUESTS_JITTER:-100}
    
    log "🚀 Avvio Gunicorn con $WORKERS workers..."
    log "📊 Configurazione: max-requests=$MAX_REQUESTS, max-requests-jitter=$MAX_REQUESTS_JITTER"
    
    exec gunicorn app.wsgi:application \
        --bind 0.0.0.0:8000 \
        --workers $WORKERS \
        --max-requests $MAX_REQUESTS \
        --max-requests-jitter $MAX_REQUESTS_JITTER \
        --timeout 30 \
        --keep-alive 2 \
        --log-level info \
        --access-logfile - \
        --error-logfile -
else
    # Argomenti passati: esegui il comando (es. celery worker, celery beat)
    log "🔄 Eseguo comando: $@"
    exec "$@"
fi

