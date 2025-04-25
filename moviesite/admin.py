from django.contrib import admin
from .models import Movie, User, Rental, Review, Collection, CollectionRequest

admin.site.register(Movie)
admin.site.register(User)
admin.site.register(Rental)
admin.site.register(Review)
admin.site.register(Collection)
admin.site.register(CollectionRequest)
