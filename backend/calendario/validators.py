from django.core.exceptions import ValidationError
from datetime import datetime, date
import os

from .constants import (
    MAX_ORE_GIORNALIERE, MIN_ORE_PERMESSO, 
    MAX_GIORNI_FUTURO, MAX_GIORNI_PASSATO,
    DEFAULT_EMAIL_RATE_LIMIT
)


def validate_orario_lavoro(ora_inizio, ora_fine):
    """Valida che l'orario di fine sia dopo quello di inizio e entro limiti ragionevoli."""
    if ora_fine <= ora_inizio:
        raise ValidationError("L'orario di fine deve essere dopo quello di inizio")
    
    # Calcola durata
    durata = datetime.combine(date.today(), ora_fine) - datetime.combine(date.today(), ora_inizio)
    ore_durata = durata.total_seconds() / 3600
    
    if ore_durata > MAX_ORE_GIORNALIERE:
        raise ValidationError(f"La durata non può superare le {MAX_ORE_GIORNALIERE} ore")
    
    if ore_durata < MIN_ORE_PERMESSO:
        raise ValidationError(f"La durata minima è di {MIN_ORE_PERMESSO} ore")


def validate_data_permesso(data_permesso):
    """Valida che la data del permesso non sia troppo nel passato o futuro."""
    oggi = date.today()
    
    # Controllo passato
    if (oggi - data_permesso).days > MAX_GIORNI_PASSATO:
        raise ValidationError(f"Non è possibile inserire permessi più vecchi di {MAX_GIORNI_PASSATO} giorni")
    
    # Controllo futuro
    if (data_permesso - oggi).days > MAX_GIORNI_FUTURO:
        raise ValidationError(f"Non è possibile inserire permessi più di {MAX_GIORNI_FUTURO} giorni nel futuro")


def validate_ore_positive(value):
    """Valida che le ore siano positive."""
    if value < 0:
        raise ValidationError("Le ore non possono essere negative")


def validate_percentuale_part_time(value):
    """Valida la percentuale part-time (0.01-100.00)."""
    from decimal import Decimal
    
    # Converte in Decimal per confronto preciso
    if isinstance(value, (int, float)):
        value = Decimal(str(value))
    
    if value < Decimal('0.01'):
        raise ValidationError("La percentuale non può essere inferiore a 0.01%")
    if value > Decimal('100.00'):
        raise ValidationError("La percentuale non può essere superiore a 100%")


def validate_email_rate_limit(user, email_type='permesso'):
    """Valida il rate limiting per l'invio email (configurabile via ENV)."""
    import os
    from django.core.cache import cache
    
    # Leggi configurazione rate limiting (0 = disabilitato)
    rate_limit_seconds = int(os.getenv('EMAIL_RATE_LIMIT_SECONDS', '300'))
    
    # Se è 0, rate limiting disabilitato
    if rate_limit_seconds == 0:
        return  # Nessun controllo
    
    cache_key = f"email_rate_{user.id}_{email_type}"
    
    # Controlla se ha già inviato email nel periodo di rate limiting
    if cache.get(cache_key):
        if rate_limit_seconds < 60:
            raise ValidationError(f"Puoi inviare solo una email ogni {rate_limit_seconds} secondi")
        else:
            minuti = rate_limit_seconds // 60
            raise ValidationError(f"Puoi inviare solo una email ogni {minuti} minuti")
    
    # NOTA: Il limite viene impostato solo DOPO l'invio riuscito nel EmailService