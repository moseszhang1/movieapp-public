from django.urls import path, include
from . import views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('', views.index, name='index'),
    path('login/', views.login, name='login'),
    path('login-patron/', views.login_patron, name='login-patron'),
    path('login-librarian/', views.login_librarian, name='login-librarian'),
    path('home-patron/', views.home_patron, name='home-patron'),
    path('home-librarian/', views.home_librarian, name='home-librarian'),
    path('sign-out/', views.sign_out, name='sign_out'),
    path('auth-receiver-patron/', views.auth_receiver_patron, name='auth-receiver-patron'),
    path('auth-receiver-librarian/', views.auth_receiver_librarian, name='auth-receiver-librarian'),
    path('upload-profile-picture/', views.user_profile_image_upload, name='user-profile-image-upload'),
    path('add-collection', views.add_collection, name='add-collection'),

] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)