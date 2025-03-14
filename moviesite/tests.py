from django.test import TestCase
from .models import Movie

# Create your tests here.
class BasicTests(TestCase):
    def test_homepage(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
    
    def test_create_movie(self):
        movie = Movie.objects.create(
            title="Test Movie",
            status="available",
            location="New York",
            plot_description="This is a test movie",
            genre="Action",
            rating=4.5,
            year_released=2021,
            runtime=120
        )
        self.assertEqual(movie.title, "Test Movie")
        self.assertEqual(movie.status, "available")
        self.assertEqual(movie.location, "New York")
        self.assertEqual(movie.plot_description, "This is a test movie")
        self.assertEqual(movie.genre, "Action")
        self.assertEqual(movie.rating, 4.5)
        self.assertEqual(movie.year_released, 2021)
        self.assertEqual(movie.runtime, 120)
    
    def test_create_movie_2(self):
        movie = Movie.objects.create(
            title="Test Movie",
            status="available",
            location="New York",
            plot_description="This is a test movie",
            genre="Action",
            rating=4.5,
            year_released=2021,
            runtime=120
        )
        self.assertNotEqual(movie.title, "Test Movie 2")