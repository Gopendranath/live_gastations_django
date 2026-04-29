"""
Middleware for the Fuel Route API.

Provides rate limiting to prevent abuse.
"""

import logging
import time
from typing import Dict, List

from django.http import JsonResponse

logger = logging.getLogger(__name__)

# Rate limit: 30 requests per minute per IP
RATE_LIMIT_REQUESTS = 30
RATE_LIMIT_WINDOW = 60  # seconds


class RateLimitMiddleware:
    """
    Simple in-memory rate limiting middleware.
    
    Limits each IP to 30 requests per minute.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
        # Store request timestamps per IP: {ip: [timestamp1, timestamp2, ...]}
        self.request_history: Dict[str, List[float]] = {}
    
    def __call__(self, request):
        # Get client IP
        ip = self._get_client_ip(request)
        
        # Clean old entries and check rate limit
        now = time.time()
        if ip in self.request_history:
            # Remove timestamps older than the window
            self.request_history[ip] = [
                ts for ts in self.request_history[ip]
                if now - ts < RATE_LIMIT_WINDOW
            ]
        
        # Check if limit exceeded
        if ip in self.request_history and len(self.request_history[ip]) >= RATE_LIMIT_REQUESTS:
            logger.warning(f"Rate limit exceeded for IP: {ip}")
            return JsonResponse(
                {
                    "error": "rate_limited",
                    "detail": f"Rate limit exceeded: {RATE_LIMIT_REQUESTS} requests per {RATE_LIMIT_WINDOW} seconds. Please try again later."
                },
                status=429
            )
        
        # Record this request
        if ip not in self.request_history:
            self.request_history[ip] = []
        self.request_history[ip].append(now)
        
        return self.get_response(request)
    
    def _get_client_ip(self, request) -> str:
        """Get the client IP address from the request."""
        # Check for X-Forwarded-For header (when behind proxy)
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            ip = x_forwarded_for.split(",")[0].strip()
        else:
            ip = request.META.get("REMOTE_ADDR", "unknown")
        return ip
