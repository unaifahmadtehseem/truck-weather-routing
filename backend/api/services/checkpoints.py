"""Checkpoint generation along a route, with the truck's ETA at each one."""
from bisect import bisect_right
from datetime import timedelta, timezone

from .geo import cumulative_miles, point_at

MIN_TAIL_GAP_MI = 0.5  # don't add a checkpoint right next to the destination


def iso_utc(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _cumulative_seconds(cum_miles, total_duration_s, segment_durations):
    """Elapsed seconds at every vertex.

    Uses Mapbox's per-segment durations when they line up with the geometry (so slow
    and fast road sections are respected), otherwise assumes constant speed.
    """
    total = cum_miles[-1]
    if segment_durations and len(segment_durations) == len(cum_miles) - 1 and sum(segment_durations) > 0:
        acc = [0.0]
        for d in segment_durations:
            acc.append(acc[-1] + d)
        scale = total_duration_s / acc[-1]
        return [t * scale for t in acc]
    return [total_duration_s * (m / total) for m in cum_miles]


def build_checkpoints(coords, distance_mi, duration_s, interval_mi, departure, segment_durations=None):
    """Return checkpoints every `interval_mi` miles plus the destination.

    coords: [[lon, lat], ...] full route geometry.
    distance_mi / duration_s: the routing API's totals (geometry length is rescaled to match).
    departure: timezone-aware datetime.
    """
    if len(coords) < 2 or distance_mi <= 0:
        raise ValueError("Route geometry is too short to build checkpoints.")

    cum = cumulative_miles(coords)
    if cum[-1] <= 0:
        raise ValueError("Route geometry has zero length.")
    scale = distance_mi / cum[-1]
    cum_scaled = [m * scale for m in cum]
    cum_seconds = _cumulative_seconds(cum_scaled, duration_s, segment_durations)

    targets = []
    d = 0.0
    while d < distance_mi - MIN_TAIL_GAP_MI:
        targets.append(d)
        d += interval_mi
    targets.append(distance_mi)

    checkpoints = []
    for i, target in enumerate(targets):
        lat, lon = point_at(coords, cum_scaled, target)
        elapsed = _interp(cum_scaled, cum_seconds, target)
        checkpoints.append(
            {
                "index": i,
                "distance_mi": round(target, 2),
                "lat": round(lat, 6),
                "lon": round(lon, 6),
                "elapsed_s": int(round(elapsed)),
                "eta": iso_utc(departure + timedelta(seconds=elapsed)),
            }
        )
    return checkpoints


def _interp(xs, ys, x):
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    i = bisect_right(xs, x) - 1
    span = xs[i + 1] - xs[i]
    frac = 0.0 if span == 0 else (x - xs[i]) / span
    return ys[i] + (ys[i + 1] - ys[i]) * frac


def segment_miles(distances, total_distance):
    """Miles of route each checkpoint represents.

    Each checkpoint covers the stretch from the midpoint to its previous neighbour to the
    midpoint to its next neighbour (origin starts at 0, destination ends at the total).
    The values always sum to total_distance.
    """
    n = len(distances)
    out = []
    for i, d in enumerate(distances):
        start = 0.0 if i == 0 else (distances[i - 1] + d) / 2
        end = total_distance if i == n - 1 else (d + distances[i + 1]) / 2
        out.append(max(0.0, end - start))
    return out
