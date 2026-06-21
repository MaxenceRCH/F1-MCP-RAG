from __future__ import annotations

from mcp_server.tools.fastf1_helpers import (
    driver_laps,
    format_lap_time,
    normalize_driver,
    normalize_gp,
)


def _pace_summary(year: int, gp: str, driver: str) -> dict:
    laps = driver_laps(year, gp, driver)
    representative = laps[laps["PitOutTime"].isna() & laps["PitInTime"].isna()].copy()
    if representative.empty:
        representative = laps
    return {
        "driver": normalize_driver(driver),
        "laps_counted": int(len(representative)),
        "average_pace_seconds": round(float(representative["LapTimeSeconds"].mean()), 3),
        "median_pace_seconds": round(float(representative["LapTimeSeconds"].median()), 3),
        "best_lap_seconds": round(float(representative["LapTimeSeconds"].min()), 3),
        "consistency_std_dev": round(float(representative["LapTimeSeconds"].std()), 3),
        "average_pace": format_lap_time(float(representative["LapTimeSeconds"].mean())),
        "best_lap": format_lap_time(float(representative["LapTimeSeconds"].min())),
    }


def compare_drivers(year: int, gp: str, driver1: str, driver2: str) -> dict:
    first = _pace_summary(int(year), gp, driver1)
    second = _pace_summary(int(year), gp, driver2)
    delta = round(first["average_pace_seconds"] - second["average_pace_seconds"], 3)
    faster = first["driver"] if delta < 0 else second["driver"] if delta > 0 else "Even"
    return {
        "year": int(year),
        "gp": normalize_gp(gp),
        "driver1": first,
        "driver2": second,
        "average_pace_delta_seconds": delta,
        "faster_on_average": faster,
        "interpretation": (
            f"{faster} was faster on average by {abs(delta):.3f}s per counted lap."
            if faster != "Even"
            else "The counted average pace was effectively even."
        ),
    }
