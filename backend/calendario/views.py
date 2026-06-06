# === Standard Library ===
import calendar
import logging
from calendar import monthrange
from collections import defaultdict
from datetime import date, timedelta, datetime, time
from decimal import Decimal, getcontext
# === Django Core ===
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.models import User
from django.contrib.auth.views import LoginView
from django.db.models import Sum, Q, Prefetch
from django.db import models
from django.http import HttpResponse, Http404
from django.shortcuts import render, redirect
from django.template.loader import render_to_string
from django.urls import reverse_lazy, reverse
from django.utils.timezone import now
from django.views import View
from django.views.decorators.http import require_POST
from django.views.generic import TemplateView, ListView, CreateView, UpdateView, DeleteView
from django.views.generic.edit import FormView
from django.forms import modelformset_factory

# === Third Party ===
# Nessuna dipendenza third-party al momento

# === Local App ===
from .business_logic.balance_service import BalanceService
from .business_logic.permessi_service import PermessiService
from .constants import MONTHS_IT, WEEKDAYS_IT, LEAVE_TYPES
from .exceptions import CalendarioException, PermessoDuplicatoTipoError
from .forms import *
from .models import *






logger = logging.getLogger('calendario')


# === Login Custom ===
class CustomLoginView(LoginView):
    template_name = 'registration/login.html' 
    authentication_form = CustomLoginForm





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

        # Ottimizzazione query smart working con prefetch
        employees = Employee.objects.select_related('user').prefetch_related(
            'smartworking_schedule',
            Prefetch(
                'smartworking_changes',
                queryset=SmartWorkingChange.objects.filter(date__year=year, date__month=month)
            )
        )
        
        schedules = {}
        change_map = {}
        for emp in employees:
            try:
                schedules[emp.id] = emp.smartworking_schedule
            except SmartWorkingSchedule.DoesNotExist:
                pass
            
            for change in emp.smartworking_changes.all():
                change_map[(emp.id, change.date)] = change.smartworking

        smartworking_per_day = defaultdict(list)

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

        ctx["holidays"] = holidays_dict  # importante: ora è un dict!
     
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
            'weekdays': WEEKDAYS_IT,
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
        logger.info(f"form_valid chiamato per utente: {self.request.user.username}")
        # Se l'utente non è superuser, assegna l'employee
        if not self.request.user.is_superuser:
            try:
                employee = Employee.objects.get(user=self.request.user)
            except Employee.DoesNotExist:
                raise Http404("Dipendente non trovato per l'utente attuale")
        else:
            employee = form.cleaned_data['employee']

        data_inizio = form.cleaned_data['date']
        data_fine = form.cleaned_data.get('data_fine') or data_inizio

        try:
            # Usa il nuovo servizio per creare i permessi
            permessi_creati = PermessiService.crea_permesso_range(
                employee=employee,
                data_inizio=data_inizio,
                data_fine=data_fine,
                ora_inizio=form.cleaned_data['ora_inizio'],
                ora_fine=form.cleaned_data['ora_fine'],
                leave_type=form.cleaned_data['leave_type'],
                note=form.cleaned_data['note'],
                user=self.request.user
            )
            
            # Invalida cache saldi
            BalanceService.invalidate_cache(employee)
            
            return redirect(self.success_url)
            
        except PermessoDuplicatoTipoError as e:
            form.add_error(None, e.message)
            return self.form_invalid(form)

        except CalendarioException as e:
            logger.error(f"CalendarioException durante creazione permesso: {e}")
            # Il middleware si occuperà di gestire l'errore
            raise e

    def form_invalid(self, form):
        logger.error(f"Form non valido per utente {self.request.user.username}")
        logger.error(f"Errori form: {form.errors}")
        logger.error(f"Errori non-field: {form.non_field_errors}")
        return super().form_invalid(form)

    # Metodo email spostato in EmailService per riutilizzabilità


    def get_initial(self):
        initial = super().get_initial()
        data_str = self.request.GET.get('data')
        if data_str:
            try:
                initial['date'] = date.fromisoformat(data_str)
            except ValueError:
                pass
        from .constants import ORARIO_STANDARD
        initial['ora_inizio'] = ORARIO_STANDARD['mattina_inizio'].strftime('%H:%M')
        initial['ora_fine'] = ORARIO_STANDARD['pomeriggio_fine'].strftime('%H:%M')
        return initial

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        oggi = date.today()
        mese = oggi.month
        anno = oggi.year
        from . import services as svc
        dipendenti = Employee.objects.select_related('user').order_by('user__first_name', 'user__last_name')

        if self.request.user.is_superuser:
            emps = list(dipendenti)
        else:
            try:
                emps = [Employee.objects.get(user=self.request.user)]
            except Employee.DoesNotExist:
                emps = []

        # Studio visibile solo se almeno uno dei dipendenti visualizzati ha studio attivo
        any_studio_attivo = any(emp.permesso_studio_attivo for emp in emps)

        employees_json = []
        for emp in emps:
            try:
                bal = svc.BalanceCalculator(emp, anno, mese)
                saldi = bal.calculate()
            except Exception:
                saldi = BalanceService.get_current_balance(emp, anno, mese)

            entry = {
                'id': emp.pk,
                'name': emp.user.get_full_name(),
                'rol':    {k: str(round(float(v), 2)) for k, v in saldi.get('rol', {}).items()},
                'exfest': {k: str(round(float(v), 2)) for k, v in saldi.get('exfest', {}).items()},
                'ferie':  {k: str(round(float(v), 2)) for k, v in saldi.get('ferie', {}).items()},
            }
            if emp.permesso_studio_attivo:
                entry['studio'] = {k: str(round(float(v), 2)) for k, v in saldi.get('studio', {}).items()}
            employees_json.append(entry)

        import json
        context['saldi_iniziali'] = json.dumps({
            'mese': mese, 'anno': anno,
            'any_studio_attivo': any_studio_attivo,
            'employees': employees_json,
        })
        context['any_studio_attivo'] = any_studio_attivo
        context['saldi_ajax_url'] = reverse('saldi_ajax')
        return context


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
        _mesi_ita = ['Gennaio','Febbraio','Marzo','Aprile','Maggio','Giugno',
                     'Luglio','Agosto','Settembre','Ottobre','Novembre','Dicembre']
        ctx["mesi"] = list(enumerate(_mesi_ita, start=1))
        ctx["tipi"] = LEAVE_TYPES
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

    def form_valid(self, form):
        permesso = self.get_object()
        employee = permesso.employee
        year = permesso.date.year
        response = super().form_valid(form)
        BalanceService.invalidate_cache(employee, year)
        return response

    def get_success_url(self):
        return reverse('calendar_month')


@require_POST
@login_required
def elimina_permessi_multipli(request):
    if not request.user.is_superuser:
        return HttpResponse("Accesso negato", status=403)

    # Validazione robusta degli ID
    try:
        ids = [int(x) for x in request.POST.getlist("ids") if x.isdigit()]
        if not ids:
            return HttpResponse("Nessun ID valido fornito", status=400)
        
        # Verifica che i permessi esistano e appartengano all'utente (se non admin)
        queryset = PermessiRichiesta.objects.filter(id__in=ids)
        if not request.user.is_superuser:
            queryset = queryset.filter(employee__user=request.user)
        
        # Raccogli employee/anno per invalidare cache dopo delete
        cache_targets = set()
        for p in queryset.select_related('employee'):
            cache_targets.add((p.employee, p.date.year))

        deleted_count = queryset.count()
        queryset.delete()

        # Invalida cache saldi per ogni dipendente/anno coinvolto
        for employee, year in cache_targets:
            BalanceService.invalidate_cache(employee, year)
        
        # Log dell'operazione
        import logging
        logger = logging.getLogger('calendario')
        logger.info(f"Utente {request.user.username} ha eliminato {deleted_count} permessi con IDs: {ids}")
        
    except ValueError:
        return HttpResponse("ID non validi", status=400)
    except Exception as e:
        import logging
        logger = logging.getLogger('calendario')
        logger.error(f"Errore durante eliminazione permessi multipli: {e}")
        return HttpResponse("Errore interno del server", status=500)

    return redirect('permessi_lista')




##  RIEPILOGO PRESENZE



