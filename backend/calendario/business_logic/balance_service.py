"""
Servizio per il calcolo dei saldi con cache.
"""

import logging
import os
from datetime import date
from decimal import Decimal
from django.core.cache import cache

from ..models import Employee
from ..constants import DEFAULT_CACHE_TIMEOUT, STATS_CACHE_TIMEOUT, FERIE_SOGLIA_ALTA

logger = logging.getLogger('calendario')


class BalanceService:
    """Servizio per la gestione dei saldi con cache."""
    
    # Timeout cache configurabile via ENV con fallback a costante
    CACHE_TIMEOUT = int(os.getenv('CACHE_TIMEOUT_DEFAULT', DEFAULT_CACHE_TIMEOUT))
    
    @classmethod
    def get_current_balance(cls, employee, year=None, month=None):
        """
        Ottiene il saldo corrente con cache.
        """
        if not year:
            year = date.today().year
        if not month:
            month = date.today().month
        
        cache_key = f"saldi_{employee.id}_{year}_{month}"
        saldi = cache.get(cache_key)
        
        if saldi is None:
            # Calcola saldi usando il servizio esistente
            try:
                # Import diretto dal file services.py
                import importlib
                services_module = importlib.import_module('calendario.services')
                BalanceCalculator = services_module.BalanceCalculator
                bal = BalanceCalculator(employee, year, month)
                saldi = bal.calculate()
                
                # Salva in cache
                cache.set(cache_key, saldi, cls.CACHE_TIMEOUT)
                
                logger.debug(f"Calcolati saldi per {employee.user.username}: {saldi}")
                
            except Exception as e:
                logger.error(f"Errore calcolo saldi per {employee.user.username}: {e}")
                # Fallback: saldi vuoti
                saldi = {
                    'rol': {'inizio': 0, 'maturate': 0, 'godute': 0, 'fine': 0},
                    'exfest': {'inizio': 0, 'maturate': 0, 'godute': 0, 'fine': 0},
                    'ferie': {'inizio': 0, 'maturate': 0, 'godute': 0, 'fine': 0},
                    'studio': {'inizio': 0, 'maturate': 0, 'godute': 0, 'fine': 0},
                }
        
        return saldi
    
    @classmethod
    def invalidate_cache(cls, employee, year=None):
        """Invalida la cache dei saldi per un dipendente."""
        if not year:
            year = date.today().year
        
        # Invalida per tutti i mesi dell'anno
        for month in range(1, 13):
            cache_key = f"saldi_{employee.id}_{year}_{month}"
            cache.delete(cache_key)
        
        logger.debug(f"Cache saldi invalidata per {employee.user.username}")
    
    @classmethod
    def get_team_statistics(cls, year=None, month=None):
        """Ottiene statistiche di team (per admin)."""
        if not year:
            year = date.today().year
        if not month:
            month = date.today().month
        
        cache_key = f"team_stats_{year}_{month}"
        stats = cache.get(cache_key)
        
        if stats is None:
            stats = {
                'totale_dipendenti': 0,
                'ferie_totali': Decimal('0'),
                'rol_totali': Decimal('0'),
                'exfest_totali': Decimal('0'),
                'dipendenti_saldi_bassi': []
            }
            
            try:
                employees = Employee.objects.select_related('user').all()
                stats['totale_dipendenti'] = employees.count()
                
                for emp in employees:
                    saldi = cls.get_current_balance(emp, year, month)
                    
                    # Accumula totali
                    stats['ferie_totali'] += saldi.get('ferie', {}).get('fine', 0)
                    stats['rol_totali'] += saldi.get('rol', {}).get('fine', 0)
                    stats['exfest_totali'] += saldi.get('exfest', {}).get('fine', 0)
                    
                    # Identifica dipendenti con saldi bassi
                    ferie_saldo = saldi.get('ferie', {}).get('fine', 0)
                    soglia_alta = int(os.getenv('FERIE_SOGLIA_ALTA', FERIE_SOGLIA_ALTA))
                    if ferie_saldo > soglia_alta:  # Soglia configurabile per ferie accumulate
                        stats['dipendenti_saldi_bassi'].append({
                            'nome': emp.user.get_full_name(),
                            'ferie': ferie_saldo
                        })
                
                # Salva in cache (timeout configurabile)
                stats_timeout = int(os.getenv('CACHE_TIMEOUT_STATS', STATS_CACHE_TIMEOUT))
                cache.set(cache_key, stats, stats_timeout)
                
            except Exception as e:
                logger.error(f"Errore calcolo statistiche team: {e}")
        
        return stats