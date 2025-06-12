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

class AttendanceCreateView(CreateView):
    model = Attendance
    fields = ['employee', 'date', 'check_in', 'check_out', 'note']
    template_name = 'attendance_form.html'
    success_url = reverse_lazy('attendance_list')

    def get_initial(self):
        initial = super().get_initial()
        # pre-imposta la data dalla querystring ?date=YYYY-MM-DD
        qd = self.request.GET.get('date')
        if qd:
            initial['date'] = qd
        return initial



class AttendanceListView(ListView):
    model = Attendance
    template_name = 'attendance_list.html'
    paginate_by = 20



class EventListView(ListView):
    model = Event
    template_name = 'event_list.html'
    paginate_by = 20

class EventCreateView(CreateView):
    model = Event
    fields = ['title', 'start', 'end', 'description']
    template_name = 'event_form.html'
    success_url = reverse_lazy('event_list')


