from django.urls import path, include
from . import views

urlpatterns = [
    path('', include('sim.urls')),
    path('login/', views.render_login, name='login'),

]