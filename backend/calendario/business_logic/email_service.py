"""
Servizio per l'invio di email con rate limiting e logging.
"""

import logging
from datetime import date
from django.core.mail import EmailMultiAlternatives
from django.contrib.auth.models import User
from django.template.loader import render_to_string
from django.core.cache import cache

from ..validators import validate_email_rate_limit
from ..models import Festivita

logger = logging.getLogger('calendario')


class EmailService:
    """Servizio per la gestione delle email."""
    
    MESI_IT = {
        1: "gennaio", 2: "febbraio", 3: "marzo", 4: "aprile", 
        5: "maggio", 6: "giugno", 7: "luglio", 8: "agosto", 
        9: "settembre", 10: "ottobre", 11: "novembre", 12: "dicembre"
    }
    
    @classmethod
    def invia_notifica_permesso(cls, permesso, data_fine=None, user=None):
        """
        Invia email di notifica per un nuovo permesso.
        Estrae la logica da PermessiAddView.invia_mail_permesso.
        """
        try:
            # Rate limiting
            if user:
                validate_email_rate_limit(user, 'permesso')
            
            # Trova l'admin
            try:
                admin = User.objects.get(username='root')
            except User.DoesNotExist:
                # Fallback: primo superuser
                admin = User.objects.filter(is_superuser=True).first()
                if not admin:
                    logger.warning("Nessun admin trovato per l'invio email")
                    return False
            
            # Formatta date
            data = permesso.date
            data_it = f"{data.day} {cls.MESI_IT[data.month]} {data.year}"
            
            # Calcola giorni lavorativi se è un range
            giorni_lavorativi = 0
            if data_fine and data_fine != permesso.date:
                giorni_lavorativi = cls._calcola_giorni_lavorativi(permesso.date, data_fine)
                data_fine_it = f"{data_fine.day} {cls.MESI_IT[data_fine.month]} {data_fine.year}"
                subject = (f"{permesso.get_leave_type_display().upper()} richiesto da "
                          f"{permesso.employee.user.get_full_name()} dal {data_it} al {data_fine_it}")
            else:
                subject = (f"{permesso.get_leave_type_display().upper()} richiesto da "
                          f"{permesso.employee.user.get_full_name()} per il {data_it}")
            
            # Rendering template HTML
            html_content = render_to_string("email/mail_permesso.html", {
                'dipendente': permesso.employee.user.get_full_name(),
                'data': permesso.date,
                'data_fine': data_fine,
                'inizio': permesso.ora_inizio,
                'fine': permesso.ora_fine,
                'tipo': permesso.get_leave_type_display(),
                'note': permesso.note,
                'giorni_lavorativi': giorni_lavorativi,
            })
            
            # Invio email
            msg = EmailMultiAlternatives(
                subject=subject,
                body=html_content,
                from_email=None,  # Usa DEFAULT_FROM_EMAIL
                to=[admin.email]
            )
            msg.attach_alternative(html_content, "text/html")
            msg.send()
            
            # Log successo
            logger.info(f"Email inviata per permesso {permesso.id} di {permesso.employee.user.username}")
            
            # Imposta rate limit
            if user:
                cache.set(f"email_rate_{user.id}_permesso", True, 300)  # 5 minuti
            
            return True
            
        except Exception as e:
            logger.error(f"Errore invio email per permesso {permesso.id}: {e}")
            return False
    
    @classmethod
    def _calcola_giorni_lavorativi(cls, data_inizio, data_fine):
        """Calcola giorni lavorativi escludendo weekend e festività."""
        from datetime import timedelta
        
        giorni_festivi = set()
        
        # Raccogli tutte le festività nell'anno
        for fest in Festivita.objects.all():
            if fest.ricorrente:
                # Festività ricorrente
                festa_data = date(data_inizio.year, fest.data.month, fest.data.day)
                giorni_festivi.add(festa_data)
            elif fest.data.year == data_inizio.year:
                # Festività specifica
                giorni_festivi.add(fest.data)
        
        # Conta giorni lavorativi
        count = 0
        current = data_inizio
        while current <= data_fine:
            # Esclude weekend (5=sab, 6=dom) e festività
            if current.weekday() < 5 and current not in giorni_festivi:
                count += 1
            current += timedelta(days=1)
        
        return count
    
    @classmethod
    def invia_promemoria_ferie(cls, employee, ore_accumulate):
        """Invia promemoria per ferie accumulate (da usare con task periodici)."""
        try:
            subject = f"Promemoria ferie accumulate - {employee.user.get_full_name()}"
            
            html_content = render_to_string("email/promemoria_ferie.html", {
                'dipendente': employee.user.get_full_name(),
                'ore_accumulate': ore_accumulate,
                'anno': date.today().year
            })
            
            msg = EmailMultiAlternatives(
                subject=subject,
                body=html_content,
                from_email=None,
                to=[employee.user.email]
            )
            msg.attach_alternative(html_content, "text/html")
            msg.send()
            
            logger.info(f"Promemoria ferie inviato a {employee.user.username}")
            return True
            
        except Exception as e:
            logger.error(f"Errore invio promemoria ferie a {employee.user.username}: {e}")
            return False