# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 🗓️ Calendario Docker - Sistema di Gestione Permessi e Presenze

### Architettura Generale
Sistema basato su Docker Compose con architettura enterprise a microservizi:
- **Django + Gunicorn** (web server principale)
- **PostgreSQL** (database principale)
- **Redis** (cache e message queue)
- **Celery Worker** (elaborazione task in background)
- **Celery Beat** (task schedulati)
- **PgAdmin** (gestione database)

### Comandi Principali

#### Avvio Sviluppo
```bash
./scripts/start-dev.sh
# oppure
docker compose --profile monitoring up --build -d
```

#### Avvio Produzione
```bash
./scripts/start-prod.sh
# oppure
docker compose up --build -d web db redis celery-worker celery-beat pgadmin
```

#### Debugging e Manutenzione
```bash
# Django shell nel container
docker compose exec web python manage.py shell

# Migrazioni database
docker compose exec web python manage.py migrate

# Logs specifici
docker compose logs -f web
docker compose logs -f celery-worker

# Health check endpoints
curl http://localhost:8050/health/
curl http://localhost:8050/ready/
curl http://localhost:8050/live/
```

#### Test e Validazione
```bash
# Verifica database
docker compose exec web python manage.py check --database default

# Test Redis
docker compose exec web python -c "from django.core.cache import cache; cache.set('test', 'value'); print('Redis OK' if cache.get('test') == 'value' else 'Redis FAIL')"

# Celery worker status
docker compose exec celery-worker celery -A app inspect active
```

### Architettura del Codice

#### Modelli Principali (calendario/models.py)
- **Employee**: Dipendenti con gestione part-time e orari di lavoro
- **PermessiRichiesta**: Gestione permessi (ferie, rol, exfest, straordinario)
- **SaldoOre**: Sistema di contabilizzazione ore per tipo di permesso
- **SmartWorkingSchedule**: Programmazione smart working settimanale
- **SmartWorkingChange**: Eccezioni giornaliere smart working
- **Festivita**: Gestione festività ricorrenti e specifiche

#### Business Logic Layer (calendario/business_logic/)
- **PermessiService**: Logica di creazione permessi con validazione sovrapposizioni e saldi
- **BalanceService**: Calcolo saldi ferie/rol/exfest con cache
- **EmailService**: Gestione notifiche email

#### Pattern Architetturali Chiave
- **Service Layer**: Business logic estratta dalle views per riutilizzabilità
- **Exception Handling**: Middleware personalizzato per gestione errori (CalendarioExceptionMiddleware)
- **Validation Layer**: Validatori custom nel file validators.py
- **Caching**: Redis per performance con invalidazione intelligente

#### Task Celery (calendario/tasks.py)
- Task schedulati per promemoria ferie accumulate (Lunedì 9:00)
- Pulizia automatica cache (ogni giorno 2:00)
- Backup automatico database (Domenica 3:00)

#### Template Structure
- Base template in `templates/main/base.html`
- Form templates con widget_tweaks per styling
- Email templates in `templates/email/`

### Convenzioni di Sviluppo

#### Gestione Permessi
- Validazione orari con esclusione automatica pausa pranzo (13:00-13:30)
- Calcolo ore effettive con sovrapposizioni temporali
- Verifica saldi disponibili prima dell'inserimento
- Notifiche email automatiche agli amministratori

#### Database e Migrazioni
- Usa sempre `docker compose exec web python manage.py makemigrations`
- Modelli con validazione full_clean() nel save()
- Unique constraints per evitare duplicati (SmartWorkingChange, SaldoOre)

#### Debugging Permessi
Se i permessi non si salvano:
1. Controllare logs: `docker compose logs -f web`
2. Verificare validazione in `models.py` e `validators.py`
3. Controllare middleware `CalendarioExceptionMiddleware`
4. Testare form validation nel template

#### Configurazione Ambiente
File `.env` con variabili per:
- Database PostgreSQL
- Redis/Celery
- Email SMTP
- Debug e sicurezza
- **Rate limiting email configurabile**

#### Rate Limiting Email
Sistema configurabile tramite variabile `EMAIL_RATE_LIMIT_SECONDS`:
- `0` = Rate limiting **DISABILITATO** (email illimitate)
- `60` = 1 email ogni minuto  
- `300` = 1 email ogni 5 minuti (default)
- Qualsiasi valore > 0 = Rate limiting personalizzato

```bash
# Nel file .env
EMAIL_RATE_LIMIT_SECONDS=0  # Disabilita completamente

# Comando diagnosi email
docker compose exec web python manage.py diagnose_email
```

### Struttura Porte
- **8050**: Applicazione web principale
- **5050**: PgAdmin
- **5555**: Flower (monitoring Celery, solo development)
- **6379**: Redis (esposto per debug)

### Scripts di Manutenzione

#### Backup Database
```bash
./scripts/backup-db.sh
```
Esegue backup automatico del database PostgreSQL con timestamp e compressione.
I backup vengono mantenuti per 7 giorni.

#### Healthcheck Sistema
```bash
./scripts/healthcheck.sh
```
Verifica completa dello stato del sistema:
- Status containers
- Connettività database e Redis
- Endpoint health Django
- Status Celery worker

#### Configurazione Multi-Environment
Il progetto ora supporta configurazioni separate:
- `app/settings/base.py` - Configurazioni condivise
- `app/settings/development.py` - Settings per sviluppo
- `app/settings/production.py` - Settings ottimizzati per produzione

Per usare environment specifico:
```bash
export DJANGO_SETTINGS_MODULE=app.settings.production
# oppure
export DJANGO_SETTINGS_MODULE=app.settings.development
```

#### File Configurazione
- `.env.example` - Template per variabili ambiente
- `backend/.dockerignore` - Ottimizzazione build context Docker
- `logs/` - Directory centralizzata per file di log
- `backups/` - Directory per backup database