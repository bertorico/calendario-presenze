#!/bin/bash
# Healthcheck completo per il sistema Calendario Docker

set -e

echo "=== CALENDARIO DOCKER HEALTHCHECK ==="
echo "Data: $(date)"
echo ""

# Funzione per controllare status di un servizio
check_service() {
    local service=$1
    echo -n "🔍 Controllando $service... "
    
    if docker compose ps "$service" | grep -q "Up"; then
        echo "✅ OK"
        return 0
    else
        echo "❌ ERRORE"
        return 1
    fi
}

# Funzione per test HTTP endpoint
check_endpoint() {
    local url=$1
    local name=$2
    echo -n "🌐 Controllando $name ($url)... "
    
    if curl -sf "$url" > /dev/null 2>&1; then
        echo "✅ OK"
        return 0
    else
        echo "❌ ERRORE"
        return 1
    fi
}

# Check container status
echo "📦 STATUS CONTAINER:"
check_service "db" || exit 1
check_service "redis" || exit 1
check_service "web" || exit 1
check_service "celery-worker" || exit 1
check_service "celery-beat" || exit 1

echo ""

# Check endpoints
echo "🌐 TEST ENDPOINT:"
check_endpoint "http://localhost:8050/health/" "Django Health"
check_endpoint "http://localhost:8050/ready/" "Django Ready"
check_endpoint "http://localhost:8050/live/" "Django Live"

echo ""

# Check database connectivity
echo "🗄️ TEST DATABASE:"
echo -n "Connessione PostgreSQL... "
if docker compose exec -T db pg_isready -U "${DATABASE_USER:-calendario_user}" > /dev/null 2>&1; then
    echo "✅ OK"
else
    echo "❌ ERRORE"
    exit 1
fi

# Check Redis
echo "📦 TEST REDIS:"
echo -n "Connessione Redis... "
if docker compose exec -T redis redis-cli ping | grep -q "PONG"; then
    echo "✅ OK"
else
    echo "❌ ERRORE"
    exit 1
fi

# Check Celery worker
echo "👷 TEST CELERY:"
echo -n "Celery Worker... "
if docker compose exec -T celery-worker celery -A app inspect ping | grep -q "pong"; then
    echo "✅ OK"
else
    echo "❌ ERRORE"
    exit 1
fi

echo ""
echo "🎉 TUTTI I CONTROLLI COMPLETATI CON SUCCESSO!"
echo "=========================="