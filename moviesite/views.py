from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render, redirect
from django.http import HttpResponse, HttpResponseForbidden
from django.template import loader
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from google.oauth2 import id_token
from google.auth.transport import requests
import os, random
from .forms import EditRequestForm, MovieImageUploadForm, PatronCollectionForm, UserProfileImageUploadForm, LibrarianCollectionForm, MovieForm, SearchForm, RequestCollectionForm, ReviewForm
from .models import Collection, CollectionRequest, Movie, Collection, Review, User, Rental
from django.db.models import Avg, Count, Q
from django.utils import timezone
from django.db.models import Q
from .models import MovieGalleryImage


def index(request):
    return render(request, 'moviesite/index.html')

# LOGGING IN

def login(request):
    return render(request, 'moviesite/login.html')

def request_collection(request, id):
    # get session email (or fallback)
    user_data = request.session.get('user_data', {})
    email = user_data.get('email', 'anonymous@example.com')

    collection = get_object_or_404(Collection, pk=id)

    # Check for an existing "open" (pending) request
    pending = CollectionRequest.objects.filter(
        collection=collection,
        patron=email,
        status=CollectionRequest.PENDING
    ).exists()

    accepted = CollectionRequest.objects.filter(
        collection=collection,
        patron=email,
        status=CollectionRequest.ACCEPTED
    ).exists()

    denied = CollectionRequest.objects.filter(
        collection=collection,
        patron=email,
        status=CollectionRequest.DENIED
    ).exists()

    # If they already have a pending request, block any POST and skip form-creation
    if pending:
        if request.method == 'POST':
            return HttpResponse("You already have a pending request for this collection.", status=400)
        # GET: just render the page with a flag so the template can show a message
        return render(request, 'moviesite/request_collection.html', {
            'collection': collection,
            'already_requested': True,
        })
    elif accepted:
        if request.method == 'POST':
            return HttpResponse("Your request has already been accepted.", status=400)
        # GET: just render the page with a flag so the template can show a message
        return render(request, 'moviesite/request_collection.html', {
            'collection': collection,
            'already_requested': True,
        })
    elif denied:
        if request.method == 'POST':
            return HttpResponse("Your request has been denied.", status=400)
        # GET: just render the page with a flag so the template can show a message
        return render(request, 'moviesite/request_collection.html', {
            'collection': collection,
            'already_requested': True,
        })

    # No existing pending request → proceed as normal
    if request.method == 'POST':
        form = RequestCollectionForm(request.POST)
        if form.is_valid():
            req = form.save(commit=False)
            req.patron = email
            req.collection = collection
            req.save()
            form.save_m2m()
            return redirect('home-patron')
        else:
            return HttpResponse("Form is invalid: " + str(form.errors), status=400)
    else:
        form = RequestCollectionForm()

    return render(request, 'moviesite/request_collection.html', {
        'form': form,
        'collection': collection,
        'already_requested': False,
    })

@csrf_exempt
def auth_receiver(request):
    """
    Google calls this URL after the user has signed in with their Google account.
    """
    token = request.POST.get('credential')
    if not token: # in case of missing credentials
        return HttpResponse("Missing credential", status=400)

    try:
        user_data = id_token.verify_oauth2_token(
            token, requests.Request(), os.environ['GOOGLE_OAUTH_CLIENT_ID']
        )
    except ValueError:
        return HttpResponse(status=403)

    # In a real app, I'd also save any new user here to the database.
    # You could also authenticate the user here using the details from Google (https://docs.djangoproject.com/en/4.2/topics/auth/default/#how-to-log-a-user-in)
    # Create or update user with defaults
    request.session['user_data'] = user_data
    user = get_or_create_user(request)
    if user.is_librarian:
        return redirect('home-librarian')
    else:
        return redirect('home-patron')

def sign_out(request):
    request.session.flush()  # Clears ALL session data safely
    return redirect('login')

# RENTALS

def auto_close_expired_rentals():
    now = timezone.now()
    expired_rentals = Rental.objects.filter(status='rented', return_date__lt=now)

    for rental in expired_rentals:
        rental.status = 'returned'
        rental.movie.status = 'available'
        rental.save()
        rental.movie.save()

def rental_requests(request): #these are the requests that would show up on requests.html
    auto_close_expired_rentals()

    rental_requests = Rental.objects.filter(status='pending').select_related('movie', 'user')
    for rental in rental_requests:
        # Annotate each with how many OTHER requests exist for the same movie
        rental.other_requests_count = Rental.objects.filter(
            movie=rental.movie,
            status='pending'
        ).exclude(id=rental.id).count()

    approved_rentals = Rental.objects.filter(status='rented').select_related('movie', 'user')
    for rental in approved_rentals:
        rental.remaining_string = calculate_time_remaining_string(rental.return_date)

    return render(request, 'moviesite/requests.html', {
        'rental_requests': rental_requests,
        'approved_rentals': approved_rentals,
    })

