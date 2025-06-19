# calendario/services.py

from datetime import date
from calendar import monthrange
from decimal import Decimal, getcontext

from django.db.models import Sum

from .models import *

from .utils import calcola_ore_maturate_mese

getcontext().prec = 10


class BalanceCalculator:
    def __init__(self, employee, year, month):
        self.emp        = employee
        self.year       = year
        self.month      = month
        self.start_year = date(year, 1, 1)
        self.end_month  = date(year, month, monthrange(year, month)[1])

    def get_initial(self, tipo):
        """
        Restituisce il record di saldo al 1° gennaio:
          - rec.ore: saldo iniziale
          - rec.ore_godute: eventuali consumi manuali a inizio anno
        Se non esiste, lo crea con 0.
        """
        primo_gen = date(self.year, 1, 1)
        rec, _ = SaldoOre.objects.get_or_create(
            employee=self.emp,
            tipo=tipo,
            data_riferimento=primo_gen,
            defaults={'ore': Decimal('0'), 'ore_godute': Decimal('0')}
        )
        return Decimal(rec.ore), Decimal(rec.ore_godute or 0)

    def get_accrued(self, tipo):
        """
        Ore maturate cumulativamente fino al mese selezionato.
        """
        rate = Decimal(str(calcola_ore_maturate_mese(self.emp, tipo)))
        return rate * Decimal(self.month)

    def calculate(self):
        risultati = {}
        for tipo in ['rol', 'exfest', 'ferie']:
            # saldo iniziale e consumi manuali a gennaio
            init_ore, init_manual = self.get_initial(tipo)

            # maturazioni mensili
            maturate = self.get_accrued(tipo)

            # consumi automatici (permessi) da 1° gennaio a fine mese
            auto = PermessiRichiesta.objects.filter(
                employee=self.emp,
                leave_type=tipo,
                date__range=(self.start_year, self.end_month)
            ).aggregate(tot=Sum('hours'))['tot'] or Decimal('0')

            # somma totale delle ore godute (manuali + automatiche)
            tot_godute = init_manual + auto

            # saldo finale
            fine = init_ore + maturate - tot_godute

            risultati[tipo] = {
                'inizio':   init_ore,
                'maturate': maturate,
                'godute':   tot_godute,   
                'fine':     fine,
            }

        return risultati