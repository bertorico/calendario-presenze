"""
Middleware personalizzato per l'applicazione calendario.
"""

import logging
from django.shortcuts import redirect
from django.contrib import messages
from django.http import JsonResponse
from django.core.exceptions import ValidationError

from .exceptions import CalendarioException, PermissioneNegataError


logger = logging.getLogger('calendario')


class CalendarioExceptionMiddleware:
    """Middleware per gestire le eccezioni personalizzate del calendario."""
    
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        return response

    def process_exception(self, request, exception):
        """Processa le eccezioni personalizzate."""
        
        # Log di tutte le eccezioni
        logger.error(f"Eccezione in {request.path}: {str(exception)}", exc_info=True)
        
        # Gestione eccezioni personalizzate
        if isinstance(exception, PermissioneNegataError):
            messages.error(request, f"Accesso negato: {exception.message}")
            return redirect('calendar_month')
        
        elif isinstance(exception, CalendarioException):
            # Se è una richiesta AJAX, restituisci JSON
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'error': True,
                    'message': exception.message
                }, status=400)
            
            # Altrimenti messaggio normale e redirect
            messages.error(request, exception.message)
            return redirect('calendar_month')
        
        elif isinstance(exception, ValidationError):
            if hasattr(exception, 'message_dict'):
                # Errori di validazione multipli
                error_messages = []
                for field, errors in exception.message_dict.items():
                    error_messages.extend(errors)
                message = '; '.join(error_messages)
            else:
                # Singolo errore di validazione
                message = str(exception)
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'error': True,
                    'message': message
                }, status=400)
            
            messages.error(request, f"Errore di validazione: {message}")
            return redirect(request.META.get('HTTP_REFERER', 'calendar_month'))
        
        # Se non è un'eccezione che gestiamo, lascia passare
        return None