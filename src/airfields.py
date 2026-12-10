import csv
import json
import math
import os
from dataclasses import dataclass, field
from typing import List, Dict, Any
import requests

AIRPORTS_CSV_URL = "https://davidmegginson.github.io/ourairports-data/airports.csv"
RUNWAYS_CSV_URL = "https://davidmegginson.github.io/ourairports-data/runways.csv"
CACHE_DIR = ".flycheck_cache"


@dataclass
class AirfieldTarget:
    name: str
    code: str
    mode: str
    lat: float
    lon: float
    runways: List[int]
    minimums: Dict[str, Any] = field(default_factory=dict)


def ensure_airfield_db() -> tuple[str, str]:
    """Downloads and caches OurAirports CSV files locally if not present."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    airports_path = os.path.join(CACHE_DIR, "airports.csv")
    runways_path = os.path.join(CACHE_DIR, "runways.csv")

    for url, path in [(AIRPORTS_CSV_URL, airports_path), (RUNWAYS_CSV_URL, runways_path)]:
        if not os.path.exists(path):
            print(f"Downloading {os.path.basename(path)} (one-time setup)...")
            resp = requests.get(url, timeout=25)
            resp.raise_for_status()
            with open(path, "wb") as f:
                f.write(resp.content)

    return airports_path, runways_path


def load_favorites(favorites_path: str = "config/favorites.json") -> List[AirfieldTarget]:
    """Loads saved favourite airfields from JSON configuration."""
    if not os.path.exists(favorites_path):
        return []

    with open(favorites_path, "r", encoding="utf-8") as f:
        raw = json.load(f)

    targets = []
    for item in raw.get("favorites", []):
        targets.append(
            AirfieldTarget(
                name=item["name"],
                code=item["code"],
                mode=item.get("mode", "powered"),
                lat=float(item["lat"]),
                lon=float(item["lon"]),
                runways=[int(r) for r in item.get("runways", [0, 90])],
                minimums=item.get("minimums", {}),
            )
        )
    return targets


def lookup_airfield(
    identifier: str,
    mode: str = "powered",
    defaults_path: str = "config/default_minimums.json",
) -> AirfieldTarget:
    """Finds any airfield globally by ICAO/ident code and pulls its runway headings."""
    airports_path, runways_path = ensure_airfield_db()
    ident_upper = identifier.strip().upper()
    found = None

    with open(airports_path, mode="r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if (
                row["ident"].upper() == ident_upper
                or row["icao_code"].upper() == ident_upper
                or row["local_code"].upper() == ident_upper
            ):
                found = row
                break

    if not found:
        raise ValueError(f"Airfield '{identifier}' not found in OurAirports database.")

    headings = []
    with open(runways_path, mode="r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["airport_ident"].upper() == found["ident"].upper() and row["closed"] == "0":
                for col in ("le_heading_degT", "he_heading_degT", "le_ident", "he_ident"):
                    val = row.get(col, "").strip()
                    if val:
                        digits = "".join(c for c in val if c.isdigit())
                        if digits:
                            hdg = float(val) if "." in val else float(digits) * 10
                            if 0 <= hdg <= 360:
                                headings.append(int(round(hdg)))
                        break

    if not headings:
        headings = [0, 90]

    with open(defaults_path, "r", encoding="utf-8") as f:
        defaults = json.load(f)

    return AirfieldTarget(
        name=found["name"],
        code=found["ident"],
        mode=mode,
        lat=float(found["latitude_deg"]),
        lon=float(found["longitude_deg"]),
        runways=sorted(list(set(headings))),
        minimums=defaults.get(mode, defaults["powered"]),
    )


def calculate_best_runway(wind_dir_deg: float, wind_speed_kt: float, runways: List[int]) -> Dict[str, Any]:
    """Selects the optimal runway and returns headwind and crosswind components in knots."""
    best = None
    for rwy in runways:
        angle_rad = math.radians(wind_dir_deg - rwy)
        headwind = wind_speed_kt * math.cos(angle_rad)
        crosswind = abs(wind_speed_kt * math.sin(angle_rad))
        score = crosswind - (headwind * 0.25)
        if best is None or score < best["score"]:
            rwy_num = int(round(rwy / 10)) % 36
            rwy_label = f"{36 if rwy_num == 0 else rwy_num:02d}"
            best = {
                "runway": rwy_label,
                "heading": rwy,
                "headwind_kt": round(headwind, 1),
                "crosswind_kt": round(crosswind, 1),
                "score": score,
            }
    return best
