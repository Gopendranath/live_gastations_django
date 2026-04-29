import django
django.setup()

from api.router import get_route
from api.fuel_loader import get_all_stations
from api.algorithm import plan_fuel_stops

route = get_route((40.7128, -74.0060), (34.0522, -118.2437))
print(f"Route distance: {route['distance_miles']:.2f} miles")

stations = get_all_stations()
print(f"Loaded {len(stations)} stations")

try:
    result = plan_fuel_stops(route['polyline_coords'], route['distance_miles'], stations)
    print('Number of fuel stops:', len(result['stops']))
    print('Total gallons:', result['total_fuel_gallons'])
    print('Total cost: $', result['total_fuel_cost_usd'])
    for stop in result['stops'][:10]:  # Limit to first 10 stops
        print(f"  Stop {stop['order']}: {stop['name']} ({stop['city']}, {stop['state']}) @ ${stop['price_per_gallon']}/gal — {stop['miles_into_trip']:.0f} miles in")
except ValueError as e:
    print(f"Note: {e}")
    print("This is expected with mock geocoded station coordinates.")
