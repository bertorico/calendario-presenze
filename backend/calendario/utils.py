# calendario/services.py

from datetime import date
from calendar import monthrange
from decimal import Decimal, getcontext
from django.db.models import Sum
from .models import SaldoOre, PermessiRichiesta

getcontext().prec = 10

def calcola_ore_maturate_mese(emp, tipo):
    """
    Restituisce il rate mensile di maturazione in base al tipo.
    """
    if tipo == "ferie":
        return 173 / 12
    elif tipo == "exfest":
        return 32 / 12
    elif tipo == "rol":
        if not emp.data_assunzione:
            return 0
        anni = (date.today() - emp.data_assunzione).days // 365
        if anni <= 2:
            return 0
        elif 3 <= anni <= 4:
            return 56 / 12 / 2
        else:
            return 56 / 12
    return 0
