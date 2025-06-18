from django.shortcuts import render
from django.http import HttpResponse
from django.db.models import Sum, Q
from django.views.generic import TemplateView, ListView, CreateView, UpdateView, DeleteView
import calendar
from calendar import monthrange
from datetime import date, timedelta, datetime, time
from django.urls import reverse_lazy, reverse
from .models import *
from .forms import *
from collections import defaultdict
from django.utils.timezone import now
from django.contrib.auth.views import LoginView
import logging
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django import forms
from django.http import Http404
from django.core.mail import send_mail
from django.contrib.auth.models import User
from django.core.mail import EmailMultiAlternatives
from django.forms import modelformset_factory
from django.views.generic.edit import FormView
from django.template.loader import render_to_string
from django.views import View
from django.shortcuts import redirect
from decimal import Decimal, getcontext



# Login Custom
class CustomLoginView(LoginView):
    template_name = 'registration/login.html' 
    authentication_form = CustomLoginForm



WEEKDAYS = ["Lunedì","Martedì","Mercoledì","Giovedì","Venerdì"]

MONTHS_IT = [
    "",  # per allineare 1-based index
    "Gennaio", "Febbraio", "Marzo", "Aprile", "Maggio", "Giugno",
    "Luglio", "Agosto", "Settembre", "Ottobre", "Novembre", "Dicembre"
]





##  CALENDARIO

class CalendarView(TemplateView):
    template_name = 'calendar_month.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)

        today = date.today()
        year  = int(self.request.GET.get('year',  today.year))
        month = int(self.request.GET.get('month', today.month))

        cal = calendar.Calendar(firstweekday=0)
        month_days = cal.monthdatescalendar(year, month)

        prev_month = (date(year, month, 1) - timedelta(days=1))
        next_month = (date(year, month, calendar.monthrange(year,month)[1]) + timedelta(days=1))

        permessi = PermessiRichiesta.objects.filter(date__year=year, date__month=month)
        permessi_per_giorno = {}
        for p in permessi:
            permessi_per_giorno.setdefault(p.date, []).append(p)

        schedules = {s.employee_id: s for s in SmartWorkingSchedule.objects.select_related('employee')}
        changes = SmartWorkingChange.objects.filter(date__year=year, date__month=month)
        change_map = {(c.employee_id, c.date): c.smartworking for c in changes}

        smartworking_per_day = defaultdict(list)
        employees = Employee.objects.select_related('user')

        for emp in employees:
            sched = schedules.get(emp.id)
            for week in month_days:
                for day in week:
                    if day.month != month:
                        continue
                    override = change_map.get((emp.id, day))
                    if override and override != "none":
                        smartworking_per_day[day].append((emp, override))
                    elif sched:
                        turno = sched.turno_giorno(day)
                        if turno != "none":
                            smartworking_per_day[day].append((emp, turno))


        ctx["smartworking_per_day"] = smartworking_per_day        



        ## Festività
        festivita = Festivita.objects.all()
        holidays_dict = {}

        for fest in festivita:
            if fest.ricorrente:
                d = date(year, fest.data.month, fest.data.day)
            elif fest.data.year == year:
                d = fest.data
            else:
                continue
            holidays_dict[d] = fest.nome

        ctx["holidays"] = holidays_dict  # ⬅️ importante: ora è un dict!
     
        ## --------------------  



        ctx.update({
            'month_days': month_days,
            'year': year,
            'month': month,
            'month_name': MONTHS_IT[month],
            'prev_year': prev_month.year,
            'prev_month': prev_month.month,
            'next_year': next_month.year,
            'next_month': next_month.month,
            'permessi_per_giorno': permessi_per_giorno,
            'weekdays': WEEKDAYS,
            'today': today,
        })
        return ctx







##  GESTIONE PERMESSI

