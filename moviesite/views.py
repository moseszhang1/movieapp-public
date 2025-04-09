from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render, redirect
from django.http import HttpResponse, HttpResponseForbidden
from django.template import loader
from django.views.decorators.csrf import csrf_exempt
from google.oauth2 import id_token
from google.auth.transport import requests
import os
from .forms import MovieImageUploadForm, PatronCollectionForm, UserProfileImageUploadForm, LibrarianCollectionForm, MovieForm, SearchForm, ReviewForm
from django.shortcuts import render
from .models import Collection, Movie, Collection, Review, User, Rental
from django.db.models import Avg, Count, Q
from django.utils import timezone

def index(request):
    return render(request, 'moviesite/index.html')

def login(request):
    return render(request, 'moviesite/login.html')

def login_patron(request):
    return render(request, 'moviesite/login_patron.html')

def login_librarian(request):
    return render(request, 'moviesite/login_librarian.html')

def rental_requests(request): #these are the requests that would show up on requests.html
    rental_requests = Rental.objects.filter(status='pending').select_related('movie', 'user')

    # Annotate each with how many OTHER requests exist for the same movie
    for rental in rental_requests:
        rental.other_requests_count = Rental.objects.filter(
            movie=rental.movie,
            status='pending'
        ).exclude(id=rental.id).count()

    approved_rentals = Rental.objects.filter(status='rented').select_related('movie', 'user')
    
    return render(request, 'moviesite/requests.html', {
        'rental_requests': rental_requests,
        'approved_rentals': approved_rentals,
    })


def approve_rental(request, rental_id):
    user_data = request.session.get("user_data")
    if not user_data:
        return redirect('login')
    custom_user = get_object_or_404(User, email=user_data['email'])

    if request.method == 'POST':
        rental = get_object_or_404(Rental, pk=rental_id)

        # Prevent double approving a rental
        if rental.movie.status == 'rented':
            return HttpResponse("This movie has already been rented by someone else.")

        rental.is_approved = True
        rental.status = 'rented'
        rental.rental_date = timezone.now()
        rental.approved_by = custom_user  
        rental.movie.status = 'rented'  
        rental.save()
        rental.movie.save()

        # Reject all other pending requests for the same movie
        Rental.objects.filter(
            movie=rental.movie,
            status='pending'
        ).exclude(id=rental.id).update(status='rejected', is_approved=False)

    return redirect('requests')

def end_immediately(request, rental_id):
    if request.method == 'POST':
        rental = get_object_or_404(Rental, pk=rental_id)
        rental.status = 'returned'
        rental.movie.status = 'available'  
        rental.save()
        rental.movie.save()
    return redirect('requests')

def rented_movies(request):
    user_data = request.session.get("user_data")
    if not user_data:
        return redirect('login')
    custom_user = get_object_or_404(User, email=user_data['email'])
    rented_movies = Rental.objects.filter(user=custom_user, status='rented')
    return render(request, 'moviesite/rented_movies.html', {
        'rented_movies': rented_movies,
        "user_role": get_user_role(request)
    })

def reject_rental(request, rental_id):
    if request.method == 'POST':
        rental = get_object_or_404(Rental, pk=rental_id)
        rental.status = 'rejected'
        rental.is_approved = False
        rental.save()
    return redirect('requests')

def request_rental(request, movie_id):
    if request.method == 'POST':
        movie = get_object_or_404(Movie, pk=movie_id)
        user_data = request.session.get("user_data")
        rental_period = request.POST.get("rental_period", 7)  # default to 7 days if not provided
        if not user_data:
            return redirect('login')
        custom_user = get_object_or_404(User, email=user_data['email'])

        # Check if there's already a pending or rented rental for this user & movie
        existing_rental = Rental.objects.filter(
            user=custom_user,
            movie=movie,
            status__in=['pending', 'rented']
        ).first()

        if existing_rental:
            return HttpResponse("You have already requested or rented this movie.")

        Rental.objects.create(
            movie=movie,
            user=custom_user,
            return_date=timezone.now() + timezone.timedelta(days=int(rental_period)),
            status='pending',
            request_date=timezone.now(),
        )

        return redirect('movie-details', id=movie_id) 

def edit_movie(request, id):
    movie = get_object_or_404(Movie, pk=id)

    if request.method == 'POST':
        form = MovieForm(request.POST, instance=movie)
        if form.is_valid():
            form.save()
            return redirect('movie-details', id=movie.movie_id)  
    else:
        form = MovieForm(instance=movie)

    return render(request, 'moviesite/edit_movie.html', {'form': form, 'movie': movie})

def delete_movie(request, id):
    movie = get_object_or_404(Movie, pk=id)

    if request.method == 'POST':
        movie.delete()
        return redirect('home-librarian')  # Redirect to the librarian home page

    return redirect('collections-homepage', id=id) 

