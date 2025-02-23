from django.shortcuts import render, redirect
from django.http import HttpResponse
from django.template import loader
from django.views.decorators.csrf import csrf_exempt
from google.oauth2 import id_token
from google.auth.transport import requests
import os


def index(request):
    template = loader.get_template('moviesite/index.html')
    return HttpResponse(template.render()) 

def login(request):
    return render(request, 'moviesite/login.html')

def login_patron(request):
    return render(request, 'moviesite/login_patron.html')

def login_librarian(request):
    return render(request, 'moviesite/login_librarian.html')


def home_patron(request):
    return render(request, 'moviesite/home_patron.html')

def home_librarian(request):
    return render(request, 'moviesite/home_librarian.html')

@csrf_exempt
def auth_receiver_patron(request):
    """
    Google calls this URL after the user has signed in with their Google account.
    """
    print('Inside')
    token = request.POST['credential']

    try:
        user_data = id_token.verify_oauth2_token(
            token, requests.Request(), os.environ['GOOGLE_OAUTH_CLIENT_ID']
        )
    except ValueError:
        return HttpResponse(status=403)

    # In a real app, I'd also save any new user here to the database.
    # You could also authenticate the user here using the details from Google (https://docs.djangoproject.com/en/4.2/topics/auth/default/#how-to-log-a-user-in)
    request.session['user_data'] = user_data

    return redirect('home-patron')

@csrf_exempt
def auth_receiver_librarian(request):
    """
    Google calls this URL after the user has signed in with their Google account.
    """
    print('Inside')
    token = request.POST['credential']

    try:
        user_data = id_token.verify_oauth2_token(
            token, requests.Request(), os.environ['GOOGLE_OAUTH_CLIENT_ID']
        )
    except ValueError:
        return HttpResponse(status=403)

    # In a real app, I'd also save any new user here to the database.
    # You could also authenticate the user here using the details from Google (https://docs.djangoproject.com/en/4.2/topics/auth/default/#how-to-log-a-user-in)
    request.session['user_data'] = user_data

    return redirect('home-librarian')

def sign_out(request):
    del request.session['user_data']
    return redirect('login')