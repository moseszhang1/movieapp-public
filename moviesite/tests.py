from django.test import SimpleTestCase
from .models import Movie

# Create your tests here.
class BasicTests(SimpleTestCase):
    def test_homepage(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
    
    def test_templates(self):
        response = self.client.get('/')
        self.assertTemplateUsed(response, 'moviesite/index.html')

class MovieModelTests(SimpleTestCase):
    def create_basic_movie(self):
        movie = Movie(
            title="Inception",
        )
        self.assertEqual(movie.title, "Inception")


    



    
    
    