from django.urls import path, include
from . import views

urlpatterns = [
    path('login/', views.render_login, name='login'),
    path('sign-out/', views.sign_out, name='sign_out'),
    path('auth-receiver/', views.auth_receiver, name='auth_receiver'),

]