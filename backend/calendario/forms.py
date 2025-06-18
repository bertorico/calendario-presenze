from django import forms
from django.contrib.auth.forms import AuthenticationForm
from .models import *


class CustomLoginForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Utente'
        })
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Password'
        })
    )


class PermessiForm(forms.ModelForm):
    class Meta:
        model = PermessiRichiesta
        fields = ['employee', 'date', 'ora_inizio', 'ora_fine', 'leave_type', 'note']
        labels = {
            'employee': 'Dipendente',
            'date': 'Data',
            'leave_type': 'Tipo',
        }


class SaldoOreForm(forms.ModelForm):
    class Meta:
        model = SaldoOre
        fields = ['employee', 'data_riferimento', 'tipo', 'ore', 'ore_godute']
        labels = {
            'employee': 'Dipendente',
            'data_riferimento': 'Data riferimento',
            'tipo': 'Tipo saldo',
            'ore': 'Ore totali',
            'ore_godute': 'Ore godute manuali',
        }
