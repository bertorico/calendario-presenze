# calendario/services.py

from datetime import date
from calendar import monthrange
from decimal import Decimal, getcontext
from django.db.models import Sum
from .models import SaldoOre, PermessiRichiesta
from .utils import calcola_ore_maturate_mese

getcontext().prec = 10

class BalanceCalculator:
    """
    Calcola per ogni tipo ('rol','exfest','ferie'):
      - saldo iniziale (ore + ore_godute manuali) preso al 1° del mese
      - ore maturate da gennaio a fine mese
      - ore godute = automatiche (PermessiRichiesta) + manuali
      - saldo finale = inizio + maturate - godute
    """
    def __init__(self, employee, year, month):
        self.emp            = employee
        self.year           = year
        self.month          = month
        # rimane per sommare i permessi automatici da gennaio
        self.start_of_year  = date(year, 1, 1)
        # **NUOVO**: servirà per pescare il saldo più recente fino all'inizio del mese
        self.start_of_month = date(year, month, 1)
        self.ref_date       = date(year, month, monthrange(year, month)[1])

    def get_initial(self, tipo):
        """
        Prendo l'ultimo SaldoOre <= al PRIMO GIORNO del mese selezionato,
        così leggo sia 'ore' (saldo iniziale) sia 'ore_godute' (manuali).
        """
        rec = SaldoOre.objects.filter(
            employee=self.emp,
            tipo=tipo,
            data_riferimento__lte=self.start_of_month
        ).order_by('-data_riferimento').first()

        if rec:
            return Decimal(rec.ore), Decimal(rec.ore_godute or 0)
        return Decimal('0'), Decimal('0')

    def get_accrued(self, tipo):
        """
        Ore maturate da gennaio fino al mese corrente
        (rate mensile * numero di mesi).
        """
        rate_mensile = Decimal(str(calcola_ore_maturate_mese(self.emp, tipo)))
        return rate_mensile * Decimal(self.month)

    def get_consumed(self, tipo):
        """
        Ore godute automatiche (PermessiRichiesta) da gennaio a fine mese.
        """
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
            maturate   = self.get_accrued(tipo)
            auto       = self.get_consumed(tipo)
            tot_godute = auto + init_manual
            fine       = init_ore + maturate - tot_godute

            risultati[tipo] = {
                'inizio':   init_ore,
                'maturate': maturate,
                'godute':   tot_godute,
                'fine':     fine,
            }
        return risultati
