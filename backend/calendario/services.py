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
    Calcolatore saldi ore dipendenti con logica semplificata e chiara.

    LOGICA COLONNE:
    ===============
    1. ANNO PR (Inizio):
       - Valore FISSO per tutto l'anno
       - Proviene dal saldo di gennaio (campo 'ore' in SaldoOre)
       - Rimane identico da gennaio a dicembre

    2. MATURATE:
       - Ore cumulative dall'inizio anno: rate_mensile × numero_mese
       - Gen: 14.42×1, Feb: 14.42×2, Mar: 14.42×3, ..., Dic: 14.42×12
       - Riparte da zero ogni anno

    3. GODUTE:
       - Opzione A: Se esiste inserimento manuale → valore_manuale + permessi_dopo
       - Opzione B: Se NO inserimento manuale → somma_tutti_permessi_anno
       - Riparte da zero ogni anno
       - Inserimenti manuali validi solo nell'anno corrente

    4. FINE:
       - Formula: Anno Pr + Maturate - Godute

    ESEMPIO PRATICO:
    ================
    Gennaio: AnnoPr=37.89, Maturate=14.42, Godute=0, Fine=52.31
    Febbraio: AnnoPr=37.89 (STESSO!), Maturate=28.83, Godute=0, Fine=66.72
    Marzo: AnnoPr=37.89 (STESSO!), Maturate=43.25, Godute=50(manuale), Fine=31.14
    """

    def __init__(self, employee, year, month):
        self.emp = employee
        self.year = year
        self.month = month

    def get_anno_precedente(self, tipo):
        """
        Ritorna il saldo di gennaio - VALORE FISSO PER TUTTO L'ANNO.
        Questo è il saldo riportato dall'anno precedente o inserito manualmente.
        """
        saldo_gennaio = SaldoOre.objects.filter(
            employee=self.emp,
            tipo=tipo,
            data_riferimento=date(self.year, 1, 1)
        ).first()

        return Decimal(saldo_gennaio.ore) if saldo_gennaio else Decimal('0')

    def get_maturate(self, tipo):
        """
        Ore maturate cumulative dall'inizio anno.

        IMPORTANTE: Calcola il rate mese per mese per gestire correttamente
        i cambi di anzianità durante l'anno (es. passaggio da 3 a 4 anni).

        Esempio: Se a gennaio il dipendente matura 2.33h/mese e a febbraio
        passa a 4.67h/mese, il totale a febbraio sarà 2.33 + 4.67 = 7.00h,
        non 4.67 × 2 = 9.33h.

        Riparte da zero ogni gennaio.
        """
        totale_maturate = Decimal('0')

        # Itera da gennaio al mese corrente
        for mese in range(1, self.month + 1):
            rate_mese_specifico = Decimal(str(calcola_ore_maturate_mese(
                self.emp, tipo, self.year, mese
            )))
            totale_maturate += rate_mese_specifico

        return totale_maturate

    def get_godute(self, tipo):
        """
        Ore godute cumulative nell'anno corrente.

        LOGICA PRIORITARIA:
        1. Cerca ultimo inserimento manuale (ore_godute > 0) fino al mese corrente
        2. Se trovato: valore_manuale + permessi_successivi_al_mese_inserimento
        3. Se non trovato: somma_tutti_permessi_dall_inizio_anno

        IMPORTANTE:
        - Ogni anno riparte da zero
        - Inserimenti manuali hanno precedenza sui permessi
        - Se visualizzi il mese dell'inserimento, vedi solo il valore manuale
        - Se visualizzi mesi dopo, vedi manuale + permessi accumulati dopo
        """
        # Cerca ultimo inserimento manuale nell'anno FINO al mese corrente
        inserimento_manuale = SaldoOre.objects.filter(
            employee=self.emp,
            tipo=tipo,
            data_riferimento__year=self.year,
            data_riferimento__month__lte=self.month,
            ore_godute__gt=0
        ).order_by('-data_riferimento').first()

        if inserimento_manuale:
            # CASO CON INSERIMENTO MANUALE
            base_manuale = Decimal(inserimento_manuale.ore_godute)
            mese_inserimento = inserimento_manuale.data_riferimento.month

            # Se stiamo visualizzando il mese dell'inserimento stesso
            if self.month == mese_inserimento:
                return base_manuale

            # Se stiamo visualizzando un mese DOPO l'inserimento
            if self.month > mese_inserimento:
                # Aggiungi permessi dal mese successivo all'inserimento
                inizio_permessi = date(self.year, mese_inserimento + 1, 1)

                permessi_dopo = PermessiRichiesta.objects.filter(
                    employee=self.emp,
                    leave_type=tipo,
                    date__gte=inizio_permessi,
                    date__year=self.year,
                    date__month__lte=self.month
                ).aggregate(tot=Sum('hours'))['tot'] or Decimal('0')

                return base_manuale + permessi_dopo

            # Se stiamo visualizzando un mese PRIMA dell'inserimento
            # (non dovrebbe succedere con il filtro month__lte, ma per sicurezza)
            # Conta solo i permessi fino al mese corrente
            permessi_fino_a_ora = PermessiRichiesta.objects.filter(
                employee=self.emp,
                leave_type=tipo,
                date__year=self.year,
                date__month__lte=self.month
            ).aggregate(tot=Sum('hours'))['tot'] or Decimal('0')

            return permessi_fino_a_ora

        else:
            # CASO SENZA INSERIMENTO MANUALE
            # Somma tutti i permessi dall'inizio anno fino al mese corrente
            permessi_totali = PermessiRichiesta.objects.filter(
                employee=self.emp,
                leave_type=tipo,
                date__year=self.year,
                date__month__lte=self.month
            ).aggregate(tot=Sum('hours'))['tot'] or Decimal('0')

            return permessi_totali

    def calculate(self):
        """
        Calcola i saldi per tutti i tipi (rol, exfest, ferie).

        Ritorna dizionario:
        {
            'ferie': {
                'inizio': Decimal,    # Anno Pr (fisso)
                'maturate': Decimal,  # Cumulative anno
                'godute': Decimal,    # Manuale o permessi
                'fine': Decimal       # inizio + maturate - godute
            },
            ...
        }
        """
        risultati = {}

        for tipo in ['rol', 'exfest', 'ferie', 'studio']:
            # 1. Anno Precedente (FISSO per tutto l'anno)
            anno_pr = self.get_anno_precedente(tipo)

            # 2. Maturate (cumulative da gennaio)
            maturate = self.get_maturate(tipo)

            # 3. Godute (manuale + permessi O solo permessi)
            godute = self.get_godute(tipo)

            # 4. Saldo Finale
            fine = anno_pr + maturate - godute

            risultati[tipo] = {
                'inizio': anno_pr,
                'maturate': maturate,
                'godute': godute,
                'fine': fine,
            }

        return risultati
