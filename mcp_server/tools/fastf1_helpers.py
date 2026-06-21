from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import pandas as pd

from mcp_server.tools.driver_registry import normalize_driver
from mcp_server.tools.gp_registry import normalize_gp

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CACHE_DIR = PROJECT_ROOT / ".fastf1_cache"


@lru_cache(maxsize=24)
def load_race_session(year: int, gp: str) -> Any:
    import fastf1

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    fastf1.Cache.enable_cache(str(CACHE_DIR))
    session = fastf1.get_session(year, normalize_gp(gp), "R")
    session.load(laps=True, telemetry=False, weather=False, messages=False)
    return session


def seconds(value: Any) -> float | None:
    if pd.isna(value):
        return None
    if hasattr(value, "total_seconds"):
        return round(float(value.total_seconds()), 3)
    try:
        return round(float(value), 3)
    except (TypeError, ValueError):
        return None


def format_lap_time(total_seconds: float | None) -> str | None:
    if total_seconds is None:
        return None
    minutes = int(total_seconds // 60)
    seconds_part = total_seconds - minutes * 60
    return f"{minutes}:{seconds_part:06.3f}"


def clean_records(df: pd.DataFrame) -> list[dict]:
    records = []
    for record in df.to_dict(orient="records"):
        cleaned = {}
        for key, value in record.items():
            if pd.isna(value):
                cleaned[key] = None
            elif hasattr(value, "total_seconds"):
                cleaned[key] = seconds(value)
            else:
                cleaned[key] = value.item() if hasattr(value, "item") else value
        records.append(cleaned)
    return records


def driver_laps(year: int, gp: str, driver: str) -> pd.DataFrame:
    session = load_race_session(year, gp)
    abbreviation = normalize_driver(driver)
    laps = session.laps.pick_drivers(abbreviation).copy()
    if laps.empty:
        raise ValueError(f"No laps found for driver '{driver}' ({abbreviation}) in {year} {gp}.")
    laps["LapTimeSeconds"] = laps["LapTime"].apply(seconds)
    return laps.dropna(subset=["LapTimeSeconds"])
