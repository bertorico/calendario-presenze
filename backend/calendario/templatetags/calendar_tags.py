# calendario/templatetags/calendar_tags.py

from django import template
from calendario.models import Attendance

register = template.Library()

@register.filter
def attendance_count(day):
    """
    Ritorna il numero di Attendance registrate per la data `day`.
    """
    return Attendance.objects.filter(date=day).count()
