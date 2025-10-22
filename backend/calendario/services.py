# calendario/services.py

from datetime import date
from calendar import monthrange
from decimal import Decimal, getcontext

from django.db.models import Sum

from .models import SaldoOre, PermessiRichiesta

from .utils import calcola_ore_maturate_mese

getcontext().prec = 10


class BalanceCalculator:
    # Cache di classe per evitare ricalcoli durante la ricorsione
    _cache = {}

    def __init__(self, employee, year, month):
        self.emp        = employee
        self.year       = year
        self.month      = month
        self.start_year = date(year, 1, 1)
        self.start_of_month = date(year, month, 1)           # nuovo!
        self.end_month  = date(year, month, monthrange(year, month)[1])

        # Chiave univoca per il caching
        self.cache_key = f"{employee.id}_{year}_{month}"

    def get_initial(self, tipo):
        """
        Calcola il saldo iniziale del mese corrente.
        - Per Gennaio: legge dal DB (saldo riportato dall'anno precedente)
        - Per altri mesi: calcola ricorsivamente il saldo finale del mese precedente
        """
        if self.month == 1:
            # Gennaio: leggi dal database
            saldo_gen = SaldoOre.objects.filter(
                employee=self.emp,
                tipo=tipo,
                data_riferimento=date(self.year, 1, 1)
            ).first()
            ore = Decimal(saldo_gen.ore) if saldo_gen else Decimal('0')
        else:
            # Altri mesi: calcola saldo finale del mese precedente
            calc_precedente = BalanceCalculator(self.emp, self.year, self.month - 1)
            risultati_precedente = calc_precedente.calculate()
            ore = risultati_precedente[tipo]['fine']

        # Le ore godute non vengono più restituite qui - verranno calcolate
        # direttamente nel metodo calculate() come permessi cumulativi dell'anno
        return ore

    def get_accrued(self, tipo):
        """
        Ore maturate cumulativamente dall'inizio dell'anno corrente fino al mese selezionato.
        Riparte da zero ogni anno a gennaio.
        """
        rate = Decimal(str(calcola_ore_maturate_mese(self.emp, tipo)))
        return rate * Decimal(self.month)

    def calculate(self):
        # Controlla cache
        if self.cache_key in BalanceCalculator._cache:
            return BalanceCalculator._cache[self.cache_key]

        risultati = {}
        for tipo in ['rol', 'exfest', 'ferie']:
            # saldo iniziale
            init_ore = self.get_initial(tipo)

            # maturazioni cumulative dall'inizio anno
            maturate = self.get_accrued(tipo)

            # Calcolo ore godute con supporto inserimenti manuali
            # 1. Cerca ultimo inserimento manuale nell'anno corrente FINO al mese corrente
            ultimo_manuale = SaldoOre.objects.filter(
                employee=self.emp,
                tipo=tipo,
                data_riferimento__year=self.year,
                data_riferimento__month__lte=self.month,  # Solo fino al mese corrente
                ore_godute__gt=0
            ).order_by('-data_riferimento').first()

            if ultimo_manuale:
                # C'è un inserimento manuale - usa quello come base
                base_godute = Decimal(ultimo_manuale.ore_godute)

                # Aggiungi i permessi DOPO la data dell'inserimento manuale fino al mese corrente
                if ultimo_manuale.data_riferimento.month >= self.month:
                    # Inserimento nel mese corrente o futuro - non aggiungere permessi
                    permessi_dopo = Decimal('0')
                else:
                    # Data di inizio: primo giorno del mese successivo all'inserimento
                    inizio_accumulo = date(ultimo_manuale.data_riferimento.year,
                                          ultimo_manuale.data_riferimento.month + 1, 1)

                    # Permessi dal mese dopo l'inserimento fino al mese corrente
                    permessi_dopo = PermessiRichiesta.objects.filter(
                        employee=self.emp,
                        leave_type=tipo,
                        date__gte=inizio_accumulo,
                        date__month__lte=self.month,
                        date__year=self.year
                    ).aggregate(tot=Sum('hours'))['tot'] or Decimal('0')

                tot_godute = base_godute + permessi_dopo
            else:
                # Nessun inserimento manuale - conta permessi dall'inizio anno
                tot_godute = PermessiRichiesta.objects.filter(
                    employee=self.emp,
                    leave_type=tipo,
                    date__year=self.year,
                    date__month__lte=self.month
                ).aggregate(tot=Sum('hours'))['tot'] or Decimal('0')

            # saldo finale
            fine = init_ore + maturate - tot_godute

            risultati[tipo] = {
                'inizio':   init_ore,
                'maturate': maturate,
                'godute':   tot_godute,
                'fine':     fine,
            }

        # Salva in cache
        BalanceCalculator._cache[self.cache_key] = risultati
        return risultati

    @classmethod
    def clear_cache(cls):
        """Pulisce la cache interna dei calcoli"""
        cls._cache = {}