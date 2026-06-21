from __future__ import annotations

DRIVER_ALIASES = {
    # Current grid aliases.
    "george": "RUS",
    "russell": "RUS",
    "kimi": "ANT",
    "antonelli": "ANT",
    "andrea kimi antonelli": "ANT",
    "charles": "LEC",
    "leclerc": "LEC",
    "lewis": "HAM",
    "hamilton": "HAM",
    "lando": "NOR",
    "norris": "NOR",
    "oscar": "PIA",
    "piastri": "PIA",
    "max": "VER",
    "verstappen": "VER",
    "isack": "HAD",
    "hadjar": "HAD",
    "pierre": "GAS",
    "gasly": "GAS",
    "franco": "COL",
    "colapinto": "COL",
    "liam": "LAW",
    "lawson": "LAW",
    "arvid": "LIN",
    "lindblad": "LIN",
    "esteban": "OCO",
    "ocon": "OCO",
    "oliver": "BEA",
    "bearman": "BEA",
    "carlos": "SAI",
    "sainz": "SAI",
    "alexander": "ALB",
    "alex": "ALB",
    "albon": "ALB",
    "nico": "HUL",
    "hulkenberg": "HUL",
    "gabriel": "BOR",
    "bortoleto": "BOR",
    "fernando": "ALO",
    "alonso": "ALO",
    "lance": "STR",
    "stroll": "STR",
    "sergio": "PER",
    "perez": "PER",
    "checo": "PER",
    "valtteri": "BOT",
    "bottas": "BOT",
    # Recent historical aliases kept for FastF1 archive queries.
    "yuki": "TSU",
    "tsunoda": "TSU",
    "daniel": "RIC",
    "ricciardo": "RIC",
    "kevin": "MAG",
    "magnussen": "MAG",
    "guanyu": "ZHO",
    "zhou": "ZHO",
    "logan": "SAR",
    "sargeant": "SAR",
}

DRIVER_DISPLAY_NAMES = {
    "RUS": "Russell",
    "ANT": "Antonelli",
    "LEC": "Leclerc",
    "HAM": "Hamilton",
    "NOR": "Norris",
    "PIA": "Piastri",
    "VER": "Verstappen",
    "HAD": "Hadjar",
    "GAS": "Gasly",
    "COL": "Colapinto",
    "LAW": "Lawson",
    "LIN": "Lindblad",
    "OCO": "Ocon",
    "BEA": "Bearman",
    "SAI": "Sainz",
    "ALB": "Albon",
    "HUL": "Hulkenberg",
    "BOR": "Bortoleto",
    "ALO": "Alonso",
    "STR": "Stroll",
    "PER": "Perez",
    "BOT": "Bottas",
    "TSU": "Tsunoda",
    "RIC": "Ricciardo",
    "MAG": "Magnussen",
    "ZHO": "Zhou",
    "SAR": "Sargeant",
}

DRIVER_NAMES = list(dict.fromkeys(DRIVER_DISPLAY_NAMES.values()))


def normalize_driver(driver: str) -> str:
    key = driver.strip().lower()
    return DRIVER_ALIASES.get(key, driver.strip().upper()[:3])


def display_name_for_alias(alias: str) -> str | None:
    code = DRIVER_ALIASES.get(alias.strip().lower())
    return DRIVER_DISPLAY_NAMES.get(code) if code else None
