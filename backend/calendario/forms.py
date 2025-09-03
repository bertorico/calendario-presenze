from django import forms
from decimal import Decimal, InvalidOperation
from django.contrib.auth.forms import AuthenticationForm
from .models import PermessiRichiesta, SaldoOre



class CustomLoginForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control-login',
            'placeholder': 'Utente'
        })
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control-login',
            'placeholder': 'Password'
        })
    )


class RestrictedTimeWidget(forms.Select):
    """
    Widget Select personalizzato per orari con minuti limitati a 00 e 30
    """
    def __init__(self, *args, **kwargs):
        # Genera opzioni orarie dalle 07:00 alle 18:30 con incrementi di 30 minuti
        choices = [('', '---------')]  # Opzione vuota iniziale
        for hour in range(7, 19):  # da 07 a 18
            choices.append((f"{hour:02d}:00", f"{hour:02d}:00"))
            choices.append((f"{hour:02d}:30", f"{hour:02d}:30"))
        
        kwargs['choices'] = choices
        super().__init__(*args, **kwargs)
        self.attrs.update({
            'class': 'form-control',
        })


class PermessiForm(forms.ModelForm):
    data_fine = forms.DateField(
        required=False,
        label="A",
        widget=forms.DateInput(attrs={"type": "date"})
    )
    
    def clean(self):
        cleaned_data = super().clean()
        d1 = cleaned_data.get("date")
        d2 = cleaned_data.get("data_fine")
        if d2 and d2 < d1:
            raise forms.ValidationError("La data di fine non può essere prima di quella iniziale.")
            
        # Validazione minuti per ora_inizio e ora_fine
        ora_inizio = cleaned_data.get("ora_inizio")
        ora_fine = cleaned_data.get("ora_fine")
        
        # Le validazioni ora sono gestite dal widget Select stesso
        # che permette solo valori 00 e 30

    class Meta:
        model = PermessiRichiesta
        fields = ['employee', 'date', 'data_fine', 'ora_inizio', 'ora_fine', 'leave_type', 'note']
        labels = {
            'employee': 'Dipendente',
            'date': 'Data',
            'leave_type': 'Tipo',
        }
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'ora_inizio': RestrictedTimeWidget(),
            'ora_fine': RestrictedTimeWidget(),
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
    ore = forms.DecimalField(
        max_digits=10,
        decimal_places=5,
        required=False,
        widget=PreciseNumberInput(attrs={'step': '0.00001'}),
        label='Ore totali'
    )
    ore_godute = forms.DecimalField(
        max_digits=10,
        decimal_places=5,
        required=False,
        widget=PreciseNumberInput(attrs={'step': '0.00001'}),
        label='Ore godute manuali'
    )

    class Meta:
        model = SaldoOre
        fields = ['employee', 'tipo', 'data_riferimento', 'ore', 'ore_godute']