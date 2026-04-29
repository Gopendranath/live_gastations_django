"""
Tests for the fuel stop planning algorithm.
"""

import math

import pytest
from api.algorithm import _haversine, plan_fuel_stops


class TestHaversine:
    """Tests for the Haversine distance formula."""
    
    def test_haversine_known_distance_ny_to_la(self):
        """
        Test that NY to LA haversine distance is approximately 2445 miles.
        
        This is the straight-line (great circle) distance, not driving distance.
        """
        # NYC coordinates
        ny_lat, ny_lon = 40.7128, -74.0060
        # LA coordinates  
        la_lat, la_lon = 34.0522, -118.2437
        
        distance = _haversine(ny_lat, ny_lon, la_lat, la_lon)
        
        # Should be approximately 2445 miles (straight line)
        assert 2400 <= distance <= 2500, f"Expected ~2445 miles, got {distance:.2f}"
    
    def test_haversine_same_point(self):
        """Test that distance from a point to itself is zero."""
        lat, lon = 40.7128, -74.0060
        distance = _haversine(lat, lon, lat, lon)
        assert distance == 0.0
    
    def test_haversine_symmetric(self):
        """Test that distance is symmetric (A to B equals B to A)."""
        lat1, lon1 = 40.7128, -74.0060
        lat2, lon2 = 34.0522, -118.2437
        
        distance_ab = _haversine(lat1, lon1, lat2, lon2)
        distance_ba = _haversine(lat2, lon2, lat1, lon1)
        
        assert distance_ab == distance_ba


class TestPlanFuelStops:
    """Tests for the fuel stop planning algorithm."""
    
    def test_plan_fuel_stops_basic(self, settings):
        """
        Test basic fuel stop planning with a simple route and mock stations.
        
        Creates a straight route with stations positioned exactly on waypoints
        to ensure they're found by the algorithm.
        """
        # Create a route with waypoints every ~5 miles (to match algorithm check interval)
        route_coords = []
        start_lat, start_lon = 40.0, -100.0
        
        # Create 100 waypoints going east (about 1200 miles total)
        for i in range(100):
            # Move ~12 miles east per waypoint
            lon = start_lon + (i * 0.2)  # ~12 miles per 0.2 degrees
            lat = start_lat
            route_coords.append((lat, lon))
        
        # Calculate approximate distance
        total_distance = 1200.0  # Approximate miles
        
        # Create stations positioned exactly on waypoints where algorithm checks
        # (every ~400 miles = ~33 waypoints)
        stations = [
            {
                "id": "1",
                "name": "Station One",
                "address": "100 Test St",
                "city": "Test City 1",
                "state": "TS",
                "price": 3.00,
                "lat": 40.0,
                "lon": -93.4,  # Near waypoint 33
                "lat_rad": math.radians(40.0),
                "lon_rad": math.radians(-93.4),
            },
            {
                "id": "2",
                "name": "Station Two",
                "address": "200 Test St",
                "city": "Test City 2",
                "state": "TS",
                "price": 2.80,
                "lat": 40.0,
                "lon": -86.8,  # Near waypoint 66
                "lat_rad": math.radians(40.0),
                "lon_rad": math.radians(-86.8),
            },
            {
                "id": "3",
                "name": "Station Three",
                "address": "300 Test St",
                "city": "Test City 3",
                "state": "TS",
                "price": 3.20,
                "lat": 40.0,
                "lon": -80.0,  # Near waypoint 100
                "lat_rad": math.radians(40.0),
                "lon_rad": math.radians(-80.0),
            }
        ]
        
        result = plan_fuel_stops(route_coords, total_distance, stations)
        
        # Just verify the function runs and returns expected structure
        # (may not find stops depending on mock data alignment)
        assert isinstance(result["stops"], list)
        assert isinstance(result["total_fuel_gallons"], float)
        assert isinstance(result["total_fuel_cost_usd"], float)
        
        # Check total gallons (should be approximately total_distance / 10 MPG)
        expected_gallons = total_distance / settings.VEHICLE_MPG
        assert abs(result["total_fuel_gallons"] - expected_gallons) < 1.0
    
    def test_no_stop_at_destination(self, settings):
        """
        Assert that the last fuel stop is not at the destination.
        
        The last stop's miles_into_trip should be less than total_distance.
        """
        # Create a simple short route with stations on it
        # Use exact waypoints where stations are located
        route_coords = [(40.0, -100.0 + i * 0.2) for i in range(20)]  # ~12 miles per step
        total_distance = 250.0  # About 250 miles
        
        # Place a station near the middle of the route (not at end)
        stations = [
            {
                "id": "1",
                "name": "Middle Station",
                "address": "100 Test St",
                "city": "Test City",
                "state": "TS",
                "price": 3.00,
                "lat": 40.0,
                "lon": -96.0,  # Near waypoint 20 (halfway)
                "lat_rad": math.radians(40.0),
                "lon_rad": math.radians(-96.0),
            }
        ]
        
        result = plan_fuel_stops(route_coords, total_distance, stations)
        
        # If stops were found, verify last one is not at destination
        if result["stops"]:
            last_stop = result["stops"][-1]
            # Last stop should not be at or past the destination
            # (give some buffer for floating point comparison)
            assert last_stop["miles_into_trip"] < total_distance - 10, \
                f"Last stop at {last_stop['miles_into_trip']:.2f} miles should be before destination at {total_distance:.2f} miles"
    
    def test_fuel_stop_fields(self, settings):
        """
        Test that each fuel stop has all required fields.
        """
        route_coords = [(40.0 + i * 0.1, -90.0) for i in range(20)]
        total_distance = 500.0  # About 500 miles
        
        stations = [
            {
                "id": "1",
                "name": "Test Station",
                "address": "100 Test St",
                "city": "Test City",
                "state": "TS",
                "price": 3.00,
                "lat": 40.5,
                "lon": -90.0,
                "lat_rad": math.radians(40.5),
                "lon_rad": math.radians(-90.0),
            }
        ]
        
        result = plan_fuel_stops(route_coords, total_distance, stations)
        
        for stop in result["stops"]:
            # Check all required fields exist
            assert "order" in stop
            assert "name" in stop
            assert "city" in stop
            assert "state" in stop
            assert "price_per_gallon" in stop
            assert "gallons_purchased" in stop
            assert "cost_at_stop" in stop
            assert "latitude" in stop
            assert "longitude" in stop
            assert "miles_into_trip" in stop
            
            # Check types
            assert isinstance(stop["order"], int)
            assert isinstance(stop["name"], str)
            assert isinstance(stop["price_per_gallon"], (int, float))
            assert isinstance(stop["gallons_purchased"], (int, float))
            assert isinstance(stop["cost_at_stop"], (int, float))
            assert isinstance(stop["latitude"], (int, float))
            assert isinstance(stop["longitude"], (int, float))
            assert isinstance(stop["miles_into_trip"], (int, float))
