"""
Tests for the geocoding module.
"""

import pytest
from unittest.mock import patch, MagicMock
from api.geocoder import geocode_location, _GEOCODE_CACHE


class TestGeocodeLocation:
    """Tests for the geocode_location function."""
    
    def setup_method(self):
        """Clear the geocode cache before each test."""
        _GEOCODE_CACHE.clear()
    
    def test_geocode_chicago_from_known_cities(self):
        """
        Test that Chicago geocoding returns coords near (41.85, -87.65).
        
        Chicago is in the KNOWN_CITIES lookup, so this tests the fast path.
        """
        lat, lon = geocode_location("Chicago, IL")
        
        # Should be near (41.8781, -87.6298)
        assert 41.0 <= lat <= 42.0, f"Expected lat ~41.85, got {lat}"
        assert -88.0 <= lon <= -87.0, f"Expected lon ~-87.65, got {lon}"
    
    def test_geocode_new_york_from_known_cities(self):
        """
        Test that New York geocoding returns correct coords.
        """
        lat, lon = geocode_location("New York, NY")
        
        # Should be near (40.7128, -74.0060)
        assert 40.0 <= lat <= 41.0, f"Expected lat ~40.71, got {lat}"
        assert -75.0 <= lon <= -73.0, f"Expected lon ~-74.01, got {lon}"
    
    def test_geocode_outside_usa(self):
        """
        Test that "London, UK" raises ValueError mentioning USA bounds.
        """
        with pytest.raises(ValueError) as exc_info:
            geocode_location("London, UK")
        
        # Error message should mention USA or bounds
        error_msg = str(exc_info.value).lower()
        assert "usa" in error_msg or "bounds" in error_msg or "outside" in error_msg
    
    def test_geocode_caching(self):
        """
        Test that repeated calls return cached result (no second HTTP call).
        """
        # First call
        result1 = geocode_location("Chicago, IL")
        
        # Second call should return cached result
        result2 = geocode_location("Chicago, IL")
        
        # Results should be identical
        assert result1 == result2
        # Cache key should be normalized (lowercase)
        assert "chicago, il" in _GEOCODE_CACHE
    
    @patch("api.geocoder.Nominatim")
    def test_geocode_api_call_for_unknown_city(self, mock_nominatim_class):
        """
        Test that unknown cities trigger a Nominatim API call.
        """
        # Setup mock
        mock_geocoder = MagicMock()
        mock_location = MagicMock()
        mock_location.latitude = 39.7392
        mock_location.longitude = -104.9903
        mock_geocoder.geocode.return_value = mock_location
        mock_nominatim_class.return_value = mock_geocoder
        
        # Call with an unknown city (not in KNOWN_CITIES)
        lat, lon = geocode_location("SomeUnknownCity, XX")
        
        # Should have made the API call
        mock_nominatim_class.assert_called_once()
        mock_geocoder.geocode.assert_called_once()
        
        # Check returned coordinates
        assert lat == 39.7392
        assert lon == -104.9903
    
    @patch("api.geocoder.Nominatim")
    def test_geocode_api_not_found(self, mock_nominatim_class):
        """
        Test that Nominatim returning None raises ValueError.
        """
        # Setup mock to return None (not found)
        mock_geocoder = MagicMock()
        mock_geocoder.geocode.return_value = None
        mock_nominatim_class.return_value = mock_geocoder
        
        with pytest.raises(ValueError) as exc_info:
            geocode_location("Nowhereville, XX")
        
        assert "not found" in str(exc_info.value).lower()
    
    @patch("api.geocoder.Nominatim")
    def test_geocode_api_outside_usa(self, mock_nominatim_class):
        """
        Test that coordinates outside USA bounds raise ValueError.
        """
        # Setup mock to return London coordinates
        mock_geocoder = MagicMock()
        mock_location = MagicMock()
        mock_location.latitude = 51.5074  # London lat (outside USA)
        mock_location.longitude = -0.1278  # London lon
        mock_geocoder.geocode.return_value = mock_location
        mock_nominatim_class.return_value = mock_geocoder
        
        with pytest.raises(ValueError) as exc_info:
            geocode_location("Paris, France")
        
        # Should mention being outside USA bounds
        error_msg = str(exc_info.value).lower()
        assert "outside" in error_msg or "usa" in error_msg or "bounds" in error_msg
    
    @patch("api.geocoder.Nominatim")
    def test_geocode_api_timeout(self, mock_nominatim_class):
        """
        Test that geocoder timeout raises RuntimeError with user-friendly message.
        """
        from geopy.exc import GeocoderTimedOut
        
        # Setup mock to raise timeout
        mock_geocoder = MagicMock()
        mock_geocoder.geocode.side_effect = GeocoderTimedOut("Timeout")
        mock_nominatim_class.return_value = mock_geocoder
        
        with pytest.raises(RuntimeError) as exc_info:
            geocode_location("Slow City, SS")
        
        assert "unavailable" in str(exc_info.value).lower()
    
    @patch("api.geocoder.Nominatim")
    def test_geocode_api_service_error(self, mock_nominatim_class):
        """
        Test that geocoder service error raises RuntimeError with user-friendly message.
        """
        from geopy.exc import GeocoderServiceError
        
        # Setup mock to raise service error
        mock_geocoder = MagicMock()
        mock_geocoder.geocode.side_effect = GeocoderServiceError("Service Error")
        mock_nominatim_class.return_value = mock_geocoder
        
        with pytest.raises(RuntimeError) as exc_info:
            geocode_location("Error City, EE")
        
        assert "unavailable" in str(exc_info.value).lower()