@login_required
def calcola_presenze_mese(request):
    """
    View che calcola e visualizza il riepilogo delle presenze mensili per ogni dipendente.
    Gestisce ore lavorate, straordinari, permessi e saldi di ferie, exfest e rol.
    """
    # 1) Estrazione anno e mese dai parametri di query (default = mese e anno correnti)
    try:
        anno = int(request.GET.get("anno", date.today().year))
    except (ValueError, TypeError):
        anno = date.today().year
    
    mese_param = request.GET.get("mese", date.today().month)
    try:
        if isinstance(mese_param, str) and mese_param.startswith('('):
            # Estrae il numero dalla tupla "(5, 'Maggio')" -> 5
            mese = int(mese_param.split(',')[0].replace('(', '').strip())
        else:
            mese = int(mese_param)
    except (ValueError, AttributeError):
        mese = date.today().month

    # Calcolo data di inizio e fine mese
    start_date = date(anno, mese, 1)
    end_date = date(anno, mese, monthrange(anno, mese)[1])

    # 2) Se user è superuser, prendo tutti i dipendenti, altrimenti solo sé stesso
    # Ottimizzazione: prefetch dei saldi per evitare query multiple
    if request.user.is_superuser:
        dipendenti = Employee.objects.select_related("user").prefetch_related(
            Prefetch(
                'saldi',
                queryset=SaldoOre.objects.filter(
                    data_riferimento__year=anno,
                    data_riferimento__month__lte=mese
                ).order_by('-data_riferimento')
            )
        ).all()
    else:
        dipendenti = Employee.objects.filter(user=request.user).select_related("user").prefetch_related(
            Prefetch(
                'saldi',
                queryset=SaldoOre.objects.filter(
                    data_riferimento__year=anno,
                    data_riferimento__month__lte=mese
                ).order_by('-data_riferimento')
            )
        )

    # Flag per colonna P. Studio condizionale
    any_studio_attivo = dipendenti.filter(permesso_studio_attivo=True).exists()

    # 3) Carico tutti i permessi e le festività utili
    permessi = PermessiRichiesta.objects.filter(date__range=(start_date, end_date))
    festivita = Festivita.objects.all()

    # 4) Costruisco insieme di giorni festivi (ricorrenti e specifici del mese)
    giorni_festivi = {
        date(anno, f.data.month, f.data.day) if f.ricorrente else f.data
        for f in festivita
        if f.ricorrente or (f.data.year == anno and f.data.month == mese)
    }

    # 5) Elenco dei giorni effettivamente lavorativi (lun-ven esclusi festivi)
    giorni_lavorativi = [
        giorno for giorno in
        (start_date + timedelta(n) for n in range((end_date - start_date).days + 1))
        if giorno.weekday() < 5 and giorno not in giorni_festivi
    ]

    # 6) Mappo permessi per dipendente e per giorno per accesso rapido
    permessi_map = defaultdict(lambda: defaultdict(list))
    for p in permessi:
        permessi_map[p.employee_id][p.date].append(p)

    riepilogo = []

    # 7) Ciclo su ogni dipendente per calcolare righe e saldi
    for emp in dipendenti:
        emp.refresh_from_db()  # aggiorna il db
#        print(f"{emp.user.username} - PT%: {emp.percentuale_part_time}")
        righe = {
            "dipendente": emp,
            "O": [],         # ore lavorate giornaliere
            "S": [],         # ore straordinario
            "P": [],         # etichette permessi (F, R, EX)
            "T": [],         # ticket mensa (1 se ore >= 5)
            "tot_O": 0,
            "tot_S": 0,
            "tot_T": 0,
        }

        # 7a) Calcolo dei valori giornalieri
        for giorno in giorni_lavorativi:
            ore_std = emp.ore_giornaliere  # cached_property del model Employee
            permessi_giorno = permessi_map[emp.id].get(giorno, [])

            # ore di permesso (ferie/exfest/rol/malattia/lutto/104) e straordinario
            ore_perm = sum(float(p.hours) for p in permessi_giorno if p.leave_type in ["ferie", "exfest", "rol", "malattia", "lutto", "104", "studio"])
            ore_extra = sum(float(p.hours) for p in permessi_giorno if p.leave_type == "straordinario")

            # ore effettivamente lavorate
            ore_lavorate = round(max(0, ore_std - ore_perm), 1)

            # popolo colonne O e S e accumulo totali
            righe["O"].append(ore_lavorate)
            righe["S"].append(ore_extra)
            righe["tot_O"] += ore_lavorate
            righe["tot_S"] += ore_extra

            # colonna P: etichetta permessi (tipi unici, ordine preservato)
            if permessi_giorno:
                tipi_unici = list(dict.fromkeys(
                    p.leave_type for p in permessi_giorno if p.leave_type != "straordinario"
                ))
                label = "".join(
                    "F"   if lt == "ferie" else
                    "RL"  if lt == "rol" else
                    "PF"  if lt == "exfest" else
                    "MA"  if lt == "malattia" else
                    "PL"  if lt == "lutto" else
                    "104" if lt == "104" else
                    "P1"  if lt == "studio" else ""
                    for lt in tipi_unici
                )
                righe["P"].append(label)
            else:
                righe["P"].append("")

            # colonna T: ticket mensa
            # Logica speciale: part-time al 50% esatto ha soglia 4h, tutti gli altri 5h
            soglia_ticket = 4 if emp.percentuale_part_time == 50 else 5
            ticket_ok = 1 if ore_lavorate >= soglia_ticket else 0
            righe["T"].append(ticket_ok)
            righe["tot_T"] += ticket_ok

        # 7b) Calcolo saldi iniziale, maturato, goduto e saldo finale con BalanceCalculator
        try:
            # Lazy import per evitare import circolari
            from . import services as old_services
            bal = old_services.BalanceCalculator(emp, anno, mese)
            saldi = bal.calculate()
        except (ImportError, AttributeError):
            # Fallback con BalanceService
            saldi = BalanceService.get_current_balance(emp, anno, mese)
#        print(f"{emp.user.username} - ferie maturate: {saldi['ferie']['maturate']}")        
        for tipo, vals in saldi.items():
            righe[f"inizio_{tipo}"]   = vals['inizio']
            righe[f"maturate_{tipo}"] = vals['maturate']
            righe[f"goduto_{tipo}"]   = vals['godute']
            righe[f"fine_{tipo}"]     = vals['fine']

        riepilogo.append(righe)
    
    # 8) Recupero la nota del riepilogo per il mese corrente
    try:
        nota_riepilogo = NoteRiepilogoMensile.objects.get(anno=anno, mese=mese)
        nota_esistente = nota_riepilogo.nota
    except NoteRiepilogoMensile.DoesNotExist:
        nota_esistente = ""

    # 9) Passaggio al template
    context = {
        "riepilogo": riepilogo,
        "giorni": giorni_lavorativi,
        "mese": mese,
        "anno": anno,
        "mese_nome": MONTHS_IT[mese],
        "mesi": [(k, v) for k, v in MONTHS_IT.items()],
        "nota_riepilogo": nota_esistente,
        "is_presenze_page": True,  # Flag per mostrare link riporto saldi in navbar
        "any_studio_attivo": any_studio_attivo,
    }
    return render(request, "presenze_riepilogo.html", context)


## Saldi INIZIALI

