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
    Classe per calcolare saldi iniziali, ore maturate, ore godute (automatiche + manuali) e saldo finale.
    """
    def __init__(self, employee, year, month):
        self.emp = employee
        self.year = year
        self.month = month
        self.start_of_year = date(year, 1, 1)
        # data di riferimento = ultimo giorno del mese selezionato
        self.ref_date = date(year, month, monthrange(year, month)[1])

    def get_initial(self, tipo):
        """
        Ritorna (saldo_ore_iniziali, ore_godute_manuali) basati sul record SaldoOre più recente <= inizio anno.
        """
        rec = SaldoOre.objects.filter(
            employee=self.emp,
            tipo=tipo,
            data_riferimento__lte=self.start_of_year
        ).order_by('-data_riferimento').first()

        if rec:
            return Decimal(rec.ore), Decimal(rec.ore_godute)
        return Decimal('0'), Decimal('0')

    def get_accrued(self, tipo):
        """
        Calcola le ore maturate da gennaio fino al mese corrente.
        calcola_ore_maturate_mese restituisce il rate mensile.
        """
        mensile = Decimal(str(calcola_ore_maturate_mese(self.emp, tipo)))
        return mensile * Decimal(self.month)

    def get_consumed(self, tipo):
        """
        Calcola le ore godute (automatiche da PermessiRichiesta) da gennaio fino a fine mese.
        """
        used = PermessiRichiesta.objects.filter(
            employee=self.emp,
            leave_type=tipo,
            date__range=(self.start_of_year, self.ref_date)
        ).aggregate(tot=Sum('hours'))['tot'] or 0
        return Decimal(used)

    def calculate(self):
        """
        Restituisce un dizionario per ciascun tipo ('rol', 'exfest', 'ferie') con:
          - inizio: saldo iniziale
          - maturate: ore maturate da inizio anno
          - godute: ore godute automatiche + manuali
          - fine: saldo finale (inizio + maturate - godute)
        """
        risultati = {}
        for tipo in ['rol', 'exfest', 'ferie']:
            init_ore, init_manual = self.get_initial(tipo)
            accrued = self.get_accrued(tipo)
            consumed_auto = self.get_consumed(tipo)
            # totale ore godute = automatiche + manuali
            total_consumed = consumed_auto + init_manual
            # saldo finale = saldo iniziale + maturate - totale godute
            fine = init_ore + accrued - total_consumed

            risultati[tipo] = {
                'inizio': init_ore,
                'maturate': accrued,
                'godute': total_consumed,
                'fine': fine
            }
        return risultati