def approve_rental(request, rental_id):
    auto_close_expired_rentals()
    
    user = get_or_create_user(request)
    if not user:
        return redirect('login')

    if request.method == 'POST':
        rental = get_object_or_404(Rental, pk=rental_id)

        # Prevent double approving a rental
        if rental.status != 'pending':
            return HttpResponse("This request is no longer pending.")

        rental.is_approved = True
        rental.status = 'rented'
        rental.rental_date = timezone.now()
        rental.return_date = rental.rental_date + timezone.timedelta(days=rental.request_duration_days)
        rental.approved_by = user  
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

def reject_rental(request, rental_id):
    if request.method == 'POST':
        rental = get_object_or_404(Rental, pk=rental_id)
        rental.status = 'rejected'
        rental.is_approved = False
        rental.save()
    return redirect('requests')

def request_rental(request, movie_id):
    auto_close_expired_rentals()

    if request.method == 'POST':
        movie = get_object_or_404(Movie, pk=movie_id)
        user = get_or_create_user(request)
        rental_period = request.POST.get("rental_period", 7)  # default to 7 days if not provided
        if not user:
            return redirect('login')

        is_requesting = Rental.objects.filter(user=user, movie=movie, status=['pending']).first()
        if is_requesting:
            return HttpResponse("You already requested this movie.")

        is_renting = Rental.objects.filter(user=user, movie=movie, status=['rented']).first()
        if is_renting:
            return HttpResponse("You're already renting this movie.")

        Rental.objects.create(
            movie=movie,
            user=user,
            request_duration_days=int(rental_period),
            status='pending',
            request_date=timezone.now(),
            return_date=None
        )

        return redirect('movie-details', id=movie_id) 

# MOVIES

def edit_movie(request, id):
    movie = get_object_or_404(Movie, pk=id)

    if request.method == 'POST':
        form = MovieForm(request.POST, request.FILES, instance=movie)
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

def view_movie(request, id):
    auto_close_expired_rentals()

    movie = Movie.objects.get(movie_id=id)
    user = get_or_create_user(request)

    patron_reviews = Review.objects.filter(movie=movie).select_related('user')
    avg_patron_rating = patron_reviews.aggregate(avg=Avg('rating'))['avg']
    if avg_patron_rating is not None: # convert avg rating to a string with 1 decimal for display
        avg_patron_rating = f"{avg_patron_rating:.1f}"

    existing_review = None
    is_requesting, is_renting, someone_else_is_renting = False, False, False

    review_form = None

    if user:
        # only show review form if user hasn't reviewed yet
        existing_review = Review.objects.filter(user=user, movie=movie).first()
        if not existing_review:
            review_form = ReviewForm()

        # Only show rent button if user hasn't requested/is renting
        is_requesting = Rental.objects.filter(user=user, movie=movie, status='pending').first()
        is_renting = Rental.objects.filter(user=user, movie=movie, status='rented').first()
        someone_else_is_renting = Rental.objects.filter(movie=movie, status='rented').exclude(user=user).first()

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
        'is_requesting': is_requesting,
        'is_renting': is_renting,
        'someone_else_is_renting': someone_else_is_renting
    })

def get_random_movie(request):
    """Return one random movie that is *not* locked in a private collection."""
    eligible_movies = (
        Movie.objects
             .exclude(collection_to_movies__visibility=Collection.PRIVATE)
             .distinct()                       # avoid duplicates created by the join
             .values_list('movie_id', flat=True)
    )

    if eligible_movies:
        random_id = random.choice(list(eligible_movies))
        return redirect('movie-details', id=random_id)

    # no movies available → fall back gracefully
    return redirect('collections_homepage')

def add_movie(request):
    if request.method == 'POST': #and 'image' in request.FILES:
        form = MovieForm(request.POST, request.FILES)
        if form.is_valid():
            movie = form.save()
            files = request.FILES.getlist('gallery_images')
            for f in files:
                MovieGalleryImage.objects.create(movie=movie, image=f)
            return redirect('home-librarian')  # Redirect to the librarian home page
        else:
            # If form is invalid, you can log errors or return them for debugging
            return HttpResponse("Form is invalid: " + str(form.errors))
    else:
        form = MovieForm()
    return render(request, 'moviesite/add_movie.html', {'form': form})

def movie_image_upload(request):
    if request.method == 'POST' and 'movie_image' in request.FILES:
        form = MovieImageUploadForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return HttpResponse("Movie image uploaded successfully!")
    else:
        form = MovieImageUploadForm()

    return render(request, 'upload_image.html', {'form': form})

# ACCOUNT DETAILS

