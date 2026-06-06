from django.urls import path
from . import views




urlpatterns = [
    path('', views.CalendarView.as_view(), name='calendar_month'),
    path('permessi/',         views.PermessiListaView.as_view(),     name='permessi_lista'),
    path('permessi/add/',     views.PermessiAddView.as_view(),   name='permesso_inserimento'),
    path('permessi/saldi-ajax/', views.saldi_ajax, name='saldi_ajax'),
    path('permessi/<int:pk>/edit/',   views.PermessoUpdateView.as_view(),   name='permesso_modifica'),
    path('permessi/<int:pk>/delete/', views.PermessoDeleteView.as_view(),  name='permesso_elimina'),
    path("presenze/", views.calcola_presenze_mese, name="presenze_riepilogo"),
    path("presenze/export-excel/", views.export_presenze_excel, name="export_presenze_excel"),
    path("presenze/salva-nota/", views.salva_nota_riepilogo, name="salva_nota_riepilogo"),
    path("presenze/riporta-saldi/", views.riporta_saldi_dicembre_gennaio, name="riporta_saldi_dicembre_gennaio"),
    path('saldo/', views.SaldoInizialeView.as_view(), name='saldo_iniziale'),
    path('permessi/elimina-multipli/', views.elimina_permessi_multipli, name='permessi_elimina_multipli'),
    path('festivita/', views.GestioneFestivitaView.as_view(), name='festivita_gestione'),
    path('festivita/<int:pk>/edit/', views.FestivitaUpdateView.as_view(), name='festivita_modifica'),
    path('festivita/<int:pk>/delete/', views.FestivitaDeleteView.as_view(), name='festivita_elimina'),
    path('presenze/simulazione-pdf/', views.simulazione_permessi_pdf, name='simulazione_permessi_pdf'),

]