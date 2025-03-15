from django.test import TestCase
from .models import Movie

# Create your tests here.
class BasicTests(TestCase):
    def test_homepage(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
    
    