from src.airfields import AirfieldTarget, calculate_best_runway
from src.weather_clients import WeatherSnapshot
from src.evaluators import EvaluationResult


def evaluate_powered(target: AirfieldTarget, wx: WeatherSnapshot) -> EvaluationResult:
    """Evaluates powered VFR flight conditions against personal minimums."""
    mins = target.minimums
    # Use steady mean wind speed for runway selection and crosswind calculation
    rwy = calculate_best_runway(wx.wind_dir_deg, wx.wind_speed_kt, target.runways)

    reasons = []
    notes = []
    status = "GO"

    if wx.est_cloud_base_ft < mins.get("min_ceiling_ft", 2000):
        status = "NO-GO"
        reasons.append(f"Est. cloud base {wx.est_cloud_base_ft} ft < {mins['min_ceiling_ft']} ft min")

    if wx.visibility_m < mins.get("min_visibility_m", 8000):
        status = "NO-GO"
        reasons.append(f"Visibility {int(wx.visibility_m)} m < {mins['min_visibility_m']} m min")

    if wx.wind_speed_kt > mins.get("max_wind_kt", 20) or wx.wind_gust_kt > mins.get("max_gust_kt", 25):
        status = "NO-GO"
        reasons.append(
            f"Wind {wx.wind_speed_kt:.0f}G{wx.wind_gust_kt:.0f} kt exceeds limit "
            f"({mins['max_wind_kt']}/{mins['max_gust_kt']} kt)"
        )

    if rwy["crosswind_kt"] > mins.get("max_crosswind_kt", 12):
        status = "NO-GO"
        reasons.append(
            f"Crosswind {rwy['crosswind_kt']} kt on Rwy {rwy['runway']} > {mins['max_crosswind_kt']} kt limit"
        )

    max_rain = mins.get("max_rain_24h_mm", 5.0)
    if wx.past_rain_24h_mm > max_rain:
        if status == "GO":
            status = "MARGINAL"
        reasons.append(f"{wx.past_rain_24h_mm} mm rain in past 24h — check grass surface condition")

    if wx.spread_c <= 2.5:
        if status == "GO":
            status = "MARGINAL"
        reasons.append(f"Tight T/Td spread ({wx.spread_c}°C) — fog/low stratus & carb-icing risk")
    elif 0 <= wx.temp_c <= 15 and wx.spread_c <= 5.0:
        notes.append("Moderate carb-icing risk zone — apply carb heat as required")

    return EvaluationResult(
        airfield_name=target.name,
        airfield_code=target.code,
        mode="POWERED VFR",
        status=status,
        runway_info=rwy,
        reasons=reasons,
        notes=notes,
    )
