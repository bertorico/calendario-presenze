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
        - saldo.ore_godute: implementa propagazione temporale FINO AL MESE PRECEDENTE.
        """
        # Prendo saldo di gennaio (per saldo iniziale)
        saldo_gen = SaldoOre.objects.filter(
            employee=self.emp,
            tipo=tipo,
            data_riferimento=date(self.year, 1, 1)
        ).first()

        # saldo iniziale solo da gennaio
        ore = Decimal(saldo_gen.ore) if saldo_gen else Decimal('0')

        # Calcola ore_godute FINO AL MESE PRECEDENTE (esclude il mese corrente)
        # TRANNE se c'è un inserimento manuale nel mese corrente stesso

        # Prima controlla se c'è un inserimento manuale nel mese corrente
        inserimento_mese_corrente = SaldoOre.objects.filter(
            employee=self.emp,
            tipo=tipo,
            data_riferimento=self.start_of_month,
            ore_godute__gt=0
        ).first()

        if inserimento_mese_corrente:
            # C'è un inserimento manuale nel mese corrente - usalo come base
            ore_godute = Decimal(inserimento_mese_corrente.ore_godute)
        elif self.month == 1:
            # A gennaio, non c'è mese precedente - usa zero
            ore_godute = Decimal('0')
        else:
            # Per gli altri mesi, calcola fino al mese precedente
            mese_precedente = self.month - 1
            data_fine_mese_precedente = date(self.year, mese_precedente, monthrange(self.year, mese_precedente)[1])

            # Trova l'ultimo inserimento manuale PRIMA del mese corrente
            ultimo_manuale = SaldoOre.objects.filter(
                employee=self.emp,
                tipo=tipo,
                data_riferimento__lte=data_fine_mese_precedente,
                ore_godute__gt=0
            ).order_by('-data_riferimento').first()

            if ultimo_manuale:
                # Base: valore dell'ultimo inserimento manuale
                ore_godute_base = Decimal(ultimo_manuale.ore_godute)

                # Accumula permessi dal mese dopo l'inserimento fino al mese precedente
                data_inizio_accumulo = ultimo_manuale.data_riferimento

                if data_inizio_accumulo.month == 12:
                    inizio_accumulo = date(data_inizio_accumulo.year + 1, 1, 1)
                else:
                    inizio_accumulo = date(data_inizio_accumulo.year, data_inizio_accumulo.month + 1, 1)

                # Accumula solo fino al mese precedente (non include il mese corrente)
                permessi_accumulati = PermessiRichiesta.objects.filter(
                    employee=self.emp,
                    leave_type=tipo,
                    date__gte=inizio_accumulo,
                    date__lte=data_fine_mese_precedente
                ).aggregate(tot=Sum('hours'))['tot'] or Decimal('0')

                ore_godute = ore_godute_base + permessi_accumulati
            else:
                # Nessun inserimento manuale: calcola solo permessi dall'inizio anno fino al mese precedente
                inizio_anno = date(self.year, 1, 1)
                permessi_precedenti = PermessiRichiesta.objects.filter(
                    employee=self.emp,
                    leave_type=tipo,
                    date__gte=inizio_anno,
                    date__lte=data_fine_mese_precedente
                ).aggregate(tot=Sum('hours'))['tot'] or Decimal('0')
                ore_godute = permessi_precedenti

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
            # saldo iniziale e ore godute FINO al mese precedente
            init_ore, ore_godute_precedenti = self.get_initial(tipo)

            # maturazioni mensili
            maturate = self.get_accrued(tipo)

            # Controllo se c'è un inserimento manuale nel mese corrente
            inserimento_corrente = SaldoOre.objects.filter(
                employee=self.emp,
                tipo=tipo,
                data_riferimento=self.start_of_month,
                ore_godute__gt=0
            ).exists()

            if inserimento_corrente:
                # Se c'è un inserimento manuale nel mese corrente,
                # i permessi del mese NON si aggiungono (sono già "resettati")
                permessi_mese_corrente = Decimal('0')
            else:
                # Permessi del mese corrente (da aggiungere ai precedenti)
                permessi_mese_corrente = PermessiRichiesta.objects.filter(
                    employee=self.emp,
                    leave_type=tipo,
                    date__range=(self.start_of_month, self.end_month)
                ).aggregate(tot=Sum('hours'))['tot'] or Decimal('0')

            # Totale ore godute = precedenti + mese corrente
            tot_godute = ore_godute_precedenti + permessi_mese_corrente

            # saldo finale
            fine = init_ore + maturate - tot_godute

            risultati[tipo] = {
                'inizio':   init_ore,
                'maturate': maturate,
                'godute':   tot_godute,
                'fine':     fine,
                # Aggiungo info separate per debug/trasparenza
                'godute_precedenti': ore_godute_precedenti,
                'godute_mese_corrente': permessi_mese_corrente,
            }

        return risultati