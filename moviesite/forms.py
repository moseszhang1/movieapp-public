# forms.py
from django import forms
from .models import Movie, User, Collection, CollectionRequest

class MovieImageUploadForm(forms.ModelForm):
    class Meta:
        model = Movie
        fields = ['title', 'image']

class UserProfileImageUploadForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['profile_picture']

class PatronCollectionForm(forms.ModelForm):
    class Meta:
        model = Collection
        fields = ['title', 'description', 'movies']
        
class LibrarianCollectionForm(forms.ModelForm):
    class Meta:
        model = Collection
        fields = ['title', 'description', 'movies', 'visibility']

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
            'comments'
        ]

class SearchForm(forms.Form):
    query = forms.CharField(label='Search', max_length=100, required=False)

class RequestCollectionForm(forms.ModelForm):
    class Meta:
        model = CollectionRequest
        fields = ['reason']


class EditRequestForm(forms.ModelForm):
    class Meta:
        model = CollectionRequest
        fields = ['status']