# 🗓️ Calendario Docker - Guida Completa

> **📚 Riferimento operativo completo**: per modelli, business logic, view/URL, form, calcoli
> saldi e best practice consulta [CLAUDE.md](CLAUDE.md) e la skill `run-calendario-docker`
> (`.claude/skills/run-calendario-docker/`). Questo README è la guida rapida a deploy e
> configurazione.

## 📋 Panoramica Servizi

### 🏗️ Architettura Enterprise
```
┌─── web (Django + Gunicorn)        [Port 8050]
├─── redis (Cache + Message Queue)  [Port 6379, --requirepass]
├─── celery-worker (Background Tasks)
├─── celery-beat (Scheduled Tasks)
├─── db (PostgreSQL 14)             [Internal]
└─── flower (Celery Monitor)        [Port 5555] [profilo `monitoring`]

(opzionale) pgadmin (DB Management) [Port 5050] — disabilitato di default
            (commentato in docker-compose.yaml, vedi sotto per riattivarlo)
```

## 🚀 Avvio Rapido

### Sviluppo
```bash
./scripts/start-dev.sh
```
> In sviluppo (`DEBUG=True`) l'entrypoint crea automaticamente il superuser **`admin` / `admin123`**.

### Produzione  
```bash
./scripts/start-prod.sh
```

### Manuale
```bash
# Sviluppo completo con monitoring (include Flower)
docker compose --profile monitoring up --build -d

# Solo produzione (servizi essenziali)
docker compose up --build -d web db redis celery-worker celery-beat
```

> ℹ️ **PgAdmin** è disabilitato di default (commentato in `docker-compose.yaml`). Per usarlo,
> de-commenta il servizio `pgadmin` nel compose, valorizza `PGADMIN_EMAIL`/`PGADMIN_PASSWORD`
> in `.env` e aggiungi `pgadmin` ai servizi da avviare.

## 🔧 Configurazione

### Variabili Ambiente (.env)

> Copia [.env.example](.env.example) in `.env` e valorizza le variabili (mai committare `.env`).
> Di seguito tutte le categorie effettivamente usate dal codice.

```bash
# Django
SECRET_KEY=your_secret_key_here
DEBUG=False                       # ⚠️ Sempre False in produzione
DJANGO_ENVIRONMENT=production     # selettore settings: development | production
ALLOWED_HOSTS=localhost,127.0.0.1,your-domain.com

# Database (PostgreSQL)
DATABASE_NAME=calendario_db
DATABASE_USER=calendario_user
DATABASE_PASSWORD=your_secure_password
DATABASE_HOST=db
DATABASE_PORT=5432

# Redis & Celery
# REDIS_PASSWORD è usata da docker-compose per --requirepass e DEVE combaciare con la password negli URL
REDIS_PASSWORD=your_redis_password
REDIS_URL=redis://:${REDIS_PASSWORD}@redis:6379/0
CELERY_BROKER_URL=redis://:${REDIS_PASSWORD}@redis:6379/0
CELERY_RESULT_BACKEND=redis://:${REDIS_PASSWORD}@redis:6379/1

# Email SMTP
MAIL_DJANGO=your-email@company.com
PASSWD_MAIL_DJANGO=your_app_password
EMAIL_RATE_LIMIT_SECONDS=0        # 0=disabilitato, 300=default produzione
# Override opzionali (default in backend/app/settings/base.py): EMAIL_HOST, EMAIL_PORT, EMAIL_USE_TLS

# Cache
CACHE_TIMEOUT_DEFAULT=3600        # cache saldi (secondi)
CACHE_TIMEOUT_STATS=1800          # cache statistiche (secondi)
CACHE_MAX_ENTRIES=1000

# Business Logic
FERIE_SOGLIA_ALTA=100             # soglia ferie accumulate "eccessive" (ore)
FERIE_SOGLIA_BASSA=10             # soglia ferie "scarse" (ore)

# Security (valori di produzione)
SECURE_SSL_REDIRECT=False
SECURE_PROXY_SSL_HEADER_NAME=
SECURE_PROXY_SSL_HEADER_VALUE=

# Performance (Gunicorn)
GUNICORN_WORKERS=4
GUNICORN_MAX_REQUESTS=1000
GUNICORN_MAX_REQUESTS_JITTER=100

# Logging
DJANGO_LOG_LEVEL=INFO

# PgAdmin (solo se de-commenti il servizio in docker-compose.yaml)
PGADMIN_EMAIL=admin@company.com
PGADMIN_PASSWORD=pgadmin_password
```

## 📊 Monitoraggio

### Health Checks
- **Health**: http://localhost:8050/health/
- **Readiness**: http://localhost:8050/ready/
- **Liveness**: http://localhost:8050/live/

### Logs
```bash
# Tutti i servizi
docker compose logs -f

# Solo applicazione web
docker compose logs -f web

# Solo Celery worker
docker compose logs -f celery-worker

# Solo database
docker compose logs -f db
```

### Flower (Celery UI) - profilo `monitoring`
```bash
# Avvia con monitoring
docker compose --profile monitoring up -d

# Accedi a: http://localhost:5555
```

## 🔍 Debugging

### Shell nei Container
```bash
# Django shell
docker compose exec web python manage.py shell

# Bash nel container web
docker compose exec web bash

# Bash nel container Redis (richiede autenticazione: --requirepass)
docker compose exec redis redis-cli -a ${REDIS_PASSWORD}

# Psql nel database
docker compose exec db psql -U ${DATABASE_USER} ${DATABASE_NAME}
```

