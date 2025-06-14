from django.urls import path
from . import views




urlpatterns = [
    path('', views.CalendarView.as_view(), name='calendar_month'),
    path('permessi/',         views.PermessiListaView.as_view(),     name='permessi_lista'),
    path('permessi/add/',     views.PermessiAddView.as_view(),   name='permesso_inserimento'),
]