class PermessiAddView(LoginRequiredMixin, CreateView):
    model = PermessiRichiesta
    form_class = PermessiForm
    template_name = 'permessi_inserimento.html'
    success_url = reverse_lazy('calendar_month')

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        if not self.request.user.is_superuser:
            try:
                employee = Employee.objects.get(user=self.request.user)
            except Employee.DoesNotExist:
                raise Http404("Dipendente non trovato")
            # Elimina il campo employee del tutto (non serve nel form)
            del form.fields['employee']
            # Assegna dopo nel form_valid
        return form

    def form_valid(self, form):
        if not self.request.user.is_superuser:
            try:
                employee = Employee.objects.get(user=self.request.user)
            except Employee.DoesNotExist:
                raise Http404("Dipendente non trovato per l'utente attuale")
            form.instance.employee = employee


        response = super().form_valid(form)
        
        # invio mail inserimento permesso
        try:
            admin = User.objects.get(username='root')

            MESI_IT = {
                1: "gennaio", 2: "febbraio", 3: "marzo", 4: "aprile", 5: "maggio", 6: "giugno",
                7: "luglio", 8: "agosto", 9: "settembre", 10: "ottobre", 11: "novembre", 12: "dicembre"
            }

            data = form.instance.date
            data_it = f"{data.day} {MESI_IT[data.month]} {data.year}"
            tipo = form.instance.get_leave_type_display().upper()
            subject = f"{tipo} richiesto da {form.instance.employee.user.get_full_name()} per il {data_it}"
            from_email = None
            to = [admin.email]

            # Contenuto testuale (opzionale)
            text_content = f"Nuovo {form.instance.get_leave_type_display()} richiesto da {form.instance.employee.user.get_full_name()} per il {form.instance.date}."

            # HTML
            html_content = render_to_string("email/mail_permesso.html", {
                'dipendente': form.instance.employee.user.get_full_name(),
                'data': form.instance.date,
                'inizio': form.instance.ora_inizio,
                'fine': form.instance.ora_fine,
                'tipo': form.instance.get_leave_type_display(),
                'note': form.instance.note,
            })

            msg = EmailMultiAlternatives(subject, text_content, from_email, to)
            msg.attach_alternative(html_content, "text/html")
            msg.send()


        except User.DoesNotExist:
            pass


        return response

    def get_initial(self):
        initial = super().get_initial()
        data_str = self.request.GET.get('data')
        if data_str:
            try:
                initial['date'] = date.fromisoformat(data_str)
            except ValueError:
                pass
        initial['ora_inizio'] = time(8, 30)
        initial['ora_fine'] = time(17, 0)
        return initial


class PermessiListaView(LoginRequiredMixin, ListView):
    model = PermessiRichiesta
    template_name = 'permessi_lista.html'
    paginate_by = 20

    def get_queryset(self):
        qs = super().get_queryset().select_related("employee__user")
        q = self.request.GET

        if not self.request.user.is_superuser:
            qs = qs.filter(employee__user=self.request.user)

        if q.get("dipendente"):
            qs = qs.filter(employee_id=q.get("dipendente"))

        if q.get("mese"):
            mese = int(q["mese"])
            qs = qs.filter(date__month=mese)

        if q.get("tipo"):
            qs = qs.filter(leave_type=q["tipo"])

        return qs



    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        if self.request.user.is_superuser:
            ctx["dipendenti"] = Employee.objects.select_related("user")
        else:
            ctx["dipendenti"] = Employee.objects.filter(user=self.request.user)
        ctx["mesi"] = range(1, 13)
        ctx["tipi"] = PermessiRichiesta.PERM_TYPE
        ctx["selected"] = self.request.GET
        return ctx


class PermessoUpdateView(LoginRequiredMixin, UpdateView):
    model = PermessiRichiesta
    form_class = PermessiForm 
#    fields = ['employee', 'date', 'ora_inizio', 'ora_fine', 'leave_type', 'note']
    template_name = 'permessi_modifica.html'

    def get_queryset(self):
        if self.request.user.is_superuser:
            return PermessiRichiesta.objects.all()
        return PermessiRichiesta.objects.filter(employee__user=self.request.user)
    def get_success_url(self):
        return reverse('calendar_month')


class PermessoDeleteView(LoginRequiredMixin, DeleteView):
    model = PermessiRichiesta
    template_name = 'permessi_conferma_elimina.html'

    def get_queryset(self):
        if self.request.user.is_superuser:
            return PermessiRichiesta.objects.all()
        return PermessiRichiesta.objects.filter(employee__user=self.request.user)
    def get_success_url(self):
        return reverse('calendar_month')



def calcola_ore_maturate_mese(emp: Employee, tipo: str) -> float:
    if tipo == "ferie":
        return 173 / 12  # ≈ 14.41666667  ≈ 
    elif tipo == "exfest":
        return 32 / 12  # ≈ 2.66666667
    elif tipo == "rol":
        if not emp.data_assunzione:
            return 0
        anni = (date.today() - emp.data_assunzione).days // 365
        if anni <= 2:
            return 0
        elif 3 <= anni <= 4:
            return 56 / 12 / 2  # metà maturazione
        elif anni >= 5:
            return 56 / 12
    return 0




