from django.shortcuts import render
from django.http import HttpResponse

# Create your views here.

def saluto(request):
    return HttpResponse("<h1>AAAAAAAAAAAAAAA</h1>")