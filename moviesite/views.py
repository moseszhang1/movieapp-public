from django.shortcuts import render
from django.http import HttpResponse
from  django.template import loader


def index(request):
    return render(request, 'moviesite/index.html')

def render_login(request):
    return render(request, 'moviesite/login.html')