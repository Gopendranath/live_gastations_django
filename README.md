# Fuel Route API

A Django REST API that accepts a start and end location (both within the USA), returns an optimal fuel stop plan along the route, and calculates total fuel cost. The vehicle has a 500-mile maximum range and 10 miles per gallon fuel efficiency.

The API uses the OSRM routing service for route calculation and Nominatim for geocoding. Fuel station data is loaded from a CSV file into memory at startup for fast lookups.

## Setup Instructions

### Prerequisites

- Python 3.13 or higher
- [uv](https://github.com/astral-sh/uv) package manager

### Installation

1. Clone the repository and navigate to the project directory.

2. Install dependencies using uv:
   ```bash
   uv sync
   ```

3. Create a `.env` file with your configuration (see Environment Variables section below):
   ```bash
   cp .env.example .env
   # Edit .env with your settings
   ```

4. Populate the fuel stations data (see Data Setup section below).

5. Run the development server:
   ```bash
   uv run manage.py runserver
   ```

The API will be available at `http://localhost:8000`.

## Data Setup

The API requires fuel station data from the OPIS (Oil Price Information Service) dataset.

1. Obtain the `fuel-prices.csv` file from OPIS or your data provider.

2. Place the file at `data/fuel-prices.csv` with the following columns:
   - `OPIS Truckstop ID`
   - `Truckstop Name`
   - `Address`
   - `City`
   - `State`
   - `Rack ID`
   - `Retail Price`

3. The CSV is automatically loaded into memory when the server starts.

## API Usage

### Example Request

```bash
curl -X POST http://localhost:8000/api/route/ \
  -H "Content-Type: application/json" \
  -d '{"start": "New York, NY", "end": "Los Angeles, CA"}'
```

### Example Response

```json
{
  "start": "New York, NY",
  "end": "Los Angeles, CA",
  "total_distance_miles": 2798.39,
  "total_fuel_gallons": 279.84,
  "total_fuel_cost_usd": 456.52,
  "fuel_stops": [
    {
      "order": 1,
      "name": "KUM & GO #1568",
      "city": "Waynesville",
      "state": "MO",
      "price_per_gallon": 3.099,
      "gallons_purchased": 50.0,
      "cost_at_stop": 154.95,
      "latitude": 41.0,
      "longitude": -81.0,
      "miles_into_trip": 401.66
    }
  ],
  "route_polyline": "",
  "map_url": "https://www.openstreetmap.org/?mlat=41.11&mlon=-96.22#map=6/41.11/-96.22"
}
```

**Response Fields:**
- `start`: Starting location as provided
- `end`: Ending location as provided
- `total_distance_miles`: Total driving distance in miles
- `total_fuel_gallons`: Estimated fuel needed (distance / 10 MPG)
- `total_fuel_cost_usd`: Estimated total fuel cost
- `fuel_stops`: Array of optimal fuel stops with station details
- `route_polyline`: Route geometry (placeholder for future implementation)
- `map_url`: OpenStreetMap URL centered on the route midpoint

### Health Check

```bash
curl http://localhost:8000/api/health/
```

Response:
```json
{
  "status": "ok",
  "stations_loaded": 6738,
  "version": "1.0.0"
}
```

### Error Responses

All errors follow this format:

```json
{
  "error": "error_type",
  "detail": "Human-readable error description"
}
```

Common error codes:
- `400`: Validation error or location outside USA
- `429`: Rate limit exceeded (30 requests per minute)
- `503`: External service error (OSRM/Nominatim)
- `500`: Internal server error

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DJANGO_SECRET_KEY` | Django secret key for security | `your-secret-key` |
| `DJANGO_DEBUG` | Enable debug mode | `True` |
| `ALLOWED_HOSTS` | Comma-separated list of allowed hosts | `localhost,127.0.0.1` |
| `OSRM_BASE_URL` | OSRM routing service URL | `http://router.project-osrm.org` |
| `NOMINATIM_USER_AGENT` | User agent for Nominatim geocoding | `fuel-route-api/1.0` |
| `FUEL_STOP_SEARCH_RADIUS_MILES` | Search radius for fuel stations | `50` |
| `VEHICLE_RANGE_MILES` | Maximum vehicle range | `500` |
| `VEHICLE_MPG` | Vehicle fuel efficiency | `10` |

Create a `.env` file in the project root with these variables. **Never commit the `.env` file.**

## Running Tests

```bash
uv run pytest -v
```

All 23 tests should pass. Tests use mocked HTTP calls and do not make real network requests.

## Project Structure

```
fuel_route/
├── api/
│   ├── views.py         # RouteView and HealthView
│   ├── urls.py          # URL routing
│   ├── serializers.py   # Input validation
│   ├── middleware.py    # Rate limiting
│   ├── fuel_loader.py   # CSV loading
│   ├── geocoder.py      # Nominatim wrapper
│   ├── router.py        # OSRM wrapper
│   └── algorithm.py     # Fuel stop planning
├── data/
│   └── fuel-prices.csv  # Fuel station data
├── tests/               # Test suite
├── .env                 # Environment variables (not committed)
└── README.md            # This file
```

## Rate Limiting

The API implements rate limiting of 30 requests per minute per IP address. If exceeded, the API returns:

```json
{
  "error": "rate_limited",
  "detail": "Rate limit exceeded: 30 requests per 60 seconds. Please try again later."
}
```

## Technologies

- **Python 3.13+** with type hints
- **Django 6.0+** + Django REST Framework
- **OSRM** (Open Source Routing Machine) for route calculation
- **Nominatim** via geopy for geocoding
- **uv** for dependency management
- **pytest** for testing

## License

MIT License
