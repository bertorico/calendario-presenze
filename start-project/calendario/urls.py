from django.urls import path
from . import views




urlpatterns = [
    path('', views.saluto, name='saluto'),
]

