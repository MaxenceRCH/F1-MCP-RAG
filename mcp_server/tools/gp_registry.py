from __future__ import annotations

import re

GP_ALIASES = {
    # 2026 calendar and common user names.
    "australia": "Australian",
    "australian": "Australian",
    "melbourne": "Australian",
    "albert park": "Australian",
    "china": "Chinese",
    "chinese": "Chinese",
    "shanghai": "Chinese",
    "japan": "Japanese",
    "japanese": "Japanese",
    "suzuka": "Japanese",
    "miami": "Miami",
    "canada": "Canadian",
    "canadian": "Canadian",
    "montreal": "Canadian",
    "monaco": "Monaco",
    "monte carlo": "Monaco",
    "barcelona": "Barcelona-Catalunya",
    "barcelona-catalunya": "Barcelona-Catalunya",
    "catalunya": "Barcelona-Catalunya",
    "catalonia": "Barcelona-Catalunya",
    "spanish": "Spanish",
    "spain": "Spanish",
    "austria": "Austrian",
    "austrian": "Austrian",
    "spielberg": "Austrian",
    "red bull ring": "Austrian",
    "great britain": "British",
    "britain": "British",
    "british": "British",
    "silverstone": "British",
    "belgium": "Belgian",
    "belgian": "Belgian",
    "spa": "Belgian",
    "spa-francorchamps": "Belgian",
    "hungary": "Hungarian",
    "hungarian": "Hungarian",
    "hungaroring": "Hungarian",
    "netherlands": "Dutch",
    "dutch": "Dutch",
    "zandvoort": "Dutch",
    "italy": "Italian",
    "italian": "Italian",
    "monza": "Italian",
    "madrid": "Madrid",
    "espana": "Madrid",
    "espana gp": "Madrid",
    "azerbaijan": "Azerbaijan",
    "baku": "Azerbaijan",
    "singapore": "Singapore",
    "united states": "United States",
    "usa": "United States",
    "us": "United States",
    "cota": "United States",
    "austin": "United States",
    "mexico": "Mexico City",
    "mexico city": "Mexico City",
    "mexican": "Mexico City",
    "brazil": "Brazilian",
    "brazilian": "Brazilian",
    "sao paulo": "Brazilian",
    "interlagos": "Brazilian",
    "las vegas": "Las Vegas",
    "vegas": "Las Vegas",
    "qatar": "Qatar",
    "lusail": "Qatar",
    "losail": "Qatar",
    "abu dhabi": "Abu Dhabi",
    "yas marina": "Abu Dhabi",
    # Recent historical races kept for archive queries.
    "bahrain": "Bahrain",
    "sakhir": "Bahrain",
    "saudi arabia": "Saudi Arabian",
    "saudi arabian": "Saudi Arabian",
    "jeddah": "Saudi Arabian",
    "emilia romagna": "Emilia Romagna",
    "imola": "Emilia Romagna",
}

GP_NAMES = list(dict.fromkeys(GP_ALIASES.values()))


def normalize_gp(gp: str) -> str:
    value = gp.strip()
    return GP_ALIASES.get(value.lower(), value)


def extract_gp_name(text: str) -> str | None:
    lower = text.lower()
    for alias, normalized in sorted(GP_ALIASES.items(), key=lambda item: len(item[0]), reverse=True):
        pattern = rf"\b{re.escape(alias)}\b"
        if re.search(pattern, lower):
            return normalized
    return None
