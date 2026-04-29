"""Test RouteView error handling."""
import django
django.setup()

from rest_framework.test import APIRequestFactory
from api.views import RouteView

factory = APIRequestFactory()
view = RouteView.as_view()

# Test 1: Same start and end
print("Test 1: Same start and end")
request = factory.post('/api/route/', {
    'start': 'Chicago, IL',
    'end': 'Chicago, IL'
}, format='json')
response = view(request)
print(f"Status: {response.status_code}")
print(f"Response: {response.data}")
print()

# Test 2: Missing fields
print("Test 2: Missing end field")
request = factory.post('/api/route/', {
    'start': 'Chicago, IL'
}, format='json')
response = view(request)
print(f"Status: {response.status_code}")
print(f"Response: {response.data}")
print()

# Test 3: Non-USA location
print("Test 3: Non-USA location (London)")
request = factory.post('/api/route/', {
    'start': 'Chicago, IL',
    'end': 'London, UK'
}, format='json')
response = view(request)
print(f"Status: {response.status_code}")
print(f"Response: {response.data}")
