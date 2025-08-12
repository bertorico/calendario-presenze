"""
Comando per diagnosticare problemi email del sistema.
"""

from django.core.management.base import BaseCommand
from django.core.mail import EmailMultiAlternatives, send_mail
from django.conf import settings
from django.contrib.auth.models import User
from django.template.loader import render_to_string
from datetime import date, time
import logging


class Command(BaseCommand):
    help = 'Diagnostica problemi email del sistema calendario'

    def add_arguments(self, parser):
        parser.add_argument(
            '--test-smtp',
            action='store_true',
            help='Testa connessione SMTP diretta',
        )
        parser.add_argument(
            '--test-template',
            action='store_true',
            help='Testa template email',
        )
        parser.add_argument(
            '--test-service',
            action='store_true',
            help='Testa EmailService completo',
        )
        parser.add_argument(
            '--email',
            type=str,
            help='Email di destinazione per test (default: admin)',
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('🔧 DIAGNOSI EMAIL SISTEMA CALENDARIO'))
        self.stdout.write('=' * 50)
        
        # Info configurazione
        self.print_config()
        
        if options['test_smtp']:
            self.test_smtp_connection(options.get('email'))
            
        if options['test_template']:
            self.test_email_template()
            
        if options['test_service']:
            self.test_email_service(options.get('email'))

    def print_config(self):
        """Stampa configurazione email attuale."""
        import os
        
        self.stdout.write('\n📋 CONFIGURAZIONE EMAIL:')
        self.stdout.write(f'  Backend: {settings.EMAIL_BACKEND}')
        self.stdout.write(f'  Host: {settings.EMAIL_HOST}:{settings.EMAIL_PORT}')
        self.stdout.write(f'  TLS: {settings.EMAIL_USE_TLS}')
        self.stdout.write(f'  User: {settings.EMAIL_HOST_USER}')
        self.stdout.write(f'  From: {settings.DEFAULT_FROM_EMAIL}')
        self.stdout.write(f'  Password: {"***" if settings.EMAIL_HOST_PASSWORD else "❌ NON CONFIGURATA"}')
        
        # Rate limiting config
        rate_limit = int(os.getenv('EMAIL_RATE_LIMIT_SECONDS', '300'))
        if rate_limit == 0:
            self.stdout.write(f'  Rate Limiting: 🚫 DISABILITATO')
        else:
            if rate_limit < 60:
                self.stdout.write(f'  Rate Limiting: ⏱️  {rate_limit} secondi')
            else:
                minuti = rate_limit // 60
                self.stdout.write(f'  Rate Limiting: ⏱️  {minuti} minuti ({rate_limit}s)')

    def test_smtp_connection(self, test_email=None):
        """Testa connessione SMTP diretta."""
        self.stdout.write('\n🔌 TEST CONNESSIONE SMTP:')
        
        # Trova email destinazione
        if not test_email:
            admin = User.objects.filter(is_superuser=True).first()
            test_email = admin.email if admin else 'test@example.com'
        
        try:
            result = send_mail(
                subject='🔧 Test SMTP - Sistema Calendario',
                message='Questo è un test per verificare la connessione SMTP.',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[test_email],
                fail_silently=False,
            )
            
            if result == 1:
                self.stdout.write(self.style.SUCCESS(f'  ✅ SMTP send() riuscito'))
                self.stdout.write(f'  📧 Email inviata a: {test_email}')
                self.stdout.write(f'  ⚠️  Se non ricevi l\'email, il problema è nel provider SMTP')
            else:
                self.stdout.write(self.style.ERROR(f'  ❌ send() ha ritornato: {result}'))
                
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'  ❌ ERRORE SMTP: {type(e).__name__}: {e}'))

    def test_email_template(self):
        """Testa rendering template email."""
        self.stdout.write('\n📄 TEST TEMPLATE EMAIL:')
        
        try:
            html_content = render_to_string("email/mail_permesso.html", {
                'dipendente': 'Test User',
                'data': date.today(),
                'data_fine': None,
                'inizio': time(9, 0),
                'fine': time(17, 0),
                'tipo': 'Ferie',
                'note': 'Test template email',
                'giorni_lavorativi': 1,
            })
            
            self.stdout.write(self.style.SUCCESS('  ✅ Template renderizzato correttamente'))
            self.stdout.write(f'  📝 Lunghezza HTML: {len(html_content)} caratteri')
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'  ❌ ERRORE TEMPLATE: {e}'))

    def test_email_service(self, test_email=None):
        """Testa EmailService completo."""
        self.stdout.write('\n🎯 TEST EMAILSERVICE COMPLETO:')
        
        from calendario.business_logic.email_service import EmailService
        from calendario.models import PermessiRichiesta
        
        try:
            # Trova ultimo permesso per test
            permesso = PermessiRichiesta.objects.last()
            if not permesso:
                self.stdout.write(self.style.ERROR('  ❌ Nessun permesso trovato per test'))
                return
            
            user = User.objects.first()
            result = EmailService.invia_notifica_permesso(permesso, None, user)
            
            if result:
                self.stdout.write(self.style.SUCCESS('  ✅ EmailService ha ritornato True'))
                self.stdout.write(f'  📧 Test con permesso ID: {permesso.id}')
            else:
                self.stdout.write(self.style.ERROR('  ❌ EmailService ha ritornato False'))
                
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'  ❌ ERRORE EmailService: {e}'))

    def style_status(self, success, message):
        """Helper per formattare messaggi."""
        if success:
            return self.style.SUCCESS(f'✅ {message}')
        else:
            return self.style.ERROR(f'❌ {message}')