def get_or_create_user(request, is_librarian=False):
    user_data = request.session.get('user_data')
    if not user_data:
        return None

    email = user_data.get('email')
    first_name = user_data.get('given_name', '')
    last_name = user_data.get('family_name', '')

    user, created = User.objects.get_or_create(
        email=email,
        defaults={
            'first_name': first_name,
            'last_name': last_name,
            'join_date': timezone.now(),
            'is_librarian': is_librarian
        }
    )

    # Patch missing or outdated info
    updated = False
    if user.first_name != first_name:
        user.first_name = first_name
        updated = True
    if user.last_name != last_name:
        user.last_name = last_name
        updated = True
    if user.join_date is None:
        user.join_date = timezone.now()
        updated = True

    if created and user.is_librarian != is_librarian:
        user.is_librarian = is_librarian
        updated = True
    if updated:
        user.save()

    return user

def get_logged_in_user(request):
    user_data = request.session.get('user_data')
    if not user_data:
        return None

    # Maybe Google login failed to return an email or the session was manually tampered with (just to be safe)
    email = user_data.get('email')
    if not email:
        return None

    try:
        return User.objects.get(email=email)
    except User.DoesNotExist:
        return None

def get_user_role(request):
    user = get_logged_in_user(request)
    if not user:
        return None
    return "librarian" if user.is_librarian else "patron"

def calculate_time_remaining_string(return_date):
    if not return_date:
        return "Unknown"
    remaining_td = return_date - timezone.now()
    if remaining_td.total_seconds() > 0:
        total_minutes = remaining_td.total_seconds() // 60
        total_hours = total_minutes // 60
        total_days = remaining_td.days

        if total_days >= 1:
            return f"{int(total_days)} day{'s' if total_days != 1 else ''} left"
        elif total_hours >= 1:
            return f"{int(total_hours)} hour{'s' if total_hours != 1 else ''} left"
        else:
            return f"{int(total_minutes)} minute{'s' if total_minutes != 1 else ''} left"
    else:
        return "Expired"

def home_patron(request):
    auto_close_expired_rentals()

    user = get_or_create_user(request)
    form = UserProfileImageUploadForm()

    user_reviews = []
    rented_movies = []
    returned_rentals = []

    if user:
        user_reviews = Review.objects.filter(user=user).select_related('movie')
        rented_movies = Rental.objects.filter(user=user, status='rented').select_related('movie')
        for rental in rented_movies:
            rental.remaining_string = (
                calculate_time_remaining_string(rental.return_date)
                if rental.return_date else "Unknown"
            )
        returned_rentals = Rental.objects.filter(user=user, status='returned').select_related('movie')

    return render(request, 'moviesite/home_patron.html', {
        'form': form,
        'user': user,
        'user_reviews': user_reviews,
        'rented_movies': rented_movies,
        'returned_rentals': returned_rentals
    })

def home_librarian(request):
    auto_close_expired_rentals()

    user = get_or_create_user(request)
    form = UserProfileImageUploadForm()

    user_reviews = []
    rented_movies = []
    returned_rentals = []
    if user:
        user_reviews = Review.objects.filter(user=user).select_related('movie')
        rented_movies = Rental.objects.filter(user=user, status='rented').select_related('movie')
        for rental in rented_movies:
            rental.remaining_string = calculate_time_remaining_string(rental.return_date)
        returned_rentals = Rental.objects.filter(user=user, status='returned').select_related('movie')

    return render(request, 'moviesite/home_librarian.html', {
        'form': form,
        'user': user,
        'user_reviews': user_reviews,
        'rented_movies': rented_movies,
        'returned_rentals': returned_rentals
    })

def user_profile_image_upload(request):
    user = get_logged_in_user(request)
    if request.method == 'POST' and 'profile_picture' in request.FILES:
        if not user:
            return redirect('login')

        form = UserProfileImageUploadForm(request.POST, request.FILES, instance=user)
        if form.is_valid():
            form.save()
        else:
            print("Form errors:", form.errors)

    if user and user.is_librarian:
        return redirect('home-librarian')
    return redirect('home-patron')

def manage_users(request):
    user = get_logged_in_user(request)
    if not user or not user.is_librarian:
        return HttpResponseForbidden("Only librarians can access this page.")

    users = User.objects.all().order_by('join_date')

    return render(request, 'moviesite/manage_users.html', {
        'users': users,
    })

@require_POST
def promote_user(request, user_id):
    user = get_logged_in_user(request)
    if not user or not user.is_librarian:
        return HttpResponseForbidden("Only librarians can promote users.")

    target_user = get_object_or_404(User, pk=user_id)

    if not target_user.is_librarian:
        target_user.is_librarian = True
        target_user.save()

    return redirect('manage-users')

# REVIEWS