### Celery Tasks
```bash
# Controlla worker attivi
docker compose exec celery-worker celery -A app inspect active

# Controlla task schedulati
docker compose exec celery-beat celery -A app inspect scheduled

# Test task manuale
docker compose exec web python manage.py shell -c "
from calendario.tasks import invia_promemoria_ferie_accumulate
result = invia_promemoria_ferie_accumulate.delay()
print(f'Task ID: {result.id}')
"
```

## 🏥 Health Monitoring

### Status Container
```bash
docker compose ps
```

### Verifica Connessioni
```bash
# Test database
docker compose exec web python manage.py check --database default

# Test Redis
docker compose exec web python -c "
from django.core.cache import cache
cache.set('test', 'value')
print('Redis OK' if cache.get('test') == 'value' else 'Redis FAIL')
"
```

## 📦 Maintenance

### Aggiornamenti
```bash
# Pull nuove immagini
docker compose pull

# Rebuild con aggiornamenti
docker compose up --build -d

# Migrazioni database
docker compose exec web python manage.py migrate
```

### Backup
```bash
# Database
docker compose exec db pg_dump -U ${DATABASE_USER} ${DATABASE_NAME} > backup.sql

# Dati applicazione
docker compose exec web python manage.py dumpdata calendario > backup.json

# Redis (se necessario)
docker compose exec redis redis-cli -a ${REDIS_PASSWORD} save
```

> ℹ️ Il database PostgreSQL è persistito su bind-mount `./postgres_calendario_data` (non un volume
> named); il backup `pg_dump` qui sopra resta il metodo consigliato.

### Pulizia
```bash
# Stop tutti i servizi
docker compose down

# Rimozione volumi (ATTENZIONE: cancella dati!)
docker compose down -v

# Pulizia immagini inutilizzate
docker system prune
```

## 🛡️ Sicurezza

### Features Implementate
- ✅ Container non-root
- ✅ Network isolato
- ✅ Health checks
- ✅ Resource limits
- ✅ Secrets in variabili ambiente
- ✅ HTTPS headers di sicurezza

### Raccomandazioni Produzione
```bash
# 1. Cambia DEBUG a False
DEBUG=False

# 2. Usa HTTPS
SECURE_SSL_REDIRECT=True

# 3. Limita ALLOWED_HOSTS
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com

# 4. Usa password robuste
SECRET_KEY=lungo-e-casuale-per-produzione

# 5. Backup automatici
# Configura cron per backup giornalieri
```

## 🔥 Task Celery Disponibili

### Task Automatici (Celery Beat)
- **Promemoria Ferie**: Lunedì 9:00 - Notifica dipendenti con troppe ore accumulate
- **Pulizia Cache**: Ogni giorno 2:00 - Pulisce cache vecchia
- **Backup Database**: Domenica 3:00 - Backup automatico dati

### Task Manuali
```python
# Pulisci cache
from calendario.tasks import pulisci_cache_vecchia
pulisci_cache_vecchia.delay()

# Ricalcola saldi
from calendario.tasks import ricalcola_saldi_tutti_dipendenti  
ricalcola_saldi_tutti_dipendenti.delay()

# Backup manuale
from calendario.tasks import backup_dati_importante
backup_dati_importante.delay()
```

## 📈 Performance

### Configurazioni Ottimizzate
- **Gunicorn**: 4 workers per default (configurabile)
- **Redis**: 256MB memory limit con LRU eviction
- **PostgreSQL**: Configurazione standard con health check
- **Celery**: 2 worker concurrency per default

### Scaling
```bash
# Aumenta worker Celery
docker compose up --scale celery-worker=3 -d

# Modifica worker Gunicorn
GUNICORN_WORKERS=6 docker compose up -d
```

## ❓ Troubleshooting

### Problemi Comuni

**Container non si avvia**
```bash
docker compose logs [service_name]
docker compose ps
```

**Database non raggiungibile**
```bash
# Verifica che il DB sia in esecuzione
docker compose exec db pg_isready

# Test connessione Django
docker compose exec web python manage.py check --database default
```

**Redis non funziona**
```bash
# Test Redis (richiede autenticazione: --requirepass)
docker compose exec redis redis-cli -a ${REDIS_PASSWORD} ping

# Test cache Django
docker compose exec web python manage.py shell -c "from django.core.cache import cache; print(cache.get('test'))"
```

**Celery worker non funziona**
```bash
# Controlla logs
docker compose logs celery-worker

# Verifica connessione Redis
docker compose exec celery-worker celery -A app inspect ping
```

## 📞 Supporto

Per problemi o domande:
1. Controlla i logs: `docker compose logs [service]`
2. Verifica health check: `curl http://localhost:8050/health/`
3. Controlla configurazione .env
4. Consulta questa documentazione

## 📄 File di Configurazione

### Template Configurazione
Il template completo e aggiornato delle variabili è in [.env.example](.env.example): copialo in
`.env` e valorizzalo. Vedi anche la sezione [Variabili Ambiente](#variabili-ambiente-env) sopra.

### Variabili Critiche per Produzione
- **SECRET_KEY**: Genera una chiave sicura unica (min 50 caratteri)
- **DEBUG**: Imposta sempre a `False` in produzione
- **DJANGO_ENVIRONMENT**: Imposta a `production` (abilita HSTS, secure cookies, throttling)
- **ALLOWED_HOSTS**: Specifica solo domini autorizzati
- **DATABASE_PASSWORD**: Usa password robuste (min 12 caratteri)
- **REDIS_PASSWORD**: Obbligatoria (`--requirepass`); deve combaciare con la password negli URL Redis/Celery

## 🎯 Prossimi Passi

- [ ] Configurare SSL/TLS per produzione  
- [ ] Implementare backup automatici
- [ ] Configurare alerting e monitoring
- [ ] Setup CI/CD pipeline
- [ ] Kubernetes deployment (opzionale)