from django.db import models
from django.utils import timezone
from django.contrib.postgres.fields import ArrayField
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from django.db.models import Q

class User(models.Model): 
   first_name = models.CharField(max_length=100)
   last_name = models.CharField(max_length=100)
   email = models.EmailField(unique=True, null=True) #email field with unique constraint; allow null temporarily
   join_date = models.DateTimeField(default=timezone.now) #date when the user was created
   is_librarian = models.BooleanField(default=False) #boolean field to check if the user is a librarian or not
   profile_picture = models.ImageField(upload_to='images/profiles/', null=True, blank=True)  #profile picture field

   def __str__(self):
       return self.first_name + " " + self.last_name

   @property
   def profile_picture_url(self):
       if self.profile_picture:
           return self.profile_picture.url
       return None  # Return None if no profile picture
   
class Movie(models.Model):
    title = models.CharField(max_length=100)
    movie_id = models.AutoField(primary_key=True) #primary key 
    status = models.CharField(max_length=100)
    location = models.CharField(max_length=100)
    plot_description = models.TextField()
    image = models.ImageField(upload_to='images/movies/')  #stores movie images in a 'movies' folder in S3
    gallery = models.ManyToManyField('GalleryImage', blank = True,related_name = 'movies')     # a gallery of extra images
    rating = models.DecimalField(max_digits=2, decimal_places=1) # official imdb rating (0.0 to 5.0)
    year_released = models.IntegerField()
    runtime = models.IntegerField()
    comments = models.TextField(null=True, blank=True)
    rented_by = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)  # this is the PATRON who sends the request to the librarian
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_movies', null=True, blank=True)  # this is the LIBRARIAN who created the movie entry (take this in using the user's email)

    def __str__(self):
        return self.title
    
    def in_private_collection(self):
        return self.collection_to_movies.filter(visibility=Collection.PRIVATE).exists()
    
def default_users_allowed():
    return []

class MovieGalleryImage(models.Model):
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name='gallery_images')
    image = models.ImageField(upload_to='movies/gallery/')  # uses default storage (e.g., S3)

    def __str__(self):
        return f"{self.movie.title} - Gallery Image {self.id}"

class Collection(models.Model):
    PUBLIC = 'public'
    PRIVATE = 'private'
    
    VISIBILITY_CHOICES = [
        (PUBLIC, 'Public'),
        (PRIVATE, 'Private'),
    ]

    title = models.CharField(max_length=255)
    description = models.TextField()
    creator = models.CharField(
        max_length=255, 
        default='no_user',
    )
    visibility = models.CharField(  
        max_length=10,  # Add max_length
        choices=VISIBILITY_CHOICES,
        default=PUBLIC,
    )
    users_allowed = models.JSONField(default=default_users_allowed, blank=True)
    movies = models.ManyToManyField(Movie, related_name="collection_to_movies")

    def __str__(self):
        return self.title
    
    def clean(self):
        """
        A movie that already belongs to *any* private collection
        (other than this one) may not be added.
        """
        super().clean()

        if not self.pk:
            return  # No need to validate if the collection isn't saved yet

        # Refresh movies relationship to avoid stale/missing data
        if not self.movies.exists():
            return

        # Movies picked for this collection **that are also in another
        # private collection**.
        blocked = (
            self.movies
                .filter(collection_to_movies__visibility=Collection.PRIVATE)
                .exclude(collection_to_movies=self)       # ignore ourselves when editing
                .distinct()
        )

        if blocked.exists():
            titles = ", ".join(blocked.values_list("title", flat=True))
            raise ValidationError(
                _("The following movies are already locked inside a private "
                  "collection and can’t be reused: %(titles)s"),
                params={"titles": titles},
                code="private_conflict",
            )
    
class Rental(models.Model):
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    status = models.CharField(
        max_length=10,
        choices=[('pending', 'Pending'), ('rented', 'Rented'), ('returned', 'Returned')],
        default='pending'
    )
    is_approved = models.BooleanField(default=False)
    request_date = models.DateTimeField(default=timezone.now)   # When patron requests
    request_duration_days = models.IntegerField(default=7)      # How many days patron requested
    rental_date = models.DateTimeField(null=True, blank=True)   # When librarian approves
    return_date = models.DateTimeField(null=True, blank=True)   # When the rental ends
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_rentals') # Librarian who approved

    def __str__(self):
        return f"{self.user} - {self.movie.title} ({self.status})"

class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    def __str__(self):
        return f"To: {self.user} - {self.message[:50]}"

class Review(models.Model):
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    review = models.TextField()
    rating = models.DecimalField(max_digits=2, decimal_places=1) # individual user rating (0.0 to 5.0)

    def __str__(self):
        return f"{self.user} - {self.movie.title} ({self.rating})"

class CollectionRequest(models.Model):
    reason = models.TextField()
    collection = models.ForeignKey(Collection, on_delete=models.CASCADE)
    patron = models.CharField(
        max_length=255, 
        default='no_user',
    )
    PENDING = 'pending'
    ACCEPTED = 'accepted'
    DENIED = 'denied'
    
    STATUS_CHOICES = [
        (PENDING, 'Pending'),
        (ACCEPTED, 'Accepted'),
        (DENIED, 'Denied'),
    ]

    status = models.CharField(  
        max_length=10,  # Add max_length
        choices=STATUS_CHOICES,
        default=PENDING,
    )

    class Meta:
        unique_together = ('collection', 'patron')

class GalleryImage(models.Model):
    image = models.ImageField(upload_to='images/movies/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"GalleryImage #{self.pk}"