def delete_review(request, review_id):
    review = get_object_or_404(Review, id=review_id)

    user = get_logged_in_user(request)
    if review.user.email == user.email:
        review.delete()

        # Determine where to redirect from request origin
        next_url = request.POST.get('next', '')
        if next_url:
            return redirect(next_url)
        return redirect('movie-details', id=review.movie.movie_id)
    else:
        return HttpResponseForbidden("You can't delete someone else's review.")

# COLLECTIONS

def add_collection_patron(request):
    user = get_or_create_user(request)
    if request.method == 'POST':
        form = PatronCollectionForm(request.POST)
        if form.is_valid():
            collection = form.save(commit=False)
            collection.creator = user.email

            if collection.visibility == Collection.PRIVATE:
                collection.users_allowed.append(user.email)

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

def add_collection_librarian(request):
    user = get_or_create_user(request)
    if request.method == 'POST':
        form = LibrarianCollectionForm(request.POST)
        if form.is_valid():
            collection = form.save(commit=False)
            collection.creator = user.email

            if collection.visibility == Collection.PRIVATE:
                collection.users_allowed.append(user.email)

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

def add_collection(request):
    return render(request, 'moviesite/add-collection.html')

def collections_homepage(request):
    form = SearchForm(request.GET)
    query = request.GET.get('query', '')
    search_type = request.GET.get('search_type', 'movie')

    # 1) Filter collections based on radio input
    if query:
        if search_type == 'collection':
            collections = (
                Collection.objects
                          .prefetch_related("movies")
                          .filter(title__icontains=query)
                          .distinct()
            )
        else:  # default to 'movie' search
            collections = (
                Collection.objects
                          .prefetch_related("movies")
                          .filter(movies__title__icontains=query)
                          .distinct()
            )
    else:
        collections = Collection.objects.prefetch_related("movies").all()

    # 2) Attach filtered_movies for display
    for collection in collections:
        if query:
            if search_type == 'collection' and query.lower() in collection.title.lower():
                collection.filtered_movies = collection.movies.all()
            else:
                collection.filtered_movies = collection.movies.filter(title__icontains=query)
        else:
            collection.filtered_movies = collection.movies.all()

    # 3) Unprotected movies section (optional filtering)
    unprotected_movies = (
        Movie.objects
             .exclude(collection_to_movies__visibility=Collection.PRIVATE)
             .distinct()
    )
    if query and search_type == 'movie':
        unprotected_movies = unprotected_movies.filter(title__icontains=query)

    # 4) Recommended movies for logged-in users
    user = get_logged_in_user(request)
    recommended_movies = None
    if user:
        top_collection = get_user_top_collection_genre(user)
        if top_collection:
            matching_collections = collections.filter(title=top_collection, visibility=Collection.PUBLIC)
            recommended_movies = Movie.objects.filter(collection_to_movies__in=matching_collections).distinct()

    return render(request, 'moviesite/collections_homepage.html', {
        'collections':        collections,
        'form':               form,
        'user_role':          get_user_role(request),
        'unprotected_movies': unprotected_movies,
        'recommended_movies': recommended_movies 
    })

def get_user_top_collection_genre(user):
    # Get the top genre rented by the user for recommendations based on past rentals
    completed_rentals = Rental.objects.filter(user=user, status='returned').values_list('movie_id', flat=True)
    
    if not completed_rentals:
        return None
    
    top_collection = Collection.objects.filter(movies__movie_id__in=completed_rentals).annotate(match_count=Count('movies')).order_by('-match_count').first()
    if top_collection:
        return top_collection.title
    
    return None


def edit_collection_patron(request, collection_id):
    collection = get_object_or_404(Collection, pk=collection_id)
    
    # If you store user email in session like request.session['user_data']['email'],
    # and the Collection model's 'creator' is also stored as an email, 
    # you can check if they match. For example:
    user = get_logged_in_user(request)
    if not user or collection.creator != user.email:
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
    
    user = get_logged_in_user(request)
    if not user or collection.creator != user.email:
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
    user = get_logged_in_user(request)    
    if not user:
        # If there's no email in the session, the user isn't logged in
        return HttpResponseForbidden("You must be logged in to view your collections.")
    
    # Get all collections created by this user
    user_collections = Collection.objects.filter(creator=user.email)
    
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

def collection_detail(request, pk):
    """
    Dedicated page that lists *only* the movies in one collection.
    """
    collection = get_object_or_404(Collection, pk=pk)

    # `filtered_movies` is what you already use on the main page.
    # It likely returns a list/QuerySet that’s pre-filtered for the visitor.
    movies = Movie.objects.filter(collection_to_movies=collection).order_by("title")
    q = request.GET.get("q", "").strip()
    if q:
        movies = movies.filter(title__icontains=q)

    ctx = {
        "collection": collection,
        "movies": movies,
        # re-use any context bits your nav bars expect:
        'user_role': get_user_role(request),
    }
    return render(request, "moviesite/collection_detail.html", ctx)

