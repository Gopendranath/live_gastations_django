"""
Fuel stop planning algorithm module.

Implements the core logic for determining optimal fuel stops along a route
using the Haversine formula for distance calculations.
"""

import logging
import math
from typing import List, Tuple, Dict, Any

from django.conf import settings

logger = logging.getLogger(__name__)

# Earth's radius in miles for Haversine formula
EARTH_RADIUS_MILES = 3959.0

# Constants for fuel stop planning
FUEL_STOP_SEARCH_RADIUS_WIDENED_MILES = 100  # Widened search radius when no stations found
CHECK_INTERVAL_MILES = 5.0  # Sample waypoints every 5 miles for performance
NEAR_DESTINATION_THRESHOLD_MILES = 50  # Don't stop within 50 miles of destination
FUEL_STOP_THRESHOLD_RATIO = 0.8  # Stop at 80% of vehicle range


def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the great circle distance between two points on Earth
    using the Haversine formula.
    
    Args:
        lat1: Latitude of first point in degrees
        lon1: Longitude of first point in degrees
        lat2: Latitude of second point in degrees
        lon2: Longitude of second point in degrees
        
    Returns:
        Distance in miles
    """
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    lon1_rad = math.radians(lon1)
    lon2_rad = math.radians(lon2)
    return _haversine_rad(lat1_rad, lon1_rad, lat2_rad, lon2_rad)


def _haversine_rad(lat1_rad: float, lon1_rad: float, lat2_rad: float, lon2_rad: float) -> float:
    """
    Calculate the great circle distance between two points on Earth
    using the Haversine formula with pre-computed radians.
    
    Args:
        lat1_rad: Latitude of first point in radians
        lon1_rad: Longitude of first point in radians
        lat2_rad: Latitude of second point in radians
        lon2_rad: Longitude of second point in radians
        
    Returns:
        Distance in miles
    """
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2) ** 2
    c = 2 * math.asin(math.sqrt(a))
    
    return EARTH_RADIUS_MILES * c


def plan_fuel_stops(
    route_coords: List[Tuple[float, float]],
    total_distance_miles: float,
    stations: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Plan optimal fuel stops along a route.
    
    Args:
        route_coords: List of (lat, lon) tuples representing the route
        total_distance_miles: Total distance of the route in miles
        stations: List of station dictionaries with lat, lon, lat_rad, lon_rad, price, name, city, state
        
    Returns:
        Dictionary containing:
        - stops: List of fuel stop dictionaries
        - total_fuel_gallons: Total fuel needed for the trip
        - total_fuel_cost_usd: Total cost of fuel for the trip
        
    Raises:
        ValueError: If no station can be found within the widened search radius
                   at a required fuel stop location
    """
    vehicle_range = settings.VEHICLE_RANGE_MILES
    vehicle_mpg = settings.VEHICLE_MPG
    search_radius = settings.FUEL_STOP_SEARCH_RADIUS_MILES
    
    # Stop at configured percentage of range to have fuel cushion
    stop_threshold = vehicle_range * FUEL_STOP_THRESHOLD_RATIO
    
    stops: List[Dict[str, Any]] = []
    accumulated_distance = 0.0
    total_fuel_gallons = 0.0
    total_fuel_cost = 0.0
    
    # Track the waypoint index for the last fuel stop
    last_stop_index = 0
    last_stop_distance = 0.0
    
    logger.info(f"Planning fuel stops for {total_distance_miles:.2f} mile trip with {len(route_coords)} waypoints")
    
    last_checked_distance = 0.0
    
    for i in range(len(route_coords) - 1):
        # Calculate distance between current and next waypoint
        current_lat, current_lon = route_coords[i]
        next_lat, next_lon = route_coords[i + 1]
        segment_distance = _haversine(current_lat, current_lon, next_lat, next_lon)
        
        accumulated_distance += segment_distance
        
        # Only check for fuel stops at configured interval to improve performance
        if accumulated_distance - last_checked_distance < CHECK_INTERVAL_MILES:
            continue
        
        last_checked_distance = accumulated_distance
        
        # Check if we need to stop for fuel
        # Stop when accumulated distance since last stop reaches stop_threshold
        # OR if we're near the end of the trip
        distance_since_last_stop = accumulated_distance - last_stop_distance
        distance_remaining = total_distance_miles - accumulated_distance
        
        should_stop = (
            distance_since_last_stop >= stop_threshold and
            distance_remaining > NEAR_DESTINATION_THRESHOLD_MILES
        )
        
        if should_stop:
            # Find the waypoint at ~80% of the range from the last stop
            target_distance_from_last = stop_threshold
            waypoint_index = last_stop_index
            
            # Walk forward from last stop to find the waypoint at target distance
            temp_distance = 0.0
            for j in range(last_stop_index, i + 1):
                if j < len(route_coords) - 1:
                    seg_dist = _haversine(
                        route_coords[j][0], route_coords[j][1],
                        route_coords[j + 1][0], route_coords[j + 1][1]
                    )
                    if temp_distance + seg_dist >= target_distance_from_last:
                        waypoint_index = j
                        break
                    temp_distance += seg_dist
            
            waypoint_lat, waypoint_lon = route_coords[waypoint_index]
            waypoint_lat_rad = math.radians(waypoint_lat)
            waypoint_lon_rad = math.radians(waypoint_lon)
            
            # Find stations within search radius of waypoint using pre-computed radians
            nearby_stations = []
            for station in stations:
                station_lat_rad = station.get("lat_rad")
                station_lon_rad = station.get("lon_rad")
                if station_lat_rad is None or station_lon_rad is None:
                    continue
                
                distance_to_waypoint = _haversine_rad(
                    waypoint_lat_rad, waypoint_lon_rad,
                    station_lat_rad, station_lon_rad
                )
                
                if distance_to_waypoint <= search_radius:
                    nearby_stations.append((station, distance_to_waypoint))
            
            # If no stations found, widen search to configured radius
            if not nearby_stations:
                for station in stations:
                    station_lat_rad = station.get("lat_rad")
                    station_lon_rad = station.get("lon_rad")
                    if station_lat_rad is None or station_lon_rad is None:
                        continue
                    
                    distance_to_waypoint = _haversine_rad(
                        waypoint_lat_rad, waypoint_lon_rad,
                        station_lat_rad, station_lon_rad
                    )
                    
                    if distance_to_waypoint <= FUEL_STOP_SEARCH_RADIUS_WIDENED_MILES:
                        nearby_stations.append((station, distance_to_waypoint))
            
            # Sort by price and pick cheapest
            if nearby_stations:
                nearby_stations.sort(key=lambda x: x[0]["price"])
                best_station, _ = nearby_stations[0]
                
                # Calculate fuel needed to next stop (or destination)
                # Estimate as vehicle_range (or remaining distance if less)
                miles_to_next = min(vehicle_range, distance_remaining)
                gallons_needed = miles_to_next / vehicle_mpg
                cost_at_stop = gallons_needed * best_station["price"]
                
                # Record the stop
                stop = {
                    "order": len(stops) + 1,
                    "name": best_station["name"],
                    "city": best_station["city"],
                    "state": best_station["state"],
                    "price_per_gallon": best_station["price"],
                    "gallons_purchased": gallons_needed,
                    "cost_at_stop": cost_at_stop,
                    "latitude": best_station["lat"],
                    "longitude": best_station["lon"],
                    "miles_into_trip": accumulated_distance
                }
                
                stops.append(stop)
                total_fuel_gallons += gallons_needed
                total_fuel_cost += cost_at_stop
                
                last_stop_index = waypoint_index
                last_stop_distance = accumulated_distance
                
                logger.info(
                    f"Stop #{len(stops)}: {best_station['name']} in {best_station['city']}, "
                    f"{best_station['state']} at {accumulated_distance:.2f} miles, "
                    f"${best_station['price']:.3f}/gal"
                )
            else:
                # No station found even with widened search radius
                error_msg = f"No fuel station found within {FUEL_STOP_SEARCH_RADIUS_WIDENED_MILES} miles at approximately {accumulated_distance:.0f} miles into trip"
                logger.error(error_msg)
                raise ValueError(error_msg)
    
    # Calculate total fuel needed for the entire trip
    total_fuel_gallons = total_distance_miles / vehicle_mpg
    total_fuel_cost = total_fuel_gallons * stops[0]["price_per_gallon"] if stops else 0.0
    
    # Recalculate total cost based on actual stops
    if stops:
        total_fuel_cost = sum(stop["cost_at_stop"] for stop in stops)
    
    logger.info(
        f"Fuel stop planning complete: {len(stops)} stops, "
        f"{total_fuel_gallons:.2f} gallons, ${total_fuel_cost:.2f} total"
    )
    
    return {
        "stops": stops,
        "total_fuel_gallons": total_fuel_gallons,
        "total_fuel_cost_usd": total_fuel_cost
    }
