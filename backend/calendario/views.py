from django.shortcuts import render
from django.http import HttpResponse
from django.views.generic import TemplateView, ListView, CreateView
import calendar
import datetime
from django.urls import reverse_lazy
from .models import *


WEEKDAYS = ["Lunedì","Martedì","Mercoledì","Giovedì","Venerdì","Sabato","Domenica"]




class CalendarView(TemplateView):
    template_name = 'calendar_month.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        # anno e mese correnti (si possono anche prendere da GET?yyyy?mm)
        today = datetime.date.today()
        year  = int(self.request.GET.get('year',  today.year))
        month = int(self.request.GET.get('month', today.month))

        # genera le settimane del mese
        cal = calendar.Calendar(firstweekday=0)
        month_days = cal.monthdatescalendar(year, month)

        # contesto per prev/next
        prev_month = (datetime.date(year, month, 1) - datetime.timedelta(days=1))
        next_month = (datetime.date(year, month, calendar.monthrange(year,month)[1]) + datetime.timedelta(days=1))

        ctx.update({
            'month_days': month_days,
            'year': year,
            'month': month,
            'prev_year': prev_month.year,
            'prev_month': prev_month.month,
            'next_year': next_month.year,
            'next_month': next_month.month,
            'weekdays': WEEKDAYS,
        })
        return ctx



class PermessiAddView(CreateView):
    model        = PermessiRichiesta
    fields       = ['employee','date','hours','leave_type','note']
    template_name= 'permessi_inserimento.html'
    success_url  = reverse_lazy('permessi_lista')


class PermessiListaView(ListView):
    model         = PermessiRichiesta
    template_name = 'permessi_lista.html'
    paginate_by   = 20