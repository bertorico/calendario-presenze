"""
Costanti condivise del sistema calendario.
Centralizza valori duplicati e configurazioni.
"""

from decimal import Decimal
from datetime import time

# === PERMESSI E SALDI ===
LEAVE_TYPES = [
    ('rol', 'ROL'),
    ('exfest', 'Ex Festività'),
    ('ferie', 'Ferie'),
    ('malattia', 'Malattia'),
    ('lutto', 'Permesso Lutto'),
    ('104', '104'),
    ('straordinario', 'Straordinario'),
    ('studio', 'Permesso Studio'),
]

# Solo per SaldoOre (esclude straordinario)
BALANCE_TYPES = [
    ('rol', 'ROL'),
    ('exfest', 'Ex Festività'),
    ('ferie', 'Ferie'),
    ('studio', 'Permesso Studio'),
]

# === SMART WORKING ===
SMART_WORKING_CHOICES = [
    ("none", "Presente"), 
    ("mat", "Mattina"), 
    ("pom", "Pomeriggio"), 
    ("full", "Tutto il giorno")
]

GIORNI_SETTIMANA = [
    ("mon", "Lunedì"), 
    ("tue", "Martedì"), 
    ("wed", "Mercoledì"), 
    ("thu", "Giovedì"), 
    ("fri", "Venerdì")
]

# === ORARI DI LAVORO ===
# Configurazione pausa pranzo centralizzata
PAUSA_PRANZO_INIZIO = time(13, 0)
PAUSA_PRANZO_FINE = time(13, 30)

# Orari di lavoro standard
ORARIO_STANDARD = {
    'mattina_inizio': time(8, 30),
    'mattina_fine': time(13, 0),
    'pomeriggio_inizio': time(13, 30),
    'pomeriggio_fine': time(17, 0),
}

# === LOCALIZZAZIONE ===
WEEKDAYS_IT = ["Lunedì", "Martedì", "Mercoledì", "Giovedì", "Venerdì"]

MONTHS_IT = {
    1: "Gennaio", 2: "Febbraio", 3: "Marzo", 4: "Aprile", 
    5: "Maggio", 6: "Giugno", 7: "Luglio", 8: "Agosto", 
    9: "Settembre", 10: "Ottobre", 11: "Novembre", 12: "Dicembre"
}

# === VALIDAZIONI ===
# Percentuale part-time
MIN_PART_TIME = Decimal('0.01')
MAX_PART_TIME = Decimal('100.00')
DEFAULT_PART_TIME = Decimal('100.00')

# Ore
MAX_ORE_GIORNALIERE = 12
MIN_ORE_PERMESSO = 0.5

# Date
MAX_GIORNI_FUTURO = 365
MAX_GIORNI_PASSATO = 365

# === EMAIL ===
# Rate limiting email (secondi)
DEFAULT_EMAIL_RATE_LIMIT = 300  # 5 minuti

# === CACHE ===
# Timeout cache (secondi)
DEFAULT_CACHE_TIMEOUT = 3600  # 1 ora
STATS_CACHE_TIMEOUT = 1800    # 30 minuti

# === BUSINESS LOGIC ===
# Soglie per segnalazioni
FERIE_SOGLIA_ALTA = 100  # Ore di ferie accumulate considerate "tante"
FERIE_SOGLIA_BASSA = 10  # Ore di ferie sotto le quali avvertire

# === PERMESSO STUDIO ===
PERMESSO_STUDIO_ORE_ANNUE_DEFAULT = Decimal('90')
PERMESSO_STUDIO_ANNI_DEFAULT = 3

# === ORIGINE SALDI ===
ORIGINE_SALDO_CHOICES = [
    ('manuale', 'Manuale'),
    ('copiato', 'Copiato da mese precedente'),
    ('automatico', 'Automatico'),
]