##  RIEPILOGO PRESENZE

@login_required
def calcola_presenze_mese(request):
    anno = int(request.GET.get("anno", datetime.now().year))
    mese = int(request.GET.get("mese", datetime.now().month))

    start_date = date(anno, mese, 1)
    end_date = date(anno, mese, monthrange(anno, mese)[1])


    ##  Se superuser, tutti. -- Se utente normale, solo sé stesso.
    if request.user.is_superuser:
        dipendenti = Employee.objects.select_related("user")
    else:
        dipendenti = Employee.objects.filter(user=request.user).select_related("user")



    permessi = PermessiRichiesta.objects.filter(date__range=(start_date, end_date))
    festivita = Festivita.objects.all()

    giorni_festivi = {
        date(anno, f.data.month, f.data.day) if f.ricorrente else f.data
        for f in festivita
        if f.ricorrente or (f.data.year == anno and f.data.month == mese)
    }

    giorni_lavorativi = [
        g for g in (start_date + timedelta(n) for n in range((end_date - start_date).days + 1))
        if g.weekday() < 5 and g not in giorni_festivi
    ]

    permessi_map = defaultdict(lambda: defaultdict(list))
    for p in permessi:
        permessi_map[p.employee_id][p.date].append(p)

    riepilogo = []

    for emp in dipendenti:
        righe = {
            "dipendente": emp,
            "O": [],
            "S": [],
            "P": [],
            "T": [],
            "tot_O": 0,
            "tot_S": 0,
            "tot_T": 0,
        }

        for g in giorni_lavorativi:
            ore_std = emp.ore_giornaliere()
            permessi_giorno = permessi_map[emp.id].get(g, [])

            ore_perm = sum(float(p.hours) for p in permessi_giorno if p.leave_type in ["ferie", "exfest", "rol"])
            ore_extra = sum(float(p.hours) for p in permessi_giorno if p.leave_type == "straordinario")

            ore_lavorate = round(ore_std - ore_perm, 1) if ore_std > ore_perm else 0

            righe["O"].append(ore_lavorate)
            righe["S"].append(ore_extra)
            righe["tot_O"] += ore_lavorate
            righe["tot_S"] += ore_extra

            # RIGA P
            if permessi_giorno:
                label = "".join(
                    "F" if p.leave_type == "ferie" else
                    "R" if p.leave_type == "rol" else
                    "EX" if p.leave_type == "exfest" else ""
                    for p in permessi_giorno if p.leave_type != "straordinario"
                )
                righe["P"].append(label)
            else:
                righe["P"].append("")


            # RIGA T
            ticket_ok = 1 if ore_lavorate >= 4.5 else 0
            righe["T"].append(ticket_ok)
            righe["tot_T"] += ticket_ok

        riepilogo.append(righe)

        # SALDI RECENTI
        from calendario.models import SaldoOre

        saldo_inizio = {}
        saldo_fine = {}

        for tipo in ['rol', 'exfest', 'ferie']:
            saldo_record = SaldoOre.objects.filter(
                employee=emp, tipo=tipo,
                data_riferimento__lte=start_date
            ).order_by('-data_riferimento').first()
            ore_inizio = saldo_record.ore if saldo_record else 0

            ore_usate = permessi.filter(employee=emp, leave_type=tipo).aggregate(tot=Sum('hours'))['tot'] or 0
            mesi_trascorsi = mese
            maturate_mensile = Decimal(calcola_ore_maturate_mese(emp, tipo))
            maturate_totali_annuali = maturate_mensile * Decimal(mese)

            getcontext().prec = 10
            ore_fine = Decimal(ore_inizio or 0) + maturate_mensile - Decimal(ore_usate or 0)

            saldo_inizio[tipo] = ore_inizio
            saldo_fine[tipo] = ore_fine

            righe[f"maturate_{tipo}"] = maturate_totali_annuali  # ore maturate annuali per tabella presenze

            # Calcola ore godute da inizio anno fino a fine mese corrente + somma con quelle salvate.
            # 1) Prendo il saldo iniziale più recente (può contenere ore_godute manuali)
            saldo_iniziale = SaldoOre.objects.filter(
                employee=emp,
                tipo=tipo,
                data_riferimento__lte=start_date
            ).order_by('-data_riferimento').first()
     
            ore_godute_manuali = float(saldo_iniziale.ore_godute) if saldo_iniziale and saldo_iniziale.ore_godute else 0

            # 2) Uso la sua data_riferimento come inizio per sommare i permessi
            data_inizio_permessi = saldo_iniziale.data_riferimento if saldo_iniziale else start_date
            permessi_usati = PermessiRichiesta.objects.filter(
                employee=emp,
                leave_type=tipo,
                date__range=(data_inizio_permessi, end_date)
            ).aggregate(tot=Sum('hours'))['tot'] or 0

            # 3) Totale ore godute = manuale + permessi da data_inizio_permessi
            righe[f"goduto_{tipo}"] = ore_godute_manuali + float(permessi_usati)

            # ------------------------------------------------------------


            fine_mese = end_date
            SaldoOre.objects.update_or_create(
                employee=emp,
                tipo=tipo,
                data_riferimento=fine_mese,
                defaults={
                    'ore': ore_fine,
                    'origine': 'copiato'
                }
            )




        righe["inizio_rol"] = saldo_inizio['rol']
        righe["inizio_exfest"] = saldo_inizio['exfest']
        righe["inizio_ferie"] = saldo_inizio['ferie']
        righe["fine_rol"] = saldo_fine['rol']
        righe["fine_exfest"] = saldo_fine['exfest']
        righe["fine_ferie"] = saldo_fine['ferie']



    context = {
        "riepilogo": riepilogo,
        "giorni": giorni_lavorativi,
        "mese": mese,
        "anno": anno,
        "mese_nome": MONTHS_IT[mese],
        "mesi": list(enumerate(MONTHS_IT))[1:]
    }

    return render(request, "presenze_riepilogo.html", context)