def home_patron(request):
    user_data = request.session.get('user_data')
    form = UserProfileImageUploadForm()
    user_reviews = []

    if user_data:
        first_name = user_data.get("given_name", "")
        last_name = user_data.get("family_name", "")
        user = User.objects.filter(first_name=first_name, last_name=last_name).first()
        if user:
            user_reviews = Review.objects.filter(user=user).select_related('movie')

    return render(request, 'moviesite/home_patron.html', {
        'form': form,
        'user_reviews': user_reviews
    })

def home_librarian(request):
    return render(request, 'moviesite/home_librarian.html')

def add_collection(request):
    return render(request, 'moviesite/add-collection.html')

def view_movie(request, id):
    movie = Movie.objects.get(movie_id=id)

    patron_reviews = Review.objects.filter(movie=movie).select_related('user')
    avg_patron_rating = patron_reviews.aggregate(avg=Avg('rating'))['avg']
    if avg_patron_rating is not None: # convert avg rating to a string with 1 decimal for display
        avg_patron_rating = f"{avg_patron_rating:.1f}"

    user_data = request.session.get('user_data')
    user = None
    
    existing_review = None
    existing_rental = None
    review_form = None
    
    # only show rental form if user is logged in
    if user_data:
        first_name = user_data.get("given_name", "")
        last_name = user_data.get("family_name", "")
        user, created = User.objects.get_or_create(
            first_name=first_name,
            last_name=last_name,
            email=user_data.get("email")
        )

        # only show review form if user hasn't reviewed yet
        existing_review = Review.objects.filter(user=user, movie=movie).first()
        if not existing_review:
            review_form = ReviewForm()

        # Only show rent button if user hasn't requested/is renting
        existing_rental = Rental.objects.filter(
            user=user,
            movie=movie,
            status__in=['pending', 'rented']
        ).first()

    if request.method == 'POST' and user and not existing_review:
        review_form = ReviewForm(request.POST)
        if review_form.is_valid():
            review = review_form.save(commit=False)
            review.movie = movie
            review.user = user
            review.save()
            return redirect('movie-details', id=movie.movie_id)

    return render(request, 'moviesite/movie_details.html', {
        'movie': movie,
        'review_form': review_form,
        'existing_review': existing_review,
        'patron_reviews': patron_reviews,
        'avg_patron_rating': avg_patron_rating,
        'user_role': get_user_role(request),
        'existing_rental': existing_rental,
    })

def delete_review(request, review_id):
    review = get_object_or_404(Review, id=review_id)

    user_data = request.session.get('user_data', {})
    if review.user.first_name == user_data.get('given_name') and review.user.last_name == user_data.get('family_name'):
        review.delete()

        # Determine where to redirect from request origin
        next_url = request.POST.get('next', '')
        if next_url:
            return redirect(next_url)
        return redirect('movie-details', id=review.movie.movie_id)
    else:
        return HttpResponseForbidden("You can't delete someone else's review.")

@csrf_exempt
def auth_receiver_patron(request):
    """
    Google calls this URL after the user has signed in with their Google account.
    """
    token = request.POST['credential']

    try:
        user_data = id_token.verify_oauth2_token(
            token, requests.Request(), os.environ['GOOGLE_OAUTH_CLIENT_ID']
        )
    except ValueError:
        return HttpResponse(status=403)

    # In a real app, I'd also save any new user here to the database.
    # You could also authenticate the user here using the details from Google (https://docs.djangoproject.com/en/4.2/topics/auth/default/#how-to-log-a-user-in)
    # Create or update user with defaults
    user, created = User.objects.get_or_create(
        email=user_data['email'],
        defaults={
            'first_name': user_data.get('given_name', ''),
            'last_name': user_data.get('family_name', ''),
            'join_date': timezone.now(),
            'is_librarian': False
        }
    )

    if not created:
        # Make sure pre-migration users get updated fields
        if user.join_date is None:
            user.join_date = timezone.now()
        if user.is_librarian is None:
            user.is_librarian = False
        user.save()

    return redirect('home-patron')

@csrf_exempt
def auth_receiver_librarian(request):
    """
    Google calls this URL after the user has signed in with their Google account.
    """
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

    user, created = User.objects.get_or_create(
        email=user_data['email'],
        defaults={
            'first_name': user_data.get('given_name', ''),
            'last_name': user_data.get('family_name', ''),
            'join_date': timezone.now(),
            'is_librarian': True
        }
    )

    if not created:
        if user.join_date is None:
            user.join_date = timezone.now()
        if user.is_librarian is None:
            user.is_librarian = True
        user.save()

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

def get_user_role(request):
    user_data = request.session.get('user_data')
    user_role = None

    if user_data:
        email = user_data.get('email', '')
        if 'librarian' in email:
            user_role = 'librarian'
        else:
            user_role = 'patron'
    
    return user_role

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
        'form': form,
        'user_role': get_user_role(request)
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

def librarian_collections(request):
    
    user_collections = Collection.objects.filter()
    
    return render(request, 'moviesite/librarian_collections.html', {
        'user_collections': user_collections
    })