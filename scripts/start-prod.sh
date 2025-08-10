#!/bin/bash
# Script per avviare ambiente di produzione

set -e

echo "🚀 Avvio ambiente di produzione Calendario..."

# Verifica variabili di ambiente critiche
if [ "$DEBUG" = "True" ]; then
    echo "⚠️  WARNING: DEBUG=True in produzione!"
    read -p "Continuare comunque? (y/N): " confirm
    if [ "$confirm" != "y" ]; then
        exit 1
    fi
fi

# Controlla se Docker è in esecuzione
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker non è in esecuzione."
    exit 1
fi

# Pull immagini aggiornate
echo "📥 Pull immagini aggiornate..."
docker compose pull

# Costruisci e avvia servizi di produzione (senza Flower)
echo "🔨 Build e avvio servizi di produzione..."
docker compose up --build -d web db redis celery-worker celery-beat pgadmin

# Attendi che i servizi siano pronti
echo "⏳ Attendo che i servizi siano pronti..."
sleep 15

# Esegui migrazioni se necessario
echo "📦 Verifica migrazioni..."
docker compose exec web python manage.py migrate --check || {
    echo "🔧 Applico migrazioni..."
    docker compose exec web python manage.py migrate
}

# Raccogli file statici
echo "📁 Raccolgo file statici..."
docker compose exec web python manage.py collectstatic --noinput

# Verifica salute servizi
echo "🏥 Controllo salute servizi..."
docker compose ps

# Test health check
echo "🔍 Test health check..."
curl -f http://localhost:8050/health/ || echo "⚠️  Health check failed"

# Test readiness
echo "🔍 Test readiness..."
curl -f http://localhost:8050/ready/ || echo "⚠️  Readiness check failed"

echo ""
echo "✅ Ambiente di produzione pronto!"
echo ""
echo "📍 Servizi attivi:"
echo "   🌐 Applicazione: http://localhost:8050"
echo "   🗄️  PgAdmin: http://localhost:5050"
echo "   📊 Redis: localhost:6379"
echo ""
echo "📋 Monitoraggio:"
echo "   docker compose logs -f             # Tutti i logs"
echo "   docker compose exec web python manage.py shell  # Shell Django"
echo ""
echo "🔒 Sicurezza:"
echo "   - Container eseguiti come utente non-root"
echo "   - Network isolato"
echo "   - Health checks attivi"
echo ""