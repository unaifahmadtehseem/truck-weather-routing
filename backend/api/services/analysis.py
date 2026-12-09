"""Turns routes + hourly weather into per-checkpoint risk, route statistics and a recommendation."""
from datetime import datetime, timedelta, timezone

from ..errors import ApiError
from .checkpoints import segment_miles
from .recommendation import recommend
from .risk import assess_conditions, summarize_levels
from .weather import hours_needed, load_weather, location_key, MAX_FORECAST_DAYS_AHEAD

FORECAST_HOURS = 48


def floor_hour(dt):
    return dt.astimezone(timezone.utc).replace(minute=0, second=0, microsecond=0)


def _conditions(series, hour_index):
    """(wind, rain, snow) at an hour index, or None if any value is missing."""
    if series is None or hour_index < 0 or hour_index >= len(series["wind"]):
        return None
    values = (series["wind"][hour_index], series["rain"][hour_index], series["snow"][hour_index])
    return None if any(v is None for v in values) else values


def analyze_route(route, series_by_loc, base_hour, load_lb):
    """Risk at the truck's ETA for every checkpoint, plus the 0-48h forecast arrays for the heatmap."""
    miles = segment_miles([c["distance_mi"] for c in route["checkpoints"]], route["distance_mi"])
    out_checkpoints, levels = [], []

    for cp in route["checkpoints"]:
        series = series_by_loc.get(location_key(cp["lat"], cp["lon"]))
        eta = datetime.fromisoformat(cp["eta"].replace("Z", "+00:00"))
        eta_index = int(round((eta - base_hour).total_seconds() / 3600))

        at_eta = _conditions(series, eta_index)
        if at_eta is None:
            weather, risk = None, None
            levels.append(None)
        else:
            a = assess_conditions(*at_eta, load_lb)
            weather = {"wind_mph": round(at_eta[0], 1), "rain_in_hr": round(at_eta[1], 2), "snow_in_hr": round(at_eta[2], 2)}
            risk = {"level": a.level, "label": a.label, "reason": a.reason}
            levels.append(a.level)

        forecast = {"wind": [], "rain": [], "snow": [], "risk": []}
        for h in range(FORECAST_HOURS + 1):
            c = _conditions(series, h)
            if c is None:
                for key in forecast:
                    forecast[key].append(None)
            else:
                forecast["wind"].append(round(c[0], 1))
                forecast["rain"].append(round(c[1], 2))
                forecast["snow"].append(round(c[2], 2))
                forecast["risk"].append(assess_conditions(*c, load_lb).level)

        out_checkpoints.append({"index": cp["index"], "weather": weather, "risk": risk, "forecast": forecast})

    return {"id": route["id"], "stats": summarize_levels(levels, miles), "checkpoints": out_checkpoints}


def assess_routes(routes, departure, load_lb):
    """Full assessment: fetch weather once for all routes, analyse each, recommend one."""
    base_hour = floor_hour(departure)
    n_hours = hours_needed(max(r["duration_s"] for r in routes), FORECAST_HOURS)

    last_day = (base_hour + timedelta(hours=n_hours - 1)).date()
    if last_day > datetime.now(timezone.utc).date() + timedelta(days=MAX_FORECAST_DAYS_AHEAD):
        raise ApiError(
            "Weather forecasts only extend about two weeks ahead. Choose an earlier departure.", 422, "forecast_unavailable"
        )

    points = [(c["lat"], c["lon"]) for r in routes for c in r["checkpoints"]]
    series = load_weather(points, base_hour, n_hours)

    analyzed = [analyze_route(r, series, base_hour, load_lb) for r in routes]
    usable = [a for a in analyzed if a["stats"]["avg_risk"] is not None]
    if not usable:
        raise ApiError("Weather data was unavailable along these routes. Please try again.", 502, "weather_unavailable")

    by_id = {r["id"]: r for r in routes}
    candidates = [
        {"id": a["id"], "number": by_id[a["id"]]["number"], "duration_s": by_id[a["id"]]["duration_s"], "stats": a["stats"]}
        for a in usable
    ]
    return {
        "weather": {"source": "Open-Meteo", "base_time": base_hour.strftime("%Y-%m-%dT%H:%M:%SZ"), "hours": FORECAST_HOURS + 1},
        "routes": analyzed,
        "recommendation": recommend(candidates),
    }
