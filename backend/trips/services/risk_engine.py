
import math


RISK_LEVELS = {
    0: "low",
    1: "moderate",
    2: "high",
    3: "severe",
    4: "no_travel",
    None: "unknown",
}


def classify_value(
    value,
    moderate,
    high,
    severe,
    no_travel,
    inclusive=False,
):
    """Classify an individual weather measurement."""

    try:
        value = float(value)

        if not math.isfinite(value) or value < 0:
            return None

    except (TypeError, ValueError):
        return None

    if value > no_travel or (
        inclusive and value == no_travel
    ):
        return 4

    if value >= severe:
        return 3

    if value >= high:
        return 2

    if value >= moderate:
        return 1

    return 0


def classify_checkpoint(weather, load_weight):
    """Calculate weather and cargo-adjusted risk."""

    load_weight = float(load_weight)

    if not math.isfinite(load_weight) or load_weight < 0:
        raise ValueError("Invalid load weight.")

    wind = classify_value(
        weather.get("wind_mph"),
        25, 35, 45, 55,
        inclusive=True,
    )

    rain = classify_value(
        weather.get("rain_in_hr"),
        0.10, 0.25, 0.50, 1.00,
    )

    snow = classify_value(
        weather.get("snow_in_hr"),
        0.5, 1.0, 2.0, 3.0,
    )

    base_wind = wind
    load_rule = None

    # Apply the assessment's cargo weight rules.
    if wind == 3 and load_weight > 30000:
        wind = 4
        load_rule = "Heavy load in severe wind"

    elif wind == 2 and load_weight > 40000:
        wind = 3
        load_rule = "Heavy load in high wind"

    scores = [wind, rain, snow]

    # A known No Travel condition takes precedence,
    # even when other weather measurements are missing.
    if 4 in scores:
        final_score = 4

    elif None in scores:
        final_score = None

    else:
        final_score = max(scores)

    return {
        "level": RISK_LEVELS[final_score],
        "score": final_score,
        "base_wind_level": RISK_LEVELS[base_wind],
        "wind_level": RISK_LEVELS[wind],
        "rain_level": RISK_LEVELS[rain],
        "snow_level": RISK_LEVELS[snow],
        "load_rule": load_rule,
        "weather_complete": None not in scores,
    }


def add_checkpoint_risks(checkpoints, load_weight):
    """Attach risk classification to every checkpoint."""

    results = []

    for checkpoint in checkpoints:

        risk = classify_checkpoint(
            checkpoint["weather"],
            load_weight,
        )

        results.append({
            **checkpoint,
            "risk": risk,
        })

    return results
