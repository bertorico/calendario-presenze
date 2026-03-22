# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Calendario Docker - Sistema di Gestione Permessi e Presenze

### Architettura Generale
Sistema basato su Docker Compose con architettura enterprise a microservizi:
- **Django 4.2.18 + Gunicorn** (web server principale con WhiteNoise per static files)
- **PostgreSQL 14** (database principale con healthcheck via `pg_isready`)
- **Redis 7-alpine** (cache e message broker con persistenza appendonly, LRU eviction 256MB)
- **Celery Worker** (elaborazione task in background, concurrency=2)
- **Celery Beat** (task schedulati con DatabaseScheduler)
- **PgAdmin** (gestione database GUI)
- **Flower** (monitoring Celery, solo con profile `monitoring`)

Tutti i servizi su network bridge `calendario_network` con healthcheck, restart policies e volumi condivisi (redis_data, static_volume, media_volume, logs_volume).

Container names: `calendario-backend`, `calendario-db`, `calendario-redis`, `calendario-celery-worker`, `calendario-celery-beat`, `calendario-pgadmin`, `calendario-flower`.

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

### Struttura Progetto
```
calendario_docker/
├── docker-compose.yaml
├── CLAUDE.md
├── .env
├── scripts/
│   ├── backup-db.sh
│   ├── healthcheck.sh
│   ├── start-dev.sh
│   └── start-prod.sh
├── backend/
│   ├── Dockerfile                     # Multi-stage build (python:3.11-slim)
│   ├── entrypoint.sh                  # Web: wait services, migrate, collectstatic, gunicorn
│   ├── entrypoint-celery.sh           # Celery: wait services, check db, exec celery
│   ├── requirements.txt
│   ├── manage.py
│   ├── app/
│   │   ├── __init__.py
│   │   ├── wsgi.py, asgi.py
│   │   ├── celery.py                  # Beat schedule: promemoria lun 9:00, cache 2:00, backup dom 3:00
│   │   ├── urls.py                    # Root URLs: admin, accounts, health endpoints, calendario
│   │   └── settings/
│   │       ├── __init__.py            # Selettore environment-based
│   │       ├── base.py                # Settings condivisi
│   │       ├── development.py         # DEBUG=True, verbose logging
│   │       └── production.py          # Security hardened, file logging, throttling
│   ├── calendario/
│   │   ├── models.py
│   │   ├── views.py                   # ~2000 righe
│   │   ├── forms.py                   # ~450 righe
│   │   ├── urls.py
│   │   ├── admin.py
│   │   ├── apps.py
│   │   ├── constants.py
│   │   ├── exceptions.py
│   │   ├── middleware.py
│   │   ├── validators.py
│   │   ├── utils.py
│   │   ├── services.py               # BalanceCalculator
│   │   ├── tasks.py                   # Celery tasks
│   │   ├── health_views.py            # Health/ready/live endpoints
│   │   ├── tests.py                   # TestCalcoloOreEffettive
│   │   ├── business_logic/
│   │   │   ├── __init__.py
│   │   │   ├── permessi_service.py
│   │   │   ├── balance_service.py
│   │   │   └── email_service.py
│   │   ├── management/commands/
│   │   │   └── diagnose_email.py
│   │   ├── migrations/                # 0001-0010
│   │   └── templatetags/
│   │       ├── calendar_tags.py       # dict_get filter
│   │       ├── custom_filters.py      # get_item filter
│   │       ├── decimal_filters.py     # truncate_dec filter
│   │       └── time_filters.py        # to_hm filter (decimal -> H:MM)
│   ├── templates/
│   │   ├── main/base.html             # Bootstrap 5.3.3, dark theme, Flatpickr, html2canvas
│   │   ├── calendario/
│   │   │   ├── calendar_month.html
│   │   │   ├── permessi_inserimento.html
│   │   │   ├── permessi_lista.html
│   │   │   ├── permessi_modifica.html
│   │   │   ├── permessi_conferma_elimina.html
│   │   │   ├── presenze_riepilogo.html      # ~30KB, riepilogo + saldi + simulazione
│   │   │   ├── saldo_iniziale.html
│   │   │   ├── festivita_gestione.html      # Gestione festivita + permessi massivi
│   │   │   ├── festivita_modifica.html
│   │   │   ├── festivita_conferma_elimina.html
│   │   │   └── simulazione_permessi_pdf.html
│   │   ├── registration/login.html
│   │   └── email/
│   │       ├── mail_permesso.html
│   │       └── promemoria_ferie.html
│   └── static/
│       ├── styles.css                 # ~30KB, dark theme (#121212), accent viola (#a426d4)
│       ├── media.css                  # Print stylesheet (landscape A4)
│       ├── favicon_v2.ico
│       └── img/                       # citius.png, citius_sfondo.png
├── logs/
├── backups/
└── pgadmin-data/
```

