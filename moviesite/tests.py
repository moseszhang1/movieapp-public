from django.test import SimpleTestCase, TransactionTestCase
from .models import Movie

# Create your tests here.
class BasicTests(SimpleTestCase):
    def test_homepage(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
    
class MovieTests(TransactionTestCase):
    def test_str(self):
        movie = Movie(title='Test Movie')
        self.assertEqual(str(movie), 'Test Movie')
    

    
    
    