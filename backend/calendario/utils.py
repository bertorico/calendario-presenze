# calendario/utils.py

from datetime import date, timedelta
from calendar import monthrange
from decimal import Decimal, getcontext
from django.db.models import Sum
from .models import SaldoOre, PermessiRichiesta, Employee


getcontext().prec = 10


def load_festivita():
    """
    Carica tutte le festività dal DB una sola volta.
    Ritorna (set di date specifiche, set di tuple (month, day) ricorrenti).
    """
    from .models import Festivita
    date_specifiche = set()
    ricorrenti = set()
    for fest in Festivita.objects.all():
        if fest.ricorrente:
            ricorrenti.add((fest.data.month, fest.data.day))
        else:
            date_specifiche.add(fest.data)
    return date_specifiche, ricorrenti


def is_giorno_lavorativo(data, festivita_cache=None):
    """
    Verifica se un giorno è lavorativo (lun-ven, non festivo).
    Se festivita_cache è fornito, evita query al DB.
    festivita_cache = (set di date specifiche, set di tuple (month, day) ricorrenti)
    """
    if data.weekday() >= 5:
        return False

    if festivita_cache is None:
        festivita_cache = load_festivita()

    date_specifiche, ricorrenti = festivita_cache
    if data in date_specifiche:
        return False
    if (data.month, data.day) in ricorrenti:
        return False

    return True


def calcola_giorni_lavorativi(data_inizio, data_fine, festivita_cache=None):
    """
    Conta i giorni lavorativi in un range, escludendo weekend e festività.
    """
    if festivita_cache is None:
        festivita_cache = load_festivita()

    count = 0
    current = data_inizio
    while current <= data_fine:
        if is_giorno_lavorativo(current, festivita_cache):
            count += 1
        current += timedelta(days=1)
    return count

def calcola_ore_maturate_mese(emp: Employee, tipo: str, anno: int = None, mese: int = None) -> Decimal:
    """
    Restituisce il rate mensile di maturazione, scalato per la
    percentuale di part-time (emp.percentuale_part_time).

    Args:
        emp: Dipendente
        tipo: Tipo permesso ('ferie', 'exfest', 'rol')
        anno: Anno di riferimento (default: anno corrente)
        mese: Mese di riferimento (default: mese corrente)

    Returns:
        Decimal: Ore maturate nel mese specifico
    """
    # Fattore part-time (es. 50% → 0.5)
    pct = (emp.percentuale_part_time or Decimal('100.00')) / Decimal('100.00')

    # Determina data di riferimento per calcolo anzianità
    if anno is None or mese is None:
        data_riferimento = date.today()
    else:
        data_riferimento = date(anno, mese, 1)

    # Calcolo base mensile in ore
    if tipo == "ferie":
        base = Decimal('173') / Decimal('12')
    elif tipo == "exfest":
        base = Decimal('32') / Decimal('12')
    elif tipo == "rol":
        if not emp.data_assunzione:
            return Decimal('0')
        # Calcola anzianità alla data di riferimento specifica
        anni = (data_riferimento - emp.data_assunzione).days // 365
        if anni < 3:
            base = Decimal('0')
        elif anni < 4:
            # 3° anno: rate dimezzato (28h/anno = 2.33h/mese)
            base = (Decimal('56') / Decimal('12')) / Decimal('2')
        else:
            # Dal 4° anno completato in poi: rate pieno (56h/anno = 4.67h/mese)
            base = Decimal('56') / Decimal('12')
    elif tipo == "studio":
        if not emp.permesso_studio_attivo:
            return Decimal('0')
        # Se c'è data inizio, verifica periodo di validità
        if emp.permesso_studio_data_inizio:
            anni_trascorsi = (data_riferimento - emp.permesso_studio_data_inizio).days / 365.25
            if anni_trascorsi >= emp.permesso_studio_anni or data_riferimento < emp.permesso_studio_data_inizio:
                return Decimal('0')
        # Tutto a gennaio: ore annue intere al mese 1, zero gli altri mesi
        if mese == 1 or (anno is None and data_riferimento.month == 1):
            base = emp.permesso_studio_ore_annue
        else:
            base = Decimal('0')
        # NO scaling part-time: ritorna direttamente
        return base.quantize(Decimal('0.00000001'))
    else:
        base = Decimal('0')

    # Applica part-time e ritorna
    return (base * pct).quantize(Decimal('0.00000001'))