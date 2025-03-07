# forms.py
from django import forms
from .models import Movie, User

class MovieImageUploadForm(forms.ModelForm):
    class Meta:
        model = Movie
        fields = ['title', 'image']

class UserProfileImageUploadForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['profile_picture']
