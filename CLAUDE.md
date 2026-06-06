# CLAUDE.md

Guida per Claude Code in questo repository.

## Calendario Docker — Gestione Permessi e Presenze

App Django su stack Docker Compose per gestire permessi, presenze, smart working e saldi
ore dei dipendenti (part-time, permesso studio, festività, calcolo automatico ore effettive).

> **📚 Riferimento completo**: per il dettaglio di modelli, business logic, view/URL, form,
> calcoli saldi, env, entrypoint, Dockerfile e best practices, **invoca la skill
> `run-calendario-docker`** → [.claude/skills/run-calendario-docker/SKILL.md](.claude/skills/run-calendario-docker/SKILL.md)
> e [reference.md](.claude/skills/run-calendario-docker/reference.md). La skill copre anche
> come avviare, testare e fare screenshot dell'app. Consultala ogni volta che serve contesto
> sul codice o sull'esecuzione. Aggiornala ogni volta necessario, dopo cambiamenti che ne impattano il contenuto ma anche quando si evolve, vengono fatti fix e il resto che ritieni necessario o opportuno.


## Utilità

Per aggiornare i file statici, quando fai interventi css, tamplate, etc devi sempre riavviare tutto lo stack con `docker compose down && docker compose up -d` altrimenti non si aggiornano, aspetta sempre che tutto sia up, ci mette un po' di tempo, aspetta che il web sia healthy.
Per playwright usa queste credenziali per testare e accedere al programma: user: root password: bertorico, per l'utente riccardo passowrd: bertorico.

## Architettura

Microservizi su network bridge `calendario_network` (healthcheck, restart policies, volumi
`redis_data`/`static_volume`/`media_volume`/`logs_volume`):

- **Django 4.2.18 + Gunicorn** (web, WhiteNoise per static) — container `calendario-backend`
- **PostgreSQL 14** — `calendario-db`
- **Redis 7-alpine** (cache + broker, appendonly, LRU 256MB) — `calendario-redis`
- **Celery Worker** (concurrency=2) — `calendario-celery-worker`
- **Celery Beat** (DatabaseScheduler) — `calendario-celery-beat`
- **PgAdmin** — `calendario-pgadmin` · **Flower** (profile `monitoring`) — `calendario-flower`

App Django sotto `backend/`; app principale `calendario/`; config in `backend/app/settings/`
(selettore via `DJANGO_ENVIRONMENT`).

## Comandi principali

> Usa sempre **`docker compose`** (non `docker-compose`).

```bash
# Avvio sviluppo (con monitoring/Flower)
./scripts/start-dev.sh        # oppure: docker compose --profile monitoring up --build -d

# Avvio produzione (servizi essenziali)
./scripts/start-prod.sh       # oppure: docker compose up --build -d web db redis celery-worker celery-beat pgadmin

# Debug / manutenzione
docker compose exec web python manage.py shell
docker compose exec web python manage.py makemigrations   # poi migrate
docker compose exec web python manage.py migrate
docker compose logs -f web                                # o celery-worker / celery-beat
docker compose exec web python manage.py diagnose_email

# Test e validazione
docker compose exec web python manage.py test calendario
docker compose exec web python manage.py check --database default
bash .claude/skills/run-calendario-docker/smoke.sh        # health + stato container

# Health endpoints
curl http://localhost:8050/health/   # /ready/  /live/
```

In dev (`DEBUG=True`) l'entrypoint crea il superuser **`admin` / `admin123`**.

## Porte

- **8050** web (Django/Gunicorn) · **8050** PgAdmin · **5555** Flower (profile `monitoring`) · **6379** Redis

## Convenzioni di sviluppo chiave

- **Pausa pranzo personalizzata** per dipendente, esclusa automaticamente dal calcolo ore
  effettive (overlap detection, precisione 5 decimali).
- **Saldi negativi intenzionali**: `verifica_saldo_disponibile()` è disabilitato di proposito —
  non trattarlo come bug.
- **Skip automatico weekend/festività** solo per permessi ferie/rol/exfest/104/studio
  (non per malattia/lutto/straordinario). Festività ricorrenti (giorno+mese) o specifiche (data).
- **Permesso Studio**: ore annue intere caricate a gennaio, **NON** scalate per part-time
  (a differenza di ferie/rol/exfest). Configurabile per dipendente.
- **Maturazione mensile** (`calendario/utils.py`): Ferie 173h/anno, ExFest 32h/anno, ROL per
  anzianità (0h sotto i 3 anni · 28h/anno al 3° anno con rate dimezzato · 56h/anno dal 4°
  anno completato in poi), tutte scalate part-time tranne Studio.
- **Migrazioni** sempre via container; i modelli chiamano `full_clean()` nel `save()`.
- **Cache saldi** via `BalanceService` (Redis); invalidare solo dopo save/delete permessi.
- **Notifiche email** automatiche agli admin a ogni permesso, con rate limiting configurabile.

Se un permesso non si salva: vedi la checklist in
[reference.md](.claude/skills/run-calendario-docker/reference.md) §"Debugging permessi".

## Configurazione ambiente (`.env`)

Categorie di variabili (mai committare `.env`):

- **Django**: `SECRET_KEY`, `DEBUG`, `DJANGO_ENVIRONMENT`, `ALLOWED_HOSTS`
- **PostgreSQL**: `DATABASE_NAME/USER/PASSWORD/HOST/PORT`
- **Redis/Celery**: `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`
- **Email SMTP**: `EMAIL_HOST/PORT`, `EMAIL_USE_TLS`, `MAIL_DJANGO`, `PASSWD_MAIL_DJANGO`
- **Cache**: `CACHE_TIMEOUT_DEFAULT/STATS`, `CACHE_MAX_ENTRIES`
- **Rate limit email**: `EMAIL_RATE_LIMIT_SECONDS` (`0`=disabilitato, `300`=default prod)
- **Business**: `FERIE_SOGLIA_ALTA/BASSA`
- **Security**: `SECURE_SSL_REDIRECT`, `SECURE_PROXY_SSL_HEADER_NAME/VALUE`
- **Performance**: `GUNICORN_WORKERS` (4), `GUNICORN_MAX_REQUESTS` (1000), `..._JITTER` (100)
- **Logging**: `DJANGO_LOG_LEVEL` · **PgAdmin**: `PGADMIN_EMAIL/PASSWORD`

## Multi-environment

`app/settings/__init__.py` seleziona via `DJANGO_ENVIRONMENT`: `base.py` (condiviso),
`development.py` (DEBUG=True, console logging), `production.py` (DEBUG=False, HSTS, secure
cookies, RotatingFileHandler, REST throttling). TZ `Europe/Rome`, `USE_TZ=True`.

## Preferenze

- Rispondi e commenta sempre **in italiano**.
- Cambiamenti significativi → commit sul branch; se stravolgono una parte rilevante, crea
  prima un nuovo branch.
- Salva sempre gli sceenshots di playwright-mcp in docs/screenshots.
- GLi sceenshots di playwright devono essere fatti di 1920*1080