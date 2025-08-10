#!/bin/bash
# Script per backup automatico del database PostgreSQL

set -e

# Configurazione
BACKUP_DIR="/opt/calendario_docker/backups"
DB_NAME=${DATABASE_NAME:-calendario_db}
DB_USER=${DATABASE_USER:-calendario_user}
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="$BACKUP_DIR/${DB_NAME}_backup_${TIMESTAMP}.sql"

# Crea directory backup se non exists
mkdir -p "$BACKUP_DIR"

echo "Avvio backup database: $DB_NAME"
echo "File di destinazione: $BACKUP_FILE"

# Esegue backup tramite docker compose
docker compose exec -T db pg_dump -U "$DB_USER" "$DB_NAME" > "$BACKUP_FILE"

# Comprime il backup
gzip "$BACKUP_FILE"

echo "Backup completato: ${BACKUP_FILE}.gz"

# Pulizia backup vecchi (mantiene ultimi 7 giorni)
find "$BACKUP_DIR" -name "*.sql.gz" -mtime +7 -delete

echo "Pulizia backup vecchi completata"