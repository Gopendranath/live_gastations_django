"""
Tests for the route request serializer.
"""

import pytest
from api.serializers import RouteRequestSerializer


class TestRouteRequestSerializer:
    """Tests for RouteRequestSerializer validation."""
    
    def test_valid_input(self):
        """
        Test that valid start and end locations pass validation.
        
        "New York, NY" and "Los Angeles, CA" should pass.
        """
        data = {
            "start": "New York, NY",
            "end": "Los Angeles, CA"
        }
        serializer = RouteRequestSerializer(data=data)
        
        assert serializer.is_valid(), f"Expected valid, got errors: {serializer.errors}"
        assert serializer.validated_data["start"] == "New York, NY"
        assert serializer.validated_data["end"] == "Los Angeles, CA"
    
    def test_missing_end(self):
        """
        Test that missing end field returns a validation error.
        """
        data = {
            "start": "New York, NY"
        }
        serializer = RouteRequestSerializer(data=data)
        
        assert not serializer.is_valid()
        assert "end" in serializer.errors
        assert "This field is required." in str(serializer.errors["end"])
    
    def test_missing_start(self):
        """
        Test that missing start field returns a validation error.
        """
        data = {
            "end": "Los Angeles, CA"
        }
        serializer = RouteRequestSerializer(data=data)
        
        assert not serializer.is_valid()
        assert "start" in serializer.errors
    
    def test_same_start_end(self):
        """
        Test that same start and end locations fail validation.
        
        "Chicago, IL" and "chicago, il" (case-insensitive) should fail.
        """
        data = {
            "start": "Chicago, IL",
            "end": "chicago, il"  # lowercase
        }
        serializer = RouteRequestSerializer(data=data)
        
        assert not serializer.is_valid()
        # Check for error message mentioning they must be different
        error_str = str(serializer.errors)
        assert "different" in error_str.lower() or "must" in error_str.lower()
    
    def test_same_start_end_after_strip(self):
        """
        Test that same start and end with extra whitespace fail validation.
        """
        data = {
            "start": "  Chicago, IL  ",
            "end": "Chicago, IL"
        }
        serializer = RouteRequestSerializer(data=data)
        
        assert not serializer.is_valid()
    
    def test_empty_strings(self):
        """
        Test that empty strings are treated as missing.
        """
        data = {
            "start": "",
            "end": "Los Angeles, CA"
        }
        serializer = RouteRequestSerializer(data=data)
        
        # Empty string should fail required validation
        assert not serializer.is_valid()
        assert "start" in serializer.errors
    
    def test_max_length_validation(self):
        """
        Test that locations over 200 characters fail validation.
        """
        data = {
            "start": "A" * 201,
            "end": "Los Angeles, CA"
        }
        serializer = RouteRequestSerializer(data=data)
        
        assert not serializer.is_valid()
        assert "start" in serializer.errors
    
    def test_boundary_max_length(self):
        """
        Test that locations exactly at 200 characters pass validation.
        """
        data = {
            "start": "A" * 200,
            "end": "Los Angeles, CA"
        }
        serializer = RouteRequestSerializer(data=data)
        
        # Should be valid (max_length includes the limit)
        # But start and end are different, so should pass
        assert serializer.is_valid()
