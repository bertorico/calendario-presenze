import logging
from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.functional import cached_property
from datetime import datetime, date, timedelta
from decimal import Decimal

from .constants import (
    LEAVE_TYPES, BALANCE_TYPES, SMART_WORKING_CHOICES, GIORNI_SETTIMANA,
    PAUSA_PRANZO_INIZIO, PAUSA_PRANZO_FINE, ORARIO_STANDARD,
    MIN_PART_TIME, MAX_PART_TIME, DEFAULT_PART_TIME, ORIGINE_SALDO_CHOICES,
    PERMESSO_STUDIO_ORE_ANNUE_DEFAULT, PERMESSO_STUDIO_ANNI_DEFAULT,
    MONTHS_IT
)
from .validators import validate_orario_lavoro, validate_data_permesso


class Employee(models.Model):
    user                  = models.OneToOneField(User, on_delete=models.CASCADE)
    data_assunzione       = models.DateField(null=True, blank=True)
    note_dipendente       = models.CharField(max_length=50, default="null", blank=True)
    dipendente_cons       = models.BooleanField(default=False)
    # Campo part-time ottimizzato (0-100%)
    percentuale_part_time = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=DEFAULT_PART_TIME,
        validators=[
            MinValueValidator(MIN_PART_TIME), 
            MaxValueValidator(MAX_PART_TIME)
        ],
        help_text="Percentuale di contratto (es. 50.00 per 50%)"
    )

    # Orari di lavoro standard configurabili
    orario_inizio_mattina = models.TimeField(default=ORARIO_STANDARD['mattina_inizio'])
    orario_fine_mattina   = models.TimeField(default=ORARIO_STANDARD['mattina_fine'])
    orario_inizio_pom     = models.TimeField(default=ORARIO_STANDARD['pomeriggio_inizio'])
    orario_fine_pom       = models.TimeField(default=ORARIO_STANDARD['pomeriggio_fine'])

    # Permesso studio
    permesso_studio_attivo = models.BooleanField(default=False)
    permesso_studio_ore_annue = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=PERMESSO_STUDIO_ORE_ANNUE_DEFAULT,
    )
    permesso_studio_anni = models.IntegerField(
        default=PERMESSO_STUDIO_ANNI_DEFAULT,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
    )
    permesso_studio_data_inizio = models.DateField(null=True, blank=True)

    def __str__(self):
        return f"{self.user.get_full_name()}"

    @cached_property
    def ore_giornaliere(self):
        """Calcola ore giornaliere teoriche per il dipendente (cached)."""
        # Usa una data fissa per il calcolo (non cambia mai)
        reference_date = date(2025, 1, 1)
        delta_mattina = (
            datetime.combine(reference_date, self.orario_fine_mattina) - 
            datetime.combine(reference_date, self.orario_inizio_mattina)
        )
        delta_pom = (
            datetime.combine(reference_date, self.orario_fine_pom) - 
            datetime.combine(reference_date, self.orario_inizio_pom)
        )
        return (delta_mattina + delta_pom).total_seconds() / 3600
    
    def ore_giornaliere_effettive(self):
        """Ore giornaliere considerando part-time."""
        return self.ore_giornaliere * (self.percentuale_part_time / 100)
    
    class Meta:
        ordering = ['user__first_name', 'user__last_name']



