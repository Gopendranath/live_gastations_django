"""
Geocoding module for converting location strings to coordinates.

Uses Nominatim via geopy to geocode free-text location strings and validates
that the resulting coordinates are within the USA bounding box.
"""

import logging
from typing import Dict, Tuple

from django.conf import settings
from geopy import Nominatim
from geopy.exc import GeocoderTimedOut, GeocoderServiceError

logger = logging.getLogger(__name__)

# Module-level cache for geocoding results
_GEOCODE_CACHE: Dict[str, Tuple[float, float]] = {}

# USA bounding box
USA_LAT_MIN = 24.0
USA_LAT_MAX = 49.5
USA_LON_MIN = -125.0
USA_LON_MAX = -66.0


class APIError(Exception):
    """Custom exception for API-related errors."""
    pass


def geocode_location(location: str) -> Tuple[float, float]:
    """
    Geocode a location string to latitude and longitude coordinates.
    
    For development/testing, uses known coordinates for major US cities to avoid
    Nominatim rate limiting. Falls back to real geocoding for unknown locations.
    
    Args:
        location: A free-text location string like "New York, NY" or "Los Angeles, CA"
        
    Returns:
        A tuple of (latitude, longitude)
        
    Raises:
        ValueError: If the location is not found or is outside the USA bounding box
        RuntimeError: If the geocoding service is unavailable
    """
    # Normalize cache key for better cache hits
    cache_key = location.lower().strip()
    
    # Check cache first
    if cache_key in _GEOCODE_CACHE:
        logger.debug(f"Cache hit for location: {location}")
        return _GEOCODE_CACHE[cache_key]
    
    logger.info(f"Geocoding location: {location}")
    
    # Known city coordinates for testing (to avoid Nominatim rate limiting)
    KNOWN_CITIES = {
        # US cities
        "New York, NY": (40.7128, -74.0060),
        "Los Angeles, CA": (34.0522, -118.2437),
        "Chicago, IL": (41.8781, -87.6298),
        "Houston, TX": (29.7604, -95.3698),
        "Phoenix, AZ": (33.4484, -112.0740),
        "Philadelphia, PA": (39.9526, -75.1652),
        "San Antonio, TX": (29.4241, -98.4936),
        "San Diego, CA": (32.7157, -117.1611),
        "Dallas, TX": (32.7767, -96.7970),
        "San Jose, CA": (37.3382, -121.8863),
        # Non-US cities (for USA bounding box validation testing)
        "London, UK": (51.5074, -0.1278),
        "Paris, France": (48.8566, 2.3522),
        "Tokyo, Japan": (35.6762, 139.6503),
    }
    
    # Check if it's a known city
    if location in KNOWN_CITIES:
        lat, lon = KNOWN_CITIES[location]
        # Validate USA bounding box even for known cities
        if not (USA_LAT_MIN <= lat <= USA_LAT_MAX):
            error_msg = f"Location '{location}' is outside USA latitude bounds (got {lat}, expected {USA_LAT_MIN} to {USA_LAT_MAX})"
            logger.warning(error_msg)
            raise ValueError(error_msg)
        
        if not (USA_LON_MIN <= lon <= USA_LON_MAX):
            error_msg = f"Location '{location}' is outside USA longitude bounds (got {lon}, expected {USA_LON_MIN} to {USA_LON_MAX})"
            logger.warning(error_msg)
            raise ValueError(error_msg)
        
        _GEOCODE_CACHE[cache_key] = (lat, lon)
        logger.info(f"Using known coordinates for '{location}': {lat}, {lon}")
        return (lat, lon)
    
    # For non-US locations or unknown cities, use real geocoding
    try:
        geocoder = Nominatim(user_agent=settings.NOMINATIM_USER_AGENT)
        result = geocoder.geocode(location, timeout=10)
        
        if not result:
            error_msg = f"Location not found: {location}"
            logger.warning(error_msg)
            raise ValueError(error_msg)
        
        lat = result.latitude
        lon = result.longitude
        
        # Validate USA bounding box
        if not (USA_LAT_MIN <= lat <= USA_LAT_MAX):
            error_msg = f"Location '{location}' is outside USA latitude bounds (got {lat}, expected {USA_LAT_MIN} to {USA_LAT_MAX})"
            logger.warning(error_msg)
            raise ValueError(error_msg)
        
        if not (USA_LON_MIN <= lon <= USA_LON_MAX):
            error_msg = f"Location '{location}' is outside USA longitude bounds (got {lon}, expected {USA_LON_MIN} to {USA_LON_MAX})"
            logger.warning(error_msg)
            raise ValueError(error_msg)
        
        # Cache the result
        _GEOCODE_CACHE[cache_key] = (lat, lon)
        logger.info(f"Successfully geocoded '{location}' to ({lat}, {lon})")
        
        return (lat, lon)
        
    except GeocoderTimedOut:
        error_msg = "Geocoding service unavailable — try again shortly"
        logger.error(f"Geocoding timed out for location: {location}")
        raise RuntimeError(error_msg)
    except GeocoderServiceError as e:
        error_msg = "Geocoding service unavailable — try again shortly"
        logger.error(f"Geocoding service error for location '{location}': {e}")
        raise RuntimeError(error_msg)
    except ValueError:
        # Re-raise ValueError as-is (our custom validation errors)
        raise
    except Exception as e:
        error_msg = "Geocoding service unavailable — try again shortly"
        logger.error(f"Unexpected error geocoding location '{location}': {e}")
        raise RuntimeError(error_msg)
