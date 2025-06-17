from django.urls import path
from . import views




urlpatterns = [
    path('', views.CalendarView.as_view(), name='calendar_month'),
    path('permessi/',         views.PermessiListaView.as_view(),     name='permessi_lista'),
    path('permessi/add/',     views.PermessiAddView.as_view(),   name='permesso_inserimento'),
    path('permessi/<int:pk>/edit/',   views.PermessoUpdateView.as_view(),   name='permesso_modifica'),
    path('permessi/<int:pk>/delete/', views.PermessoDeleteView.as_view(),  name='permesso_elimina'),
    path("ticket/", views.calcola_ticket_mese, name="ticket_riepilogo"),
    path('saldo/', views.SaldoOreCreateView.as_view(), name='saldo_aggiungi'),


]