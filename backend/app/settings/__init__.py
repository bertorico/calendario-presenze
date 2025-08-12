# Settings package per gestire environments diversi
import os

# Importa le configurazioni basate sull'ambiente
django_environment = os.getenv('DJANGO_ENVIRONMENT', 'development')

if django_environment == 'production':
    from .production import *
else:
    from .development import *