class SaldoInizialeView(LoginRequiredMixin, UserPassesTestMixin, View):
    template_name = 'saldo_iniziale.html'
    success_url = reverse_lazy('presenze_riepilogo')

    def test_func(self):
        return self.request.user.is_authenticated

    def get(self, request):
        oggi = date.today()
        mese_param = request.GET.get("mese", 1)
        # Gestione parametro mese che può essere sia un intero che una tupla serializzata
        try:
            if isinstance(mese_param, str) and mese_param.startswith('('):
                # Estrae il numero dalla tupla "(5, 'Maggio')" -> 5
                mese = int(mese_param.split(',')[0].replace('(', '').strip())
            else:
                mese = int(mese_param)
        except (ValueError, AttributeError):
            mese = 1
        
        try:
            anno = int(request.GET.get("anno", oggi.year))
        except (ValueError, TypeError):
            anno = oggi.year
        context = {
            "mesi": [(k, v) for k, v in MONTHS_IT.items()],
            "oggi": date.today(),
            "godute_map": {},
        }

        if mese and anno:
            mese = int(mese)
            anno = int(anno)
            data_rif = date(anno, mese, 1)

            # 1) raccolta dipendenti con filtro
            if request.user.is_superuser:
                # Admin può vedere tutti o filtrare per dipendente specifico
                dipendente_id = request.GET.get("dipendente")
                if dipendente_id and dipendente_id != "tutti":
                    dipendenti = Employee.objects.filter(id=dipendente_id)
                else:
                    dipendenti = Employee.objects.all()
            else:
                dipendenti = Employee.objects.filter(user=request.user)

            # 2) creo o copio i SaldoOre per ogni dipendente e tipo
            tipi = ['rol', 'exfest', 'ferie', 'studio']
            for emp in dipendenti:
                for tipo in tipi:
                    saldo_obj, created = SaldoOre.objects.get_or_create(
                        employee=emp,
                        tipo=tipo,
                        data_riferimento=data_rif,
                        defaults={'ore': 0, 'ore_godute': 0}
                    )
                    if created:
                        if mese == 1:
                            # A gennaio non c'è nulla prima: inizializza a zero
                            saldo_obj.ore = 0
                            saldo_obj.ore_godute = 0
                        else:
                            # Se non c'è gennaio, crealo
                            gennaio = date(anno, 1, 1)
                            saldo_gen, gen_created = SaldoOre.objects.get_or_create(
                                employee=emp,
                                tipo=tipo,
                                data_riferimento=gennaio,
                                defaults={'ore': 0, 'ore_godute': 0}
                            )
                            saldo_obj.ore = saldo_gen.ore
                            saldo_obj.ore_godute = 0
                        saldo_obj.origine = 'copiato'
                        saldo_obj.save()

            # 3) preparo il formset
            SaldoFormSet = modelformset_factory(
                SaldoOre, form=SaldoOreForm, extra=0, can_delete=False
            )
            qs = SaldoOre.objects.filter(
                data_riferimento=data_rif,
                employee__in=dipendenti
            ).order_by('employee__user__last_name')
            formset = SaldoFormSet(queryset=qs)


            # 4) nascondo i campi non editabili e forzo widget
            for form in formset:
                if mese == 1:
                    form.can_edit_ore = True
                    form.can_edit_manual = False
                    form.fields["ore"].widget = PreciseNumberInput(decimals=5)
                    form.fields["ore_godute"].widget = forms.HiddenInput()
                    form.fields["ore_godute"].required = False  # ✅ fix definitivo
                else:
                    form.can_edit_ore = False
                    form.can_edit_manual = True
                    form.fields["ore"].widget = forms.HiddenInput()
                    form.fields["ore_godute"].widget = PreciseNumberInput(decimals=5)
                    form.fields["ore"].required = False  # opzionale: evitare errori

            

            context["formset"] = formset

            # 5) costruisco la mappa delle ore godute (permessi) da inizio anno
            inizio_anno = date(anno, 1, 1)
            fine_mese = date(anno, mese, monthrange(anno, mese)[1])
            permessi = PermessiRichiesta.objects.filter(
                date__range=(inizio_anno, fine_mese)
            )
            godute_map = defaultdict(lambda: defaultdict(Decimal))
            for p in permessi:
                godute_map[p.employee_id][p.leave_type] += p.hours
            context["godute_map"] = godute_map

            # passo anno/mese per mantenere la selezione
            context["mese_sel"] = mese
            context["anno_sel"] = anno

            # Per admin: aggiungi lista dipendenti per filtro
            if request.user.is_superuser:
                all_dipendenti = Employee.objects.select_related('user').order_by('user__last_name')
                context["all_dipendenti"] = all_dipendenti
                context["dipendente_selezionato"] = request.GET.get("dipendente", "tutti")

        return render(request, self.template_name, context)

    def post(self, request):
        # 1) Riprendo mese/anno prima da POST (campi hidden), altrimenti da querystring
        try:
            mese = int(request.POST.get("mese") or request.GET.get("mese") or 0)
            anno = int(request.POST.get("anno") or request.GET.get("anno") or 0)
        except ValueError:
            raise Http404("Mese o anno non validi")

        if not (1 <= mese <= 12):
            raise Http404("Mese fuori range")

        data_rif = date(anno, mese, 1)

        # 2) Dipendenti (stessa logica del GET)
        if request.user.is_superuser:
            dipendente_id = request.GET.get("dipendente")
            if dipendente_id and dipendente_id != "tutti":
                dipendenti = Employee.objects.filter(id=dipendente_id)
            else:
                dipendenti = Employee.objects.all()
        else:
            dipendenti = Employee.objects.filter(user=request.user)

        # 3) Queryset e Formset
        qs = SaldoOre.objects.filter(
            data_riferimento=data_rif,
            employee__in=dipendenti
        )

        SaldoFormSet = modelformset_factory(
            SaldoOre, form=SaldoOreForm, extra=0, can_delete=False
        )
        formset = SaldoFormSet(request.POST, queryset=qs)

        if formset.is_valid():
            for form in formset:
                saldo = form.save(commit=False)
                orig = SaldoOre.objects.get(pk=saldo.pk)

                if saldo.data_riferimento.month == 1:
                    # A gennaio si possono modificare entrambi
                    saldo.ore = form.cleaned_data.get("ore") or 0
                    saldo.ore_godute = form.cleaned_data.get("ore_godute") or 0
                else:
                    # Negli altri mesi: ore resta invariato, salvo solo le godute
                    saldo.ore = orig.ore
                    saldo.ore_godute = form.cleaned_data.get("ore_godute") or 0

                if request.user.is_superuser or saldo.employee.user == request.user:
                    saldo.save()

            return redirect(self.success_url)


        # Se non valido, torno alla pagina con il formset e i parametri corretti
        context = {
            "formset": formset,
            "mesi": [(k, v) for k, v in MONTHS_IT.items()],
            "mese_sel": mese,
            "anno_sel": anno,
            "oggi": date.today(),
        }
        return render(request, self.template_name, context)


@login_required
@require_POST
def salva_nota_riepilogo(request):
    """
    Salva la nota del riepilogo mensile tramite AJAX.
    Accessibile solo ai superuser.
    """
    from django.http import JsonResponse

    # Verifica autorizzazione
    if not request.user.is_superuser:
        return JsonResponse({'error': 'Non autorizzato'}, status=403)

    try:
        anno = int(request.POST.get('anno'))
        mese = int(request.POST.get('mese'))
        nota = request.POST.get('nota', '').strip()

        # Validazione parametri
        if not (1 <= mese <= 12):
            return JsonResponse({'error': 'Mese non valido'}, status=400)
        if not (2020 <= anno <= 2050):
            return JsonResponse({'error': 'Anno non valido'}, status=400)

        # Salva o aggiorna la nota
        nota_obj, created = NoteRiepilogoMensile.objects.update_or_create(
            anno=anno,
            mese=mese,
            defaults={
                'nota': nota,
                'utente_modifica': request.user
            }
        )

        return JsonResponse({
            'success': True,
            'message': 'Nota salvata con successo',
            'nota': nota_obj.nota
        })

    except (ValueError, TypeError) as e:
        return JsonResponse({'error': f'Parametri non validi: {str(e)}'}, status=400)
    except Exception as e:
        logger.error(f"Errore nel salvataggio nota riepilogo: {str(e)}")
        return JsonResponse({'error': 'Errore interno del server'}, status=500)


@login_required
@require_POST
def riporta_saldi_dicembre_gennaio(request):
    """
    Copia i saldi finali di Dicembre come saldi iniziali di Gennaio dell'anno successivo.
    Accessibile solo ai superuser.
    Sovrascrive eventuali saldi già esistenti per Gennaio.
    """
    from django.http import JsonResponse
    from django.db import transaction
    from django.contrib import messages

    # Verifica autorizzazione
    if not request.user.is_superuser:
        messages.error(request, 'Non autorizzato: solo gli amministratori possono eseguire questa operazione.')
        return redirect('presenze_riepilogo')

    try:
        # Leggi parametri dal form
        anno = int(request.POST.get('anno'))
        mese = int(request.POST.get('mese'))

        # Validazione anno
        if not (2020 <= anno <= 2050):
            messages.error(request, f'Anno non valido: {anno}')
            return redirect('presenze_riepilogo')

        # Calcola anno successivo
        anno_successivo = anno + 1
        data_gennaio = date(anno_successivo, 1, 1)

        logger.info(f"Inizio riporto saldi da Dicembre {anno} a Gennaio {anno_successivo} - Utente: {request.user.username}")

        # Contatori per report
        dipendenti_processati = 0
        saldi_creati = 0
        saldi_aggiornati = 0
        errori = []

        # Ottieni tutti i dipendenti attivi
        dipendenti = Employee.objects.select_related('user').all()

        if not dipendenti.exists():
            messages.warning(request, 'Nessun dipendente trovato nel sistema.')
            return redirect('presenze_riepilogo')

        # Transazione atomica per garantire consistenza
        with transaction.atomic():
            # Per ogni dipendente
            for emp in dipendenti:
                try:
                    # Calcola i saldi finali di Dicembre tramite BalanceService
                    saldi_dicembre = BalanceService.get_current_balance(emp, anno, 12)

                    # Per ogni tipo di saldo (rol, exfest, ferie)
                    for tipo in ['rol', 'exfest', 'ferie', 'studio']:
                        # Ottieni il saldo finale di Dicembre
                        saldo_fine_dicembre = saldi_dicembre.get(tipo, {}).get('fine', Decimal('0'))

                        # Crea o aggiorna il record per Gennaio anno successivo
                        saldo_obj, created = SaldoOre.objects.update_or_create(
                            employee=emp,
                            tipo=tipo,
                            data_riferimento=data_gennaio,
                            defaults={
                                'ore': saldo_fine_dicembre,
                                'ore_godute': Decimal('0'),  # Azzera ore godute manuali
                                'origine': 'copiato'
                            }
                        )

                        if created:
                            saldi_creati += 1
                            logger.debug(f"Creato saldo {tipo} per {emp.user.username}: {saldo_fine_dicembre}h")
                        else:
                            saldi_aggiornati += 1
                            logger.debug(f"Aggiornato saldo {tipo} per {emp.user.username}: {saldo_fine_dicembre}h")

                    dipendenti_processati += 1

                except Exception as e:
                    errore_msg = f"Errore per {emp.user.get_full_name()}: {str(e)}"
                    errori.append(errore_msg)
                    logger.error(errore_msg)
                    continue

        # Invalida cache per anno successivo (per tutti i dipendenti)
        for emp in dipendenti:
            try:
                BalanceService.invalidate_cache(emp, anno_successivo)
            except Exception as e:
                logger.warning(f"Errore invalidazione cache per {emp.user.username}: {e}")

        # Messaggio di successo dettagliato
        if errori:
            messages.warning(
                request,
                f'Riporto saldi completato con alcuni errori:\n'
                f'✓ {dipendenti_processati}/{dipendenti.count()} dipendenti processati\n'
                f'✓ {saldi_creati} saldi creati, {saldi_aggiornati} saldi aggiornati\n'
                f'✗ {len(errori)} errori riscontrati (vedi log)'
            )
        else:
            messages.success(
                request,
                f'✓ Riporto saldi completato con successo!\n'
                f'• {dipendenti_processati} dipendenti processati\n'
                f'• {saldi_creati} saldi creati, {saldi_aggiornati} saldi aggiornati\n'
                f'• Saldi di Dicembre {anno} copiati in Gennaio {anno_successivo}'
            )

        logger.info(
            f"Riporto saldi completato - "
            f"Dipendenti: {dipendenti_processati}, "
            f"Creati: {saldi_creati}, "
            f"Aggiornati: {saldi_aggiornati}, "
            f"Errori: {len(errori)}"
        )

        # Redirect alla pagina presenze di Gennaio anno successivo
        return redirect(f"{reverse('presenze_riepilogo')}?anno={anno_successivo}&mese=1")

    except (ValueError, TypeError) as e:
        messages.error(request, f'Parametri non validi: {str(e)}')
        logger.error(f"Errore parametri riporto saldi: {str(e)}")
        return redirect('presenze_riepilogo')

    except Exception as e:
        messages.error(request, f'Errore durante il riporto saldi: {str(e)}')
        logger.error(f"Errore generale riporto saldi: {str(e)}", exc_info=True)
        return redirect('presenze_riepilogo')


