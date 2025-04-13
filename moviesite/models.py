from django.db import models
from django.utils import timezone
from django.contrib.postgres.fields import ArrayField

class Movie(models.Model):
    title = models.CharField(max_length=100)
    movie_id = models.AutoField(primary_key=True) #primary key 
    status = models.CharField(max_length=100)
    location = models.CharField(max_length=100)
    plot_description = models.TextField()
    image = models.ImageField(upload_to='images/movies/')  #stores movie images in a 'movies' folder in S3
    rating = models.DecimalField(max_digits=3, decimal_places=2)
    year_released = models.IntegerField()
    runtime = models.IntegerField()
    comments = models.TextField(null=True, blank=True)

    def __str__(self):
        return self.title
    
    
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
    users_allowed = ArrayField(
        models.CharField(max_length=255),
        default=list,
        blank=True
    )
    movies = models.ManyToManyField(Movie, related_name="collection_to_movies")

    def __str__(self):
        return self.title

class User(models.Model): 
   first_name = models.CharField(max_length=100)
   last_name = models.CharField(max_length=100)
   profile_picture = models.ImageField(upload_to='images/profiles/', null=True, blank=True)  #profile picture field

   def __str__(self):
       return self.first_name + " " + self.last_name

   @property
   def profile_picture_url(self):
       if self.profile_picture:
           return self.profile_picture.url
       return None  # Return None if no profile picture
   
class Rental(models.Model):
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    rental_date = models.DateTimeField(default=timezone.now)
    return_date = models.DateTimeField()
    status = models.CharField(
        max_length=10,  # Add max_length
        choices=[('rented', 'Rented'), ('returned', 'Returned')],
        default='rented'
    )

    def __str__(self):
        return f"{self.user} - {self.movie.title} ({self.status})"


class Review(models.Model):
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    review = models.TextField()
    rating = models.DecimalField(max_digits=3, decimal_places=2)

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