### Architettura del Codice

#### Modelli Principali (calendario/models.py)
- **Employee**: Dipendenti con gestione part-time e orari personalizzabili
  - Fields: `user` (OneToOne), `data_assunzione`, `note_dipendente`, `dipendente_cons`, `percentuale_part_time` (Decimal 5,2)
  - Orari: `orario_inizio_mattina`, `orario_fine_mattina`, `orario_inizio_pom`, `orario_fine_pom`
  - Permesso Studio: `permesso_studio_attivo` (Boolean), `permesso_studio_ore_annue` (Decimal 6,2 default=90), `permesso_studio_anni` (Integer 1-10 default=3), `permesso_studio_data_inizio` (DateField nullable)
  - `cached_property` `ore_giornaliere` per ottimizzazione performance
  - `ore_giornaliere_effettive()` con scaling part-time
  - Meta: ordering by first_name, last_name
- **PermessiRichiesta**: Gestione permessi con tipi: ferie, rol, exfest, malattia, lutto, 104, straordinario, **studio**
  - Fields: `employee` (FK), `date`, `ora_inizio`, `ora_fine` (TimeField), `hours` (Decimal 8,5 editable=False), `leave_type`, `note`
  - `clean()`: validazione, `calcola_ore_effettive()` (static): calcolo escludendo pausa pranzo
  - `_get_pausa_pranzo_orari()` (static): orari pausa dal dipendente
  - `save()` chiama `full_clean()` per integrità
  - Meta: ordering ['-date']
