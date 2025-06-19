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

class BalanceCalculator:
    def __init__(self, employee, year, month):
        self.emp            = employee
        self.year           = year
        self.month          = month
        self.start_of_year  = date(year, 1, 1)               # rimane per il consumo automatico
        self.start_of_month = date(year, month, 1)           # nuovo!
        self.ref_date       = date(year, month,
                                   monthrange(year, month)[1])

    def get_initial(self, tipo):
        """
        Prende l'ultimo record di saldo fino al mese selezionato.
        - saldo.ore: valido solo se è di gennaio.
        - saldo.ore_godute: valido sempre (ultimo valore disponibile).
        """
        rec = SaldoOre.objects.filter(
            employee=self.emp,
            tipo=tipo,
            data_riferimento__lte=self.start_of_month
        ).order_by('-data_riferimento').first()

        # saldo iniziale: valido solo se è gennaio
        ore = Decimal(rec.ore) if rec and rec.data_riferimento.month == 1 else Decimal('0')
        ore_godute = Decimal(rec.ore_godute or 0) if rec else Decimal('0')
        return ore, ore_godute

    def get_accrued(self, tipo):
        mensile = Decimal(str(calcola_ore_maturate_mese(self.emp, tipo)))
        return mensile * Decimal(self.month)

    def get_consumed(self, tipo):
        used = PermessiRichiesta.objects.filter(
            employee=self.emp,
            leave_type=tipo,
            date__range=(self.start_of_year, self.ref_date)
        ).aggregate(tot=Sum('hours'))['tot'] or 0
        return Decimal(used)

    def calculate(self):
        risultati = {}
        for tipo in ['rol', 'exfest', 'ferie']:
            init_ore, init_manual = self.get_initial(tipo)
            accrued = self.get_accrued(tipo)
            consumed = self.get_consumed(tipo)
            final = init_ore + accrued - consumed
            risultati[tipo] = {
                'inizio': init_ore,
                'maturate': accrued,
                'godute': consumed + init_manual,
                'fine': final
            }
        return risultati
