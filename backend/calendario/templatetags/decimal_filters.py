# calendario/templatetags/decimal_filters.py

from django import template
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP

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

   
    base = Decimal('1e-' + str(digits))  

   
    val = val.quantize(base, rounding=ROUND_HALF_UP)

    # restituisci come stringa con esattamente N decimali
    return format(val, f'.{digits}f').replace('.', ',')