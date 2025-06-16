from django.shortcuts import render
from django.http import HttpResponse
from django.views.generic import TemplateView, ListView, CreateView
import calendar
from datetime import date, timedelta
from django.urls import reverse_lazy
from .models import *   
from collections import defaultdict
from django.db.models import Q
from django.utils.timezone import now


WEEKDAYS = ["Lunedì","Martedì","Mercoledì","Giovedì","Venerdì"]

MONTHS_IT = [
    "",  # per allineare 1-based index
    "Gennaio", "Febbraio", "Marzo", "Aprile", "Maggio", "Giugno",
    "Luglio", "Agosto", "Settembre", "Ottobre", "Novembre", "Dicembre"
]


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
     
        ## --------------------s  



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
        })
        return ctx



from datetime import time

class PermessiAddView(CreateView):
    model = PermessiRichiesta
    fields = ['employee', 'date', 'ora_inizio', 'ora_fine', 'leave_type', 'note']
    template_name = 'permessi_inserimento.html'
    success_url = reverse_lazy('calendar_month')

    def get_initial(self):
        initial = super().get_initial()
        data_str = self.request.GET.get('data')
        if data_str:
            try:
                initial['date'] = date.fromisoformat(data_str)
            except ValueError:
                pass

        # Imposta orario ferie di default
        initial['ora_inizio'] = time(8, 30)
        initial['ora_fine']   = time(17, 0)
        return initial



class PermessiListaView(ListView):
    model = PermessiRichiesta
    template_name = 'permessi_lista.html'
    paginate_by = 20

    def get_queryset(self):
        qs = super().get_queryset().select_related("employee__user")
        q = self.request.GET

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
        ctx["dipendenti"] = Employee.objects.select_related("user")
        ctx["mesi"] = range(1, 13)
        ctx["tipi"] = PermessiRichiesta.PERM_TYPE
        ctx["selected"] = self.request.GET
        return ctx

from django.views.generic import UpdateView, DeleteView
from django.urls import reverse

class PermessoUpdateView(UpdateView):
    model = PermessiRichiesta
    fields = ['employee', 'date', 'ora_inizio', 'ora_fine', 'leave_type', 'note']
    template_name = 'permessi_modifica.html'

    def get_success_url(self):
        return reverse('calendar_month')


class PermessoDeleteView(DeleteView):
    model = PermessiRichiesta
    template_name = 'permessi_conferma_elimina.html'

    def get_success_url(self):
        return reverse('calendar_month')
