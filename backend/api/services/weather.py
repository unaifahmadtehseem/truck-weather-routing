"""Open-Meteo hourly weather (wind, rain, snowfall) for many points at once."""
import logging
import math
from datetime import timedelta

import requests
from django.core.cache import cache

from ..errors import ApiError

log = logging.getLogger(__name__)

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
CHUNK_SIZE = 40  # locations per request
CACHE_TTL_S = 30 * 60
TIMEOUT_S = 20
MAX_FORECAST_DAYS_AHEAD = 15  # Open-Meteo serves today .. today+15


def location_key(lat, lon):
    """Weather is looked up on a ~1 km grid so nearby checkpoints (and routes sharing a road) reuse one fetch."""
    return (round(lat, 2), round(lon, 2))


def _hours_list(base_hour, n_hours):
    return [(base_hour + timedelta(hours=h)).strftime("%Y-%m-%dT%H:00") for h in range(n_hours)]


def _num(values, i):
    if values is None or i >= len(values) or values[i] is None:
        return None
    return float(values[i])


def _parse_location(block, wanted_times):
    """Return {'wind': [...], 'rain': [...], 'snow': [...]} aligned to wanted_times (None where missing)."""
    hourly = block.get("hourly") or {}
    units = block.get("hourly_units") or {}
    index = {t: i for i, t in enumerate(hourly.get("time", []))}
    snow_factor = 1 / 2.54 if units.get("snowfall") == "cm" else 1.0  # we request inches; guard anyway

    wind, rain, snow = [], [], []
    for t in wanted_times:
        i = index.get(t)
        if i is None:
            wind.append(None)
            rain.append(None)
            snow.append(None)
            continue
        w = _num(hourly.get("wind_speed_10m"), i)
        r, s = _num(hourly.get("rain"), i), _num(hourly.get("showers"), i)
        sn = _num(hourly.get("snowfall"), i)
        wind.append(w)
        rain.append(None if r is None and s is None else (r or 0.0) + (s or 0.0))
        snow.append(None if sn is None else sn * snow_factor)
    return {"wind": wind, "rain": rain, "snow": snow}


def _fetch_chunk(points, base_hour, n_hours):
    last = base_hour + timedelta(hours=n_hours - 1)
    params = {
        "latitude": ",".join(str(p[0]) for p in points),
        "longitude": ",".join(str(p[1]) for p in points),
        "hourly": "wind_speed_10m,rain,showers,snowfall",
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "timezone": "GMT",
        "start_date": base_hour.strftime("%Y-%m-%d"),
        "end_date": last.strftime("%Y-%m-%d"),
    }
    resp = None
    for attempt in range(2):
        try:
            resp = requests.get(FORECAST_URL, params=params, timeout=TIMEOUT_S)
        except requests.RequestException:
            log.exception("Open-Meteo request failed (attempt %s)", attempt + 1)
            continue
        if resp.status_code < 500 and resp.status_code != 429:
            break
    if resp is None:
        raise ApiError("The weather service could not be reached. Please try again.", 502, "weather_unavailable")
    if resp.status_code == 400:
        raise ApiError(
            "A weather forecast isn't available for that date range. Choose a departure within the next ~2 weeks.",
            422,
            "forecast_unavailable",
        )
    if resp.status_code != 200:
        raise ApiError("The weather service is unavailable right now. Please try again.", 502, "weather_unavailable")
    try:
        data = resp.json()
    except ValueError:
        raise ApiError("The weather service returned an unreadable response.", 502, "weather_unavailable")
    return data if isinstance(data, list) else [data]


def load_weather(points, base_hour, n_hours):
    """points: iterable of (lat, lon). Returns {location_key: {'wind','rain','snow'}} hourly from base_hour.

    Cached per location + time window, so repeat requests (and routes that share roads) don't hit the API.
    """
    keys = sorted({location_key(lat, lon) for lat, lon in points})
    stamp = base_hour.strftime("%Y%m%d%H")
    result, missing = {}, []
    for k in keys:
        hit = cache.get(f"wx:{stamp}:{n_hours}:{k[0]}:{k[1]}")
        if hit is not None:
            result[k] = hit
        else:
            missing.append(k)

    wanted = _hours_list(base_hour, n_hours)
    for i in range(0, len(missing), CHUNK_SIZE):
        chunk = missing[i : i + CHUNK_SIZE]
        blocks = _fetch_chunk(chunk, base_hour, n_hours)
        if len(blocks) != len(chunk):
            raise ApiError("The weather service returned incomplete data.", 502, "weather_unavailable")
        for k, block in zip(chunk, blocks):
            series = _parse_location(block, wanted)
            result[k] = series
            if any(v is not None for v in series["wind"]):  # don't cache empty responses
                cache.set(f"wx:{stamp}:{n_hours}:{k[0]}:{k[1]}", series, CACHE_TTL_S)
    return result


def hours_needed(max_duration_s, forecast_hours=48):
    """Hourly values to load: the 0-48h slider range, or the longest trip if that is longer."""
    return max(forecast_hours + 1, math.ceil(max_duration_s / 3600) + 2)
