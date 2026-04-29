"""
Serializers for the Fuel Route API.

Handles input validation for route requests.
"""

from rest_framework import serializers


class RouteRequestSerializer(serializers.Serializer):
    """
    Serializer for route request input validation.
    
    Validates that start and end locations are provided and are different.
    """
    start = serializers.CharField(required=True, max_length=200)
    end = serializers.CharField(required=True, max_length=200)
    
    def validate(self, data: dict) -> dict:
        """
        Validate that start and end locations are not the same.
        
        Args:
            data: Dictionary containing start and end location strings
            
        Returns:
            Validated data dictionary
            
        Raises:
            ValidationError: If start and end are the same (case-insensitive)
        """
        start = data.get("start", "").strip()
        end = data.get("end", "").strip()
        
        if start.lower() == end.lower():
            raise serializers.ValidationError(
                {"end": "Start and end locations must be different."}
            )
        
        return data
