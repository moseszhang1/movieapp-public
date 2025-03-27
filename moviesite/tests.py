from django.test import SimpleTestCase, TestCase
from .models import Movie

# Create your tests here.
# class BasicTests(SimpleTestCase):
    # def test_homepage(self):
    #     response = self.client.get('/')
    #     self.assertEqual(response.status_code, 200)
    
    # def test_templates(self):
    #     response = self.client.get('/')
    #     self.assertTemplateUsed(response, 'moviesite/index.html')

class MovieModelTests(TestCase):
    def test_create_basic_movie(self):
        movie = Movie(
            title="Inception",
        )
        self.assertEqual(movie.title, "Inception")



    



    
    
    