class PermessiRichiesta(models.Model):
    employee   = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='permessi')
    date       = models.DateField()
    ora_inizio = models.TimeField()
    ora_fine   = models.TimeField()
    hours      = models.DecimalField(max_digits=8, decimal_places=5, editable=False)
    leave_type = models.CharField(max_length=13, choices=LEAVE_TYPES)
    note       = models.TextField(blank=True)

    class Meta:
        ordering = ['-date']

    def clean(self):
        """Validazione personalizzata del modello."""
        super().clean()

        # Valida orari
        if self.ora_inizio and self.ora_fine:
            validate_orario_lavoro(self.ora_inizio, self.ora_fine)

        # Valida data
        if self.date:
            validate_data_permesso(self.date)

        # Prevenzione duplicati: verifica se esiste già un permesso identico
        # NOTA: Usa try-except per gestire il caso in cui employee non è ancora assegnato
        # (quando il form non include il campo employee per dipendenti normali)
        try:
            employee = self.employee
        except Employee.DoesNotExist:
            # Employee non ancora assegnato - sarà assegnato in form_valid()
            # La validazione duplicati verrà fatta in PermessiService.verifica_sovrapposizione
            employee = None

        if employee and self.date and self.ora_inizio and self.ora_fine:
            # Query per cercare permessi duplicati (stesso dipendente, data, orari)
            duplicati = PermessiRichiesta.objects.filter(
                employee=employee,
                date=self.date,
                ora_inizio=self.ora_inizio,
                ora_fine=self.ora_fine
            )

            # Se stiamo modificando un permesso esistente, escludi il corrente
            if self.pk:
                duplicati = duplicati.exclude(pk=self.pk)

            # Se esiste un duplicato, solleva errore
            if duplicati.exists():
                logger = logging.getLogger(__name__)
                logger.warning(
                    f"Tentativo inserimento permesso duplicato: {employee} - "
                    f"{self.date} - {self.ora_inizio}-{self.ora_fine}"
                )
                raise ValidationError(
                    f"Esiste già un permesso per {employee} il giorno {self.date.strftime('%d/%m/%Y')} "
                    f"con orario {self.ora_inizio.strftime('%H:%M')}-{self.ora_fine.strftime('%H:%M')}. "
                    "Se vuoi modificarlo, elimina quello esistente."
                )

        # Verifica tipo diverso nello stesso giorno.
        # Il tipo '104' può coesistere con qualsiasi altro tipo.
        if employee and self.date and self.leave_type and self.leave_type != '104':
            tipo_diverso = PermessiRichiesta.objects.filter(
                employee=employee,
                date=self.date
            ).exclude(leave_type=self.leave_type).exclude(leave_type='104')
            if self.pk:
                tipo_diverso = tipo_diverso.exclude(pk=self.pk)
            if tipo_diverso.exists():
                existing = tipo_diverso.first()
                raise ValidationError(
                    f"Il giorno {self.date.strftime('%d/%m')} hai già un permesso di tipo "
                    f"'{existing.get_leave_type_display()}'. "
                    "\n Non è possibile inserire due tipi di permesso diversi nello stesso giorno."
                )
    
    @staticmethod
    def _get_pausa_pranzo_orari(employee):
        """
        Estrae gli orari di pausa pranzo per un dipendente con validazione robusta.

        Args:
            employee: Istanza Employee o None

        Returns:
            tuple: (pausa_inizio_time, pausa_fine_time)
        """
        if not employee:
            return PAUSA_PRANZO_INIZIO, PAUSA_PRANZO_FINE

        orario_fine_mattina = employee.orario_fine_mattina
        orario_inizio_pom = employee.orario_inizio_pom

        # Validazione integrità dati con logging
        if not orario_fine_mattina or not orario_inizio_pom:
            logger = logging.getLogger(__name__)
            logger.warning(
                f"Orari pausa mancanti per dipendente {employee.id}: "
                f"fine_mattina={orario_fine_mattina}, inizio_pom={orario_inizio_pom}. "
                "Uso pausa standard."
            )
            return PAUSA_PRANZO_INIZIO, PAUSA_PRANZO_FINE

        # Validazione logica orari
        if orario_fine_mattina > orario_inizio_pom:
            logger = logging.getLogger(__name__)
            logger.error(
                f"Orari pausa inconsistenti per dipendente {employee.id}: "
                f"fine_mattina ({orario_fine_mattina}) > inizio_pom ({orario_inizio_pom}). "
                "Uso pausa standard."
            )
            return PAUSA_PRANZO_INIZIO, PAUSA_PRANZO_FINE

        return orario_fine_mattina, orario_inizio_pom

    @staticmethod
    def calcola_ore_effettive(data, ora_inizio, ora_fine, employee=None):
        """
        Calcola ore effettive escludendo la pausa pranzo personalizzata del dipendente.

        Args:
            data: Data del permesso (date)
            ora_inizio: Orario inizio permesso (time)
            ora_fine: Orario fine permesso (time)
            employee: Dipendente per orari personalizzati (Employee o None)

        Returns:
            float: Ore effettive arrotondate a 5 decimali

        Raises:
            ValueError: Se ora_inizio >= ora_fine
            TypeError: Se data non è un oggetto date
        """
        # Validazione input anticipata
        if not isinstance(data, date):
            raise TypeError("Il parametro 'data' deve essere un oggetto date")

        if ora_inizio >= ora_fine:
            raise ValueError("L'ora di inizio deve essere precedente all'ora di fine")

        start = datetime.combine(data, ora_inizio)
        end = datetime.combine(data, ora_fine)

        # Ottieni orari pausa con validazione robusta
        pausa_inizio_time, pausa_fine_time = PermessiRichiesta._get_pausa_pranzo_orari(employee)

        pausa_inizio = datetime.combine(data, pausa_inizio_time)
        pausa_fine = datetime.combine(data, pausa_fine_time)

        # Durata totale
        durata = end - start

        # Rimuovi pausa se c'è sovrapposizione temporale
        if start < pausa_fine and end > pausa_inizio:
            overlap_inizio = max(start, pausa_inizio)
            overlap_fine = min(end, pausa_fine)
            durata -= (overlap_fine - overlap_inizio)

        return round(durata.total_seconds() / 3600, 5)
    
    def save(self, *args, **kwargs):
        # Validazione completa
        self.full_clean()
        
        # Calcolo ore ottimizzato con orari personalizzati dipendente
        self.hours = self.calcola_ore_effettive(self.date, self.ora_inizio, self.ora_fine, self.employee)
        
        super().save(*args, **kwargs)




