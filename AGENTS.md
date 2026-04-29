# AGENTS.md — Fuel Route API

## Project Overview
A Django REST API that accepts a start and end location (both within the USA), returns an optimal fuel stop plan along the route, and calculates total fuel cost. The vehicle has a **500-mile max range** and **10 miles per gallon**.

---

## Tech Stack
- **Python**: managed via `uv`
- **Framework**: Django (latest stable) + Django REST Framework
- **Routing API**: OSRM (free, no API key — `router.project-osrm.org`)
- **Geocoding**: Nominatim via `geopy` (free, no API key)
- **Fuel Data**: OPIS CSV loaded into memory at startup
- **Package Manager**: `uv`

---

## Project Structure
```
fuel_route/
├── AGENTS.md
├── pyproject.toml
├── uv.lock
├── manage.py
├── fuel_route/          # Django project config
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── api/                 # Main app
│   ├── views.py         # RouteView — main endpoint
│   ├── urls.py
│   ├── serializers.py   # Input validation
│   ├── fuel_loader.py   # Loads CSV into memory at startup
│   ├── geocoder.py      # Nominatim wrapper with simple cache
│   ├── router.py        # OSRM wrapper
│   └── algorithm.py     # Fuel stop selection logic
└── data/
    └── fuel_prices.csv  # OPIS fuel station dataset
```

---

## Coding Rules for the Agent

### General
- Use **Python type hints** on all functions.
- All modules must have a **module-level docstring**.
- Never use `print()` — use Python's `logging` module.
- Never hardcode URLs — store in `settings.py` as constants.
- All external HTTP calls must have a **timeout** (default: 10 seconds).
- Wrap all external API calls in try/except and raise meaningful `APIError` exceptions.

### Django
- Use **class-based views** (inherit from `APIView`).
- Use DRF `Serializer` for all input validation — never validate manually in the view.
- Keep views thin: views call services, services contain logic.
- `api/apps.py` must use `AppConfig.ready()` to preload fuel data into memory.

### Algorithm
- Use the **Haversine formula** for distance between two lat/lon points.
- A fuel stop is considered "on the route" if it is within **50 miles** of any route waypoint.
- At each 500-mile mark, select the cheapest station within range.
- If multiple rows exist for the same station (same Truckstop ID), use the **lowest price**.

### Performance
- Fuel CSV is loaded **once** at app startup into a module-level list — never re-read per request.
- Geocoding results are cached in a **module-level dict** keyed by location string.
- The OSRM routing API must be called **at most once** per request.

### Response Contract
Every successful response must include:
```json
{
  "start": "string",
  "end": "string",
  "total_distance_miles": float,
  "total_fuel_gallons": float,
  "total_fuel_cost_usd": float,
  "fuel_stops": [
    {
      "order": int,
      "name": "string",
      "city": "string",
      "state": "string",
      "price_per_gallon": float,
      "gallons_purchased": float,
      "cost_at_stop": float,
      "latitude": float,
      "longitude": float,
      "miles_into_trip": float
    }
  ],
  "route_polyline": "string",
  "map_url": "string"
}
```

Error responses must follow:
```json
{
  "error": "string",
  "detail": "string"
}
```

---

## Environment Variables
Store in `.env` (never commit):
```
DJANGO_SECRET_KEY=your-secret-key
DJANGO_DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
OSRM_BASE_URL=http://router.project-osrm.org
NOMINATIM_USER_AGENT=fuel-route-api/1.0
FUEL_STOP_SEARCH_RADIUS_MILES=50
VEHICLE_RANGE_MILES=500
VEHICLE_MPG=10
```

---

## Commands
```bash
# Install dependencies
uv sync

# Run dev server
uv run manage.py runserver

# Run tests
uv run pytest

# Add a package
uv add <package>
```

---

## Do Not
- Do NOT use `django.db` / ORM for fuel data — it lives in memory only.
- Do NOT call the routing API more than once per request.
- Do NOT expose the Django `SECRET_KEY` or `.env` file.
- Do NOT use synchronous `time.sleep()` anywhere.
- Do NOT return HTML — this is a pure JSON API.