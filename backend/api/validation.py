"""Request parsing and validation. Raises ApiError with user-facing messages."""
from datetime import datetime, timedelta, timezone

from .errors import ApiError

MAX_LOAD_LB = 80_000
INTERVALS_MI = (10, 25, 50)
MAX_DAYS_AHEAD = 13  # leaves room for the 48h slider and a long trip inside Open-Meteo's 16-day window
MAX_CHECKPOINTS = 600


def _number(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ApiError(f"{field} must be a number.", 400, "invalid_request")
    try:
        return float(value)
    except ValueError:
        raise ApiError(f"{field} must be a number.", 400, "invalid_request")


def parse_departure(value):
    if not isinstance(value, str) or not value.strip():
        raise ApiError("Enter a departure date and time.", 400, "invalid_departure")
    try:
        dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        raise ApiError("The departure date/time is not valid.", 400, "invalid_departure")
    if dt.tzinfo is None:
        raise ApiError("The departure date/time must include a timezone.", 400, "invalid_departure")
    dt = dt.astimezone(timezone.utc)
    now = datetime.now(timezone.utc)
    if dt < now - timedelta(hours=24):
        raise ApiError("Departure can't be more than a day in the past.", 400, "invalid_departure")
    if dt > now + timedelta(days=MAX_DAYS_AHEAD):
        raise ApiError(f"Weather forecasts only reach about {MAX_DAYS_AHEAD} days ahead. Choose an earlier departure.", 400, "invalid_departure")
    return dt


def parse_load(value):
    load = _number(value, "Load weight")
    if not 1 <= load <= MAX_LOAD_LB:
        raise ApiError(f"Load weight must be between 1 and {MAX_LOAD_LB:,} lb.", 400, "invalid_load")
    return load


def parse_routes_request(data):
    origin = str(data.get("origin") or "").strip()
    destination = str(data.get("destination") or "").strip()
    if not origin:
        raise ApiError("Enter an origin.", 400, "invalid_origin")
    if not destination:
        raise ApiError("Enter a destination.", 400, "invalid_destination")
    if origin.lower() == destination.lower():
        raise ApiError("Origin and destination are the same. Enter two different places.", 400, "same_location")

    interval = _number(data.get("interval_mi"), "Checkpoint interval")
    if interval not in INTERVALS_MI:
        raise ApiError("Checkpoint interval must be 10, 25 or 50 miles.", 400, "invalid_interval")

    return {
        "origin": origin,
        "destination": destination,
        "departure": parse_departure(data.get("departure")),
        "load_lb": parse_load(data.get("load_lb")),
        "interval_mi": int(interval),
    }


def parse_assess_request(data):
    raw_routes = data.get("routes")
    if not isinstance(raw_routes, list) or not 1 <= len(raw_routes) <= 3:
        raise ApiError("Provide between 1 and 3 routes to assess.", 400, "invalid_request")

    routes = []
    for i, r in enumerate(raw_routes):
        try:
            cps = [
                {
                    "index": int(c["index"]),
                    "distance_mi": float(c["distance_mi"]),
                    "lat": float(c["lat"]),
                    "lon": float(c["lon"]),
                    "eta": str(c["eta"]),
                }
                for c in r["checkpoints"]
            ]
            route = {
                "id": str(r["id"]),
                "number": int(r.get("number", i + 1)),
                "distance_mi": float(r["distance_mi"]),
                "duration_s": float(r["duration_s"]),
                "checkpoints": cps,
            }
            for c in cps:  # validates ETA format up front
                datetime.fromisoformat(c["eta"].replace("Z", "+00:00"))
        except (KeyError, TypeError, ValueError):
            raise ApiError("The route data was incomplete. Please search again.", 400, "invalid_request")
        if not 2 <= len(cps) <= MAX_CHECKPOINTS or route["distance_mi"] <= 0:
            raise ApiError("The route data was incomplete. Please search again.", 400, "invalid_request")
        routes.append(route)

    return {
        "routes": routes,
        "departure": parse_departure(data.get("departure")),
        "load_lb": parse_load(data.get("load_lb")),
    }
