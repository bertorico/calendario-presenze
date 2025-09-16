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
        - saldo.ore_godute: implementa propagazione temporale con accumulo.
        """
        # Prendo saldo di gennaio (per saldo iniziale)
        saldo_gen = SaldoOre.objects.filter(
            employee=self.emp,
            tipo=tipo,
            data_riferimento=date(self.year, 1, 1)
        ).first()

        # Trova l'ultimo inserimento manuale di ore_godute fino al mese corrente
        ultimo_manuale = SaldoOre.objects.filter(
            employee=self.emp,
            tipo=tipo,
            data_riferimento__lte=self.start_of_month,
            ore_godute__gt=0  # Solo record con ore_godute > 0 (inserimenti manuali)
        ).order_by('-data_riferimento').first()

        # saldo iniziale solo da gennaio
        ore = Decimal(saldo_gen.ore) if saldo_gen else Decimal('0')

        # Calcola ore_godute con propagazione temporale
        if ultimo_manuale:
            # Base: valore dell'ultimo inserimento manuale
            ore_godute_base = Decimal(ultimo_manuale.ore_godute)

            # Trova tutti i permessi presi DOPO l'ultimo inserimento manuale
            # fino alla fine del mese corrente
            data_inizio_accumulo = ultimo_manuale.data_riferimento

            # Se l'inserimento manuale è nello stesso mese, calcola solo per quel mese
            # Altrimenti accumula da dopo l'inserimento fino al mese corrente
            if data_inizio_accumulo.year == self.year and data_inizio_accumulo.month == self.month:
                # Stesso mese: nessun accumulo aggiuntivo
                permessi_accumulati = Decimal('0')
            else:
                # Mesi successivi: accumula permessi dal mese dopo l'inserimento
                if data_inizio_accumulo.month == 12:
                    # Se era dicembre, inizia da gennaio dell'anno dopo
                    inizio_accumulo = date(data_inizio_accumulo.year + 1, 1, 1)
                else:
                    # Altrimenti inizia dal mese successivo
                    inizio_accumulo = date(data_inizio_accumulo.year, data_inizio_accumulo.month + 1, 1)

                permessi_accumulati = PermessiRichiesta.objects.filter(
                    employee=self.emp,
                    leave_type=tipo,
                    date__gte=inizio_accumulo,
                    date__lte=self.end_month
                ).aggregate(tot=Sum('hours'))['tot'] or Decimal('0')

            ore_godute = ore_godute_base + permessi_accumulati
        else:
            # Nessun inserimento manuale: ore_godute = 0
            ore_godute = Decimal('0')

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
            # saldo iniziale e ore godute con propagazione temporale
            init_ore, ore_godute_propagate = self.get_initial(tipo)

            # maturazioni mensili
            maturate = self.get_accrued(tipo)

            # Le ore_godute_propagate già includono:
            # - Ultimo valore manuale inserito
            # - Permessi accumulati dai mesi successivi all'inserimento manuale
            # Quindi il totale delle ore godute è già corretto
            tot_godute = ore_godute_propagate

            # saldo finale
            fine = init_ore + maturate - tot_godute

            risultati[tipo] = {
                'inizio':   init_ore,
                'maturate': maturate,
                'godute':   tot_godute,
                'fine':     fine,
            }

        return risultati