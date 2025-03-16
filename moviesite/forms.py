# forms.py
from django import forms
from .models import Movie, User, Collection

class MovieImageUploadForm(forms.ModelForm):
    class Meta:
        model = Movie
        fields = ['title', 'image']

class UserProfileImageUploadForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['profile_picture']

class CollectionForm(forms.ModelForm):
    class Meta:
        model = Collection
        fields = ['title', 'description', 'visibility']

class MovieForm(forms.ModelForm):
    class Meta:
        model = Movie
        fields = [
            'title', 
            'status', 
            'location', 
            'plot_description', 
            'image', 
            'rating', 
            'year_released', 
            'runtime', 
            'comments', 
            'genres'
        ]