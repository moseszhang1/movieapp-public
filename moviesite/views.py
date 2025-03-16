from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.http import HttpResponse
from django.template import loader
from django.views.decorators.csrf import csrf_exempt
from google.oauth2 import id_token
from google.auth.transport import requests
import os
from .forms import MovieImageUploadForm, UserProfileImageUploadForm, CollectionForm, MovieForm
from django.http import JsonResponse


def index(request):
    return render(request, 'moviesite/index.html')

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

def add_collection(request):
    return render(request, 'moviesite/add-collection.html')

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

#image upload
def movie_image_upload(request):
    if request.method == 'POST' and 'movie_image' in request.FILES:
        form = MovieImageUploadForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return HttpResponse("Movie image uploaded successfully!")
    else:
        form = MovieImageUploadForm()

    return render(request, 'upload_image.html', {'form': form})

# def user_profile_image_upload(request):
#     if request.method == 'POST' and 'profile_picture' in request.FILES:
#         form = UserProfileImageUploadForm(request.POST, request.FILES)
#         if form.is_valid():
#             form.save()
#             return redirect('home-patron')  # Redirect to the patron home page
#         else:
#             # If form is invalid, you can log errors or return them for debugging
#             return HttpResponse("Form is invalid: " + str(form.errors))
#     else:
#         form = UserProfileImageUploadForm()
#     return render(request, 'moviesite/home_patron.html', {'form': form})


def user_profile_image_upload(request):
    if request.method == 'POST' and 'profile_picture' in request.FILES:
        form = UserProfileImageUploadForm(request.POST, request.FILES)
        if form.is_valid():
            # Save the form (this stores the image in S3 via the model's save method)
            user = form.save()

            # Get the image URL from S3 (assuming the image is saved via the 'profile_picture' field)
            s3_url = user.profile_picture.url  # This gives you the URL of the uploaded image

            # Store the URL in the session for later use
            request.session['profile_picture_url'] = s3_url

            # Redirect to the patron home page
            return redirect('home-patron')
        else:
            # If form is invalid, you can log errors or return them for debugging
            return HttpResponse("Form is invalid: " + str(form.errors))
    else:
        form = UserProfileImageUploadForm()

    return render(request, 'moviesite/home_patron.html', {'form': form})

# @login_required(login_url='/login-patron/')
# def user_profile_image_upload(request):
#     if request.method == 'POST' and 'profile_picture' in request.FILES:
#         form = UserProfileImageUploadForm(request.POST, request.FILES, instance=request.user)
#         if form.is_valid():
#             user = request.user  # Get the logged-in user
#             user.profile_picture = form.cleaned_data['profile_picture']
#             user.save()
#
#             # Update session data
#             request.session['user_data']['profile_picture'] = user.profile_picture.url
#
#             return redirect('home-patron')  # Redirect to the patron home page
#         else:
#             return HttpResponse("Form is invalid: " + str(form.errors))
#     else:
#         form = UserProfileImageUploadForm()
#     return render(request, 'moviesite/home_patron.html', {'form': form})
#
# def user_profile_image_upload(request):
#     if request.method == 'POST':
#         image_url = request.POST.get('image_url')  # Get the S3 URL from the request
#         return JsonResponse({"image_url": image_url})  # Return the URL to the frontend

# create a collection
def add_collection(request):
    if request.method == 'POST':
        form = CollectionForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('home-librarian')  # Redirect to the librarian home page
        else:
            # If form is invalid, you can log errors or return them for debugging
            return HttpResponse("Form is invalid: " + str(form.errors))
    else:
        form = CollectionForm()
    return render(request, 'moviesite/add_collection.html', {'form': form})

# create a movie
def add_movie(request):
    if request.method == 'POST':
        form = MovieForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('home-librarian')  # Redirect to the librarian home page
        else:
            # If form is invalid, you can log errors or return them for debugging
            return HttpResponse("Form is invalid: " + str(form.errors))
    else:
        form = MovieForm()
    return render(request, 'moviesite/add_movie.html', {'form': form})


# index can render collections_homepage via button (in index.html)
# all pages should render collections_homepage via navbar (home_navbar.html, librarian_navbar.html, patron_navbar.html)
def collections_homepage(request):
    return render(request, 'moviesite/collections_homepage.html')