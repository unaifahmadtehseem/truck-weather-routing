"""Geometry helpers: distances along a polyline and display thinning."""
import math
from bisect import bisect_right

EARTH_RADIUS_MI = 3958.7613


def haversine_mi(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = p2 - p1
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * EARTH_RADIUS_MI * math.asin(min(1.0, math.sqrt(a)))


def cumulative_miles(coords):
    """coords: [[lon, lat], ...] -> cumulative haversine miles at every vertex."""
    cum = [0.0]
    for (lon1, lat1), (lon2, lat2) in zip(coords, coords[1:]):
        cum.append(cum[-1] + haversine_mi(lat1, lon1, lat2, lon2))
    return cum


def point_at(coords, cum, target):
    """Interpolated (lat, lon) at `target` miles along the polyline (cum from cumulative_miles)."""
    if target <= 0:
        return coords[0][1], coords[0][0]
    if target >= cum[-1]:
        return coords[-1][1], coords[-1][0]
    i = bisect_right(cum, target) - 1
    seg = cum[i + 1] - cum[i]
    frac = 0.0 if seg == 0 else (target - cum[i]) / seg
    (lon1, lat1), (lon2, lat2) = coords[i], coords[i + 1]
    return lat1 + (lat2 - lat1) * frac, lon1 + (lon2 - lon1) * frac


def thin_for_display(coords, min_gap_mi=0.2):
    """Drop vertices closer than min_gap_mi apart. Returns [[lat, lon], ...] for Leaflet.

    Only used for drawing; checkpoints are always computed on the full geometry.
    """
    if not coords:
        return []
    kept = [coords[0]]
    for c in coords[1:-1]:
        if haversine_mi(kept[-1][1], kept[-1][0], c[1], c[0]) >= min_gap_mi:
            kept.append(c)
    if len(coords) > 1:
        kept.append(coords[-1])
    return [[round(lat, 5), round(lon, 5)] for lon, lat in kept]
