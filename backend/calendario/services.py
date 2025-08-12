# calendario/services.py

from datetime import date
from calendar import monthrange
from decimal import Decimal, getcontext

from django.db.models import Sum

from .models import SaldoOre, PermessiRichiesta

from .utils import calcola_ore_maturate_mese

getcontext().prec = 10


class BalanceCalculator:
    def __init__(self, employee, year, month):
        self.emp        = employee
        self.year       = year
        self.month      = month
        self.start_year = date(year, 1, 1)
        self.start_of_month = date(year, month, 1)           # nuovo!
        self.end_month  = date(year, month, monthrange(year, month)[1])

    def get_initial(self, tipo):
        """
        Prende l'ultimo record di saldo fino al mese selezionato.
        - saldo.ore: valido solo se è di gennaio.
        - saldo.ore_godute: valido sempre (ultimo valore disponibile).
        """
        # Prendo saldo di gennaio (per saldo iniziale)
        saldo_gen = SaldoOre.objects.filter(
            employee=self.emp,
            tipo=tipo,
            data_riferimento=date(self.year, 1, 1)
        ).first()

        # Prendo l'ultimo saldo goduto disponibile fino al mese corrente
        rec = SaldoOre.objects.filter(
            employee=self.emp,
            tipo=tipo,
            data_riferimento__lte=self.start_of_month
        ).order_by('-data_riferimento').first()

        # saldo iniziale solo da gennaio
        ore = Decimal(saldo_gen.ore) if saldo_gen else Decimal('0')
        # godute manuali da ultimo record disponibile
        ore_godute = Decimal(rec.ore_godute or 0) if rec else Decimal('0')

        return ore, ore_godute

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