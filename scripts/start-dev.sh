#!/bin/bash
# Script per avviare ambiente di sviluppo completo

set -e

echo "🚀 Avvio ambiente di sviluppo Calendario..."

# Controlla se Docker è in esecuzione
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker non è in esecuzione. Avvia Docker Desktop/Engine."
    exit 1
fi

# Costruisci e avvia tutti i servizi (include Flower via profilo monitoring)
echo "🔨 Build e avvio servizi..."
docker compose --profile monitoring up --build -d

# Attendi che i servizi siano pronti
echo "⏳ Attendo che i servizi siano pronti..."
sleep 10

# Controlla salute dei servizi
echo "🏥 Controllo salute servizi..."
docker compose ps

# Test health check
echo "🔍 Test health check..."
curl -f http://localhost:8050/health/ || echo "⚠️  Health check failed"

echo ""
echo "✅ Ambiente pronto!"
echo ""
echo "📍 Servizi disponibili:"
echo "   🌐 Applicazione: http://localhost:8050"
echo "   🌺 Flower (Celery): http://localhost:5555"
echo "   📊 Redis: localhost:6379"
echo "   🗄️  PgAdmin: disabilitato (de-commenta il servizio in docker-compose.yaml per abilitarlo)"
echo ""
echo "🔑 Credenziali di sviluppo:"
echo "   Admin Django: admin/admin123"
echo ""
echo "📋 Comandi utili:"
echo "   docker compose logs -f web          # Logs dell'app"
echo "   docker compose logs -f celery-worker # Logs Celery"
echo "   docker compose down                  # Ferma tutto"
echo "   docker compose exec web bash        # Shell nel container"
echo ""