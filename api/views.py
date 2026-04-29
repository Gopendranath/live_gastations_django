"""
Views for the Fuel Route API.

Provides the main route planning endpoint.
"""

import logging
import time

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from drf_spectacular.utils import extend_schema, OpenApiResponse, OpenApiExample

from api.serializers import RouteRequestSerializer
from api.geocoder import geocode_location
from api.router import get_route
from api.fuel_loader import get_all_stations
from api.algorithm import plan_fuel_stops

logger = logging.getLogger(__name__)


@extend_schema(
    operation_id="plan_route",
    summary="Calculate optimal fuel stops for a route",
    description="Accepts start and end locations within the USA and returns an optimal fuel stop plan along the route, including total fuel cost.",
    request=RouteRequestSerializer,
    responses={
        200: OpenApiResponse(description="Route plan with fuel stops calculated successfully."),
        400: OpenApiResponse(description="Validation error in request."),
        422: OpenApiResponse(description="No fuel stations found along the route."),
        500: OpenApiResponse(description="Internal server error."),
    },
)
class RouteView(APIView):
    """
    API view for calculating optimal fuel stops along a route.
    
    POST /api/route/
    
    Request body:
    {
        "start": "New York, NY",
        "end": "Los Angeles, CA"
    }
    
    Returns fuel stop plan with total distance, fuel gallons, cost, and stops.
    """
    
    def post(self, request) -> Response:
        """
        Handle POST request to plan fuel stops for a route.
        
        Args:
            request: DRF request object with start and end locations
            
        Returns:
            Response with fuel stop plan or error details
        """
        start_time = time.time()
        outcome = "success"
        error_type = None
        num_stops = 0
        
        # Step 1: Deserialize and validate request
        serializer = RouteRequestSerializer(data=request.data)
        if not serializer.is_valid():
            outcome = "error"
            error_type = "validation"
            processing_time = int((time.time() - start_time) * 1000)
            start_loc = request.data.get("start", "unknown")
            end_loc = request.data.get("end", "unknown")
            logger.warning(
                f"ROUTE_REQUEST | start={start_loc} | end={end_loc} | "
                f"time_ms={processing_time} | stops=0 | outcome={outcome} | error={error_type}"
            )
            return Response(
                {
                    "error": "validation_error",
                    "detail": serializer.errors
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        start_location = serializer.validated_data["start"]
        end_location = serializer.validated_data["end"]
        
        # Step 2: Geocode start and end locations
        try:
            start_lat, start_lon = geocode_location(start_location)
            end_lat, end_lon = geocode_location(end_location)
        except ValueError as e:
            outcome = "error"
            error_type = "location"
            processing_time = int((time.time() - start_time) * 1000)
            logger.warning(
                f"ROUTE_REQUEST | start={start_location} | end={end_location} | "
                f"time_ms={processing_time} | stops=0 | outcome={outcome} | error={error_type}"
            )
            return Response(
                {
                    "error": "location_error",
                    "detail": str(e)
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        except RuntimeError as e:
            outcome = "error"
            error_type = "geocoding_service"
            processing_time = int((time.time() - start_time) * 1000)
            logger.warning(
                f"ROUTE_REQUEST | start={start_location} | end={end_location} | "
                f"time_ms={processing_time} | stops=0 | outcome={outcome} | error={error_type}"
            )
            return Response(
                {
                    "error": "Geocoding Service Error",
                    "detail": str(e)
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        
        # Step 3: Get route from OSRM
        try:
            route_result = get_route((start_lat, start_lon), (end_lat, end_lon))
        except RuntimeError as e:
            outcome = "error"
            error_type = "routing"
            processing_time = int((time.time() - start_time) * 1000)
            logger.warning(
                f"ROUTE_REQUEST | start={start_location} | end={end_location} | "
                f"time_ms={processing_time} | stops=0 | outcome={outcome} | error={error_type}"
            )
            return Response(
                {
                    "error": "Routing Error",
                    "detail": str(e)
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        
        # Step 4: Get all fuel stations
        stations = get_all_stations()
        
        # Step 5: Plan fuel stops
        try:
            fuel_plan = plan_fuel_stops(
                route_result["polyline_coords"],
                route_result["distance_miles"],
                stations
            )
            num_stops = len(fuel_plan["stops"])
        except ValueError as e:
            outcome = "error"
            error_type = "no_station_found"
            processing_time = int((time.time() - start_time) * 1000)
            logger.warning(
                f"ROUTE_REQUEST | start={start_location} | end={end_location} | "
                f"time_ms={processing_time} | stops=0 | outcome={outcome} | error={error_type}"
            )
            return Response(
                {
                    "error": "no_station_found",
                    "detail": str(e)
                },
                status=status.HTTP_422_UNPROCESSABLE_ENTITY
            )
        except Exception as e:
            outcome = "error"
            error_type = "internal_error"
            processing_time = int((time.time() - start_time) * 1000)
            logger.error(
                f"ROUTE_REQUEST | start={start_location} | end={end_location} | "
                f"time_ms={processing_time} | stops=0 | outcome={outcome} | error={error_type}"
            )
            logger.exception(f"Unexpected error planning fuel stops: {e}")
            return Response(
                {
                    "error": "internal_error",
                    "detail": "An unexpected error occurred"
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        # Step 6: Build and return response
        response_data = {
            "start": start_location,
            "end": end_location,
            "total_distance_miles": route_result["distance_miles"],
            "total_fuel_gallons": fuel_plan["total_fuel_gallons"],
            "total_fuel_cost_usd": fuel_plan["total_fuel_cost_usd"],
            "fuel_stops": fuel_plan["stops"],
            "route_polyline": "",  # Placeholder - would need polyline encoding
            "map_url": route_result["map_url"]
        }
        
        processing_time = int((time.time() - start_time) * 1000)
        logger.info(
            f"ROUTE_REQUEST | start={start_location} | end={end_location} | "
            f"time_ms={processing_time} | stops={num_stops} | outcome={outcome} | error=None"
        )
        
        return Response(response_data, status=status.HTTP_200_OK)


@extend_schema(
    operation_id="health_check",
    summary="Health check endpoint",
    description="Returns service status and basic statistics including the number of loaded fuel stations.",
    responses={
        200: OpenApiResponse(description="Service is healthy."),
    },
)
class HealthView(APIView):
    """
    API view for health check endpoint.
    
    GET /api/health/
    
    Returns service status and basic statistics.
    """
    
    def get(self, request) -> Response:
        """
        Handle GET request for health check.
        
        Returns:
            Response with status, station count, and version
        """
        stations = get_all_stations()
        
        return Response({
            "status": "ok",
            "stations_loaded": len(stations),
            "version": "1.0.0"
        }, status=status.HTTP_200_OK)