## SALDI AJAX

@login_required
def saldi_ajax(request):
    """
    Endpoint AJAX per i saldi ore — usato dalla schermata inserimento permesso.
    GET params: employee_id (opzionale, solo superuser), mese, anno.
    """
    from django.http import JsonResponse
    import json as _json
    from . import services as svc

    oggi = date.today()
    try:
        mese = int(request.GET.get('mese', oggi.month))
        anno = int(request.GET.get('anno', oggi.year))
    except (ValueError, TypeError):
        return JsonResponse({'error': 'Parametri non validi'}, status=400)

    if not (1 <= mese <= 12) or not (2000 <= anno <= 2100):
        return JsonResponse({'error': 'Parametri fuori range'}, status=400)

    dipendenti_qs = Employee.objects.select_related('user').order_by('user__first_name', 'user__last_name')

    if request.user.is_superuser:
        employee_id = request.GET.get('employee_id')
        if employee_id:
            try:
                emps = [dipendenti_qs.get(pk=int(employee_id))]
            except (Employee.DoesNotExist, ValueError):
                return JsonResponse({'error': 'Dipendente non trovato'}, status=404)
        else:
            emps = list(dipendenti_qs)
    else:
        try:
            emps = [Employee.objects.get(user=request.user)]
        except Employee.DoesNotExist:
            return JsonResponse({'error': 'Dipendente non trovato'}, status=404)

    # La colonna Studio appare solo se almeno uno dei dipendenti restituiti ha studio attivo
    any_studio_attivo = any(emp.permesso_studio_attivo for emp in emps)

    employees_json = []
    for emp in emps:
        try:
            bal = svc.BalanceCalculator(emp, anno, mese)
            saldi = bal.calculate()
        except Exception:
            saldi = BalanceService.get_current_balance(emp, anno, mese)

        entry = {
            'id': emp.pk,
            'name': emp.user.get_full_name(),
            'rol':    {k: str(round(float(v), 2)) for k, v in saldi.get('rol', {}).items()},
            'exfest': {k: str(round(float(v), 2)) for k, v in saldi.get('exfest', {}).items()},
            'ferie':  {k: str(round(float(v), 2)) for k, v in saldi.get('ferie', {}).items()},
        }
        if emp.permesso_studio_attivo:
            entry['studio'] = {k: str(round(float(v), 2)) for k, v in saldi.get('studio', {}).items()}
        employees_json.append(entry)

    return JsonResponse({
        'mese': mese,
        'anno': anno,
        'any_studio_attivo': any_studio_attivo,
        'employees': employees_json,
    })


##  GESTIONE FESTIVITA

class GestioneFestivitaView(LoginRequiredMixin, UserPassesTestMixin, View):
    """
    View principale per gestione festività e permessi massivi.
    Mostra lista festività + form inserimento con range date + form permessi massivi.
    """
    template_name = 'festivita_gestione.html'

    def test_func(self):
        return self.request.user.is_superuser

    def get(self, request):
        # Ottieni anno dal parametro GET o usa anno corrente
        anno = int(request.GET.get('anno', date.today().year))

        # Form per inserimento festività
        form = FestivitaRangeForm()

        # Form per inserimento permessi massivi
        form_permessi = PermessiMassiviForm()

        # Lista festività esistenti filtrate per anno
        festivita_list = Festivita.objects.filter(
            models.Q(data__year=anno) | models.Q(ricorrente=True)
        ).order_by('data')

        # Raggruppa per tipo
        festivita_ricorrenti = festivita_list.filter(ricorrente=True)
        festivita_specifiche = festivita_list.filter(ricorrente=False)

        context = {
            'form': form,
            'form_permessi': form_permessi,
            'festivita_ricorrenti': festivita_ricorrenti,
            'festivita_specifiche': festivita_specifiche,
            'anno': anno,
            'is_festivita_page': True,  # Flag per navbar
        }

        return render(request, self.template_name, context)

    def post(self, request):
        anno = int(request.POST.get('anno', date.today().year))

        # Determina quale form è stato inviato
        if 'submit_festivita' in request.POST:
            # Form festività
            return self._gestisci_festivita(request, anno)
        elif 'submit_permessi' in request.POST:
            # Form permessi massivi
            return self._gestisci_permessi_massivi(request, anno)
        else:
            # Fallback: assume festivita
            return self._gestisci_festivita(request, anno)

    def _gestisci_festivita(self, request, anno):
        """Gestisce inserimento festività."""
        form = FestivitaRangeForm(request.POST)
        form_permessi = PermessiMassiviForm()

        if form.is_valid():
            try:
                festivita_create = self._crea_festivita_range(form.cleaned_data)

                # Messaggio successo
                count = len(festivita_create)
                if count == 1:
                    messages.success(
                        request,
                        f"✓ Festività '{form.cleaned_data['nome']}' aggiunta con successo!"
                    )
                else:
                    messages.success(
                        request,
                        f"✓ Aggiunte {count} festività '{form.cleaned_data['nome']}' "
                        f"dal {form.cleaned_data['data_inizio'].strftime('%d/%m/%Y')} "
                        f"al {form.cleaned_data['data_fine'].strftime('%d/%m/%Y')}"
                    )

                logger.info(
                    f"Utente {request.user.username} ha creato {count} festività: "
                    f"{form.cleaned_data['nome']}"
                )

                return redirect(f"{reverse('festivita_gestione')}?anno={anno}")

            except Exception as e:
                messages.error(request, f"Errore durante la creazione festività: {str(e)}")
                logger.error(f"Errore creazione festività: {e}", exc_info=True)

        # Se form non valido, ri-mostra con errori
        festivita_list = Festivita.objects.filter(
            models.Q(data__year=anno) | models.Q(ricorrente=True)
        ).order_by('data')

        context = {
            'form': form,
            'form_permessi': form_permessi,
            'festivita_ricorrenti': festivita_list.filter(ricorrente=True),
            'festivita_specifiche': festivita_list.filter(ricorrente=False),
            'anno': anno,
            'is_festivita_page': True,
        }

        return render(request, self.template_name, context)

    def _gestisci_permessi_massivi(self, request, anno):
        """Gestisce inserimento permessi massivi."""
        form = FestivitaRangeForm()
        form_permessi = PermessiMassiviForm(request.POST)

        if form_permessi.is_valid():
            try:
                # Estrai dati form
                data_inizio = form_permessi.cleaned_data['data_inizio']
                data_fine = form_permessi.cleaned_data.get('data_fine') or data_inizio
                ora_inizio = form_permessi.cleaned_data['ora_inizio']
                ora_fine = form_permessi.cleaned_data['ora_fine']
                leave_type = form_permessi.cleaned_data['leave_type']
                note = form_permessi.cleaned_data.get('note', '')
                tutti_dipendenti = form_permessi.cleaned_data.get('tutti_dipendenti', False)
                dipendenti_selezionati = form_permessi.cleaned_data.get('dipendenti')

                # Determina lista dipendenti
                if tutti_dipendenti:
                    dipendenti = Employee.objects.all()
                else:
                    dipendenti = dipendenti_selezionati

                # Contatori per report
                dipendenti_processati = 0
                permessi_totali = 0
                errori = []

                # Crea permessi per ogni dipendente usando PermessiService
                for emp in dipendenti:
                    try:
                        permessi_creati = PermessiService.crea_permesso_range(
                            employee=emp,
                            data_inizio=data_inizio,
                            data_fine=data_fine,
                            ora_inizio=ora_inizio,
                            ora_fine=ora_fine,
                            leave_type=leave_type,
                            note=note,
                            user=request.user
                        )

                        dipendenti_processati += 1
                        permessi_totali += len(permessi_creati)

                        # Invalida cache saldi
                        BalanceService.invalidate_cache(emp)

                        logger.info(
                            f"Creati {len(permessi_creati)} permessi {leave_type} "
                            f"per {emp.user.username} dal {data_inizio} al {data_fine}"
                        )

                    except CalendarioException as e:
                        errore_msg = f"{emp.user.get_full_name()}: {str(e)}"
                        errori.append(errore_msg)
                        logger.warning(f"Errore creazione permessi per {emp.user.username}: {e}")
                        continue

                # Messaggio di successo
                if errori:
                    messages.warning(
                        request,
                        f"⚠️ Permessi creati con alcuni errori:\n"
                        f"✓ {dipendenti_processati}/{len(dipendenti)} dipendenti processati\n"
                        f"✓ {permessi_totali} permessi totali creati\n"
                        f"✗ {len(errori)} errori: {'; '.join(errori[:3])}"
                        f"{'...' if len(errori) > 3 else ''}"
                    )
                else:
                    giorni_range = (data_fine - data_inizio).days + 1 if data_fine != data_inizio else 1
                    messages.success(
                        request,
                        f"✓ Permessi massivi creati con successo!\n"
                        f"• {dipendenti_processati} dipendenti processati\n"
                        f"• {permessi_totali} permessi totali creati\n"
                        f"• Range: {data_inizio.strftime('%d/%m/%Y')} - {data_fine.strftime('%d/%m/%Y')} "
                        f"({giorni_range} giorni)"
                    )

                logger.info(
                    f"Utente {request.user.username} ha creato permessi massivi: "
                    f"{dipendenti_processati} dipendenti, {permessi_totali} permessi totali"
                )

                return redirect(f"{reverse('festivita_gestione')}?anno={anno}")

            except Exception as e:
                messages.error(request, f"Errore durante la creazione permessi massivi: {str(e)}")
                logger.error(f"Errore creazione permessi massivi: {e}", exc_info=True)

        # Se form non valido, ri-mostra con errori
        festivita_list = Festivita.objects.filter(
            models.Q(data__year=anno) | models.Q(ricorrente=True)
        ).order_by('data')

        context = {
            'form': form,
            'form_permessi': form_permessi,
            'festivita_ricorrenti': festivita_list.filter(ricorrente=True),
            'festivita_specifiche': festivita_list.filter(ricorrente=False),
            'anno': anno,
            'is_festivita_page': True,
        }

        return render(request, self.template_name, context)

    @staticmethod
    def _crea_festivita_range(cleaned_data):
        """
        Crea festività per range di date.
        Se data_fine è None, crea solo una festività.
        """
        nome = cleaned_data['nome']
        data_inizio = cleaned_data['data_inizio']
        data_fine = cleaned_data.get('data_fine')
        ricorrente = cleaned_data['ricorrente']

        festivita_create = []

        if data_fine and data_fine != data_inizio:
            # Range multi-giorno
            delta_giorni = (data_fine - data_inizio).days + 1
            for i in range(delta_giorni):
                giorno = data_inizio + timedelta(days=i)
                festivita = Festivita.objects.create(
                    nome=nome,
                    data=giorno,
                    ricorrente=ricorrente
                )
                festivita_create.append(festivita)
        else:
            # Singola festività
            festivita = Festivita.objects.create(
                nome=nome,
                data=data_inizio,
                ricorrente=ricorrente
            )
            festivita_create.append(festivita)

        return festivita_create


class FestivitaUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """View per modificare una festività esistente."""
    model = Festivita
    form_class = FestivitaUpdateForm
    template_name = 'festivita_modifica.html'

    def test_func(self):
        return self.request.user.is_superuser

    def get_success_url(self):
        messages.success(self.request, "✓ Festività aggiornata con successo!")
        anno = self.request.GET.get('anno', date.today().year)
        return f"{reverse('festivita_gestione')}?anno={anno}"


class FestivitaDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    """View per eliminare una festività."""
    model = Festivita
    template_name = 'festivita_conferma_elimina.html'

    def test_func(self):
        return self.request.user.is_superuser

    def get_success_url(self):
        messages.success(self.request, "✓ Festività eliminata con successo!")
        anno = self.request.GET.get('anno', date.today().year)
        return f"{reverse('festivita_gestione')}?anno={anno}"


@login_required
def export_presenze_excel(request):
    """
    Genera e scarica un file Excel con il riepilogo presenze mensile.
    Include due fogli: presenze dettagliate e saldi ore.
    """
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    # 1) Estrazione anno e mese (stessa logica di calcola_presenze_mese)
    try:
        anno = int(request.GET.get("anno", date.today().year))
    except (ValueError, TypeError):
        anno = date.today().year

    mese_param = request.GET.get("mese", date.today().month)
    try:
        if isinstance(mese_param, str) and mese_param.startswith('('):
            mese = int(mese_param.split(',')[0].replace('(', '').strip())
        else:
            mese = int(mese_param)
    except (ValueError, AttributeError):
        mese = date.today().month

    # 2) Calcola dati presenze (riutilizzo logica esistente)
    start_date = date(anno, mese, 1)
    end_date = date(anno, mese, monthrange(anno, mese)[1])

    if request.user.is_superuser:
        dipendenti = Employee.objects.select_related("user").prefetch_related(
            Prefetch(
                'saldi',
                queryset=SaldoOre.objects.filter(
                    data_riferimento__year=anno,
                    data_riferimento__month__lte=mese
                ).order_by('-data_riferimento')
            )
        ).all()
    else:
        dipendenti = Employee.objects.filter(user=request.user).select_related("user").prefetch_related(
            Prefetch(
                'saldi',
                queryset=SaldoOre.objects.filter(
                    data_riferimento__year=anno,
                    data_riferimento__month__lte=mese
                ).order_by('-data_riferimento')
            )
        )

    # Flag per colonna P. Studio condizionale
    any_studio_attivo = dipendenti.filter(permesso_studio_attivo=True).exists()

    permessi = PermessiRichiesta.objects.filter(date__range=(start_date, end_date))
    festivita = Festivita.objects.all()

    # Dizionario festivi del mese: data -> nome festività
    festivita_dict = {}
    for f in festivita:
        if f.ricorrente:
            d = date(anno, f.data.month, f.data.day)
            festivita_dict[d] = f.nome
        elif f.data.year == anno and f.data.month == mese:
            festivita_dict[f.data] = f.nome

    giorni_festivi = set(festivita_dict.keys())

    giorni_lavorativi = [
        giorno for giorno in
        (start_date + timedelta(n) for n in range((end_date - start_date).days + 1))
        if giorno.weekday() < 5 and giorno not in giorni_festivi
    ]

    # Tutti i giorni del mese (inclusi weekend e festivi) per la visualizzazione Excel
    tutti_giorni_feriali = [
        giorno for giorno in
        (start_date + timedelta(n) for n in range((end_date - start_date).days + 1))
    ]

    permessi_map = defaultdict(lambda: defaultdict(list))
    for p in permessi:
        permessi_map[p.employee_id][p.date].append(p)

    riepilogo = []

    for emp in dipendenti:
        emp.refresh_from_db()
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

        for giorno in tutti_giorni_feriali:
            if giorno in giorni_festivi or giorno.weekday() >= 5:
                # Giorno festivo o weekend: celle vuote, nessun calcolo nei totali
                righe["O"].append(None)
                righe["S"].append(None)
                righe["P"].append(None)
                righe["T"].append(None)
                continue

            ore_std = emp.ore_giornaliere
            permessi_giorno = permessi_map[emp.id].get(giorno, [])

            ore_perm = sum(float(p.hours) for p in permessi_giorno if p.leave_type in ["ferie", "exfest", "rol", "malattia", "lutto", "104", "studio"])
            ore_extra = sum(float(p.hours) for p in permessi_giorno if p.leave_type == "straordinario")

            ore_lavorate = round(max(0, ore_std - ore_perm), 1)

            righe["O"].append(ore_lavorate)
            righe["S"].append(ore_extra)
            righe["tot_O"] += ore_lavorate
            righe["tot_S"] += ore_extra

            if permessi_giorno:
                label = "".join(
                    "F" if p.leave_type == "ferie" else
                    "RL" if p.leave_type == "rol" else
                    "PF" if p.leave_type == "exfest" else
                    "MA" if p.leave_type == "malattia" else
                    "PL" if p.leave_type == "lutto" else
                    "104" if p.leave_type == "104" else
                    "P1" if p.leave_type == "studio" else ""
                    for p in permessi_giorno if p.leave_type != "straordinario"
                )
                righe["P"].append(label)
            else:
                righe["P"].append("")

            # Ticket mensa: part-time al 50% esatto ha soglia 4h, tutti gli altri 5h
            soglia_ticket = 4 if emp.percentuale_part_time == 50 else 5
            ticket_ok = 1 if ore_lavorate >= soglia_ticket else 0
            righe["T"].append(ticket_ok)
            righe["tot_T"] += ticket_ok

        # Calcolo saldi
        try:
            from . import services as old_services
            bal = old_services.BalanceCalculator(emp, anno, mese)
            saldi = bal.calculate()
        except (ImportError, AttributeError):
            saldi = BalanceService.get_current_balance(emp, anno, mese)

        for tipo, vals in saldi.items():
            righe[f"inizio_{tipo}"] = vals['inizio']
            righe[f"maturate_{tipo}"] = vals['maturate']
            righe[f"goduto_{tipo}"] = vals['godute']
            righe[f"fine_{tipo}"] = vals['fine']

        riepilogo.append(righe)

    # 3) Crea workbook Excel
    wb = Workbook()

    # === FOGLIO 1: PRESENZE ===
    ws_presenze = wb.active
    ws_presenze.title = "Presenze"

    # Stili
    header_fill = PatternFill(start_color="e8e8e8", end_color="e8e8e8", fill_type="solid")
    header_font = Font(color="000000", bold=True, size=11)
    center_align = Alignment(horizontal="center", vertical="center")
    left_align = Alignment(horizontal="left", vertical="center")
    border_thin = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    # Colori righe
    fill_o = PatternFill(start_color="deedf8", end_color="deedf8", fill_type="solid")  # azzurro
    fill_s = PatternFill(start_color="E8EAED", end_color="E8EAED", fill_type="solid")  # grigio
    fill_p = PatternFill(start_color="FFF3CD", end_color="FFF3CD", fill_type="solid")  # giallo
    fill_t = PatternFill(start_color="D4EDDA", end_color="D4EDDA", fill_type="solid")  # verde
    fill_festivo_header = PatternFill(start_color="e8e8e8", end_color="e8e8e8", fill_type="solid")  # rosso scuro intestazione festivo
    fill_festivo_cella = PatternFill(start_color="FADBD8", end_color="FADBD8", fill_type="solid")   # rosa chiaro celle festivo
    fill_weekend_header = PatternFill(start_color="e8e8e8", end_color="e8e8e8", fill_type="solid")  # grigio scuro intestazione weekend
    fill_weekend_cella = PatternFill(start_color="FFF3CD", end_color="FFF3CD", fill_type="solid")   # grigio chiaro celle weekend

    # Intestazione: Titolo
    ws_presenze['A1'] = f"Presenze Citius - {MONTHS_IT[mese]} {anno}"
    ws_presenze['A1'].font = Font(bold=True, size=14)
    ws_presenze['A1'].alignment = left_align

    # === LEGENDA (righe 3-5) ===
    legenda_fill = PatternFill(start_color="e8e8e8", end_color="e8e8e8", fill_type="solid")
    legenda_font = Font(color="000000", bold=True, size=10)

    # Riga 1 legenda
    ws_presenze.cell(3, 2, "ROL").fill = legenda_fill
    ws_presenze.cell(3, 2).font = legenda_font
    ws_presenze.cell(3, 2).alignment = center_align
    ws_presenze.cell(3, 2).border = border_thin

    ws_presenze.cell(3, 3, "RL").fill = legenda_fill
    ws_presenze.cell(3, 3).font = legenda_font
    ws_presenze.cell(3, 3).alignment = center_align
    ws_presenze.cell(3, 3).border = border_thin

    ws_presenze.cell(3, 4, "Malattia").fill = legenda_fill
    ws_presenze.cell(3, 4).font = legenda_font
    ws_presenze.cell(3, 4).alignment = center_align
    ws_presenze.cell(3, 4).border = border_thin

    ws_presenze.cell(3, 5, "MA").fill = legenda_fill
    ws_presenze.cell(3, 5).font = legenda_font
    ws_presenze.cell(3, 5).alignment = center_align
    ws_presenze.cell(3, 5).border = border_thin

    # Riga 2 legenda
    ws_presenze.cell(4, 2, "Exfest").fill = legenda_fill
    ws_presenze.cell(4, 2).font = legenda_font
    ws_presenze.cell(4, 2).alignment = center_align
    ws_presenze.cell(4, 2).border = border_thin

    ws_presenze.cell(4, 3, "PF").fill = legenda_fill
    ws_presenze.cell(4, 3).font = legenda_font
    ws_presenze.cell(4, 3).alignment = center_align
    ws_presenze.cell(4, 3).border = border_thin

    ws_presenze.cell(4, 4, "P. Lutto").fill = legenda_fill
    ws_presenze.cell(4, 4).font = legenda_font
    ws_presenze.cell(4, 4).alignment = center_align
    ws_presenze.cell(4, 4).border = border_thin

    ws_presenze.cell(4, 5, "PL").fill = legenda_fill
    ws_presenze.cell(4, 5).font = legenda_font
    ws_presenze.cell(4, 5).alignment = center_align
    ws_presenze.cell(4, 5).border = border_thin

    # Riga 3 legenda
    ws_presenze.cell(5, 2, "Ferie").fill = legenda_fill
    ws_presenze.cell(5, 2).font = legenda_font
    ws_presenze.cell(5, 2).alignment = center_align
    ws_presenze.cell(5, 2).border = border_thin

    ws_presenze.cell(5, 3, "F").fill = legenda_fill
    ws_presenze.cell(5, 3).font = legenda_font
    ws_presenze.cell(5, 3).alignment = center_align
    ws_presenze.cell(5, 3).border = border_thin

    ws_presenze.cell(5, 4, "P. 104").fill = legenda_fill
    ws_presenze.cell(5, 4).font = legenda_font
    ws_presenze.cell(5, 4).alignment = center_align
    ws_presenze.cell(5, 4).border = border_thin

    ws_presenze.cell(5, 5, "104").fill = legenda_fill
    ws_presenze.cell(5, 5).font = legenda_font
    ws_presenze.cell(5, 5).alignment = center_align
    ws_presenze.cell(5, 5).border = border_thin

    # Riga 4 legenda (solo se permesso studio attivo)
    if any_studio_attivo:
        ws_presenze.cell(6, 2, "P. Studio").fill = legenda_fill
        ws_presenze.cell(6, 2).font = legenda_font
        ws_presenze.cell(6, 2).alignment = center_align
        ws_presenze.cell(6, 2).border = border_thin

        ws_presenze.cell(6, 3, "P1").fill = legenda_fill
        ws_presenze.cell(6, 3).font = legenda_font
        ws_presenze.cell(6, 3).alignment = center_align
        ws_presenze.cell(6, 3).border = border_thin

    # Intestazione: Giorni (riga 8, dopo la legenda)
    row = 8
    ws_presenze.cell(row, 1, "Dipendente").font = header_font
    ws_presenze.cell(row, 1).fill = header_fill
    ws_presenze.cell(row, 1).alignment = center_align
    ws_presenze.cell(row, 1).border = border_thin

    ws_presenze.cell(row, 2, "").font = header_font
    ws_presenze.cell(row, 2).fill = header_fill
    ws_presenze.cell(row, 2).border = border_thin

    col_offset = 3
    for i, giorno in enumerate(tutti_giorni_feriali):
        is_festivo = giorno in giorni_festivi
        is_weekend = giorno.weekday() >= 5
        if is_festivo:
            fill_header = fill_festivo_header
        elif is_weekend:
            fill_header = fill_weekend_header
        else:
            fill_header = header_fill
        cell = ws_presenze.cell(row, col_offset + i, giorno.day)
        cell.font = header_font
        cell.fill = fill_header
        cell.alignment = center_align
        cell.border = border_thin
        # Aggiunge commento con nome della festività
        if is_festivo:
            try:
                from openpyxl.comments import Comment
                nome_fest = festivita_dict.get(giorno, "Festivo")
                comment = Comment(nome_fest, "Sistema")
                comment.width = 160
                comment.height = 40
                cell.comment = comment
            except Exception:
                pass

    # Colonna totale
    tot_col = col_offset + len(tutti_giorni_feriali)
    ws_presenze.cell(row, tot_col, "Tot.").font = header_font
    ws_presenze.cell(row, tot_col).fill = header_fill
    ws_presenze.cell(row, tot_col).alignment = center_align
    ws_presenze.cell(row, tot_col).border = border_thin

    # Stile per note dipendente
    note_font = Font(size=9, italic=True, color="666666")

    # Dati presenze (iniziano dalla riga 8, dopo legenda e intestazione)
    current_row = 9
    for r in riepilogo:
        dipendente_nome = r['dipendente'].user.get_full_name()
        # Gestisce note: esclude "null", stringhe vuote e whitespace
        dipendente_note = r['dipendente'].note_dipendente
        if not dipendente_note or dipendente_note.lower() == "null" or not dipendente_note.strip():
            dipendente_note = ""

        # Riga O - Nome dipendente con note
        # Combina nome e note in una cella con interruzione di riga
        if dipendente_note:
            cell_value = f"{dipendente_nome}\n{dipendente_note}"
        else:
            cell_value = dipendente_nome

        cell_dipendente = ws_presenze.cell(current_row, 1, cell_value)
        cell_dipendente.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        cell_dipendente.border = border_thin

        # Merge celle verticali per il nome dipendente (righe O, S, P, T = 4 righe)
        start_row = current_row
        end_row = current_row + 3
        ws_presenze.merge_cells(start_row=start_row, start_column=1, end_row=end_row, end_column=1)

        # Imposta altezza riga leggermente maggiore se ci sono note
        if dipendente_note:
            ws_presenze.row_dimensions[start_row].height = 35  # Più alta per ospitare nome + note
        else:
            ws_presenze.row_dimensions[start_row].height = 20  # Altezza standard

        ws_presenze.cell(current_row, 2, "O").alignment = center_align
        ws_presenze.cell(current_row, 2).fill = fill_o
        ws_presenze.cell(current_row, 2).border = border_thin

        for i, val in enumerate(r['O']):
            giorno_i = tutti_giorni_feriali[i]
            is_festivo = giorno_i in giorni_festivi
            is_weekend = giorno_i.weekday() >= 5
            fill_cella = fill_festivo_cella if is_festivo else (fill_weekend_cella if is_weekend else fill_o)
            cell = ws_presenze.cell(current_row, col_offset + i, "" if val is None else val)
            cell.fill = fill_cella
            cell.alignment = center_align
            cell.border = border_thin

        ws_presenze.cell(current_row, tot_col, round(r['tot_O'], 1)).fill = fill_o
        ws_presenze.cell(current_row, tot_col).alignment = center_align
        ws_presenze.cell(current_row, tot_col).border = border_thin
        current_row += 1

        # Riga S (colonna 1 già merged)
        ws_presenze.cell(current_row, 2, "S").alignment = center_align
        ws_presenze.cell(current_row, 2).fill = fill_s
        ws_presenze.cell(current_row, 2).border = border_thin

        for i, val in enumerate(r['S']):
            giorno_i = tutti_giorni_feriali[i]
            is_festivo = giorno_i in giorni_festivi
            is_weekend = giorno_i.weekday() >= 5
            fill_cella = fill_festivo_cella if is_festivo else (fill_weekend_cella if is_weekend else fill_s)
            cell = ws_presenze.cell(current_row, col_offset + i, "" if val is None else val)
            cell.fill = fill_cella
            cell.alignment = center_align
            cell.border = border_thin

        ws_presenze.cell(current_row, tot_col, round(r['tot_S'], 1)).fill = fill_s
        ws_presenze.cell(current_row, tot_col).alignment = center_align
        ws_presenze.cell(current_row, tot_col).border = border_thin
        current_row += 1

        # Riga P (colonna 1 già merged)
        ws_presenze.cell(current_row, 2, "P").alignment = center_align
        ws_presenze.cell(current_row, 2).fill = fill_p
        ws_presenze.cell(current_row, 2).border = border_thin

        for i, val in enumerate(r['P']):
            giorno_i = tutti_giorni_feriali[i]
            is_festivo = giorno_i in giorni_festivi
            is_weekend = giorno_i.weekday() >= 5
            fill_cella = fill_festivo_cella if is_festivo else (fill_weekend_cella if is_weekend else fill_p)
            cell = ws_presenze.cell(current_row, col_offset + i, "" if val is None else val)
            cell.fill = fill_cella
            cell.alignment = center_align
            cell.border = border_thin

        ws_presenze.cell(current_row, tot_col, "").fill = fill_p
        ws_presenze.cell(current_row, tot_col).border = border_thin
        current_row += 1

        # Riga T (colonna 1 già merged)
        ws_presenze.cell(current_row, 2, "T").alignment = center_align
        ws_presenze.cell(current_row, 2).fill = fill_t
        ws_presenze.cell(current_row, 2).border = border_thin

        for i, val in enumerate(r['T']):
            giorno_i = tutti_giorni_feriali[i]
            is_festivo = giorno_i in giorni_festivi
            is_weekend = giorno_i.weekday() >= 5
            fill_cella = fill_festivo_cella if is_festivo else (fill_weekend_cella if is_weekend else fill_t)
            cell = ws_presenze.cell(current_row, col_offset + i, "" if val is None else val)
            cell.fill = fill_cella
            cell.alignment = center_align
            cell.border = border_thin

        ws_presenze.cell(current_row, tot_col, r['tot_T']).fill = fill_t
        ws_presenze.cell(current_row, tot_col).alignment = center_align
        ws_presenze.cell(current_row, tot_col).border = border_thin
        current_row += 1

        # Riga vuota separatore
        current_row += 1

    # Larghezza colonne automatica (A più larga per nome + note dipendente)
    ws_presenze.column_dimensions['A'].width = 35  # Aumentata per ospitare note (es. "parcheggio € 50,00")
    ws_presenze.column_dimensions['B'].width = 5
    for i in range(len(tutti_giorni_feriali) + 1):
        ws_presenze.column_dimensions[get_column_letter(col_offset + i)].width = 6

    # === FOGLIO 2: SALDI ORE ===
    ws_saldi = wb.create_sheet("Saldi Ore")

    # Intestazione saldi
    ws_saldi['A1'] = f"Saldi Ore - {MONTHS_IT[mese]} {anno}"
    ws_saldi['A1'].font = Font(bold=True, size=14)
    ws_saldi['A1'].alignment = left_align

    # Header tabella saldi (riga 3)
    row = 3
    headers = [
        "Dipendente",
        "ROL Anno Pr", "ROL Maturate", "ROL Godute", "ROL Fine",
        "ExFest Anno Pr", "ExFest Maturate", "ExFest Godute", "ExFest Fine",
        "Ferie Anno Pr", "Ferie Maturate", "Ferie Godute", "Ferie Fine",
    ]
    if any_studio_attivo:
        headers += ["P.Studio Anno Pr", "P.Studio Maturate", "P.Studio Godute", "P.Studio Fine"]

    border_thick_left = Border(
        left=Side(style='thick'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    for col_idx, header in enumerate(headers, start=1):
        cell = ws_saldi.cell(row, col_idx, header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center_align

        # Bordo spesso per separatori
        thick_header_cols = [1, 2, 6, 10]
        if any_studio_attivo:
            thick_header_cols.append(14)
        if col_idx in thick_header_cols:
            cell.border = border_thick_left
        else:
            cell.border = border_thin

    # Dati saldi
    current_row = 4
    for r in riepilogo:
        dipendente_nome = r['dipendente'].user.get_full_name()

        row_data = [
            dipendente_nome,
            float(r['inizio_rol']), float(r['maturate_rol']), float(r['goduto_rol']), float(r['fine_rol']),
            float(r['inizio_exfest']), float(r['maturate_exfest']), float(r['goduto_exfest']), float(r['fine_exfest']),
            float(r['inizio_ferie']), float(r['maturate_ferie']), float(r['goduto_ferie']), float(r['fine_ferie']),
        ]
        if any_studio_attivo:
            row_data += [float(r['inizio_studio']), float(r['maturate_studio']), float(r['goduto_studio']), float(r['fine_studio'])]

        for col_idx, value in enumerate(row_data, start=1):
            cell = ws_saldi.cell(current_row, col_idx, value)

            if col_idx == 1:
                cell.alignment = left_align
                cell.border = border_thin
            else:
                cell.alignment = center_align
                # Formattazione numero con 2 decimali
                if isinstance(value, (int, float)):
                    cell.number_format = '0.00'

                # Bordo spesso per separatori
                thick_data_cols = [2, 6, 10]
                if any_studio_attivo:
                    thick_data_cols.append(14)
                if col_idx in thick_data_cols:
                    cell.border = border_thick_left
                else:
                    cell.border = border_thin

        current_row += 1

    # Larghezza colonne saldi
    ws_saldi.column_dimensions['A'].width = 25
    max_saldi_col = 18 if any_studio_attivo else 14
    for col_idx in range(2, max_saldi_col):
        ws_saldi.column_dimensions[get_column_letter(col_idx)].width = 12

    # Freeze panes (blocca legenda + intestazioni)
    ws_presenze.freeze_panes = 'A9'  # Blocca fino alla riga 8 (legenda + intestazione)
    ws_saldi.freeze_panes = 'A4'

    # 4) Genera response HTTP
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    filename = f"presenze_citius_{MONTHS_IT[mese]}_{anno}.xlsx"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    wb.save(response)

    logger.info(f"Utente {request.user.username} ha scaricato Excel presenze {mese}/{anno}")

    return response


@login_required
def simulazione_permessi_pdf(request):
    """
    View che genera un PDF con la simulazione dei saldi ore su più mesi,
    aggiungendo ore simulate di ROL, ExFest e Ferie alle ore godute.
    """
    from weasyprint import HTML, CSS
    from django.template.loader import render_to_string
    import io

    if request.method == 'POST':
        form = SimulazionePermessiForm(request.POST)

        if form.is_valid():
            # Estrazione parametri
            mese_inizio = int(form.cleaned_data['mese_inizio'])
            anno_inizio = form.cleaned_data['anno_inizio']
            mese_fine = int(form.cleaned_data['mese_fine'])
            anno_fine = form.cleaned_data['anno_fine']

            ore_rol_simulate = form.cleaned_data.get('ore_rol_simulate') or Decimal('0')
            ore_exfest_simulate = form.cleaned_data.get('ore_exfest_simulate') or Decimal('0')
            ore_ferie_simulate = form.cleaned_data.get('ore_ferie_simulate') or Decimal('0')
            ore_studio_simulate = form.cleaned_data.get('ore_studio_simulate') or Decimal('0')

            # Calcolo lista di mesi da elaborare
            mesi_da_elaborare = []
            anno_corrente = anno_inizio
            mese_corrente = mese_inizio

            while (anno_corrente < anno_fine) or (anno_corrente == anno_fine and mese_corrente <= mese_fine):
                mesi_da_elaborare.append((anno_corrente, mese_corrente))
                mese_corrente += 1
                if mese_corrente > 12:
                    mese_corrente = 1
                    anno_corrente += 1

            # Determino dipendenti (superuser vede tutti, utente normale solo sé stesso)
            if request.user.is_superuser:
                dipendenti = Employee.objects.select_related("user").prefetch_related(
                    Prefetch(
                        'saldi',
                        queryset=SaldoOre.objects.filter(
                            data_riferimento__year__in=[anno_inizio, anno_fine]
                        ).order_by('-data_riferimento')
                    )
                ).all()
            else:
                dipendenti = Employee.objects.filter(user=request.user).select_related("user").prefetch_related(
                    Prefetch(
                        'saldi',
                        queryset=SaldoOre.objects.filter(
                            data_riferimento__year__in=[anno_inizio, anno_fine]
                        ).order_by('-data_riferimento')
                    )
                )

            # Flag per colonna P. Studio condizionale
            any_studio_attivo = dipendenti.filter(permesso_studio_attivo=True).exists()

            # Elaboro ogni mese
            risultati_mensili = []

            for anno, mese in mesi_da_elaborare:
                start_date = date(anno, mese, 1)
                end_date = date(anno, mese, monthrange(anno, mese)[1])

                # Carico permessi e festività
                permessi = PermessiRichiesta.objects.filter(date__range=(start_date, end_date))
                festivita = Festivita.objects.all()

                # Costruisco insieme giorni festivi
                giorni_festivi = {
                    date(anno, f.data.month, f.data.day) if f.ricorrente else f.data
                    for f in festivita
                    if f.ricorrente or (f.data.year == anno and f.data.month == mese)
                }

                # Giorni lavorativi
                giorni_lavorativi = [
                    giorno for giorno in
                    (start_date + timedelta(n) for n in range((end_date - start_date).days + 1))
                    if giorno.weekday() < 5 and giorno not in giorni_festivi
                ]

                # Mappo permessi
                permessi_map = defaultdict(lambda: defaultdict(list))
                for p in permessi:
                    permessi_map[p.employee_id][p.date].append(p)

                riepilogo_mese = []

                # Ciclo su dipendenti
                for emp in dipendenti:
                    emp.refresh_from_db()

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

                    # Calcolo valori giornalieri (come in calcola_presenze_mese)
                    for giorno in giorni_lavorativi:
                        ore_std = emp.ore_giornaliere
                        permessi_giorno = permessi_map[emp.id].get(giorno, [])

                        ore_perm = sum(float(p.hours) for p in permessi_giorno if p.leave_type in ["ferie", "exfest", "rol", "malattia", "lutto", "104", "studio"])
                        ore_extra = sum(float(p.hours) for p in permessi_giorno if p.leave_type == "straordinario")

                        ore_lavorate = round(max(0, ore_std - ore_perm), 1)

                        righe["O"].append(ore_lavorate)
                        righe["S"].append(ore_extra)
                        righe["tot_O"] += ore_lavorate
                        righe["tot_S"] += ore_extra

                        # Etichetta permessi
                        if permessi_giorno:
                            label = "".join(
                                "F" if p.leave_type == "ferie" else
                                "RL" if p.leave_type == "rol" else
                                "PF" if p.leave_type == "exfest" else
                                "MA" if p.leave_type == "malattia" else
                                "PL" if p.leave_type == "lutto" else
                                "104" if p.leave_type == "104" else
                                "P1" if p.leave_type == "studio" else ""
                                for p in permessi_giorno if p.leave_type != "straordinario"
                            )
                            righe["P"].append(label)
                        else:
                            righe["P"].append("")

                        # Ticket mensa: part-time al 50% esatto ha soglia 4h, tutti gli altri 5h
                        soglia_ticket = 4 if emp.percentuale_part_time == 50 else 5
                        ticket_ok = 1 if ore_lavorate >= soglia_ticket else 0
                        righe["T"].append(ticket_ok)
                        righe["tot_T"] += ticket_ok

                    # Calcolo saldi con BalanceCalculator
                    try:
                        from . import services as old_services
                        bal = old_services.BalanceCalculator(emp, anno, mese)
                        saldi = bal.calculate()
                    except (ImportError, AttributeError):
                        saldi = BalanceService.get_current_balance(emp, anno, mese)

                    # Aggiungo ore simulate alle ore godute
                    saldi['rol']['godute'] = Decimal(str(saldi['rol']['godute'])) + ore_rol_simulate
                    saldi['exfest']['godute'] = Decimal(str(saldi['exfest']['godute'])) + ore_exfest_simulate
                    saldi['ferie']['godute'] = Decimal(str(saldi['ferie']['godute'])) + ore_ferie_simulate
                    saldi['studio']['godute'] = Decimal(str(saldi['studio']['godute'])) + ore_studio_simulate

                    # Ricalcolo saldo finale con ore simulate
                    for tipo_sim in ['rol', 'exfest', 'ferie', 'studio']:
                        saldi[tipo_sim]['fine'] = (
                            Decimal(str(saldi[tipo_sim]['inizio'])) +
                            Decimal(str(saldi[tipo_sim]['maturate'])) -
                            saldi[tipo_sim]['godute']
                        )

                    for tipo, vals in saldi.items():
                        righe[f"inizio_{tipo}"] = vals['inizio']
                        righe[f"maturate_{tipo}"] = vals['maturate']
                        righe[f"goduto_{tipo}"] = vals['godute']
                        righe[f"fine_{tipo}"] = vals['fine']

                    riepilogo_mese.append(righe)

                # Aggiungo risultato del mese
                risultati_mensili.append({
                    'anno': anno,
                    'mese': mese,
                    'mese_nome': MONTHS_IT[mese],
                    'giorni': giorni_lavorativi,
                    'riepilogo': riepilogo_mese
                })

            # Calcolo conversione ore -> giorni (assumendo 8 ore/giorno standard)
            ORE_PER_GIORNO = Decimal('8.0')

            giorni_rol_simulate = (ore_rol_simulate / ORE_PER_GIORNO).quantize(Decimal('0.01'))
            giorni_exfest_simulate = (ore_exfest_simulate / ORE_PER_GIORNO).quantize(Decimal('0.01'))
            giorni_ferie_simulate = (ore_ferie_simulate / ORE_PER_GIORNO).quantize(Decimal('0.01'))
            giorni_studio_simulate = (ore_studio_simulate / ORE_PER_GIORNO).quantize(Decimal('0.01'))

            totale_ore_simulate = ore_rol_simulate + ore_exfest_simulate + ore_ferie_simulate + ore_studio_simulate
            totale_giorni_simulate = (totale_ore_simulate / ORE_PER_GIORNO).quantize(Decimal('0.01'))

            # Rendering template HTML per PDF
            context = {
                'risultati_mensili': risultati_mensili,
                'ore_rol_simulate': ore_rol_simulate,
                'ore_exfest_simulate': ore_exfest_simulate,
                'ore_ferie_simulate': ore_ferie_simulate,
                'ore_studio_simulate': ore_studio_simulate,
                'giorni_rol_simulate': giorni_rol_simulate,
                'giorni_exfest_simulate': giorni_exfest_simulate,
                'giorni_ferie_simulate': giorni_ferie_simulate,
                'giorni_studio_simulate': giorni_studio_simulate,
                'totale_ore_simulate': totale_ore_simulate,
                'totale_giorni_simulate': totale_giorni_simulate,
                'data_generazione': datetime.now().strftime('%d/%m/%Y %H:%M'),
                'any_studio_attivo': any_studio_attivo,
            }

            html_string = render_to_string('simulazione_permessi_pdf.html', context)

            # CSS personalizzato per PDF
            css_string = """
                @page {
                    size: A4 landscape;
                    margin: 0.8cm;
                }
                body {
                    font-family: Arial, sans-serif;
                    font-size: 9px;
                }
                table {
                    width: 100%;
                    border-collapse: collapse;
                    margin-bottom: 8px;
                    page-break-inside: avoid;
                }
                th, td {
                    border: 1px solid #444;
                    padding: 3px 4px;
                    text-align: center;
                    font-size: 8px;
                }
                th {
                    background-color: #c1c4c7;
                    color: white;
                    font-weight: bold;
                    padding: 4px;
                }
                h2 {
                    background-color: #c1c4c7;
                    color: white;
                    padding: 6px 10px;
                    margin: 0;
                    font-size: 12px;
                    page-break-after: avoid;
                }
                .info-simulazione {
                    background-color: #f8f9fa;
                    padding: 8px;
                    border: 1px solid #dee2e6;
                    margin-bottom: 10px;
                    page-break-inside: avoid;
                    page-break-after: avoid;
                }
                .info-simulazione table {
                    margin-bottom: 5px;
                    font-size: 9px;
                }
                .info-simulazione th,
                .info-simulazione td {
                    padding: 5px;
                    font-size: 9px;
                }
                .border-left-thick {
                    border-left: 2px solid #000 !important;
                }
            """

            # Genera PDF
            html = HTML(string=html_string)
            css = CSS(string=css_string)
            pdf_file = html.write_pdf(stylesheets=[css])

            # Risposta HTTP con PDF
            response = HttpResponse(pdf_file, content_type='application/pdf')
            filename = f"simulazione_permessi_{anno_inizio}_{mese_inizio}_to_{anno_fine}_{mese_fine}.pdf"
            response['Content-Disposition'] = f'attachment; filename="{filename}"'

            return response

    # Se GET o form non valido, torna alla pagina riepilogo
    return redirect('presenze_riepilogo')
