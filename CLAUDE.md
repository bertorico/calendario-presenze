# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 🗓️ Calendario Docker - Sistema di Gestione Permessi e Presenze

### Architettura Generale
Sistema basato su Docker Compose con architettura enterprise a microservizi:
- **Django 4.2.18 + Gunicorn** (web server principale con WhiteNoise per static files)
- **PostgreSQL 14** (database principale con healthcheck)
- **Redis 7-alpine** (cache e message broker con persistenza e LRU eviction)
- **Celery Worker** (elaborazione task in background, concurrency=2)
- **Celery Beat** (task schedulati con DatabaseScheduler)
- **PgAdmin** (gestione database GUI)
- **Flower** (monitoring Celery, solo con profile `monitoring`)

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
docker compose exec web python manage.py makemigrations
docker compose exec web python manage.py migrate

# Logs specifici
docker compose logs -f web
docker compose logs -f celery-worker
docker compose logs -f celery-beat

# Health check endpoints
curl http://localhost:8050/health/
curl http://localhost:8050/ready/
curl http://localhost:8050/live/

# Diagnosi email
docker compose exec web python manage.py diagnose_email
```

#### Test e Validazione
```bash
# Verifica database
docker compose exec web python manage.py check --database default

# Test Redis
docker compose exec web python -c "from django.core.cache import cache; cache.set('test', 'value'); print('Redis OK' if cache.get('test') == 'value' else 'Redis FAIL')"

# Celery worker status
docker compose exec celery-worker celery -A app inspect active
docker compose exec celery-worker celery -A app inspect stats

