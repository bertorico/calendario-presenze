from django import template

register = template.Library()

@register.filter
def to_hm(decimal_hours):
    """Converte 0.50 in 0:30, 1.75 in 1:45 ecc."""
    if decimal_hours is None:
        return ""
    total_minutes = int(decimal_hours * 60)
    ore = total_minutes // 60
    minuti = total_minutes % 60
    return f"{ore}:{minuti:02d}"
