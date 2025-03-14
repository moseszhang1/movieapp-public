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
        fields = ['title', 'description', 'visibility', 'genre', 'movie']

#things to do
#how tf to add movies --> 