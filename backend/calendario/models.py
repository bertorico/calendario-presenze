from django.db import models
from django.contrib.auth.models import User

# Create your models here.






class Employee(models.Model):
    user        = models.OneToOneField(User, on_delete=models.CASCADE)
    matricola   = models.CharField(max_length=20, unique=True)

    def __str__(self):
        return f"{self.user.get_full_name()} ({self.matricola})"








class PermessiRichiesta(models.Model):
    PERM_TYPE = [
        ('permesso', 'Permesso'),
        ('ferie',    'Ferie'),
    ]
    employee   = models.ForeignKey(Employee, on_delete=models.CASCADE)
    date       = models.DateField()
    hours      = models.DecimalField(max_digits=5, decimal_places=2)
    leave_type = models.CharField(max_length=10, choices=PERM_TYPE)
    note       = models.TextField(blank=True)

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f"{self.employee} – {self.get_leave_type_display()} {self.hours}h il {self.date}"