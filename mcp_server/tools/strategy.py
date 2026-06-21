from __future__ import annotations

from mcp_server.tools.fastf1_helpers import driver_laps, normalize_driver, normalize_gp
from mcp_server.tools.telemetry import get_driver_stints


def analyze_strategy(year: int, gp: str, driver: str) -> dict:
    laps = driver_laps(int(year), gp, driver).copy()
    stints = get_driver_stints(year, gp, driver)
    stint_analysis = []
    for stint in stints["stints"]:
        stint_laps = laps[laps["Stint"] == stint["Stint"]].sort_values("LapNumber")
        first_half = stint_laps.head(max(1, len(stint_laps) // 2))["LapTimeSeconds"].mean()
        second_half = stint_laps.tail(max(1, len(stint_laps) // 2))["LapTimeSeconds"].mean()
        degradation = round(float(second_half - first_half), 3)
        stint_analysis.append(
            {
                **stint,
                "pace_change_second_half_vs_first": degradation,
                "degradation_indicator": (
                    "slower late in stint"
                    if degradation > 0.25
                    else "stable or improving"
                    if degradation < 0.1
                    else "mild degradation"
                ),
            }
        )
    return {
        "year": int(year),
        "gp": normalize_gp(gp),
        "driver": normalize_driver(driver),
        "pit_laps": stints["pit_laps"],
        "strategy": stint_analysis,
    }


def simulate_strategy(year: int, gp: str, driver: str, pit_lap: int) -> dict:
    laps = driver_laps(int(year), gp, driver).copy()
    stints = get_driver_stints(year, gp, driver)
    actual_pit_laps = stints["pit_laps"]
    if not actual_pit_laps:
        return {
            "year": int(year),
            "gp": normalize_gp(gp),
            "driver": normalize_driver(driver),
            "pit_lap": int(pit_lap),
            "estimated_gain_loss_seconds": None,
            "interpretation": "No actual pit stop was detected, so a counterfactual pit shift cannot be estimated.",
        }

    actual_pit = min(actual_pit_laps, key=lambda lap: abs(lap - int(pit_lap)))
    shift = int(pit_lap) - int(actual_pit)
    current_window = laps[
        (laps["LapNumber"] >= min(actual_pit, int(pit_lap)))
        & (laps["LapNumber"] <= max(actual_pit, int(pit_lap)))
    ]
    clean_window = current_window[current_window["PitInTime"].isna() & current_window["PitOutTime"].isna()]
    local_degradation = 0.18
    if len(clean_window) >= 4:
        local_degradation = max(
            0.05,
            min(
                0.45,
                float(clean_window["LapTimeSeconds"].tail(2).mean() - clean_window["LapTimeSeconds"].head(2).mean())
                / max(1, len(clean_window)),
            ),
        )

    estimated_delta = round(shift * local_degradation, 3)
    if estimated_delta < 0:
        interpretation = f"Pitting {abs(shift)} laps earlier is estimated to gain about {abs(estimated_delta):.3f}s."
    elif estimated_delta > 0:
        interpretation = f"Pitting {shift} laps later is estimated to lose about {estimated_delta:.3f}s."
    else:
        interpretation = "The alternative pit lap is close to the actual stop, so the model estimates no meaningful change."

    return {
        "year": int(year),
        "gp": normalize_gp(gp),
        "driver": normalize_driver(driver),
        "actual_pit_lap": int(actual_pit),
        "simulated_pit_lap": int(pit_lap),
        "pit_lap_shift": shift,
        "local_degradation_seconds_per_lap": round(local_degradation, 3),
        "estimated_gain_loss_seconds": estimated_delta,
        "interpretation": interpretation,
        "model_note": "Simple counterfactual based on local lap-time trend; it does not model traffic, safety cars, or overtake difficulty.",
    }
