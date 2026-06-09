"""
Servizio per la gestione dei permessi.
Contiene la logica business estratta dalle views.
"""

import logging
from datetime import date, timedelta
from django.db import transaction
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from ..models import PermessiRichiesta, Employee, Festivita
from ..exceptions import (
    PermessoSovrappostoError,
    PermessoDiversoTipoError,
    CalendarioException
)
from ..utils import load_festivita, is_giorno_lavorativo
from .email_service import EmailService

logger = logging.getLogger('calendario')


class PermessiService:
    """Servizio per la gestione dei permessi."""
    
    @staticmethod
    def daterange(start_date, end_date):
        """Generatore per range di date."""
        for n in range((end_date - start_date).days + 1):
            yield start_date + timedelta(n)
    
    @classmethod
    def verifica_sovrapposizione(cls, employee, data, ora_inizio, ora_fine, exclude_id=None, leave_type=None):
        """
        Verifica se esiste già un permesso sovrapposto o duplicato.

        Raises:
            PermessoDuplicatoTipoError: Se esiste già un permesso dello stesso tipo nello stesso giorno
            PermessoSovrappostoError: Se esiste un permesso con orari sovrapposti
            ValidationError: Se esiste un permesso con orari identici (duplicato)
        """
        # Controllo tipo diverso nello stesso giorno.
        # Il tipo '104' può coesistere con qualsiasi altro tipo.
        if leave_type and leave_type != '104':
            qs = PermessiRichiesta.objects.filter(
                employee=employee, date=data
            ).exclude(leave_type=leave_type).exclude(leave_type='104')
            if exclude_id:
                qs = qs.exclude(id=exclude_id)
            if qs.exists():
                existing = qs.first()
                from ..constants import LEAVE_TYPES
                tipo_esistente_display = dict(LEAVE_TYPES).get(existing.leave_type, existing.leave_type)
                raise PermessoDiversoTipoError(data, tipo_esistente_display)

        permessi_esistenti = PermessiRichiesta.objects.filter(
            employee=employee,
            date=data
        )

        if exclude_id:
            permessi_esistenti = permessi_esistenti.exclude(id=exclude_id)

        for permesso in permessi_esistenti:
            # Controllo duplicato esatto (stesso orario)
            if permesso.ora_inizio == ora_inizio and permesso.ora_fine == ora_fine:
                logger.warning(
                    f"Tentativo inserimento permesso duplicato via Service: {employee} - "
                    f"{data} - {ora_inizio}-{ora_fine}"
                )
                raise ValidationError(
                    f"Esiste già un permesso per {employee} il giorno {data.strftime('%d/%m/%Y')} "
                    f"con orario {ora_inizio.strftime('%H:%M')}-{ora_fine.strftime('%H:%M')}. "
                    "Se vuoi modificarlo, elimina quello esistente."
                )

            # Controllo sovrapposizione oraria (orari diversi ma sovrapposti)
            if not (ora_fine <= permesso.ora_inizio or ora_inizio >= permesso.ora_fine):
                raise PermessoSovrappostoError(
                    data,
                    f"{permesso.ora_inizio}-{permesso.ora_fine}"
                )
    
    @classmethod
    def verifica_saldo_disponibile(cls, employee, leave_type, ore_richieste):
        """
        Verifica se il saldo è sufficiente per il permesso.
        NOTA: Questo metodo non viene più utilizzato - permettiamo saldi negativi.
        """
        # Metodo disabilitato - permettiamo sempre saldi negativi
        pass
        # if leave_type in ['ferie', 'rol', 'exfest']:
        #     from .balance_service import BalanceService
        #     saldi = BalanceService.get_current_balance(employee)
        #     saldo_disponibile = saldi.get(leave_type, {}).get('fine', 0)
        #     
        #     if saldo_disponibile < ore_richieste:
        #         raise SaldoInsufficienteError(
        #             leave_type, saldo_disponibile, ore_richieste
        #         )
    
    @classmethod
    @transaction.atomic
    def crea_permesso_range(cls, employee, data_inizio, data_fine, ora_inizio, 
                           ora_fine, leave_type, note="", user=None):
        """
        Crea permessi per un range di date.
        Estrae la logica da PermessiAddView.form_valid.
        """
        permessi_creati = []

        # Carica festività una sola volta per evitare N+1 query
        festivita_cache = load_festivita()

        try:
            for giorno in cls.daterange(data_inizio, data_fine):
                # Salta weekend e festività per alcuni tipi di permesso
                if leave_type in ['ferie', 'rol', 'exfest', '104', 'studio'] and not is_giorno_lavorativo(giorno, festivita_cache):
                    continue
                
                # Verifica sovrapposizioni e tipo duplicato
                cls.verifica_sovrapposizione(employee, giorno, ora_inizio, ora_fine, leave_type=leave_type)
                
                # Crea il permesso
                permesso = PermessiRichiesta.objects.create(
                    employee=employee,
                    date=giorno,
                    ora_inizio=ora_inizio,
                    ora_fine=ora_fine,
                    leave_type=leave_type,
                    note=note
                )
                
                permessi_creati.append(permesso)
                logger.info(f"Creato permesso {leave_type} per {employee.user.username} il {giorno}")
            
            # Invia email di notifica
            if permessi_creati and user:
                email_sent = EmailService.invia_notifica_permesso(permessi_creati[0], data_fine, user)
                if email_sent:
                    logger.info(f"Email di notifica inviata per permessi di {employee.user.username}")
                else:
                    logger.warning(f"Email di notifica NON inviata per permessi di {employee.user.username}")
            
            return permessi_creati
            
        except CalendarioException:
            raise
        except Exception as e:
            # In caso di errore, rollback automatico grazie a @transaction.atomic
            logger.error(f"Errore nella creazione permessi: {e}")
            raise CalendarioException(f"Errore nella creazione dei permessi: {str(e)}")