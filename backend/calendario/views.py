from django.shortcuts import render
from django.http import HttpResponse
from django.views.generic import ListView, CreateView
from django.urls import reverse_lazy
from .models import Attendance, Event

class AttendanceListView(ListView):
    model = Attendance
    template_name = 'attendance_list.html'
    paginate_by = 20

class AttendanceCreateView(CreateView):
    model = Attendance
    fields = ['employee', 'date', 'check_in', 'check_out', 'note']
    template_name = 'attendance_form.html'
    success_url = reverse_lazy('attendance_list')

class EventListView(ListView):
    model = Event
    template_name = 'event_list.html'
    paginate_by = 20

class EventCreateView(CreateView):
    model = Event
    fields = ['title', 'start', 'end', 'description']
    template_name = 'event_form.html'
    success_url = reverse_lazy('event_list')