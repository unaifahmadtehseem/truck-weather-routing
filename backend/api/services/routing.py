"""Mapbox Geocoding + Directions. The token stays on the server."""
import logging
from urllib.parse import quote

import requests
from django.conf import settings
from django.core.cache import cache

from ..errors import ApiError

log = logging.getLogger(__name__)

GEOCODE_URL = "https://api.mapbox.com/geocoding/v5/mapbox.places/{query}.json"
DIRECTIONS_URL = "https://api.mapbox.com/directions/v5/mapbox/driving/{coords}"
METERS_PER_MILE = 1609.344
TIMEOUT_S = 15


def _token():
    if not settings.MAPBOX_ACCESS_TOKEN:
        raise ApiError(
            "Routing is not configured on the server (missing MAPBOX_ACCESS_TOKEN).", status=503, code="not_configured"
        )
    return settings.MAPBOX_ACCESS_TOKEN


def _get(url, params, what):
    try:
        resp = requests.get(url, params=params, timeout=TIMEOUT_S)
    except requests.RequestException:
        log.exception("%s request failed", what)
        raise ApiError(f"The {what} service could not be reached. Please try again.", 502, "routing_unavailable")
    if resp.status_code in (401, 403):
        raise ApiError("The Mapbox token was rejected. Check MAPBOX_ACCESS_TOKEN.", 503, "not_configured")
    if resp.status_code == 429:
        raise ApiError(f"The {what} service is rate limited. Please try again shortly.", 502, "routing_unavailable")
    if resp.status_code >= 500:
        raise ApiError(f"The {what} service is having problems. Please try again.", 502, "routing_unavailable")
    try:
        return resp.status_code, resp.json()
    except ValueError:
        raise ApiError(f"The {what} service returned an unreadable response.", 502, "routing_unavailable")


def geocode(query, field):
    """Resolve free text to {label, lat, lon}. `field` is 'origin' or 'destination' for messages."""
    key = f"geo:{settings.GEOCODER_COUNTRY}:{query.strip().lower()}"
    cached = cache.get(key)
    if cached:
        return cached

    params = {"access_token": _token(), "limit": 1, "autocomplete": "false"}
    if settings.GEOCODER_COUNTRY:
        params["country"] = settings.GEOCODER_COUNTRY
    status, data = _get(GEOCODE_URL.format(query=quote(query.strip(), safe="")), params, "geocoding")
    features = data.get("features") or []
    if status != 200 or not features:
        raise ApiError(f"Could not find a location for the {field} \"{query}\".", 422, f"invalid_{field}")

    lon, lat = features[0]["center"]
    result = {"label": features[0].get("place_name", query), "lat": lat, "lon": lon}
    cache.set(key, result, 24 * 3600)
    return result


def fetch_routes(origin, destination):
    """Up to 3 driving routes. Each: {distance_mi, duration_s, coords [[lon, lat]], segment_durations}."""
    key = f"dir:{origin['lon']:.4f},{origin['lat']:.4f}:{destination['lon']:.4f},{destination['lat']:.4f}"
    cached = cache.get(key)
    if cached:
        return cached

    coords = f"{origin['lon']},{origin['lat']};{destination['lon']},{destination['lat']}"
    params = {
        "access_token": _token(),
        "alternatives": "true",
        "geometries": "geojson",
        "overview": "full",
        "annotations": "duration",
        "steps": "false",
    }
    status, data = _get(DIRECTIONS_URL.format(coords=coords), params, "routing")
    if data.get("code") in ("NoRoute", "NoSegment") or (status == 200 and not data.get("routes")):
        raise ApiError("No drivable route was found between those locations.", 422, "no_route")
    if status != 200 or data.get("code") != "Ok":
        log.error("Mapbox directions error: %s %s", status, data.get("code"))
        raise ApiError("The routing service could not build a route for this trip.", 502, "routing_unavailable")

    routes = []
    for r in data["routes"][:3]:
        annotation = (r.get("legs") or [{}])[0].get("annotation") or {}
        routes.append(
            {
                "distance_mi": r["distance"] / METERS_PER_MILE,
                "duration_s": r["duration"],
                "coords": r["geometry"]["coordinates"],
                "segment_durations": annotation.get("duration") if len(r.get("legs", [])) == 1 else None,
            }
        )
    cache.set(key, routes, 600)
    return routes
