from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict, Any
import requests


@dataclass
class WeatherSnapshot:
    timestamp_local: str
    temp_c: float
    dewpoint_c: float
    spread_c: float
    est_cloud_base_ft: int
    visibility_m: float
    wind_dir_deg: float
    wind_speed_kt: float
    wind_gust_kt: float
    wind_925hpa_kt: float
    wind_925hpa_dir: float
    past_rain_24h_mm: float
    cape_j_kg: float
    boundary_layer_ft: int
    nearby_metars: List[Dict[str, Any]] = field(default_factory=list)


def fetch_nearby_metars(lat: float, lon: float, radius_deg: float = 0.6) -> List[Dict[str, Any]]:
    """Queries Aviation Weather Center JSON API for live METARs within ~35 NM."""
    bbox = f"{lat - radius_deg},{lon - radius_deg},{lat + radius_deg},{lon + radius_deg}"
    url = f"https://aviationweather.gov/api/data/metar?bbox={bbox}&format=json"
    try:
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200 and resp.text.strip():
            return resp.json()
    except requests.RequestException:
        pass
    return []


def fetch_weather_snapshot(lat: float, lon: float, target_hour: int = 11) -> WeatherSnapshot:
    """Fetches Open-Meteo hourly forecast and combines it with nearby live METARs."""
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": [
            "temperature_2m",
            "dew_point_2m",
            "precipitation",
            "visibility",
            "wind_speed_10m",
            "wind_direction_10m",
            "wind_gusts_10m",
            "wind_speed_925hPa",
            "wind_direction_925hPa",
            "cape",
            "boundary_layer_height",
        ],
        "wind_speed_unit": "kn",
        "past_days": 1,
        "forecast_days": 2,
        "timezone": "Europe/London",
    }

    resp = requests.get(url, params=params, timeout=12)
    resp.raise_for_status()
    hourly = resp.json()["hourly"]
    times = hourly["time"]

    today_str = datetime.now().strftime("%Y-%m-%d")
    target_iso = f"{today_str}T{target_hour:02d}:00"
    idx = times.index(target_iso) if target_iso in times else min(24 + target_hour, len(times) - 1)

    past_rain_24h = round(sum(hourly["precipitation"][max(0, idx - 24) : idx]), 1)
    temp_c = float(hourly["temperature_2m"][idx])
    dew_c = float(hourly["dew_point_2m"][idx])
    spread_c = round(temp_c - dew_c, 1)
    est_cloud_base_ft = int(max(300, spread_c * 400))

    bl_meters = hourly["boundary_layer_height"][idx] or 0.0
    bl_ft = int(bl_meters * 3.28084)

    metars = fetch_nearby_metars(lat, lon)

    return WeatherSnapshot(
        timestamp_local=times[idx],
        temp_c=temp_c,
        dewpoint_c=dew_c,
        spread_c=spread_c,
        est_cloud_base_ft=est_cloud_base_ft,
        visibility_m=float(hourly["visibility"][idx]),
        wind_dir_deg=float(hourly["wind_direction_10m"][idx]),
        wind_speed_kt=float(hourly["wind_speed_10m"][idx]),
        wind_gust_kt=float(hourly["wind_gusts_10m"][idx]),
        wind_925hpa_kt=float(hourly["wind_speed_925hPa"][idx] or 0.0),
        wind_925hpa_dir=float(hourly["wind_direction_925hPa"][idx] or 0.0),
        past_rain_24h_mm=past_rain_24h,
        cape_j_kg=float(hourly["cape"][idx] or 0.0),
        boundary_layer_ft=bl_ft,
        nearby_metars=metars,
    )
