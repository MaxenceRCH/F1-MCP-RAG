from __future__ import annotations

from mcp_server.tools.fastf1_helpers import clean_records, load_race_session, normalize_gp


def get_race_results(year: int, gp: str) -> dict:
    session = load_race_session(int(year), normalize_gp(gp))
    results = session.results[
        ["Position", "Abbreviation", "FullName", "TeamName", "GridPosition", "Status"]
    ].copy()
    results = results.rename(
        columns={
            "Abbreviation": "driver_code",
            "FullName": "driver",
            "TeamName": "team",
            "GridPosition": "grid",
            "Status": "status",
        }
    )
    return {
        "year": int(year),
        "gp": normalize_gp(gp),
        "results": clean_records(results),
    }
