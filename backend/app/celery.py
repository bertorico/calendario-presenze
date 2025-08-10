"""
Configurazione Celery per task asincroni.
"""

import os
from celery import Celery

# Imposta il modulo delle settings di Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app.settings')

app = Celery('calendario')

# Usa le settings di Django per configurare Celery
app.config_from_object('django.conf:settings', namespace='CELERY')

# Auto-discover dei task dalle app Django
app.autodiscover_tasks()


@app.task(bind=True)
def debug_task(self):
    """Task di debug per verificare che Celery funzioni."""
    print(f'Request: {self.request!r}')


# Configurazione dei task periodici
from celery.schedules import crontab

app.conf.beat_schedule = {
    # Promemoria ferie ogni lunedì alle 9:00
    'promemoria-ferie-settimanale': {
        'task': 'calendario.tasks.invia_promemoria_ferie_accumulate',
        'schedule': crontab(hour=9, minute=0, day_of_week=1),  # Lunedì 9:00
    },
    # Pulizia cache ogni notte alle 2:00
    'pulizia-cache-notturna': {
        'task': 'calendario.tasks.pulisci_cache_vecchia',
        'schedule': crontab(hour=2, minute=0),  # Ogni giorno alle 2:00
    },
    # Backup settimanale ogni domenica alle 3:00
    'backup-settimanale': {
        'task': 'calendario.tasks.backup_dati_importante',
        'schedule': crontab(hour=3, minute=0, day_of_week=0),  # Domenica 3:00
    },
}

app.conf.timezone = 'Europe/Rome'