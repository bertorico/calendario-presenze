from django.urls import path
from . import views




urlpatterns = [
    path('attendance/', views.AttendanceListView.as_view(), name='attendance_list'),
    path('attendance/add/', views.AttendanceCreateView.as_view(), name='attendance_add'),
    path('events/', views.EventListView.as_view(), name='event_list'),
    path('events/add/', views.EventCreateView.as_view(), name='event_add'),
    path('calendar/', views.CalendarView.as_view(), name='calendar_month'),
]