from django.urls import path, include
from . import views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('', views.index, name='index'),
    path('login/', views.login, name='login'),
    path('login-patron/', views.login_patron, name='login-patron'),
    path('login-librarian/', views.login_librarian, name='login-librarian'),

    # home pages for patron and librarian
    # this is where users are ultimately redirected to after logging in
    # check comments about auth-receiver urls for more details
    path('home-patron/', views.home_patron, name='home-patron'),
    path('home-librarian/', views.home_librarian, name='home-librarian'),

    path('sign-out/', views.sign_out, name='sign_out'),

    # the two following urls are auth receivers for the login process
    # upon login in using google, the app first redirects to these
    # the pages save user data into the current session and redirects directly to home pages
    # you can access these in html using request.session.user_data (check home_librarian.html for examples)
    path('auth-receiver-patron/', views.auth_receiver_patron, name='auth-receiver-patron'),
    path('auth-receiver-librarian/', views.auth_receiver_librarian, name='auth-receiver-librarian'),


    # this url leads to the collections homepage 
    # this page can be seen by both users and non-users
    # it displays movies sorted in rows by genre (collection) 
    path('collections-homepage/', views.collections_homepage, name='collections-homepage'),
    path('upload-profile-picture/', views.user_profile_image_upload, name='user-profile-image-upload'),
    path('add-collection-patron', views.add_collection_patron, name='add-collection-patron'),
    path('add-collection-librarian', views.add_collection_librarian, name='add-collection-librarian'),
    path('add-movie', views.add_movie, name='add-movie'),
    path('movie-details/<int:id>/', views.view_movie, name='movie-details'),
    path('edit-collection-patron/<int:collection_id>/', views.edit_collection_patron, name='edit-collection-patron'),
    path('delete-collection-patron/<int:collection_id>/', views.delete_collection_patron, name='delete-collection-patron'),
    path('patron-collections/', views.patron_collections, name='patron-collections'),
    path('edit-collection-librarian/<int:collection_id>/', views.edit_collection_librarian, name='edit-collection-librarian'),
    path('delete-collection-librarian/<int:collection_id>/', views.delete_collection_librarian, name='delete-collection-librarian'),
    path('librarian-collections/', views.librarian_collections, name='librarian-collections'),
    path('delete-review/<int:review_id>/', views.delete_review, name='delete-review'),
    path('request', views.rental_requests, name ='requests'),
    path('requests/<int:rental_id>/approve/', views.approve_rental, name='approve_rental'),
    path('requests/<int:rental_id>/reject/', views.reject_rental, name='reject_rental'),
    path('rent/<int:movie_id>/', views.request_rental, name='request_rental'),
    path('return/<int:rental_id>/', views.end_immediately, name='return_movie'),
    path('rented-movies/', views.rented_movies, name='rented-movies'),
    path('edit-movie/<int:id>/', views.edit_movie, name='edit-movie'),
    path('delete-movie/<int:id>/', views.delete_movie, name='delete-movie'),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)#