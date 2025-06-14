from django.db import models
from django.contrib.auth.models import User
from datetime import datetime, date, timedelta

class Employee(models.Model):
    user        = models.OneToOneField(User, on_delete=models.CASCADE)
    matricola   = models.CharField(max_length=20, unique=True)

    # Orario standard (fisso per tutti per ora)
    orario_inizio_mattina = models.TimeField(default="08:30")
    orario_fine_mattina   = models.TimeField(default="13:00")
    orario_inizio_pom     = models.TimeField(default="13:30")
    orario_fine_pom       = models.TimeField(default="17:00")

    def __str__(self):
        return f"{self.user.get_full_name()} ({self.matricola})"

    def ore_giornaliere(self):
        today = date.today()
        delta_mattina = datetime.combine(today, self.orario_fine_mattina) - datetime.combine(today, self.orario_inizio_mattina)
        delta_pom     = datetime.combine(today, self.orario_fine_pom) - datetime.combine(today, self.orario_inizio_pom)
        return (delta_mattina + delta_pom).seconds / 3600


class PermessiRichiesta(models.Model):
    PERM_TYPE = [
        ('permesso', 'Permesso'),
        ('ferie',    'Ferie'),
    ]
    employee   = models.ForeignKey(Employee, on_delete=models.CASCADE)
    date       = models.DateField()
    ora_inizio = models.TimeField()
    ora_fine   = models.TimeField()
    hours      = models.DecimalField(max_digits=5, decimal_places=2, editable=False)
    leave_type = models.CharField(max_length=10, choices=PERM_TYPE)
    note       = models.TextField(blank=True)

    class Meta:
        ordering = ['-date']

    def save(self, *args, **kwargs):
        start = datetime.combine(self.date, self.ora_inizio)
        end   = datetime.combine(self.date, self.ora_fine)
        self.hours = round((end - start).total_seconds() / 3600, 2)
        super().save(*args, **kwargs)
