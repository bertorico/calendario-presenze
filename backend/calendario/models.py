from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from datetime import datetime, date, timedelta, time
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal
from .validators import (
    validate_orario_lavoro, validate_data_permesso, 
    validate_percentuale_part_time, validate_ore_positive
)


class Employee(models.Model):
    user                  = models.OneToOneField(User, on_delete=models.CASCADE)
    data_assunzione       = models.DateField(null=True, blank=True)
    note_dipendente       = models.CharField(max_length=50, default="null", blank=True)
    dipendente_cons       = models.BooleanField(default=False)
    # Nuovo campo part‐time (0–100%)
    percentuale_part_time   = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('100.00'),
        validators=[
            MinValueValidator(Decimal('0.01')), 
            MaxValueValidator(Decimal('100.00')),
            validate_percentuale_part_time
        ],
        help_text="Percentuale di contratto (es. 50.00 per 50%)"
    )

    # Orario standard (fisso per tutti per ora)
    orario_inizio_mattina = models.TimeField(default="08:30")
    orario_fine_mattina   = models.TimeField(default="13:00")
    orario_inizio_pom     = models.TimeField(default="13:30")
    orario_fine_pom       = models.TimeField(default="17:00")

    def __str__(self):
        return f"{self.user.get_full_name()}"

    def ore_giornaliere(self):
        today = date.today()
        delta_mattina = datetime.combine(today, self.orario_fine_mattina) - datetime.combine(today, self.orario_inizio_mattina)
        delta_pom     = datetime.combine(today, self.orario_fine_pom) - datetime.combine(today, self.orario_inizio_pom)
        return (delta_mattina + delta_pom).seconds / 3600
    
    class Meta:
        ordering = ['user__first_name', 'user__last_name']



class PermessiRichiesta(models.Model):
    PERM_TYPE = [
        ('rol', 'ROL'),
        ('exfest', 'Exfest'),
        ('ferie',    'Ferie'),
        ('straordinario', 'Straordinario'),
    ]
    employee   = models.ForeignKey(Employee, on_delete=models.CASCADE)
    date       = models.DateField()
    ora_inizio = models.TimeField()
    ora_fine   = models.TimeField()
    hours      = models.DecimalField(max_digits=5, decimal_places=2, editable=False)
    leave_type = models.CharField(max_length=13, choices=PERM_TYPE)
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
    
    def save(self, *args, **kwargs):
        # Esegui validazione completa prima del salvataggio
        self.full_clean()
        
        start = datetime.combine(self.date, self.ora_inizio)
        end   = datetime.combine(self.date, self.ora_fine)

        # intervallo pausa
        pausa_inizio = datetime.combine(self.date, time(13, 0))
        pausa_fine   = datetime.combine(self.date, time(13, 30))

        # durata effettiva
        durata = end - start

        # rimuovi pausa se cade nell'intervallo
        if start < pausa_fine and end > pausa_inizio:
            overlap_inizio = max(start, pausa_inizio)
            overlap_fine   = min(end, pausa_fine)
            durata -= (overlap_fine - overlap_inizio)

        self.hours = round(durata.total_seconds() / 3600, 2)
        super().save(*args, **kwargs)




class SmartWorkingSchedule(models.Model):
    employee = models.OneToOneField(Employee, on_delete=models.CASCADE)

    MON = "mon"
    TUE = "tue"
    WED = "wed"
    THU = "thu"
    FRI = "fri"

    GIORNI = [(MON, "Lunedì"), (TUE, "Martedì"), (WED, "Mercoledì"), (THU, "Giovedì"), (FRI, "Venerdì")]
    TURNI  = [("none", "Nessuno"), ("mat", "Mattina"), ("pom", "Pomeriggio"), ("full", "Tutto il giorno")]

    lunedì    = models.CharField(max_length=15, choices=TURNI, default="none")
    martedì   = models.CharField(max_length=15, choices=TURNI, default="none")
    mercoledì = models.CharField(max_length=15, choices=TURNI, default="none")
    giovedì   = models.CharField(max_length=15, choices=TURNI, default="none")
    venerdì   = models.CharField(max_length=15, choices=TURNI, default="none")

    def __str__(self):
        attivi = []
        for giorno, nome in zip(
            [self.lunedì, self.martedì, self.mercoledì, self.giovedì, self.venerdì],
            ["Lun", "Mar", "Mer", "Gio", "Ven"]
        ):
            if giorno != "none":
                attivi.append(f"{nome} ({giorno})")
        return f"{self.employee} – {', '.join(attivi)}"

    def turno_giorno(self, giorno):
        idx = giorno.weekday()
        if idx > 4:
            return "none"
        return [
            self.lunedì,
            self.martedì,
            self.mercoledì,
            self.giovedì,
            self.venerdì
        ][idx]




class SmartWorkingChange(models.Model):
    TIPO = [("none", "Presente"), ("mat", "Mattina"), ("pom", "Pomeriggio"), ("full", "Tutto il giorno")]

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)
    date = models.DateField()
    smartworking = models.CharField(max_length=15, choices=TIPO, default="none")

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
    TIPO = [
        ('rol', 'ROL'),
        ('exfest', 'Ex Festività'),
        ('ferie', 'Ferie'),
    ]

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)
    data_riferimento = models.DateField()
    tipo = models.CharField(max_length=10, choices=TIPO)
    ore = models.DecimalField(max_digits=10, decimal_places=7)
    ore_godute = models.DecimalField(  
        max_digits=10,
        decimal_places=7,
        default=0,
        verbose_name="Ore godute manuali"
    )

    ORIGINE_CHOICES = [
        ('manuale', 'Manuale'),
        ('copiato', 'Copiato da mese precedente'),
    ]

    origine = models.CharField(
        max_length=20,
        choices=ORIGINE_CHOICES,
        default='manuale'
    )


    class Meta:
        unique_together = ('employee', 'data_riferimento', 'tipo')
        ordering = ['employee', 'tipo', '-data_riferimento']

    def __str__(self):
        return f"{self.employee} – {self.get_tipo_display()} al {self.data_riferimento}: {self.ore}h"
