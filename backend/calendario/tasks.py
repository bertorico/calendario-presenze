"""
Task Celery per operazioni in background.
"""

import os
from datetime import date
from decimal import Decimal
import logging

from celery import shared_task
from django.contrib.auth.models import User

from .models import Employee
from .business_logic.balance_service import BalanceService
from .business_logic.email_service import EmailService

logger = logging.getLogger('calendario')


@shared_task(bind=True, max_retries=3, time_limit=300, soft_time_limit=250)
def invia_promemoria_ferie_accumulate(self):
    """
    Task giornaliero per inviare promemoria delle ferie accumulate.
    Esegui con: celery -A app beat -l info
    """
    try:
        count_sent = 0
        today = date.today()
        
        # Soglia: più di 100 ore di ferie accumulate
        SOGLIA_ORE = Decimal('100.0')
        
        employees = Employee.objects.select_related('user').all()
        
        for emp in employees:
            if not emp.user.email:
                continue
                
            try:
                saldi = BalanceService.get_current_balance(emp)
                ore_ferie = saldi.get('ferie', {}).get('fine', Decimal('0'))
                
                if ore_ferie >= SOGLIA_ORE:
                    success = EmailService.invia_promemoria_ferie(emp, ore_ferie)
                    if success:
                        count_sent += 1
                        logger.info(f"Promemoria inviato a {emp.user.username} ({ore_ferie}h)")
                    
            except Exception as e:
                logger.error(f"Errore promemoria per {emp.user.username}: {e}")
                continue
        
        logger.info(f"Task promemoria completato: {count_sent} email inviate")
        return f"Inviati {count_sent} promemoria"
        
    except Exception as e:
        logger.error(f"Errore generale nel task promemoria: {e}")
        raise


@shared_task(time_limit=120, soft_time_limit=100)
def pulisci_cache_vecchia():
    """
    Task per pulire la cache vecchia e ottimizzare le performance.
    """
    try:
        from django.core.cache import cache
        
        # Questa operazione dipende dal backend di cache
        if hasattr(cache, 'delete_pattern'):
            # Redis backend
            deleted = cache.delete_pattern('saldi_*')
            logger.info(f"Puliti {deleted} elementi dalla cache saldi")
        else:
            # LocMem backend - pulisce tutta la cache
            cache.clear()
            logger.info("Cache completamente pulita")
            
        return "Cache pulita con successo"
        
    except Exception as e:
        logger.error(f"Errore pulizia cache: {e}")
        raise


@shared_task(time_limit=600, soft_time_limit=550)
def ricalcola_saldi_tutti_dipendenti():
    """
    Task per ricalcolare tutti i saldi (utile dopo modifiche massive).
    """
    try:
        count = 0
        today = date.today()
        
        employees = Employee.objects.all()
        
        for emp in employees:
            try:
                # Invalida cache
                BalanceService.invalidate_cache(emp, today.year)
                
                # Forza ricalcolo
                saldi = BalanceService.get_current_balance(emp, today.year, today.month)
                
                count += 1
                logger.debug(f"Saldi ricalcolati per {emp.user.username}")
                
            except Exception as e:
                logger.error(f"Errore ricalcolo per {emp.user.username}: {e}")
                continue
        
        logger.info(f"Ricalcolo saldi completato per {count} dipendenti")
        return f"Ricalcolati saldi per {count} dipendenti"
        
    except Exception as e:
        logger.error(f"Errore generale nel ricalcolo saldi: {e}")
        raise


@shared_task(time_limit=300, soft_time_limit=250)
def backup_dati_importante():
    """
    Task per backup periodico dei dati importanti.
    """
    try:
        from django.core.management import call_command
        from io import StringIO
        import os
        
        # Backup del database
        backup_dir = os.getenv('BACKUP_DIR', '/app/backups')
        os.makedirs(backup_dir, exist_ok=True)
        backup_file = os.path.join(backup_dir, f"calendario_backup_{date.today().strftime('%Y%m%d')}.json")
        
        out = StringIO()
        call_command('dumpdata', 'calendario', format='json', stdout=out)
        
        with open(backup_file, 'w', encoding='utf-8') as f:
            f.write(out.getvalue())
        
        file_size = os.path.getsize(backup_file) / 1024  # KB
        
        logger.info(f"Backup creato: {backup_file} ({file_size:.1f} KB)")
        return f"Backup completato: {file_size:.1f} KB"
        
    except Exception as e:
        logger.error(f"Errore durante backup: {e}")
        raise