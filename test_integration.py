import math

import django
django.setup()

from api.router import get_route
from api.algorithm import plan_fuel_stops

# Get route
route = get_route((40.7128, -74.0060), (34.0522, -118.2437))

print(f"Route distance: {route['distance_miles']:.2f} miles")
print(f"Route waypoints: {len(route['polyline_coords'])}")

# Create mock stations along the route for testing
# Place stations at regular intervals
polyline = route['polyline_coords']
sample_interval = len(polyline) // 20  # Place 20 stations along route

stations = []
for i in range(0, len(polyline), sample_interval):
    if i < len(polyline):
        lat, lon = polyline[i]
        stations.append({
            'id': f'station_{i}',
            'name': f'Test Station {i}',
            'address': f'{i} Test St',
            'city': 'Test City',
            'state': 'TS',
            'price': 3.5 + (i * 0.001),  # Realistic varying prices (3.5 to ~7.0)
            'lat': lat,
            'lon': lon,
            'lat_rad': math.radians(lat),
            'lon_rad': math.radians(lon),
        })

print(f"Created {len(stations)} test stations")

try:
    result = plan_fuel_stops(route['polyline_coords'], route['distance_miles'], stations)
    print('Number of fuel stops:', len(result['stops']))
    print('Total gallons:', result['total_fuel_gallons'])
    print('Total cost: $', result['total_fuel_cost_usd'])
    for stop in result['stops']:
        print(f"  Stop {stop['order']}: {stop['name']} ({stop['city']}, {stop['state']}) @ ${stop['price_per_gallon']:.2f}/gal — {stop['miles_into_trip']:.0f} miles in")
except ValueError as e:
    print(f"Note: {e}")
    print("This can happen with sparse mock station placement.")
