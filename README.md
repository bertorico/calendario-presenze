# 🗓️ Calendario Docker - Guida Completa

## 📋 Panoramica Servizi

### 🏗️ Architettura Enterprise
```
┌─── web (Django + Gunicorn)      [Port 8050]
├─── redis (Cache + Message Queue) [Port 6379]
├─── celery-worker (Background Tasks)
├─── celery-beat (Scheduled Tasks)
├─── db (PostgreSQL)              [Internal]
├─── pgadmin (DB Management)      [Port 5050]
└─── flower (Celery Monitor)      [Port 5555] [Dev Only]
```

## 🚀 Avvio Rapido

### Sviluppo
```bash
./scripts/start-dev.sh
```

### Produzione  
```bash
./scripts/start-prod.sh
```

### Manuale
```bash
# Sviluppo completo con monitoring
docker compose --profile monitoring up --build -d

# Solo produzione
docker compose up --build -d web db redis celery-worker celery-beat pgadmin
```

## 🔧 Configurazione

### Variabili Ambiente (.env)
```bash
# Database Configuration
DATABASE_NAME=calendario_db
DATABASE_USER=calendario_user
DATABASE_PASSWORD=your_secure_password
DATABASE_HOST=db
DATABASE_PORT=5432

# Django Configuration
SECRET_KEY=your_secret_key_here
DEBUG=False
ALLOWED_HOSTS=localhost,127.0.0.1,your-domain.com

# Redis Configuration
REDIS_URL=redis://redis:6379/0

# Celery Configuration
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0

# Email Configuration
MAIL_DJANGO=your-email@company.com
PASSWD_MAIL_DJANGO=your_app_password

# PgAdmin Configuration
PGADMIN_EMAIL=admin@company.com
PGADMIN_PASSWORD=pgadmin_password

# Logging Level
DJANGO_LOG_LEVEL=INFO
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

### Flower (Celery UI) - Solo Development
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

# Bash nel container Redis
docker compose exec redis redis-cli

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
docker compose exec redis redis-cli save
```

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
# Test Redis
docker compose exec redis redis-cli ping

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
Per configurare correttamente il progetto, usa le seguenti configurazioni di esempio:

```bash
# Database Configuration
DATABASE_NAME=calendario_db
DATABASE_USER=calendario_user
DATABASE_PASSWORD=your_secure_password
DATABASE_HOST=db
DATABASE_PORT=5432

# Django Configuration  
SECRET_KEY=your_secret_key_here
DEBUG=False  # ⚠️ Sempre False in produzione
ALLOWED_HOSTS=localhost,127.0.0.1,your-domain.com

# Redis Configuration
REDIS_URL=redis://redis:6379/0

# Celery Configuration
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0

# Email Configuration
MAIL_DJANGO=your-email@company.com
PASSWD_MAIL_DJANGO=your_app_password

# PgAdmin Configuration
PGADMIN_EMAIL=admin@company.com
PGADMIN_PASSWORD=pgadmin_password

# Logging Level
DJANGO_LOG_LEVEL=INFO
```

### Variabili Critiche per Produzione
- **SECRET_KEY**: Genera una chiave sicura unica (min 50 caratteri)
- **DEBUG**: Imposta sempre a `False` in produzione
- **ALLOWED_HOSTS**: Specifica solo domini autorizzati
- **DATABASE_PASSWORD**: Usa password robuste (min 12 caratteri)
- **PGADMIN_PASSWORD**: Password per accesso interfaccia PgAdmin

## 🎯 Prossimi Passi

- [ ] Configurare SSL/TLS per produzione  
- [ ] Implementare backup automatici
- [ ] Configurare alerting e monitoring
- [ ] Setup CI/CD pipeline
- [ ] Kubernetes deployment (opzionale)