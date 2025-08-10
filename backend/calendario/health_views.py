"""
Health check views per monitoraggio Docker e orchestrazione.
"""

import logging
from datetime import datetime
from django.http import JsonResponse
from django.core.cache import cache
from django.db import connection
from django.conf import settings

logger = logging.getLogger('calendario')


def health_check(request):
    """
    Endpoint di health check per container Docker.
    Verifica database, cache Redis e stato generale dell'applicazione.
    """
    health_status = {
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0',
        'checks': {}
    }
    
    overall_healthy = True
    
    # Test Database
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        health_status['checks']['database'] = {
            'status': 'healthy',
            'message': 'Database connection OK'
        }
    except Exception as e:
        logger.error(f"Health check database error: {e}")
        health_status['checks']['database'] = {
            'status': 'unhealthy',
            'message': f'Database error: {str(e)}'
        }
        overall_healthy = False
    
    # Test Redis Cache (se configurato)
    if hasattr(settings, 'CACHES') and 'redis' in str(settings.CACHES.get('default', {}).get('BACKEND', '')).lower():
        try:
            cache_key = f'health_check_{datetime.now().timestamp()}'
            cache.set(cache_key, 'test', 10)
            result = cache.get(cache_key)
            cache.delete(cache_key)
            
            if result == 'test':
                health_status['checks']['cache'] = {
                    'status': 'healthy',
                    'message': 'Redis cache OK'
                }
            else:
                health_status['checks']['cache'] = {
                    'status': 'unhealthy',
                    'message': 'Redis cache not responding correctly'
                }
                overall_healthy = False
                
        except Exception as e:
            logger.error(f"Health check cache error: {e}")
            health_status['checks']['cache'] = {
                'status': 'unhealthy',
                'message': f'Cache error: {str(e)}'
            }
            overall_healthy = False
    else:
        health_status['checks']['cache'] = {
            'status': 'skipped',
            'message': 'Redis cache not configured'
        }
    
    # Test applicazione generale
    try:
        from .models import Employee
        employee_count = Employee.objects.count()
        health_status['checks']['application'] = {
            'status': 'healthy',
            'message': f'Application OK - {employee_count} employees'
        }
    except Exception as e:
        logger.error(f"Health check application error: {e}")
        health_status['checks']['application'] = {
            'status': 'unhealthy',
            'message': f'Application error: {str(e)}'
        }
        overall_healthy = False
    
    # Status finale
    if not overall_healthy:
        health_status['status'] = 'unhealthy'
        return JsonResponse(health_status, status=503)
    
    return JsonResponse(health_status, status=200)


def readiness_check(request):
    """
    Endpoint di readiness check per Kubernetes e orchestrazione.
    Verifica che l'applicazione sia pronta per ricevere traffico.
    """
    try:
        # Verifica che le migrazioni siano applicate
        from django.core.management import execute_from_command_line
        from io import StringIO
        import sys
        
        # Cattura output del comando
        old_stdout = sys.stdout
        sys.stdout = captured_output = StringIO()
        
        try:
            # Controlla migrazioni non applicate
            execute_from_command_line(['manage.py', 'showmigrations', '--plan'])
            output = captured_output.getvalue()
            
            if '[ ]' in output:  # Migrazioni non applicate
                return JsonResponse({
                    'status': 'not_ready',
                    'message': 'Pending migrations found'
                }, status=503)
                
        finally:
            sys.stdout = old_stdout
        
        return JsonResponse({
            'status': 'ready',
            'message': 'Application ready to receive traffic'
        }, status=200)
        
    except Exception as e:
        logger.error(f"Readiness check error: {e}")
        return JsonResponse({
            'status': 'not_ready',
            'message': f'Readiness check failed: {str(e)}'
        }, status=503)


def liveness_check(request):
    """
    Endpoint di liveness check per Kubernetes.
    Verifica che l'applicazione sia ancora viva e funzionante.
    """
    try:
        # Test molto semplice - solo che Django risponda
        return JsonResponse({
            'status': 'alive',
            'timestamp': datetime.now().isoformat()
        }, status=200)
        
    except Exception as e:
        logger.error(f"Liveness check error: {e}")
        return JsonResponse({
            'status': 'dead',
            'message': f'Liveness check failed: {str(e)}'
        }, status=503)