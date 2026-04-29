"""
API app configuration.
"""

from django.apps import AppConfig
import logging

logger = logging.getLogger(__name__)


class ApiConfig(AppConfig):
    """Configuration for the API app."""
    
    name = "api"
    
    def ready(self) -> None:
        """
        Called when the app is ready.
        
        Warms the fuel station cache by loading all stations at startup.
        Note: Geocoding is lazy to avoid rate limiting Nominatim.
        """
        try:
            from api.fuel_loader import load_stations
            stations = load_stations()
            logger.info(f"Fuel station cache warmed with {len(stations)} stations (geocoding on-demand)")
        except Exception as e:
            logger.error(f"Failed to warm fuel station cache: {e}")
