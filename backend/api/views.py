import json
import logging
from functools import wraps

from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST

from .errors import ApiError
from .services.analysis import assess_routes
from .services.checkpoints import build_checkpoints
from .services.geo import haversine_mi, thin_for_display
from .services.routing import fetch_routes, geocode
from .validation import MAX_CHECKPOINTS, parse_assess_request, parse_routes_request

log = logging.getLogger(__name__)


def api_view(fn):
    """Turn ApiError into a JSON error and hide unexpected exceptions behind a generic message."""

    @wraps(fn)
    def wrapper(request, *args, **kwargs):
        try:
            return fn(request, *args, **kwargs)
        except ApiError as e:
            return JsonResponse({"error": {"code": e.code, "message": e.message}}, status=e.status)
        except Exception:
            log.exception("Unhandled error in %s", fn.__name__)
            return JsonResponse(
                {"error": {"code": "server_error", "message": "Something went wrong on the server. Please try again."}},
                status=500,
            )

    return wrapper


def _json_body(request):
    try:
        data = json.loads(request.body or b"{}")
    except ValueError:
        raise ApiError("Request body must be valid JSON.", 400, "invalid_request")
    if not isinstance(data, dict):
        raise ApiError("Request body must be a JSON object.", 400, "invalid_request")
    return data


@require_GET
def health(request):
    return JsonResponse({"status": "ok"})


@require_POST
@api_view
def routes(request):
    """Geocode, fetch up to 3 routes, and build checkpoints + ETAs for each."""
    req = parse_routes_request(_json_body(request))
    origin = geocode(req["origin"], "origin")
    destination = geocode(req["destination"], "destination")
    if haversine_mi(origin["lat"], origin["lon"], destination["lat"], destination["lon"]) < 0.5:
        raise ApiError("Origin and destination resolve to the same place.", 400, "same_location")

    found = fetch_routes(origin, destination)
    out = []
    for i, r in enumerate(found, start=1):
        if r["distance_mi"] / req["interval_mi"] > MAX_CHECKPOINTS:
            raise ApiError("This trip would need too many checkpoints. Choose a larger interval.", 400, "invalid_interval")
        try:
            cps = build_checkpoints(
                r["coords"], r["distance_mi"], r["duration_s"], req["interval_mi"], req["departure"], r["segment_durations"]
            )
        except ValueError:
            raise ApiError("A route returned by the routing service was unusable.", 502, "routing_unavailable")
        out.append(
            {
                "id": f"route-{i}",
                "number": i,
                "distance_mi": round(r["distance_mi"], 2),
                "duration_s": int(round(r["duration_s"])),
                "geometry": thin_for_display(r["coords"]),
                "checkpoints": cps,
            }
        )

    return JsonResponse(
        {
            "origin": origin,
            "destination": destination,
            "departure": req["departure"].strftime("%Y-%m-%dT%H:%M:%SZ"),
            "interval_mi": req["interval_mi"],
            "requested_routes": 3,
            "routes": out,
        }
    )


@require_POST
@api_view
def assess(request):
    """Weather at each checkpoint ETA -> risk -> route stats -> recommendation."""
    req = parse_assess_request(_json_body(request))
    return JsonResponse(assess_routes(req["routes"], req["departure"], req["load_lb"]))
