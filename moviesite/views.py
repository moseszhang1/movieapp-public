from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render, redirect
from django.http import HttpResponse, HttpResponseForbidden
from django.template import loader
from django.views.decorators.csrf import csrf_exempt
from google.oauth2 import id_token
from google.auth.transport import requests
import os
from .forms import EditRequestForm, MovieImageUploadForm, PatronCollectionForm, UserProfileImageUploadForm, LibrarianCollectionForm, MovieForm, SearchForm, RequestCollectionForm
from django.shortcuts import render
from .models import Collection, CollectionRequest, Movie, Collection
from django.db.models import Q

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

def view_movie(request, id):
    movie = Movie.objects.get(movie_id=id)
    return render(request, 'moviesite/movie_details.html', {'movie': movie})

def request_collection(request, id):
    user_data = request.session.get('user_data', {})
    collection = get_object_or_404(Collection, pk=id)
    if request.method == 'POST':
        form = RequestCollectionForm(request.POST)
        if form.is_valid():
            req = form.save(commit=False)
            req.patron = user_data.get('email', 'anonymous@example.com')
            req.collection = collection
            req.save()
            # Must call save_m2m() after saving when using commit=False
            form.save_m2m()
            return redirect('home-patron')  # Redirect to the patron home page
        else:
            # If form is invalid, you can log errors or return them for debugging
            return HttpResponse("Form is invalid: " + str(form.errors))
    else:
        form = RequestCollectionForm()
    collection = Collection.objects.get(id=id)
    return render(request, 'moviesite/request_collection.html', {'form': form, 'collection': collection})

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
            #save the form
            user = form.save()

            #get the image URL from S3
            s3_url = user.profile_picture.url  # This gives you the URL of the uploaded image

            #store the URL in the session for later use
            request.session['profile_picture_url'] = s3_url

            #redirect to the patron home page
            return redirect('home-patron')
        else:
            return HttpResponse("Form is invalid: " + str(form.errors))
    else:
        form = UserProfileImageUploadForm()

    return render(request, 'moviesite/home_patron.html', {'form': form})

# create a collection
def add_collection_patron(request):
    user_data = request.session.get('user_data', {})
    if request.method == 'POST':
        form = PatronCollectionForm(request.POST)
        if form.is_valid():
            collection = form.save(commit=False)
            collection.creator = user_data.get('email', 'anonymous@example.com')
            collection.save()
            # Must call save_m2m() after saving when using commit=False
            form.save_m2m()
            return redirect('home-patron')  # Redirect to the patron home page
        else:
            # If form is invalid, you can log errors or return them for debugging
            return HttpResponse("Form is invalid: " + str(form.errors))
    else:
        form = PatronCollectionForm()
    return render(request, 'moviesite/add_collection_patron.html', {'form': form})

# create a collection
def add_collection_librarian(request):
    user_data = request.session.get('user_data', {})
    if request.method == 'POST':
        form = LibrarianCollectionForm(request.POST)
        if form.is_valid():
            collection = form.save(commit=False)
            collection.creator = user_data['email']
            collection.save()
            # Must call save_m2m() after saving when using commit=False
            form.save_m2m()
            return redirect('home-librarian')  # Redirect to the librarian home page
        else:
            # If form is invalid, you can log errors or return them for debugging
            return HttpResponse("Form is invalid: " + str(form.errors))
    else:
        form = LibrarianCollectionForm()
    return render(request, 'moviesite/add_collection_librarian.html', {'form': form})

# create a movie
def add_movie(request):
    if request.method == 'POST' and 'image' in request.FILES:
        form = MovieForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect('home-librarian')  # Redirect to the librarian home page
        else:
            # If form is invalid, you can log errors or return them for debugging
            return HttpResponse("Form is invalid: " + str(form.errors))
    else:
        form = MovieForm()
    return render(request, 'moviesite/add_movie.html', {'form': form})


def collections_homepage(request):
    form = SearchForm(request.GET)
    query = request.GET.get('query', '')

    # If there's a search query, filter by any Movie whose title contains the query
    if query:
        collections = Collection.objects.prefetch_related("movies").filter(
            movies__title__icontains=query
        ).distinct()
    else:
        collections = Collection.objects.prefetch_related("movies").all()

    # Attach a *separate* attribute for the filtered movies
    for collection in collections:
        if query:
            collection.filtered_movies = collection.movies.filter(title__icontains=query)
        else:
            collection.filtered_movies = collection.movies.all()

    return render(request, 'moviesite/collections_homepage.html', {
        'collections': collections,
        'form': form
    })

