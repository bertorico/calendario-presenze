from django import forms
from decimal import Decimal, InvalidOperation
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




class PreciseNumberInput(forms.NumberInput):
    """
    Widget per formattare sempre con N decimali e step corretto.
    """
    def __init__(self, decimals=5, *args, **kwargs):
        self.decimals = decimals
        # imposta lo step automatico: '0.00001' per 5 decimali
        step = '0.' + ('0' * (decimals - 1)) + '1'
        attrs = kwargs.pop('attrs', {})
        attrs.setdefault('step', step)
        super().__init__(attrs=attrs, *args, **kwargs)

    def format_value(self, value):
        if value is None or value == '':
            return ''
        try:
            d = Decimal(value)
        except (InvalidOperation, TypeError, ValueError):
            return super().format_value(value)
        # restituisci sempre con N decimali, es. ".xxxxx"
        return format(d, f'.{self.decimals}f')


class SaldoOreForm(forms.ModelForm):
    # usiamo 5 decimali
    ore = forms.DecimalField(
        max_digits=10,
        decimal_places=5,
        widget=PreciseNumberInput(decimals=5),
        label='Ore totali'
    )
    ore_godute = forms.DecimalField(
        max_digits=10,
        decimal_places=5,
        widget=PreciseNumberInput(decimals=5),
        label='Ore godute manuali'
    )

    class Meta:
        model = SaldoOre
        fields = ['employee', 'data_riferimento', 'tipo', 'ore', 'ore_godute']
        widgets = {
            'employee': forms.HiddenInput(),
            'data_riferimento': forms.HiddenInput(),
            'tipo': forms.HiddenInput(),
        }