class SmartWorkingSchedule(models.Model):
    employee = models.OneToOneField(Employee, on_delete=models.CASCADE, related_name='smartworking_schedule')

    lunedì    = models.CharField(max_length=15, choices=SMART_WORKING_CHOICES, default="none")
    martedì   = models.CharField(max_length=15, choices=SMART_WORKING_CHOICES, default="none")
    mercoledì = models.CharField(max_length=15, choices=SMART_WORKING_CHOICES, default="none")
    giovedì   = models.CharField(max_length=15, choices=SMART_WORKING_CHOICES, default="none")
    venerdì   = models.CharField(max_length=15, choices=SMART_WORKING_CHOICES, default="none")

    # Mapping ottimizzato per performance
    _GIORNI_MAP = {
        0: 'lunedì', 1: 'martedì', 2: 'mercoledì', 3: 'giovedì', 4: 'venerdì'
    }
    
    def __str__(self):
        attivi = []
        giorni_nome = ["Lun", "Mar", "Mer", "Gio", "Ven"]
        giorni_value = [self.lunedì, self.martedì, self.mercoledì, self.giovedì, self.venerdì]
        
        for nome, valore in zip(giorni_nome, giorni_value):
            if valore != "none":
                attivi.append(f"{nome} ({valore})")
        
        return f"{self.employee} – {', '.join(attivi) if attivi else 'Nessun SW'}"

    def turno_giorno(self, giorno):
        """Ottimizzato: usa getattr invece di lista hardcoded."""
        weekday = giorno.weekday()
        if weekday > 4:  # Weekend
            return "none"
        
        campo_giorno = self._GIORNI_MAP[weekday]
        return getattr(self, campo_giorno, "none")




class SmartWorkingChange(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='smartworking_changes')
    date = models.DateField()
    smartworking = models.CharField(max_length=15, choices=SMART_WORKING_CHOICES, default="none")

    class Meta:
        unique_together = ('employee', 'date')

    def __str__(self):
        return f"{self.employee} – {self.get_smartworking_display()} il {self.date}"




class Festivita(models.Model):
    nome = models.CharField(max_length=100)
    data = models.DateField()
    ricorrente = models.BooleanField(default=True, help_text="Ripeti ogni anno (es. Natale)")

    class Meta:
        verbose_name_plural = "Festività"
        ordering = ['data']

    def __str__(self):
        if self.ricorrente:
            return f"{self.nome} – {self.data.strftime('%d/%m')} (ricorrente)"
        return f"{self.nome} – {self.data.strftime('%d/%m/%Y')}"





class SaldoOre(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='saldi')
    data_riferimento = models.DateField()
    tipo = models.CharField(max_length=10, choices=BALANCE_TYPES)

    # Ottimizzato: 2 decimali sono sufficienti per le ore
    ore = models.DecimalField(max_digits=10, decimal_places=5)
    ore_godute = models.DecimalField(
        max_digits=10,
        decimal_places=5,
        default=0,
        verbose_name="Ore godute manuali"
    )

    origine = models.CharField(
        max_length=20,
        choices=ORIGINE_SALDO_CHOICES,
        default='manuale'
    )


    class Meta:
        unique_together = ('employee', 'data_riferimento', 'tipo')
        ordering = ['employee', 'tipo', '-data_riferimento']

    def __str__(self):
        return f"{self.employee} – {self.get_tipo_display()} al {self.data_riferimento}: {self.ore}h"


class NoteRiepilogoMensile(models.Model):
    """
    Modello per salvare le note del riepilogo presenze per ogni mese.
    Una nota per mese/anno, accessibile solo ai superuser.
    """
    anno = models.IntegerField(
        validators=[MinValueValidator(2020), MaxValueValidator(2050)],
        help_text="Anno di riferimento"
    )
    mese = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(12)],
        help_text="Mese di riferimento (1-12)"
    )
    nota = models.TextField(
        blank=True,
        max_length=1000,
        help_text="Nota del riepilogo mensile"
    )
    data_creazione = models.DateTimeField(auto_now_add=True)
    data_modifica = models.DateTimeField(auto_now=True)
    utente_modifica = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        help_text="Ultimo utente che ha modificato la nota"
    )

    class Meta:
        unique_together = ('anno', 'mese')
        ordering = ['-anno', '-mese']
        verbose_name = "Nota Riepilogo Mensile"
        verbose_name_plural = "Note Riepilogo Mensile"

    def __str__(self):
        mese_nome = MONTHS_IT.get(self.mese, f"Mese {self.mese}")
        return f"Nota {mese_nome} {self.anno}"
