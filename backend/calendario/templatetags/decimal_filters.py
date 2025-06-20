# calendario/templatetags/decimal_filters.py

from django import template
from decimal import Decimal, ROUND_DOWN

register = template.Library()

@register.filter
def truncate_dec(value, digits=2):
    """
    Tronca un numero a N decimali senza arrotondare.
    Restituisce sempre una stringa con esattamente N decimali.
    """
    try:
        val = Decimal(str(value))
    except:
        return value  # fallback

    # costruiamo il fattore di troncamento: es. 0.00001
    base = Decimal('1e-' + str(digits))  # es. '1e-5' → Decimal('0.00001')

    # tronca senza arrotondare
    val = val.quantize(base, rounding=ROUND_DOWN)

    # restituisci come stringa con esattamente N decimali
    return format(val, f'.{digits}f').replace('.', ',')