from django.core.exceptions import ValidationError
from datetime import datetime, date, time
from decimal import Decimal


def validate_orario_lavoro(ora_inizio, ora_fine):
    """Valida che l'orario di fine sia dopo quello di inizio e entro limiti ragionevoli."""
    if ora_fine <= ora_inizio:
        raise ValidationError("L'orario di fine deve essere dopo quello di inizio")
    
    # Calcola durata
    durata = datetime.combine(date.today(), ora_fine) - datetime.combine(date.today(), ora_inizio)
    ore_durata = durata.seconds / 3600
    
    if ore_durata > 12:
        raise ValidationError("La durata non può superare le 12 ore")
    
    if ore_durata < 0.5:
        raise ValidationError("La durata minima è di 30 minuti")


def validate_data_permesso(data_permesso):
    """Valida che la data del permesso non sia troppo nel passato o futuro."""
    oggi = date.today()
    
    # Non più di 1 anno nel passato
    if (oggi - data_permesso).days > 365:
        raise ValidationError("Non è possibile inserire permessi più vecchi di un anno")
    
    # Non più di 1 anno nel futuro
    if (data_permesso - oggi).days > 365:
        raise ValidationError("Non è possibile inserire permessi più di un anno nel futuro")


def validate_percentuale_part_time(value):
    """Valida la percentuale del part-time."""
    if value <= 0:
        raise ValidationError("La percentuale deve essere maggiore di 0")
    if value > 100:
        raise ValidationError("La percentuale non può essere maggiore di 100")


def validate_ore_positive(value):
    """Valida che le ore siano positive."""
    if value < 0:
        raise ValidationError("Le ore non possono essere negative")


def validate_email_rate_limit(user, email_type='permesso'):
    """Valida il rate limiting per l'invio email (implementazione base)."""
    from django.core.cache import cache
    cache_key = f"email_rate_{user.id}_{email_type}"
    
    # Controlla se ha già inviato email nelle ultime 5 minuti
    if cache.get(cache_key):
        raise ValidationError("Puoi inviare solo una email ogni 5 minuti")
    
    # Imposta il limite per 5 minuti
    cache.set(cache_key, True, 300)