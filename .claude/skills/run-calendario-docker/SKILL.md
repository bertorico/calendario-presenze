---
name: run-calendario-docker
description: Avvia, builda, testa, debugga e fa screenshot di Calendario Docker (gestione permessi/presenze Django + PostgreSQL + Redis + Celery via Docker Compose). Usa questa skill per lanciare lo stack, verificarne lo stato (health/ready/live), pilotare la web UI sulla porta 8050, o quando serve il riferimento completo di modelli, view, form, service e calcoli saldi del progetto. Trigger tipici - "avvia il calendario", "run/start calendario", "screenshot del calendario", "debug permessi", "come funzionano i saldi/ferie/rol/permesso studio", "spiegami i modelli/le view".
---

# Run Calendario Docker

App Django (gestione permessi e presenze) su stack Docker Compose: **web (Gunicorn)**,
**PostgreSQL 14**, **Redis 7**, **Celery worker + beat**, **PgAdmin**, **Flower** (profile
`monitoring`). Si pilota via `docker compose` + lo smoke script in questa skill, e la web UI
(porta **8050**) via **Playwright MCP**.

> **Riferimento completo del codice** (modelli, business logic, view/URL, form, calcoli saldi,
> env, entrypoint, Dockerfile, best practices): vedi
> [reference.md](reference.md) — è la memoria "lunga" del progetto, consultala quando serve
> dettaglio che non sta nel `CLAUDE.md` snello.

Percorsi relativi alla root del progetto `/opt/calendario_docker`. Comandi Docker: **`docker compose`** (non `docker-compose`).

## Prerequisiti

- Docker + Docker Compose v2 (`docker compose version`).
- File `.env` presente nella root (già presente; contiene secret, **mai committarlo**).
- Per pilotare/screenshottare la UI: tool **Playwright MCP** (`browser_navigate`, `browser_resize`,
  `browser_take_screenshot`, …). Nessun `chromium-cli` necessario.

## Build / Avvio

```bash
# Sviluppo (con monitoring/Flower)
./scripts/start-dev.sh
# oppure
docker compose --profile monitoring up --build -d

# Produzione (servizi essenziali)
./scripts/start-prod.sh
# oppure
docker compose up --build -d web db redis celery-worker celery-beat pgadmin
```

In modalità development (`DEBUG=True`) l'entrypoint crea il superuser **`admin` / `admin123`**.

## Run — agent path (smoke + UI)

**1. Smoke test** (health endpoints + stato container; exit ≠ 0 se qualcosa è rotto):

```bash
bash .claude/skills/run-calendario-docker/smoke.sh
```

Output atteso: `/health/ /ready/ /live/` → 200 e `RISULTATO: OK`. Verificato in sessione con
i container già attivi (web/db/redis/celery-worker healthy; celery-beat può risultare
`unhealthy` ma è benigno — vedi Gotchas).

**2. Pilotaggio web UI via Playwright MCP** — **fai SEMPRE lo screenshot alla risoluzione
standard PC 1920×1080** (ridimensiona la viewport prima di catturare):

```
browser_resize           width=1920 height=1080
browser_navigate         http://localhost:8050/
browser_snapshot         # per leggere/agire sugli elementi
browser_take_screenshot  filename=calendario.png   # png, viewport 1920x1080
```

La home `/` mostra il **calendario mensile** (permessi, smart working, festività). Se la
sessione non è autenticata, vai su `http://localhost:8050/accounts/login/` e accedi con
`admin`/`admin123`. Verificato in sessione: screenshot del calendario di Giugno 2026 con
tema scuro, permessi (ROL/Ex Festività/104), smart working e festività renderizzati.

Endpoint utili: `/` (calendario), `/permessi/`, `/presenze/`, `/saldo/`, `/festivita/`, `/admin/`.

## Run — human path

`./scripts/start-dev.sh` poi apri `http://localhost:8050` nel browser. PgAdmin su `:5050`,
Flower su `:5555` (solo profile monitoring).

## Debug e manutenzione

```bash
docker compose exec web python manage.py shell           # Django shell
docker compose exec web python manage.py makemigrations  # poi migrate
docker compose exec web python manage.py migrate
docker compose logs -f web                               # log web (anche celery-worker/-beat)
docker compose exec web python manage.py diagnose_email  # diagnosi SMTP/rate-limit
docker compose exec web python manage.py check --database default
docker compose exec celery-worker celery -A app inspect active
docker compose exec redis redis-cli                      # Redis diretto

# Test cache Redis da Django (usa shell -c: python -c fallisce, settings non configurati)
docker compose exec web python manage.py shell -c "from django.core.cache import cache; cache.set('t','v'); print('Redis OK' if cache.get('t')=='v' else 'FAIL')"
```

## Test

```bash
docker compose exec web python manage.py test calendario   # include TestCalcoloOreEffettive
```

## Porte

- **8050** web (Django/Gunicorn) · **5050** PgAdmin · **5555** Flower (profile `monitoring`) · **6379** Redis

## Gotchas (cicatrici di battaglia)

- **`docker compose`, non `docker-compose`** — preferenza di progetto, lo script usa il primo.
- **`celery-beat` spesso `unhealthy`** ma funzionante: lo smoke lo segnala ma NON fallisce per
  questo; gli health endpoint web restano 200. Non è un blocco.
- **Screenshot UI**: ridimensiona SEMPRE a **1920×1080** (`browser_resize`) prima di
  `browser_take_screenshot`, altrimenti la viewport di default taglia il calendario.
- **Saldi negativi sono intenzionali**: `verifica_saldo_disponibile()` è disabilitato di
  proposito. Non "correggerlo" come bug.
- **Permesso Studio NON è scalato per part-time** (a differenza di ferie/rol/exfest): ore annue
  intere caricate a gennaio. Vedi `utils.calcola_ore_maturate_mese`.
- **Skip weekend/festività** solo per ferie/rol/exfest/104/studio (non per malattia/lutto/straordinario).
- **Rate limiting email**: in `.env` dev è `EMAIL_RATE_LIMIT_SECONDS=0` (disabilitato). Con valore
  >0 le email vengono soppresse entro la finestra → sembra "non invia".
- **`save()` chiama `full_clean()`**: errori di validazione modello emergono al save, non solo nei form.
- **PDF (WeasyPrint)** richiede librerie cairo/pango: già installate nell'immagine, non in locale.

## Troubleshooting (errori realmente incontrati → fix)

- **Smoke: endpoint ≠ 200 / connection refused** → stack non avviato: `docker compose up -d`,
  poi attendi che `db`/`redis` siano healthy (`docker compose ps`) prima di ritestare.
- **Permesso non si salva** → segui la checklist in [reference.md](reference.md) §"Debugging permessi"
  (clean(), validators, middleware, sovrapposizioni orarie, weekend/festività).
- **Screenshot vuoto/pagina di login** → la sessione non è autenticata: login su
  `/accounts/login/` con `admin`/`admin123`, poi rinaviga a `/`.
