from django.shortcuts import render
from django.http import HttpResponse
from  django.template import loader


def index(request):
    template = loader.get_template('moviesite/index.html')
    return HttpResponse(template.render()) 

def render_login(request):
    template = loader.get_template('moviesite/login.html')
    return HttpResponse(template.render())