class SaldoInizialeView(LoginRequiredMixin, UserPassesTestMixin, View):
    template_name = 'saldo_iniziale.html'
    success_url = reverse_lazy('presenze_riepilogo')

    def test_func(self):
        return self.request.user.is_authenticated

    def get(self, request):
        mese = request.GET.get("mese")
        anno = request.GET.get("anno")
        context = {
            "mesi": range(1, 13),
            "oggi": date.today(),
            "godute_map": {},  # valore di default per sicurezza
        }

        if mese and anno:
            mese = int(mese)
            anno = int(anno)

            data_rif = date(anno, mese, 1)
            if request.user.is_superuser:
                dipendenti = Employee.objects.all()
            else:
                dipendenti = Employee.objects.filter(user=request.user)

            tipi = ['rol', 'exfest', 'ferie']

            # Genera o copia saldi precedenti
            for emp in dipendenti:
                for tipo in tipi:
                    saldo_obj, created = SaldoOre.objects.get_or_create(
                        employee=emp,
                        tipo=tipo,
                        data_riferimento=data_rif,
                        defaults={'ore': 0}
                    )
                    if created or saldo_obj.ore in [0, None]:
                        saldo_precedente = SaldoOre.objects.filter(
                            employee=emp,
                            tipo=tipo,
                            data_riferimento__lt=data_rif
                        ).order_by('-data_riferimento').first()
                        if saldo_precedente:
                            saldo_obj.ore = saldo_precedente.ore
                            saldo_obj.origine = 'copiato'
                            saldo_obj.save()

            SaldoFormSet = modelformset_factory(
                SaldoOre, form=SaldoOreForm, extra=0, can_delete=False
            )
            queryset = SaldoOre.objects.filter(
                data_riferimento=data_rif,
                employee__in=dipendenti
            )
            context["form"] = SaldoFormSet(queryset=queryset)

            # Calcola ore godute da inizio anno fino alla fine del mese selezionato
            inizio_anno = date(anno, 1, 1)
            fine_mese = date(anno, mese, monthrange(anno, mese)[1])
            permessi = PermessiRichiesta.objects.filter(date__range=(inizio_anno, fine_mese))

            godute_map = defaultdict(lambda: defaultdict(float))
            for p in permessi:
                godute_map[p.employee_id][p.leave_type] += float(p.hours)


            context["godute_map"] = godute_map

        return render(request, self.template_name, context)

    def post(self, request):
        SaldoFormSet = modelformset_factory(
            SaldoOre,
            form=SaldoOreForm,
            extra=0,
            can_delete=False
        )
        formset = SaldoFormSet(request.POST)
        if formset.is_valid():
            for form in formset:
                saldo = form.save(commit=False)
                if request.user.is_superuser or saldo.employee.user == request.user:
                    # Assicurati che anche ore_godute venga salvato
                    if "ore_godute" in form.cleaned_data:
                        saldo.ore_godute = form.cleaned_data["ore_godute"]
                    saldo.save()
            return redirect(self.success_url)
        return render(request, self.template_name, {'form': formset})
