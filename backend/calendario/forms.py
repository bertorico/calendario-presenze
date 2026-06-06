from django import forms
from decimal import Decimal, InvalidOperation
from django.contrib.auth.forms import AuthenticationForm
from .models import PermessiRichiesta, SaldoOre, Festivita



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

    def format_value(self, value):
        if hasattr(value, 'strftime'):
            value = value.strftime('%H:%M')
        return super().format_value(value)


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
        
        # Validazione server-side: minuti solo 00 o 30
        if ora_inizio and ora_inizio.minute not in (0, 30):
            self.add_error('ora_inizio', "I minuti devono essere 00 o 30")
        if ora_fine and ora_fine.minute not in (0, 30):
            self.add_error('ora_fine', "I minuti devono essere 00 o 30")

        return cleaned_data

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


class FestivitaRangeForm(forms.ModelForm):
    """
    Form per inserire festività con range date.
    Se data_fine specificata, crea una festività per ogni giorno nel range.
    """
    data_inizio = forms.DateField(
        label="Dal giorno",
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control-compact'
        }),
        help_text="Data di inizio della festività"
    )

    data_fine = forms.DateField(
        required=False,
        label="Al giorno (opzionale)",
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control-compact'
        }),
        help_text="Lascia vuoto per una singola festività"
    )

    class Meta:
        model = Festivita
        fields = ['nome', 'ricorrente']
        widgets = {
            'nome': forms.TextInput(attrs={
                'class': 'form-control-compact',
                'placeholder': 'es. Natale, Ferragosto, Ferie Agosto...'
            }),
            'ricorrente': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            })
        }
        labels = {
            'nome': 'Nome Festività',
            'ricorrente': 'Ricorrente (si ripete ogni anno)'
        }

    def clean(self):
        cleaned_data = super().clean()
        data_inizio = cleaned_data.get('data_inizio')
        data_fine = cleaned_data.get('data_fine')

        if data_fine and data_inizio:
            # Validazione: data_fine deve essere >= data_inizio
            if data_fine < data_inizio:
                raise forms.ValidationError(
                    "La data di fine deve essere successiva o uguale alla data di inizio"
                )

            # Validazione: max 365 giorni
            delta = (data_fine - data_inizio).days
            if delta > 365:
                raise forms.ValidationError(
                    "Il range non può superare 365 giorni"
                )

        return cleaned_data


class FestivitaUpdateForm(forms.ModelForm):
    """Form per modificare una singola festività esistente."""
    class Meta:
        model = Festivita
        fields = ['nome', 'data', 'ricorrente']
        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control'}),
            'data': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'ricorrente': forms.CheckboxInput(attrs={'class': 'form-check-input'})
        }
        labels = {
            'nome': 'Nome',
            'data': 'Data',
            'ricorrente': 'Ricorrente'
        }


