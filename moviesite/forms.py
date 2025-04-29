# forms.py
from django import forms
from .models import Movie, User, Collection, Review, CollectionRequest
from django.forms.widgets import FileInput

class MultiFileInput(FileInput):
    """
    A FileInput that allows selecting multiple files.
    """
    allow_multiple_selected = True

class MovieImageUploadForm(forms.ModelForm):
    class Meta:
        model = Movie
        fields = ['title', 'image']

class UserProfileImageUploadForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['profile_picture']

class _BaseCollectionForm(forms.ModelForm):
    """
    Shared logic for both Patron and Librarian forms.
    Filters the <select multiple> so it only lists movies that are *not*
    captured by someone else’s private collection (plus those already
    attached to this instance while editing).
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        allowed_qs = Movie.objects.exclude(
            collection_to_movies__visibility=Collection.PRIVATE
        )                                   # ← no distinct yet

        if self.instance.pk:
            allowed_qs = allowed_qs | self.instance.movies.all()

        allowed_qs = allowed_qs.distinct()

        self.fields["movies"].queryset = allowed_qs

class PatronCollectionForm(_BaseCollectionForm):
    class Meta:
        model = Collection
        fields = ['title', 'description', 'movies']
        
class LibrarianCollectionForm(_BaseCollectionForm):
    class Meta:
        model = Collection
        fields = ['title', 'description', 'movies', 'visibility']

class MovieForm(forms.ModelForm):
    gallery_images = forms.ImageField(
        label="Additional Images",
        required=False,
        widget=MultiFileInput(attrs={'multiple': True})
    )
    class Meta:
        model = Movie
        fields = [
            'title', 
            'status', 
            'location', 
            'plot_description', 
            'image',
            'gallery_images',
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
class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ['rating', 'review']
        widgets = {
            'rating': forms.NumberInput(attrs={'min': 1, 'max': 5, 'step': 1}),
            'review': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Add review here...'}),
        }