# Accesso diretto Redis
docker compose exec redis redis-cli
```

### Architettura del Codice

#### Modelli Principali (calendario/models.py)
- **Employee**: Dipendenti con gestione part-time (percentuale 0.01-100%) e orari lavoro personalizzabili
  - `cached_property` per ore giornaliere (ottimizzazione performance)
  - Calcolo automatico ore effettive considerando part-time
  - Orari configurabili: mattina (inizio/fine) e pomeriggio (inizio/fine)
  - Pausa pranzo personalizzabile per dipendente (default 13:00-13:30)
- **PermessiRichiesta**: Gestione permessi con tipi: ferie, rol, exfest, malattia, lutto, 104, straordinario
  - Calcolo automatico ore effettive escludendo pausa pranzo personalizzata per dipendente
  - Validazione automatica su save() con `full_clean()`
  - Gestione sovrapposizioni temporali intelligente
  - Campo `hours` con 5 decimali per precisione massima
- **SaldoOre**: Sistema di contabilizzazione ore per ferie/rol/exfest
  - `unique_together` su (employee, data_riferimento, tipo)
  - Tracciamento origine saldo: manuale, copiato, automatico
  - Campo `ore_godute` per gestione manuale decrementi
  - Precisione 5 decimali per calcoli accurati
- **SmartWorkingSchedule**: Programmazione smart working settimanale (lun-ven)
  - Modalità: none (presente), mat (mattina), pom (pomeriggio), full (tutto il giorno)
  - Metodo `turno_giorno()` ottimizzato con mapping diretto
  - OneToOne con Employee
- **SmartWorkingChange**: Eccezioni giornaliere smart working
  - `unique_together` su (employee, date) per evitare duplicati
  - Override programmazione settimanale per singole date
- **Festivita**: Gestione festività ricorrenti (es. Natale) e specifiche
  - Campo `ricorrente` per festività annuali
  - Utilizzato per skip automatico nei permessi
- **NoteRiepilogoMensile**: Note mensili per riepilogo presenze (solo superuser)
  - `unique_together` su (anno, mese)
  - Tracciamento utente modifica e timestamp
  - Validazione anno 2020-2050, mese 1-12

#### Business Logic Layer (calendario/business_logic/)
- **PermessiService** (permessi_service.py): Logica creazione permessi multi-giorno
  - `crea_permesso_range()`: creazione atomica con `@transaction.atomic`
  - `verifica_sovrapposizione()`: controllo conflitti orari
  - Skip automatico weekend e festività per ferie/rol/exfest/104
  - Invio notifiche email automatiche tramite EmailService
  - **IMPORTANTE**: Validazione saldo disabilitata - permette saldi negativi intenzionalmente
  - Helper `_is_giorno_lavorativo()` per calcolo giorni effettivi
- **BalanceService** (balance_service.py): Calcolo saldi con sistema di cache Redis
  - `get_current_balance()`: calcolo saldi con cache (timeout configurabile via `CACHE_TIMEOUT_DEFAULT`)
  - `invalidate_cache()`: invalidazione cache per anno/dipendente
  - `get_team_statistics()`: statistiche aggregate per admin con cache separata
  - Fallback automatico a saldi vuoti in caso di errore
  - Integrazione con `BalanceCalculator` in services.py
- **EmailService** (email_service.py): Gestione notifiche email
  - Rate limiting configurabile via `EMAIL_RATE_LIMIT_SECONDS`
  - Notifiche permessi, promemoria ferie accumulate
  - Template HTML personalizzati
  - Logging completo per troubleshooting

#### Pattern Architetturali Chiave
- **Service Layer**: Business logic estratta dalle views per riutilizzabilità e testabilità
  - Separazione netta tra presentation (views) e business logic (services)
  - Transaction management centralizzato nei service
- **Exception Handling**: Sistema completo con eccezioni personalizzate (exceptions.py)
  - `CalendarioException`: base exception
  - `SaldoInsufficienteError`: saldo insufficiente (attualmente non usata)
  - `PermessoSovrappostoError`: conflitto orari
  - `PermissioneNegataError`: accesso negato
  - `DataNonValidaError`, `OrarioNonValidoError`: validazioni temporali
  - Middleware `CalendarioExceptionMiddleware` per gestione automatica errori
  - Supporto richieste AJAX con risposte JSON
  - Logging automatico di tutte le eccezioni
- **Validation Layer**: Validatori centralizzati in validators.py
  - `validate_orario_lavoro()`: controllo durata min/max (0.5-12h) e orari validi
  - `validate_data_permesso()`: limiti temporali (±365 giorni, configurabile)
  - `validate_email_rate_limit()`: protezione spam email
  - `validate_ore_positive()`, `validate_percentuale_part_time()`
- **Caching Strategy**: Redis per performance con invalidazione intelligente
  - Cache saldi dipendenti: `saldi_{employee_id}_{year}_{month}`
  - Cache statistiche team: `team_stats_{year}_{month}`
  - Cache rate limiting email: `email_rate_{user_id}_{email_type}`
  - Timeout configurabili via ENV (`CACHE_TIMEOUT_DEFAULT`, `CACHE_TIMEOUT_STATS`)
  - Fallback a LocMemCache se Redis non disponibile
- **Constants Module** (constants.py): Centralizza tutte le configurazioni
  - Tipi permessi e saldi (`LEAVE_TYPES`, `BALANCE_TYPES`)
  - Orari standard e pausa pranzo configurabili
  - Soglie validazione (max ore, giorni futuro/passato)
  - Configurazioni cache, email, localizzazione italiana
  - Evita magic numbers e duplicazione

#### Task Celery (calendario/tasks.py)
- **invia_promemoria_ferie_accumulate**: notifica dipendenti con >100h ferie (soglia configurabile)
- **pulisci_cache_vecchia**: pulizia periodica cache Redis con `delete_pattern()` o LocMem con `clear()`
- **ricalcola_saldi_tutti_dipendenti**: ricalcolo forzato post-modifiche massive
- **backup_dati_importante**: export JSON database calendario in `/tmp/`
- Schedulazione tramite django-celery-beat con DatabaseScheduler (configurabile via admin)
- Logging completo di tutti i task per monitoring

#### Forms e Widgets (calendario/forms.py)
- **CustomLoginForm**: form login personalizzato con styling Bootstrap
- **PermessiForm**: gestione range date con campo `data_fine` opzionale
  - **RestrictedTimeWidget**: Select con orari 07:00-18:30 (step 30 min)
  - Validazione automatica `data_fine >= data_inizio`
  - Widget personalizzati per date (HTML5 date input)
- **SaldoOreForm**: gestione saldi con decimali precisi (5 cifre)
  - **PreciseNumberInput**: widget formattazione automatica decimali con step corretto
  - Gestione `ore` e `ore_godute` separate
- Utilizzo estensivo di `django-widget-tweaks` per styling

#### Template Structure
- Base template: `templates/main/base.html` con Bootstrap
- Template principali:
  - `calendar_month.html`: vista calendario mensile interattiva
  - `permessi_inserimento.html`: form inserimento permessi con validazione JS
  - `permessi_lista.html`: lista permessi con filtri e paginazione
  - `permessi_modifica.html`, `permessi_conferma_elimina.html`
  - `presenze_riepilogo.html`: riepilogo presenze mensile con note editabili
  - `saldo_iniziale.html`: gestione saldi iniziali per dipendente
- Email templates: `templates/email/` (HTML responsive)
- Template tags custom: `calendario/templatetags/`
  - `calendar_tags.py`: helper per rendering calendario
  - `custom_filters.py`: filtri generici
  - `decimal_filters.py`: formattazione numeri precisi
  - `time_filters.py`: formattazione orari

#### Views e URLs (calendario/views.py, calendario/urls.py)
- **CalendarView**: vista calendario mensile principale (class-based view)
- **PermessiListaView**: lista permessi con filtri
- **PermessiAddView**: inserimento permessi con range date
  - Utilizza `PermessiService.crea_permesso_range()`
  - Gestione errori con middleware
- **PermessoUpdateView**, **PermessoDeleteView**: CRUD permessi
- **calcola_presenze_mese**: function-based view per riepilogo mensile
- **salva_nota_riepilogo**: AJAX endpoint per salvataggio note
- **SaldoInizialeView**: gestione saldi iniziali
- **elimina_permessi_multipli**: eliminazione batch con conferma

#### Management Commands
- **diagnose_email**: diagnosi completa configurazione email
  - Verifica connessione SMTP (Office365/Gmail)
  - Test rate limiting con simulazioni
  - Verifica cache Redis/LocMem
  - Test invio email di prova
  - Output dettagliato colorato per troubleshooting

#### Middleware Custom (calendario/middleware.py)
- **CalendarioExceptionMiddleware**: gestione centralizzata errori
  - Intercetta `CalendarioException`, `ValidationError`, `PermissioneNegataError`
  - Logging automatico con traceback
  - Redirect intelligente con messaggi user-friendly
  - Supporto AJAX con risposte JSON strutturate

#### Services Addizionali (calendario/services.py)
- **BalanceCalculator**: logica di calcolo saldi complessa
  - Integrazione con SaldoOre per storico
  - Calcolo maturazioni mensili
  - Aggregazione ore godute da PermessiRichiesta
- **Utility Functions** (calendario/utils.py): helper condivisi

### Convenzioni di Sviluppo

#### Gestione Permessi
- **Pausa pranzo personalizzata**: ogni dipendente ha orari configurabili
  - Esclusione automatica dal calcolo ore effettive
  - Validazione con `PermessiRichiesta._get_pausa_pranzo_orari()`
- **Calcolo ore effettive**: gestione sovrapposizioni temporali avanzata
  - Overlap detection: `max(start, pausa_inizio)` to `min(end, pausa_fine)`
  - Precisione 5 decimali per accuratezza
- **Saldi negativi permessi**: comportamento intenzionale per flessibilità gestionale
  - Metodo `verifica_saldo_disponibile()` disabilitato ma mantenuto per riferimento
- **Notifiche email automatiche**: invio agli admin per ogni nuovo permesso
  - Rate limiting configurabile per prevenire spam
- **Skip automatico festività**: per permessi ferie/rol/exfest/104
  - Verifica festività ricorrenti (giorno+mese) e specifiche (data esatta)

#### Database e Migrazioni
- Usa sempre `docker compose exec web python manage.py makemigrations`
- Modelli con validazione `full_clean()` nel `save()` per integrità
- Unique constraints per evitare duplicati:
  - `SmartWorkingChange`: (employee, date)
  - `SaldoOre`: (employee, data_riferimento, tipo)
  - `NoteRiepilogoMensile`: (anno, mese)
- Indici database per performance: vedi migrazione `0002_add_database_indexes.py`
- `select_related()` e `prefetch_related()` per ottimizzazione query

#### Debugging Permessi
Se i permessi non si salvano:
1. Controllare logs container: `docker compose logs -f web`
2. Verificare validazione in `models.py` (metodo `clean()`)
3. Controllare validatori in `validators.py`
4. Verificare middleware `CalendarioExceptionMiddleware` per eccezioni intercettate
5. Testare form validation nel browser (DevTools Console)
6. Controllare sovrapposizioni orarie con permessi esistenti
7. Verificare che la data non sia weekend/festività per ferie/rol

#### Configurazione Ambiente
File `.env` con variabili per:
- **Database PostgreSQL**: `DATABASE_NAME`, `DATABASE_USER`, `DATABASE_PASSWORD`, `DATABASE_HOST`
- **Redis/Celery**: `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`
- **Email SMTP**: `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USE_TLS`, `MAIL_DJANGO`, `PASSWD_MAIL_DJANGO`
- **Debug e sicurezza**: `DEBUG`, `SECRET_KEY`, `ALLOWED_HOSTS`
- **Cache**: `CACHE_TIMEOUT_DEFAULT`, `CACHE_TIMEOUT_STATS`, `CACHE_MAX_ENTRIES`
- **Rate limiting email**: `EMAIL_RATE_LIMIT_SECONDS`
- **Business logic**: `FERIE_SOGLIA_ALTA`, `FERIE_SOGLIA_BASSA`

#### Rate Limiting Email
Sistema configurabile tramite variabile `EMAIL_RATE_LIMIT_SECONDS`:
- `0` = Rate limiting **DISABILITATO** (email illimitate, utile per sviluppo)
- `60` = 1 email ogni minuto
- `300` = 1 email ogni 5 minuti (default produzione)
- Qualsiasi valore > 0 = Rate limiting personalizzato

```bash
# Nel file .env
EMAIL_RATE_LIMIT_SECONDS=0  # Disabilita completamente

