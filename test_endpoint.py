"""Test the RouteView endpoint directly."""
import django
django.setup()

from rest_framework.test import APIRequestFactory
from api.views import RouteView

# Test 1: Valid request
factory = APIRequestFactory()
request = factory.post('/api/route/', {
    'start': 'Chicago, IL',
    'end': 'Los Angeles, CA'
}, format='json')

view = RouteView.as_view()
response = view(request)

print(f"Status: {response.status_code}")
if response.status_code == 200:
    data = response.data
    print(f"Start: {data['start']}")
    print(f"End: {data['end']}")
    print(f"Distance: {data['total_distance_miles']:.2f} miles")
    print(f"Gallons: {data['total_fuel_gallons']:.2f}")
    print(f"Cost: ${data['total_fuel_cost_usd']:.2f}")
    print(f"Stops: {len(data['fuel_stops'])}")
    print(f"Map URL: {data['map_url']}")
else:
    print(f"Error: {response.data}")
