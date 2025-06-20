# calendario/services.py

from datetime import date
from calendar import monthrange
from decimal import Decimal, getcontext
from django.db.models import Sum
from .models import SaldoOre, PermessiRichiesta, Employee


getcontext().prec = 10

def calcola_ore_maturate_mese(emp: Employee, tipo: str) -> Decimal:
    """
    Restituisce il rate mensile di maturazione, scalato per la
    percentuale di part-time (emp.percentuale_part_time).
    """
    # Fattore part-time (es. 50% → 0.5)
    pct = (emp.percentuale_part_time or Decimal('100.00')) / Decimal('100.00')

    # Calcolo base mensile in ore
    if tipo == "ferie":
        base = Decimal('173') / Decimal('12')
    elif tipo == "exfest":
        base = Decimal('32') / Decimal('12')
    elif tipo == "rol":
        if not emp.data_assunzione:
            return Decimal('0')
        anni = (date.today() - emp.data_assunzione).days // 365
        if anni <= 2:
            base = Decimal('0')
        elif 3 <= anni <= 4:
            base = (Decimal('56') / Decimal('12')) / Decimal('2')
        else:
            base = Decimal('56') / Decimal('12')
    else:
        base = Decimal('0')

    # Applica part-time e ritorna
    return (base * pct).quantize(Decimal('0.00000001'))