# Comando diagnosi email
docker compose exec web python manage.py diagnose_email
```

Implementazione:
- Cache key: `email_rate_{user_id}_{email_type}`
- Validazione in `validators.py`: `validate_email_rate_limit()`
- Gestione in `EmailService` con `_check_rate_limit()` e `_set_rate_limit()`

#### Logging Configuration
- Logger principale: `calendario` (configurato in settings)
- Livelli: DEBUG per sviluppo, INFO per produzione
- File logs: `/app/logs/` (volume persistente)
- Log rotation configurabile via settings Django

### Struttura Porte
- **8050**: Applicazione web principale (Django/Gunicorn)
- **5050**: PgAdmin (gestione database PostgreSQL)
- **5555**: Flower (monitoring Celery, solo con `--profile monitoring`)
- **6379**: Redis (esposto per debug e tool esterni)

### Scripts di Manutenzione

#### Backup Database
```bash
./scripts/backup-db.sh
```
Esegue backup automatico del database PostgreSQL con:
- Timestamp nel nome file
- Compressione gzip
- Retention 7 giorni (pulizia automatica backup vecchi)
- Output in `./backups/`

#### Healthcheck Sistema
```bash
./scripts/healthcheck.sh
```
Verifica completa dello stato del sistema:
- Status di tutti i containers Docker
- Connettività database PostgreSQL (`pg_isready`)
- Connettività Redis (`redis-cli ping`)
- Endpoint health Django (`/health/`, `/ready/`, `/live/`)
- Status Celery worker (`celery inspect ping`)
- Output colorato per facilità lettura

#### Start Scripts
- **start-dev.sh**: avvio sviluppo con Flower monitoring
  - Profile `monitoring` attivo
  - Variabili DEBUG=True
- **start-prod.sh**: avvio produzione ottimizzato
  - Solo servizi essenziali (no Flower)
  - Healthcheck prima di dichiarare "ready"
  - Variabili DEBUG=False

### Configurazione Multi-Environment

Il progetto supporta configurazioni separate per environment:
- **app/settings/base.py**: Configurazioni condivise (database, email, cache, Celery)
  - Import automatico da `.env` via `os.getenv()`
  - Fallback intelligenti per valori non configurati
  - Configurazione Celery condizionale (se `CELERY_BROKER_URL` presente)
- **app/settings/development.py**: Settings per sviluppo
  - DEBUG=True, ALLOWED_HOSTS=['*']
  - Django Debug Toolbar (se installato)
  - Email backend console per testing
- **app/settings/production.py**: Settings ottimizzati per produzione
  - DEBUG=False, ALLOWED_HOSTS strict
  - Security settings (HTTPS, HSTS, Secure Cookies)
  - Logging su file

Per usare environment specifico:
```bash
export DJANGO_SETTINGS_MODULE=app.settings.production
# oppure
export DJANGO_SETTINGS_MODULE=app.settings.development
```

Nel `docker-compose.yaml` configurato tramite ENV var passato ai containers.

### File Configurazione Importanti
- **docker-compose.yaml**: orchestrazione completa con healthcheck, restart policies, networks
- **.env** (non in git): variabili ambiente sensibili
- **.env.example**: template per setup iniziale
- **backend/.dockerignore**: ottimizzazione build context Docker (esclude cache, logs, ecc.)
- **backend/Dockerfile**: multi-stage build per ottimizzazione immagine
- **backend/entrypoint.sh**: script avvio web (migrate, collectstatic, gunicorn)
- **backend/entrypoint-celery.sh**: script avvio worker/beat
- **backend/requirements.txt**: dipendenze Python complete
- **logs/**: directory centralizzata per file di log (volume Docker)
- **backups/**: directory per backup database (generati da script)

### Dipendenze Principali (requirements.txt)
- Django 4.2.18 (LTS)
- djangorestframework 3.15.2
- psycopg2-binary 2.9.10 (PostgreSQL)
- redis 4.6.0 + django-redis 5.4.0
- celery 5.3.4 + django-celery-beat 2.5.0
- flower 2.0.1 (monitoring)
- gunicorn 23.0.0 (WSGI server)
- whitenoise 6.9.0 (static files)
- django-widget-tweaks (form styling)
- weasyprint 64.0 (PDF generation)
- pandas 2.2.2, matplotlib 3.9.1 (data analysis)

### Best Practices

#### Performance
- Usa `select_related()` per ForeignKey in query
- Usa `prefetch_related()` per ManyToMany/reverse FK
- Cache saldi frequentemente acceduti tramite BalanceService
- Invalidare cache solo quando necessario (dopo save/delete permessi)
- `cached_property` su Employee per ore giornaliere

#### Sicurezza
- Mai committare `.env` nel repository
- Rotazione regolare `SECRET_KEY` in produzione
- HTTPS obbligatorio in produzione
- Rate limiting su endpoint critici
- Validazione input completa (validators.py)
- CSRF protection attivo (middleware)

#### Testing
- Creare unit test per business logic in services/
- Test integration per views con `TestCase` Django
- Mockare chiamate esterne (email, cache) nei test
- Coverage minimo 80% per business logic critica

#### Code Style
- PEP 8 per Python
- Docstring per funzioni pubbliche
- Type hints dove possibile
- Commenti per logica complessa
- Nomi variabili in inglese (tranne model fields italiani per business)
