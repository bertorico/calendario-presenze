# calendario/templatetags/calendar_tags.py

from django import template
from calendario.models import *

register = template.Library()


@register.filter
def dict_get(dizionario, chiave):
    return dizionario.get(chiave)