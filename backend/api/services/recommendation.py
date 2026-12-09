"""Route recommendation: strict priority order from the PDF (no weighted score).

1. Fewest Severe miles
2. Fewest High miles
3. Lowest average risk
4. Shortest travel time

Values are rounded before comparing (0.1 mi, 0.01 risk, whole seconds) so floating-point
noise cannot decide a tie.
"""


def ranking_key(stats, duration_s):
    return (
        round(stats["severe_miles"], 1),
        round(stats["high_miles"], 1),
        round(stats["avg_risk"], 2),
        int(duration_s),
    )


def format_duration(seconds):
    minutes = int(round(seconds / 60))
    h, m = divmod(minutes, 60)
    return f"{h}h {m:02d}m" if h else f"{m}m"


def _first_difference(a, b):
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return i
    return None


def _fmt(index, stats, duration_s):
    if index == 0:
        return f"{stats['severe_miles']:.1f} mi"
    if index == 1:
        return f"{stats['high_miles']:.1f} mi"
    if index == 2:
        return f"{stats['avg_risk']:.2f}"
    return format_duration(duration_s)


_CRITERIA_TEXT = [
    ("fewest severe-risk miles", "fewer severe-risk miles"),
    ("fewest high-risk miles", "fewer high-risk miles"),
    ("lowest average risk (0-4 scale)", "lower average risk"),
    ("shortest travel time", "shorter travel time"),
]


def recommend(routes):
    """routes: [{id, number, duration_s, stats}] (stats from risk.summarize_levels).

    Returns {recommended_id, explanation, warnings, ranking}.
    """
    scored = [(ranking_key(r["stats"], r["duration_s"]), r) for r in routes]
    scored.sort(key=lambda item: (item[0], item[1]["number"]))
    best_key, best = scored[0]

    if len(scored) == 1:
        explanation = "Only one route was available, so there were no alternatives to compare."
    else:
        runner_key, runner = scored[1]
        explanation = _explain(best, best_key, runner, runner_key)

    ranking = []
    for rank, (key, r) in enumerate(scored, start=1):
        note = None
        if rank > 1:
            note = _why_not(best, best_key, r, key)
        ranking.append({"id": r["id"], "rank": rank, "note": note})

    warnings = []
    if best["stats"]["no_travel_miles"] > 0:
        warnings.append(
            f"Route {best['number']} is recommended but still has {best['stats']['no_travel_miles']:.1f} mi "
            "of No Travel conditions."
        )

    return {"recommended_id": best["id"], "explanation": explanation, "warnings": warnings, "ranking": ranking}


def _explain(best, best_key, runner, runner_key):
    diff = _first_difference(best_key, runner_key)
    if diff is None:
        return (
            f"Routes {best['number']} and {runner['number']} have identical weather risk and travel time; "
            f"Route {best['number']} is listed first."
        )

    best_val = _fmt(diff, best["stats"], best["duration_s"])
    runner_val = _fmt(diff, runner["stats"], runner["duration_s"])
    detail = f"({best_val} vs {runner_val} on Route {runner['number']}, the next best option)"
    if diff == 3:
        sentence = f"Recommended because the routes are tied on weather risk and it has the shortest travel time {detail}."
    else:
        sentence = f"Recommended because it has the {_CRITERIA_TEXT[diff][0]} {detail}."

    extras = []
    for i in range(diff + 1, 4):
        if best_key[i] < runner_key[i]:
            extras.append(
                f"{_CRITERIA_TEXT[i][1]} ({_fmt(i, best['stats'], best['duration_s'])} vs "
                f"{_fmt(i, runner['stats'], runner['duration_s'])})"
            )
    if extras:
        sentence += " It also has " + ", ".join(extras) + "."
    return sentence


def _why_not(best, best_key, other, other_key):
    diff = _first_difference(best_key, other_key)
    if diff is None:
        return f"Same weather risk and travel time as Route {best['number']}."
    more = ["more severe-risk miles", "more high-risk miles", "higher average risk", "longer travel time"][diff]
    return (
        f"{more[0].upper()}{more[1:]} than Route {best['number']} "
        f"({_fmt(diff, other['stats'], other['duration_s'])} vs {_fmt(diff, best['stats'], best['duration_s'])})."
    )
