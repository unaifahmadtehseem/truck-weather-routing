"""Weather risk classification. Implements the thresholds and load rules from the assessment PDF.

Boundary convention: the PDF's ranges overlap at their edges (e.g. rain 0.10-0.25 and
0.25-0.50). At an overlapping edge we use the HIGHER risk level, so exactly 0.25 in/hr is
High. The "No Travel" column is written with strict ">" for rain and snow, so exactly 1.00
in/hr of rain is Severe and exactly 3.0 in/hr of snow is Severe. Wind "No Travel" is ">= 55".
"""
from dataclasses import dataclass

LOW, MODERATE, HIGH, SEVERE, NO_TRAVEL = range(5)
LEVEL_LABELS = ["Low", "Moderate", "High", "Severe", "No Travel"]

LOAD_NO_TRAVEL_LB = 30_000  # applies to wind 45-54 mph
LOAD_SEVERE_LB = 40_000  # applies to wind 35-44 mph


def classify_wind(mph):
    if mph >= 55:
        return NO_TRAVEL
    if mph >= 45:
        return SEVERE
    if mph >= 35:
        return HIGH
    if mph >= 25:
        return MODERATE
    return LOW


def classify_rain(in_per_hr):
    if in_per_hr > 1.00:
        return NO_TRAVEL
    if in_per_hr >= 0.50:
        return SEVERE
    if in_per_hr >= 0.25:
        return HIGH
    if in_per_hr >= 0.10:
        return MODERATE
    return LOW


def classify_snow(in_per_hr):
    if in_per_hr > 3.0:
        return NO_TRAVEL
    if in_per_hr >= 2.0:
        return SEVERE
    if in_per_hr >= 1.0:
        return HIGH
    if in_per_hr >= 0.5:
        return MODERATE
    return LOW


def apply_load_rules(wind_mph, load_lb, level):
    """Load rules can only raise a level, never lower it."""
    if wind_mph >= 55:
        return NO_TRAVEL
    if wind_mph >= 45:
        return NO_TRAVEL if load_lb > LOAD_NO_TRAVEL_LB else level
    if wind_mph >= 35:
        return max(level, SEVERE) if load_lb > LOAD_SEVERE_LB else level
    return level


@dataclass(frozen=True)
class Assessment:
    level: int
    reason: str

    @property
    def label(self):
        return LEVEL_LABELS[self.level]


def assess_conditions(wind_mph, rain_in_hr, snow_in_hr, load_lb):
    """Classify one checkpoint: worst of wind/rain/snow, then load rules may raise it."""
    factors = [
        ("Wind", classify_wind(wind_mph), f"{wind_mph:.0f} mph"),
        ("Rain", classify_rain(rain_in_hr), f"{rain_in_hr:.2f} in/hr"),
        ("Snow", classify_snow(snow_in_hr), f"{snow_in_hr:.1f} in/hr"),
    ]
    weather_level = max(level for _, level, _ in factors)
    final_level = apply_load_rules(wind_mph, load_lb, weather_level)

    if final_level == LOW:
        return Assessment(LOW, "All conditions are below the Moderate thresholds.")

    parts = [f"{name} {text} ({LEVEL_LABELS[lvl]})" for name, lvl, text in factors if lvl == final_level]
    if final_level > weather_level:  # only the load rules can get us here
        parts.append(f"{load_lb:,.0f} lb load with {wind_mph:.0f} mph wind raises risk to {LEVEL_LABELS[final_level]}")
    return Assessment(final_level, "; ".join(parts))


def summarize_levels(levels, miles):
    """Aggregate per-checkpoint levels into route statistics.

    levels: risk level per checkpoint, or None when weather was unavailable (skipped).
    miles:  route miles each checkpoint represents.
    """
    by_level = [0.0] * 5
    weighted = 0.0
    covered = 0.0
    worst = None
    missing = 0
    for level, m in zip(levels, miles):
        if level is None:
            missing += 1
            continue
        by_level[level] += m
        weighted += level * m
        covered += m
        worst = level if worst is None else max(worst, level)

    avg = weighted / covered if covered > 0 else None
    return {
        "miles_by_level": [round(v, 2) for v in by_level],
        "severe_miles": round(by_level[SEVERE], 2),
        "high_miles": round(by_level[HIGH], 2),
        "no_travel_miles": round(by_level[NO_TRAVEL], 2),
        "avg_risk": None if avg is None else round(avg, 3),
        "avg_risk_label": None if avg is None else average_label(avg),
        "worst_level": worst,
        "worst_label": None if worst is None else LEVEL_LABELS[worst],
        "covered_miles": round(covered, 2),
        "unavailable_checkpoints": missing,
    }


def average_label(avg):
    """Nearest level name for a mile-weighted average on the 0-4 scale."""
    return LEVEL_LABELS[min(4, int(avg + 0.5))]