def edit_collection_patron(request, collection_id):
    collection = get_object_or_404(Collection, pk=collection_id)
    
    # If you store user email in session like request.session['user_data']['email'],
    # and the Collection model's 'creator' is also stored as an email, 
    # you can check if they match. For example:
    current_user_email = request.session.get('user_data', {}).get('email', None)
    if collection.creator != current_user_email:
        # The user is not the creator, forbid access or redirect
        return HttpResponseForbidden("You are not allowed to edit this collection.")
    
    if request.method == 'POST':
        form = PatronCollectionForm(request.POST, instance=collection)
        if form.is_valid():
            form.save()
            return redirect('patron-collections')  # or wherever you want to go
    else:
        form = PatronCollectionForm(instance=collection)
    
    return render(request, 'moviesite/edit_collection_patron.html', {'form': form, 'collection': collection})

def delete_collection_patron(request, collection_id):
    collection = get_object_or_404(Collection, pk=collection_id)
    
    current_user_email = request.session.get('user_data', {}).get('email', None)
    if collection.creator != current_user_email:
        # The user is not the creator, forbid access or redirect
        return HttpResponseForbidden("You are not allowed to delete this collection.")
    
    if request.method == 'POST':
        collection.delete()
        return redirect('patron-collections')  # or wherever you want to go
    
    return render(request, 'moviesite/delete_collection_patron.html', {'collection': collection})


def edit_collection_librarian(request, collection_id):
    collection = get_object_or_404(Collection, pk=collection_id)
    
    if request.method == 'POST':
        form = LibrarianCollectionForm(request.POST, instance=collection)
        if form.is_valid():
            form.save()
            return redirect('librarian-collections')  # or wherever you want to go
    else:
        form = LibrarianCollectionForm(instance=collection)
    
    return render(request, 'moviesite/edit_collection_librarian.html', {'form': form, 'collection': collection})


def delete_collection_librarian(request, collection_id):
    collection = get_object_or_404(Collection, pk=collection_id)
    
    if request.method == 'POST':
        collection.delete()
        return redirect('librarian-collections')  # or wherever you want to go
    
    return render(request, 'moviesite/delete_collection_librarian.html', {'collection': collection})

def patron_collections(request):
    # Retrieve the user email from session
    user_email = request.session.get('user_data', {}).get('email', None)
    
    if not user_email:
        # If there's no email in the session, the user isn't logged in
        return HttpResponseForbidden("You must be logged in to view your collections.")
    
    # Get all collections created by this user
    user_collections = Collection.objects.filter(creator=user_email)
    
    return render(request, 'moviesite/patron_collections.html', {
        'user_collections': user_collections
    })

def patron_requests(request):
    # Retrieve the user email from session
    user_email = request.session.get('user_data', {}).get('email', None)
    
    if not user_email:
        # If there's no email in the session, the user isn't logged in
        return HttpResponseForbidden("You must be logged in to view your requests.")
    
    # Get all collections created by this user
    patron_requests = CollectionRequest.objects.filter(patron=user_email)
    
    return render(request, 'moviesite/patron_requests.html', {
        'patron_requests': patron_requests
    })

def librarian_collections(request):
    
    user_collections = Collection.objects.filter()
    
    return render(request, 'moviesite/librarian_collections.html', {
        'user_collections': user_collections
    })

def librarian_requests(request):
    query = request.GET.get('q')
    if query:
        librarian_requests = CollectionRequest.objects.filter(
            Q(collection__title__icontains=query) | 
            Q(patron__icontains=query) | 
            Q(status__icontains=query)
        )
    else:
        librarian_requests = CollectionRequest.objects.all()

    return render(request, 'moviesite/librarian_requests.html', {
        'librarian_requests': librarian_requests
    })

def edit_request(request, request_id):
    req = get_object_or_404(CollectionRequest, pk=request_id)
    
    if request.method == 'POST':
        form = EditRequestForm(request.POST, instance=req)
        if form.is_valid():
            form.save()
            collection = req.collection

            # If status is accepted, add the patron to users_allowed
            if req.status == CollectionRequest.ACCEPTED:
                if req.patron not in collection.users_allowed:
                    collection.users_allowed.append(req.patron)
            # If status is any value other than accepted, remove the patron if present
            else:
                if req.patron in collection.users_allowed:
                    collection.users_allowed.remove(req.patron)

            collection.save()

            return redirect('librarian-requests')
    else:
        form = EditRequestForm(instance=req)
    
    return render(request, 'moviesite/edit_request.html', {'form': form, 'request': req})