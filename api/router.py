"""
Routing module for calculating routes between coordinates using OSRM.

Uses the OSRM (Open Source Routing Machine) API to calculate driving routes
and extract distance, geometry, and map URLs.
"""

import logging
from typing import Tuple, List, Dict

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

# Conversion factor: meters to miles
METERS_TO_MILES = 1609.34


class APIError(Exception):
    """Custom exception for API-related errors."""
    pass


def get_route(start: Tuple[float, float], end: Tuple[float, float]) -> Dict[str, any]:
    """
    Get a driving route between two coordinates using OSRM.
    
    Args:
        start: Starting coordinates as (latitude, longitude)
        end: Ending coordinates as (latitude, longitude)
        
    Returns:
        A dictionary containing:
        - distance_miles: Total distance in miles
        - polyline_coords: List of (lat, lon) tuples representing the route
        - map_url: OpenStreetMap URL centered on the route midpoint
        
    Raises:
        RuntimeError: If OSRM returns no routes
        APIError: If there's an error communicating with the OSRM service
    """
    start_lat, start_lon = start
    end_lat, end_lon = end
    
    # Build OSRM API URL
    # OSRM expects coordinates in lon,lat order
    url = f"{settings.OSRM_BASE_URL}/route/v1/driving/{start_lon},{start_lat};{end_lon},{end_lat}"
    params = {
        "overview": "full",
        "geometries": "geojson",
        "steps": "false"
    }
    
    logger.info(f"Requesting route from ({start_lat}, {start_lon}) to ({end_lat}, {end_lon})")
    
    try:
        response = requests.get(url, params=params, timeout=10)
        
        # Check for non-200 status
        if response.status_code != 200:
            error_msg = f"OSRM routing service returned HTTP {response.status_code}"
            logger.error(error_msg)
            raise RuntimeError(error_msg)
        
        data = response.json()
        
        # Check if routes were returned
        if not data.get("routes") or len(data["routes"]) == 0:
            error_msg = "OSRM returned no routes for the given coordinates"
            logger.error(error_msg)
            raise RuntimeError(error_msg)
        
        route = data["routes"][0]
        distance_meters = route["distance"]
        geometry = route["geometry"]
        
        # Convert distance to miles
        distance_miles = distance_meters / METERS_TO_MILES
        
        # Extract polyline coordinates from GeoJSON geometry
        # OSRM returns coordinates as [lon, lat], we need (lat, lon)
        polyline_coords = []
        if geometry and "coordinates" in geometry:
            for coord in geometry["coordinates"]:
                lon, lat = coord
                polyline_coords.append((lat, lon))
        
        # Calculate midpoint for map URL
        if polyline_coords:
            mid_index = len(polyline_coords) // 2
            mid_lat, mid_lon = polyline_coords[mid_index]
        else:
            # Fallback to average of start and end if no polyline
            mid_lat = (start_lat + end_lat) / 2
            mid_lon = (start_lon + end_lon) / 2
        
        # Build OpenStreetMap URL
        map_url = f"https://www.openstreetmap.org/?mlat={mid_lat}&mlon={mid_lon}#map=6/{mid_lat}/{mid_lon}"
        
        logger.info(f"Route calculated: {distance_miles:.2f} miles, {len(polyline_coords)} waypoints")
        
        return {
            "distance_miles": distance_miles,
            "polyline_coords": polyline_coords,
            "map_url": map_url
        }
        
    except requests.exceptions.Timeout:
        error_msg = "Routing service unavailable — try again shortly"
        logger.error(f"OSRM request timed out")
        raise RuntimeError(error_msg)
    except requests.exceptions.RequestException as e:
        error_msg = "Routing service unavailable — try again shortly"
        logger.error(f"OSRM request failed: {e}")
        raise RuntimeError(error_msg)
    except (KeyError, ValueError) as e:
        error_msg = f"Failed to parse OSRM response: {e}"
        logger.error(error_msg)
        raise APIError(error_msg)
    except RuntimeError:
        # Re-raise RuntimeError as-is (our custom no-routes error)
        raise
    except Exception as e:
        error_msg = f"Unexpected error getting route: {e}"
        logger.error(error_msg)
        raise APIError(error_msg)