- **SaldoOre**: Contabilizzazione ore per ferie/rol/exfest/**studio**
  - Fields: `employee` (FK related_name='saldi'), `data_riferimento`, `tipo`, `ore` (Decimal 10,5), `ore_godute` (Decimal 10,5 default=0), `origine` (manuale/copiato/automatico)
  - `unique_together`: (employee, data_riferimento, tipo)
  - Meta: ordering ['employee', 'tipo', '-data_riferimento']
- **SmartWorkingSchedule**: Programmazione smart working settimanale (OneToOne con Employee)
  - Fields: `lunedi`, `martedi`, `mercoledi`, `giovedi`, `venerdi` (CharField choices SMART_WORKING_CHOICES)
  - Modalita: none (presente), mat (mattina), pom (pomeriggio), full (tutto il giorno)
  - `turno_giorno(giorno)`: mapping diretto ottimizzato con `_GIORNI_MAP`
- **SmartWorkingChange**: Eccezioni giornaliere smart working
  - `unique_together`: (employee, date)
- **Festivita**: Gestione festivita ricorrenti e specifiche
  - Fields: `nome` (CharField 100), `data` (DateField), `ricorrente` (Boolean default=True)
  - Meta: ordering ['-data']
- **NoteRiepilogoMensile**: Note mensili per riepilogo presenze (solo superuser)
  - Fields: `anno` (2020-2050), `mese` (1-12), `nota` (max 1000), `data_creazione`, `data_modifica`, `utente_modifica` (FK User)
  - `unique_together`: (anno, mese)

#### Business Logic Layer (calendario/business_logic/)
- **PermessiService** (permessi_service.py): Logica creazione permessi multi-giorno (tutti metodi static)
  - `crea_permesso_range()`: creazione atomica con `@transaction.atomic`, skip weekend/festivita per ferie/rol/exfest/104/studio, invio email via EmailService
  - `verifica_sovrapposizione()`: controllo duplicati e conflitti orari, raise `PermessoSovrappostoError` o `ValidationError`
  - `verifica_saldo_disponibile()`: **DISABILITATO** - permette saldi negativi intenzionalmente
  - `_is_giorno_lavorativo()`, `_get_giorni_lavorativi()`, `calcola_giorni_lavorativi_permesso()`: helper giorni lavorativi
  - `daterange()`: generatore date range
- **BalanceService** (balance_service.py): Calcolo saldi con sistema di cache Redis
  - `get_current_balance(employee, year, month)`: calcolo con cache, usa BalanceCalculator, fallback a saldi vuoti
  - `invalidate_cache(employee, year)`: invalidazione per tutti i mesi dell'anno
  - `get_team_statistics(year, month)`: statistiche aggregate team con cache separata
  - Cache keys: `saldi_{employee_id}_{year}_{month}`, `team_stats_{year}_{month}`
- **EmailService** (email_service.py): Gestione notifiche email
  - `invia_notifica_permesso()`: email HTML con template `mail_permesso.html`, rate limiting, logging SMTP
  - `invia_promemoria_ferie()`: reminder ferie accumulate
  - `_calcola_giorni_lavorativi()`: conteggio giorni lavorativi per email
  - Mesi italiani integrati (`MESI_IT`)

#### Services Layer (calendario/services.py)
- **BalanceCalculator**: Logica calcolo saldi complessa
  - Constructor: `__init__(employee, year, month)`
  - `get_anno_precedente(tipo)`: saldo gennaio (fisso per tutto l'anno)
  - `get_maturate(tipo)`: maturazione cumulativa gen-mese corrente, calcolo rate mensile con gestione anzianita
  - `get_godute(tipo)`: **logica complessa** - cerca ultimo inserimento manuale (`ore_godute > 0`), se trovato: valore_manuale + permessi_dopo_mese_inserimento, altrimenti: tutti_permessi_da_inizio_anno
  - `calculate()`: ritorna dict con 'inizio', 'maturate', 'godute', 'fine' per ogni tipo

#### Utility Functions (calendario/utils.py)
- **calcola_ore_maturate_mese(emp, tipo, anno, mese)**: Calcolo rate maturazione mensile
  - Ferie: 173h/12 mesi, scalato per part-time
  - ExFest: 32h/12 mesi, scalato per part-time
  - ROL: variabile per anzianita (0-2 anni: 40h, 2-4: 72h, 4-8: 76h, 8+: 104h), scalato per part-time
  - Studio: ore annue intere a gennaio, **NO scaling part-time**
  - Precisione 8 decimali

#### Constants Module (calendario/constants.py)
- **Tipi permessi**: `LEAVE_TYPES` = rol, exfest, ferie, malattia, lutto, 104, straordinario, **studio**
- **Tipi saldi**: `BALANCE_TYPES` = rol, exfest, ferie, **studio**
- **Smart Working**: `SMART_WORKING_CHOICES` = none, mat, pom, full
- **Orari standard**: `PAUSA_PRANZO_INIZIO` = 13:00, `PAUSA_PRANZO_FINE` = 13:30, `ORARIO_STANDARD` dict
- **Localizzazione**: `WEEKDAYS_IT`, `MONTHS_IT` (italiano)
- **Validazione**: `MIN_PART_TIME=0.01`, `MAX_PART_TIME=100`, `MAX_ORE_GIORNALIERE=12`, `MIN_ORE_PERMESSO=0.5`, `MAX_GIORNI_FUTURO/PASSATO=365`
- **Cache/Email**: `DEFAULT_EMAIL_RATE_LIMIT=300s`, `DEFAULT_CACHE_TIMEOUT=3600s`, `STATS_CACHE_TIMEOUT=1800s`
- **Business logic**: `FERIE_SOGLIA_ALTA=100`, `FERIE_SOGLIA_BASSA=10`, `PERMESSO_STUDIO_ORE_ANNUE_DEFAULT=90`, `PERMESSO_STUDIO_ANNI_DEFAULT=3`
- **Origini saldo**: `ORIGINE_SALDO_CHOICES` = manuale, copiato, automatico

#### Validators (calendario/validators.py)
- `validate_orario_lavoro(ora_inizio, ora_fine)`: durata 0.5-12h, end > start
- `validate_data_permesso(data_permesso)`: limiti +/-365 giorni da oggi
- `validate_ore_positive(value)`: value >= 0
- `validate_percentuale_part_time(value)`: 0.01-100.00%
- `validate_email_rate_limit(user, email_type)`: controlla cache, rispetta `EMAIL_RATE_LIMIT_SECONDS=0` disabilita

#### Exceptions (calendario/exceptions.py)
- `CalendarioException`: base exception
- `SaldoInsufficienteError`: stores tipo_permesso, saldo_attuale, ore_richieste (attualmente non usata)
- `PermessoSovrappostoError`: stores data, orario_esistente
- `DataNonValidaError`, `OrarioNonValidoError`: validazioni temporali
- `PermissioneNegataError`: stores azione

#### Middleware (calendario/middleware.py)
- **CalendarioExceptionMiddleware**: gestione centralizzata errori
  - Intercetta `CalendarioException`, `ValidationError`, `PermissioneNegataError`
  - Logging con traceback, redirect con messaggi user-friendly
  - Supporto AJAX con risposte JSON strutturate

#### Health Views (calendario/health_views.py)
- `health_check()`: testa database, Redis, applicazione. JSON con status, timestamp, version, checks. 503 se unhealthy
- `readiness_check()`: verifica migrazioni pending. 200 se ready, 503 se non pronto
- `liveness_check()`: semplice alive check

#### Task Celery (calendario/tasks.py)
- **invia_promemoria_ferie_accumulate**: notifica dipendenti con >100h ferie (soglia configurabile)
- **pulisci_cache_vecchia**: pulizia cache Redis (`delete_pattern('saldi_*')`) o LocMem (`clear()`)
- **ricalcola_saldi_tutti_dipendenti**: ricalcolo forzato saldi con invalidazione cache
- **backup_dati_importante**: export JSON database in `/tmp/`, log dimensione file

Beat Schedule (app/celery.py):
- Promemoria ferie: lunedi ore 9:00
- Pulizia cache: ogni giorno ore 2:00
- Backup: domenica ore 3:00

#### Forms e Widgets (calendario/forms.py)
- **CustomLoginForm** (AuthenticationForm): styling Bootstrap custom
- **RestrictedTimeWidget** (Select): orari 07:00-18:30 step 30min
- **PreciseNumberInput** (NumberInput): formattazione N decimali con step configurabile
- **PermessiForm** (ModelForm): gestione range date con `data_fine` opzionale
  - Fields: employee, date, data_fine, ora_inizio, ora_fine, leave_type, note
  - Widget: HTML5 date, RestrictedTimeWidget per orari
  - Validazione: data_fine >= date, minuti solo 00 o 30
- **SaldoOreForm** (ModelForm): saldi con PreciseNumberInput a 5 decimali
- **FestivitaRangeForm** (ModelForm): creazione festivita con range date opzionale
  - Validazione: data_fine >= data_inizio, max 365 giorni
- **FestivitaUpdateForm** (ModelForm): modifica singola festivita
- **PermessiMassiviForm** (Form): creazione batch permessi per tutti/alcuni dipendenti
  - Fields: dipendenti (ModelMultipleChoiceField), tutti_dipendenti, date range, orari, leave_type, note
  - Validazione: almeno 1 dipendente, max 90 giorni range
- **SimulazionePermessiForm** (Form): simulazione permessi futuri
  - Fields: range mesi (inizio/fine), ore simulate per ROL/ExFest/Ferie/Studio
  - Validazione: fine >= inizio, max 48 mesi

#### Views e URLs (calendario/views.py, calendario/urls.py)

| URL | View | Tipo | Descrizione |
|-----|------|------|-------------|
| `/` | CalendarView | CBV TemplateView | Calendario mensile con permessi, smart working, festivita |
| `/permessi/` | PermessiListaView | CBV ListView | Lista permessi con filtri (dipendente, mese, tipo), paginata |
| `/permessi/add/` | PermessiAddView | CBV CreateView | Inserimento permessi con range date, usa PermessiService |
| `/permessi/<pk>/edit/` | PermessoUpdateView | CBV UpdateView | Modifica singolo permesso |
| `/permessi/<pk>/delete/` | PermessoDeleteView | CBV DeleteView | Eliminazione con conferma |
| `/permessi/elimina-multipli/` | elimina_permessi_multipli | FBV POST | Eliminazione batch con checkbox |
| `/presenze/` | calcola_presenze_mese | FBV | Riepilogo presenze: ore (O), straordinario (S), permessi (P), ticket (T) |
| `/presenze/export-excel/` | export_presenze_excel | FBV | Export Excel con openpyxl (2 fogli: Presenze + Saldi) |
| `/presenze/salva-nota/` | salva_nota_riepilogo | FBV AJAX POST | Salvataggio note mensili (solo superuser) |
| `/presenze/riporta-saldi/` | riporta_saldi_dicembre_gennaio | FBV POST | Carryover saldi dic->gen con transaction.atomic |
| `/presenze/simulazione-pdf/` | simulazione_permessi_pdf | FBV | Generazione PDF simulazione permessi futuri |
| `/saldo/` | SaldoInizialeView | CBV View | Gestione saldi iniziali con formset, filtri mese/anno/dipendente |
| `/festivita/` | GestioneFestivitaView | CBV View | Gestione festivita + creazione permessi massivi |
| `/festivita/<pk>/edit/` | FestivitaUpdateView | CBV UpdateView | Modifica festivita (superuser) |
| `/festivita/<pk>/delete/` | FestivitaDeleteView | CBV DeleteView | Eliminazione festivita (superuser) |

URLs root (app/urls.py):
- `admin/`: Django admin
- `accounts/login/`: CustomLoginForm
- `accounts/logout/`: LogoutView
- `health/`, `ready/`, `live/`: Health check endpoints

#### Admin (calendario/admin.py)
- **EmployeeAdmin**: list_display (user, data_assunzione, permesso_studio_attivo), list_filter (permesso_studio_attivo)
- Registrazioni raw: PermessiRichiesta, SmartWorkingSchedule, SmartWorkingChange, Festivita, SaldoOre

#### Management Commands
- **diagnose_email**: diagnosi completa configurazione email
  - Argomenti: `--test-smtp`, `--test-template`, `--test-service`, `--email`
  - Verifica: connessione SMTP, rate limiting, cache Redis/LocMem, invio test email
  - Output colorato per troubleshooting

#### Template Tags (calendario/templatetags/)
- `calendar_tags.py`: `dict_get(dictionary, key)` - accesso dict nei template
- `custom_filters.py`: `get_item(dictionary, key)` - accesso dict alternativo
- `decimal_filters.py`: `truncate_dec(value, digits=2)` - troncamento decimali senza arrotondamento, separatore virgola
- `time_filters.py`: `to_hm(decimal_hours)` - converte ore decimali in formato "H:MM" (es. 0.5 -> "0:30")

### Frontend Stack
- **CSS Framework**: Bootstrap 5.3.3 (CDN)
- **Date Picker**: Flatpickr 4.6.13 con locale italiano
- **Screenshots**: html2canvas 1.4.1 (per conferma eliminazione)
- **Fonts**: Google Fonts (Edu SA Hand, Jost)
- **Icons**: Solo emoji (nessuna libreria icone)
- **Tema**: Dark theme (#121212 background, #a426d4 accent viola)
- **Print**: Media queries per stampa landscape A4 (media.css)
- **AJAX**: Fetch API per salvataggio note con debounce 1s
- **PDF**: WeasyPrint 64.0 per generazione PDF server-side
- **Excel**: openpyxl per export presenze

### Convenzioni di Sviluppo

#### Gestione Permessi
- **Pausa pranzo personalizzata**: ogni dipendente ha orari configurabili
  - Esclusione automatica dal calcolo ore effettive
  - Validazione con `PermessiRichiesta._get_pausa_pranzo_orari()`
- **Calcolo ore effettive**: gestione sovrapposizioni temporali avanzata
  - Overlap detection: `max(start, pausa_inizio)` to `min(end, pausa_fine)`
  - Precisione 5 decimali per accuratezza
- **Saldi negativi permessi**: comportamento intenzionale per flessibilita gestionale
  - Metodo `verifica_saldo_disponibile()` disabilitato ma mantenuto per riferimento
- **Notifiche email automatiche**: invio agli admin per ogni nuovo permesso
  - Rate limiting configurabile per prevenire spam
- **Skip automatico festivita**: per permessi ferie/rol/exfest/104/studio
  - Verifica festivita ricorrenti (giorno+mese) e specifiche (data esatta)
- **Permesso Studio**: ore annue intere caricate a gennaio, non scalate per part-time
  - Configurabile per dipendente: attivazione, ore annue, durata anni, data inizio

#### Database e Migrazioni
- Usa sempre `docker compose exec web python manage.py makemigrations`
- Modelli con validazione `full_clean()` nel `save()` per integrita
- Unique constraints:
  - `SmartWorkingChange`: (employee, date)
  - `SaldoOre`: (employee, data_riferimento, tipo)
  - `NoteRiepilogoMensile`: (anno, mese)
- Indici database per performance: migrazione `0002_add_database_indexes.py`
- `select_related()` e `prefetch_related()` per ottimizzazione query
- Migrazioni attuali: 0001 (initial) fino a 0010 (permesso_studio)

#### Debugging Permessi
Se i permessi non si salvano:
1. Controllare logs container: `docker compose logs -f web`
2. Verificare validazione in `models.py` (metodo `clean()`)
3. Controllare validatori in `validators.py`
4. Verificare middleware `CalendarioExceptionMiddleware` per eccezioni intercettate
5. Testare form validation nel browser (DevTools Console)
6. Controllare sovrapposizioni orarie con permessi esistenti
7. Verificare che la data non sia weekend/festivita per ferie/rol/exfest/104/studio

#### Configurazione Ambiente
File `.env` con variabili per:
- **Django**: `SECRET_KEY`, `DEBUG`, `DJANGO_ENVIRONMENT`, `ALLOWED_HOSTS`
- **Database PostgreSQL**: `DATABASE_NAME`, `DATABASE_USER`, `DATABASE_PASSWORD`, `DATABASE_HOST`, `DATABASE_PORT`
- **Redis/Celery**: `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`
- **Email SMTP**: `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USE_TLS`, `MAIL_DJANGO`, `PASSWD_MAIL_DJANGO`
- **Cache**: `CACHE_TIMEOUT_DEFAULT`, `CACHE_TIMEOUT_STATS`, `CACHE_MAX_ENTRIES`
- **Rate limiting email**: `EMAIL_RATE_LIMIT_SECONDS`
- **Business logic**: `FERIE_SOGLIA_ALTA`, `FERIE_SOGLIA_BASSA`
- **Security**: `SECURE_SSL_REDIRECT`, `SECURE_PROXY_SSL_HEADER_NAME/VALUE`
- **Performance**: `GUNICORN_WORKERS` (default 4), `GUNICORN_MAX_REQUESTS` (1000), `GUNICORN_MAX_REQUESTS_JITTER` (100)
- **Logging**: `DJANGO_LOG_LEVEL`
- **PgAdmin**: `PGADMIN_EMAIL`, `PGADMIN_PASSWORD`

#### Rate Limiting Email
Sistema configurabile tramite variabile `EMAIL_RATE_LIMIT_SECONDS`:
- `0` = Rate limiting **DISABILITATO** (email illimitate, utile per sviluppo)
- `60` = 1 email ogni minuto
- `300` = 1 email ogni 5 minuti (default produzione)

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
- Development: DEBUG level, console + file, formato verbose
- Production: INFO level, RotatingFileHandler (15MB, 10 backups), file errori separato
- File logs: `/app/logs/` (volume persistente)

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
- Location: `/opt/calendario_docker/backups`
- Timestamp nel nome, compressione gzip
- Retention 7 giorni (pulizia automatica)

#### Healthcheck Sistema
```bash
./scripts/healthcheck.sh
```
- Status containers Docker, PostgreSQL, Redis, health endpoints, Celery worker
- Output colorato

#### Start Scripts
- **start-dev.sh**: avvio sviluppo, attende 10s, esegue healthcheck, mostra URLs
- **start-prod.sh**: verifica DEBUG!=True, pull immagini, avvio servizi essenziali, migrate, collectstatic, test health

### Configurazione Multi-Environment

- **app/settings/__init__.py**: selettore automatico basato su `DJANGO_ENVIRONMENT`
- **app/settings/base.py**: settings condivisi
  - Database PostgreSQL, Email SMTP (Office365 default), Cache Redis/LocMem fallback
  - Auth: `SESSION_COOKIE_AGE=14400` (4h), login/logout redirect
  - Static: WhiteNoise `CompressedManifestStaticFilesStorage`
  - i18n: `TIME_ZONE='Europe/Rome'`, `USE_TZ=True`
  - Celery: condizionale se `CELERY_BROKER_URL` presente
- **app/settings/development.py**: DEBUG=True, console logging, verbose format
- **app/settings/production.py**: DEBUG=False, HSTS 31536000s, secure cookies, CSRF secure, RotatingFileHandler, REST throttling (100/h anon, 1000/h user)

```bash
export DJANGO_SETTINGS_MODULE=app.settings.production
# oppure
export DJANGO_SETTINGS_MODULE=app.settings.development
```

### Entrypoint Web (backend/entrypoint.sh)
Sequenza avvio container web:
1. Crea directory: logs, media, staticfiles
2. Wait for database e Redis
3. `manage.py check --database default`
4. `manage.py makemigrations --noinput`
5. `manage.py migrate --noinput`
6. Test connettivita Redis
7. `collectstatic --noinput --clear`
8. Crea superuser admin/admin123 (solo se DEBUG=True)
9. Avvia Gunicorn: workers=$GUNICORN_WORKERS, max-requests=1000, timeout=30s, bind=0.0.0.0:8000

### Dockerfile (backend/Dockerfile)
Multi-stage build da `python:3.11-slim`:
- **Stage builder**: installa dipendenze build (libpq-dev, gcc, cairo/pango per WeasyPrint)
- **Stage runtime**: copia solo `/opt/venv`, installa librerie runtime minime
- HEALTHCHECK integrato su `/health/`
- Espone porta 8000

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
- channels 4.1.0 (ASGI)
- python-dotenv 1.0.1 (env loading)

### Best Practices

#### Performance
- `select_related()` per ForeignKey in query
- `prefetch_related()` per ManyToMany/reverse FK
- Cache saldi tramite BalanceService con invalidazione intelligente
- `cached_property` su Employee per ore giornaliere
- Invalidare cache solo dopo save/delete permessi

#### Sicurezza
- Mai committare `.env` nel repository
- Rotazione regolare `SECRET_KEY` in produzione
- HTTPS obbligatorio in produzione (HSTS, secure cookies)
- Rate limiting su endpoint critici e email
- Validazione input completa (validators.py)
- CSRF protection attivo (middleware)
- REST throttling in produzione

#### Testing
- Test esistente: `TestCalcoloOreEffettive` in tests.py
- Unit test per business logic in business_logic/
- Test integration per views con `TestCase` Django
- Mockare chiamate esterne (email, cache) nei test

#### Code Style
- PEP 8 per Python
- Docstring per funzioni pubbliche
- Type hints dove possibile
- Nomi variabili in inglese (tranne model fields italiani per business)