class PermessiMassiviForm(forms.Form):
    """
    Form per inserimento permessi massivi per più dipendenti.
    Permette di selezionare dipendenti specifici o tutti.
    """
    dipendenti = forms.ModelMultipleChoiceField(
        queryset=None,  # Sarà popolato nel __init__
        required=False,
        label="Dipendenti",
        widget=forms.CheckboxSelectMultiple(attrs={
            'class': 'form-check-input'
        }),
        help_text="Seleziona uno o più dipendenti"
    )

    tutti_dipendenti = forms.BooleanField(
        required=False,
        label="Tutti i dipendenti",
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input',
            'id': 'id_tutti_dipendenti'
        }),
        help_text="Seleziona per applicare a tutti i dipendenti"
    )

    data_inizio = forms.DateField(
        label="Dal giorno",
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control-compact'
        })
    )

    data_fine = forms.DateField(
        required=False,
        label="Al giorno (opzionale)",
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control-compact'
        }),
        help_text="Lascia vuoto per un singolo giorno"
    )

    ora_inizio = forms.TimeField(
        label="Ora inizio",
        widget=RestrictedTimeWidget()
    )

    ora_fine = forms.TimeField(
        label="Ora fine",
        widget=RestrictedTimeWidget()
    )

    leave_type = forms.ChoiceField(
        label="Tipo permesso",
        widget=forms.Select(attrs={'class': 'form-select-compact'})
    )

    note = forms.CharField(
        required=False,
        label="Note",
        widget=forms.Textarea(attrs={
            'class': 'form-control-notes',
            'rows': 2,
            'placeholder': 'Note aggiuntive (opzionale)...'
        })
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from .models import Employee
        from .constants import LEAVE_TYPES, ORARIO_STANDARD

        # Popola queryset dipendenti
        self.fields['dipendenti'].queryset = Employee.objects.select_related('user').order_by('user__last_name')

        # Popola choices tipo permesso
        self.fields['leave_type'].choices = LEAVE_TYPES

        # Valori default orari
        self.fields['ora_inizio'].initial = ORARIO_STANDARD['mattina_inizio'].strftime('%H:%M')
        self.fields['ora_fine'].initial = ORARIO_STANDARD['pomeriggio_fine'].strftime('%H:%M')

    def clean(self):
        cleaned_data = super().clean()
        dipendenti = cleaned_data.get('dipendenti')
        tutti_dipendenti = cleaned_data.get('tutti_dipendenti')
        data_inizio = cleaned_data.get('data_inizio')
        data_fine = cleaned_data.get('data_fine')
        ora_inizio = cleaned_data.get('ora_inizio')
        ora_fine = cleaned_data.get('ora_fine')

        # Validazione: almeno un dipendente deve essere selezionato
        if not tutti_dipendenti and not dipendenti:
            raise forms.ValidationError(
                "Seleziona almeno un dipendente o spunta 'Tutti i dipendenti'"
            )

        # Validazione: data_fine >= data_inizio
        if data_fine and data_inizio and data_fine < data_inizio:
            raise forms.ValidationError(
                "La data di fine deve essere successiva o uguale alla data di inizio"
            )

        # Validazione: max 90 giorni per sicurezza
        if data_fine and data_inizio:
            delta = (data_fine - data_inizio).days
            if delta > 90:
                raise forms.ValidationError(
                    "Il range non può superare 90 giorni per inserimenti massivi"
                )

        # Validazione: ora_fine > ora_inizio
        if ora_inizio and ora_fine and ora_fine <= ora_inizio:
            raise forms.ValidationError(
                "L'ora di fine deve essere successiva all'ora di inizio"
            )

        # Validazione server-side: minuti solo 00 o 30
        if ora_inizio and ora_inizio.minute not in (0, 30):
            self.add_error('ora_inizio', "I minuti devono essere 00 o 30")
        if ora_fine and ora_fine.minute not in (0, 30):
            self.add_error('ora_fine', "I minuti devono essere 00 o 30")

        return cleaned_data


class SimulazionePermessiForm(forms.Form):
    """
    Form per simulare permessi su più mesi e generare PDF.
    Permette di inserire ore simulate di ROL, ExFest e Ferie.
    """
    # Range mesi
    mese_inizio = forms.ChoiceField(
        label="Mese di inizio",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    anno_inizio = forms.IntegerField(
        label="Anno di inizio",
        widget=forms.NumberInput(attrs={'class': 'form-control', 'style': 'height: 42px;'})
    )

    mese_fine = forms.ChoiceField(
        label="Mese di fine",
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    anno_fine = forms.IntegerField(
        label="Anno di fine",
        widget=forms.NumberInput(attrs={'class': 'form-control', 'style': 'height: 42px;'})
    )

    # Ore simulate da aggiungere alle ore godute
    ore_rol_simulate = forms.DecimalField(
        label="Ore ROL simulate",
        max_digits=10,
        decimal_places=2,
        initial=0,
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.5',
            'min': '0',
            'placeholder': '0.00'
        })
    )

    ore_exfest_simulate = forms.DecimalField(
        label="Ore Ex Festività simulate",
        max_digits=10,
        decimal_places=2,
        initial=0,
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.5',
            'min': '0',
            'placeholder': '0.00'
        })
    )

    ore_ferie_simulate = forms.DecimalField(
        label="Ore Ferie simulate",
        max_digits=10,
        decimal_places=2,
        initial=0,
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.5',
            'min': '0',
            'placeholder': '0.00'
        })
    )

    ore_studio_simulate = forms.DecimalField(
        label="Ore P. Studio simulate",
        max_digits=10,
        decimal_places=2,
        initial=0,
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.5',
            'min': '0',
            'placeholder': '0.00'
        })
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from .constants import MONTHS_IT
        from datetime import date

        # Popola scelte mesi
        mesi_choices = [(str(k), v) for k, v in MONTHS_IT.items()]
        self.fields['mese_inizio'].choices = mesi_choices
        self.fields['mese_fine'].choices = mesi_choices

        # Valori default (mese e anno correnti)
        oggi = date.today()
        self.fields['mese_inizio'].initial = str(oggi.month)
        self.fields['anno_inizio'].initial = oggi.year
        self.fields['mese_fine'].initial = str(oggi.month)
        self.fields['anno_fine'].initial = oggi.year

    def clean(self):
        cleaned_data = super().clean()
        mese_inizio = int(cleaned_data.get('mese_inizio', 1))
        anno_inizio = cleaned_data.get('anno_inizio')
        mese_fine = int(cleaned_data.get('mese_fine', 1))
        anno_fine = cleaned_data.get('anno_fine')

        # Validazione: data fine >= data inizio
        from datetime import date
        try:
            data_inizio = date(anno_inizio, mese_inizio, 1)
            data_fine = date(anno_fine, mese_fine, 1)

            if data_fine < data_inizio:
                raise forms.ValidationError(
                    "Il mese/anno di fine deve essere successivo o uguale a quello di inizio"
                )

            # Validazione: max 48 mesi (4 anni)
            delta_mesi = (anno_fine - anno_inizio) * 12 + (mese_fine - mese_inizio)
            if delta_mesi > 48:
                raise forms.ValidationError(
                    "Il range non può superare 48 mesi (4 anni)"
                )
        except (ValueError, TypeError) as e:
            raise forms.ValidationError(f"Date non valide: {e}")

        return cleaned_data