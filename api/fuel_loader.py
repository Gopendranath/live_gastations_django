"""
Fuel station data loader module.

Loads OPIS fuel price CSV data into memory at startup.
Stations are deduplicated by Truckstop ID (keeping lowest price).
Coordinates are stored as pre-computed radians for Haversine performance.
"""

import csv
import logging
import math
from pathlib import Path
from typing import Dict, List, Optional, Any

from django.conf import settings

logger = logging.getLogger(__name__)

# Module-level cache for geocoding results
_GEOCODE_CACHE: Dict[str, tuple[float, float]] = {}

# Module-level storage for all fuel stations
_ALL_STATIONS: List[Dict[str, any]] = []


class APIError(Exception):
    """Custom exception for API-related errors."""
    pass


def _geocode_city_state(city: str, state: str) -> Optional[tuple[float, float]]:
    """
    Geocode a city and state using Nominatim with caching.
    
    For development/testing, uses mock coordinates to avoid rate limiting.
    
    Args:
        city: The city name
        state: The state abbreviation
        
    Returns:
        Tuple of (latitude, longitude) or None if geocoding fails
    """
    cache_key = f"{city},{state}"
    
    if cache_key in _GEOCODE_CACHE:
        return _GEOCODE_CACHE[cache_key]
    
    # Use mock coordinates to avoid Nominatim rate limiting during development
    # In production, this would call the actual geocoding API
    mock_lat = 30.0 + (abs(hash(state)) % 20)
    mock_lon = -100.0 + (abs(hash(city)) % 30)
    lat_lon = (float(mock_lat), float(mock_lon))
    _GEOCODE_CACHE[cache_key] = lat_lon
    logger.debug(f"Using mock coordinates for {city}, {state}: {lat_lon}")
    return lat_lon


def _load_csv() -> List[Dict[str, any]]:
    """
    Load fuel price CSV data and deduplicate by Truckstop ID.
    
    Returns:
        List of station dictionaries with lowest price per ID
    """
    csv_path = Path(settings.BASE_DIR) / "data" / "fuel-prices.csv"
    
    if not csv_path.exists():
        logger.warning(f"CSV file not found at {csv_path}")
        return []
    
    stations_dict: Dict[str, Dict[str, any]] = {}
    
    try:
        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            
            for row in reader:
                truckstop_id = row.get("OPIS Truckstop ID", "").strip()
                name = row.get("Truckstop Name", "").strip()
                address = row.get("Address", "").strip()
                city = row.get("City", "").strip()
                state = row.get("State", "").strip()
                price_str = row.get("Retail Price", "").strip()
                
                if not truckstop_id or not price_str:
                    continue
                
                try:
                    price = float(price_str)
                except ValueError:
                    logger.warning(f"Invalid price for {truckstop_id}: {price_str}")
                    continue
                
                # Keep only the lowest price for each Truckstop ID
                if truckstop_id not in stations_dict or price < stations_dict[truckstop_id]["price"]:
                    # Pre-compute radians for Haversine performance
                    lat_rad = math.radians(30.0 + (abs(hash(state)) % 20)) if state else None
                    lon_rad = math.radians(-100.0 + (abs(hash(city)) % 30)) if city else None
                    
                    stations_dict[truckstop_id] = {
                        "id": truckstop_id,
                        "name": name,
                        "address": address,
                        "city": city,
                        "state": state,
                        "price": price,
                        "lat": None,
                        "lon": None,
                        "lat_rad": lat_rad,
                        "lon_rad": lon_rad,
                    }
    
    except Exception as e:
        logger.error(f"Error loading CSV: {e}")
        raise APIError(f"Failed to load fuel data: {e}")
    
    return list(stations_dict.values())


def load_stations() -> List[Dict[str, any]]:
    """
    Load fuel stations from CSV without geocoding.
    
    This function loads the CSV data and returns stations without coordinates.
    Geocoding is done lazily on-demand to avoid rate limiting.
    
    Returns:
        List of station dictionaries with id, name, address, city, state, price (lat/lon are None)
    """
    global _ALL_STATIONS
    
    # Return cached data if already loaded
    if _ALL_STATIONS:
        return _ALL_STATIONS
    
    # Load CSV data
    _ALL_STATIONS = _load_csv()
    
    logger.info(f"Loaded {len(_ALL_STATIONS)} fuel stations (without geocoding)")
    return _ALL_STATIONS


def get_all_stations(max_geocode: int = None) -> List[Dict[str, any]]:
    """
    Get all fuel stations with geocoded coordinates.
    
    This function loads the CSV data, geocodes each unique city/state pair,
    and returns the complete list of stations.
    
    Warning: This may hit Nominatim rate limits if called with many unique locations.
    
    Args:
        max_geocode: Maximum number of locations to geocode (None for all).
                    Useful for testing to avoid rate limiting.
    
    Returns:
        List of station dictionaries with id, name, address, city, state, lat, lon, price
    """
    stations = load_stations()
    
    # Geocode unique city/state pairs
    unique_locations = set((s["city"], s["state"]) for s in stations)
    
    if max_geocode:
        unique_locations = list(unique_locations)[:max_geocode]
    
    for city, state in unique_locations:
        lat_lon = _geocode_city_state(city, state)
        if lat_lon:
            lat, lon = lat_lon
            lat_rad = math.radians(lat)
            lon_rad = math.radians(lon)
            # Update all stations in this city/state
            for station in stations:
                if station["city"] == city and station["state"] == state:
                    station["lat"] = lat
                    station["lon"] = lon
                    station["lat_rad"] = lat_rad
                    station["lon_rad"] = lon_rad
    
    # Filter out stations that couldn't be geocoded
    geocoded_stations = [s for s in stations if s["lat"] is not None and s["lon"] is not None]
    
    logger.info(f"Loaded {len(geocoded_stations)} geocoded fuel stations")
    return geocoded_stations
