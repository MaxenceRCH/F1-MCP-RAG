from __future__ import annotations

from mcp_server.tools.fastf1_helpers import clean_records, driver_laps, normalize_driver, normalize_gp


def get_driver_stints(year: int, gp: str, driver: str) -> dict:
    laps = driver_laps(int(year), gp, driver)
    stint_frame = (
        laps.groupby("Stint")
        .agg(
            start_lap=("LapNumber", "min"),
            end_lap=("LapNumber", "max"),
            laps=("LapNumber", "count"),
            compound=("Compound", "first"),
            avg_lap_time_seconds=("LapTimeSeconds", "mean"),
        )
        .reset_index()
    )
    stint_frame["avg_lap_time_seconds"] = stint_frame["avg_lap_time_seconds"].round(3)
    pit_laps = stint_frame["end_lap"].iloc[:-1].astype(int).tolist()
    return {
        "year": int(year),
        "gp": normalize_gp(gp),
        "driver": normalize_driver(driver),
        "pit_laps": pit_laps,
        "stints": clean_records(stint_frame),
    }
