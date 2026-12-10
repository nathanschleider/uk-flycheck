from src.airfields import AirfieldTarget, calculate_best_runway
from src.weather_clients import WeatherSnapshot
from src.evaluators import EvaluationResult


def evaluate_gliding(target: AirfieldTarget, wx: WeatherSnapshot) -> EvaluationResult:
    """Evaluates gliding launch safety/legality (GO/NO-GO) separately from soaring quality."""
    mins = target.minimums
    # Use steady mean wind speed for runway selection and crosswind calculation
    rwy = calculate_best_runway(wx.wind_dir_deg, wx.wind_speed_kt, target.runways)

    reasons = []
    notes = []
    status = "GO"

    # 1. Legal & Safe to Fly Checks (Determines GO vs NO-GO)
    if wx.est_cloud_base_ft < mins.get("min_ceiling_ft", 1800):
        status = "NO-GO"
        reasons.append(f"Est. cloud base {wx.est_cloud_base_ft} ft < {mins['min_ceiling_ft']} ft min")

    if wx.visibility_m < mins.get("min_visibility_m", 8000):
        status = "NO-GO"
        reasons.append(f"Visibility {int(wx.visibility_m)} m < {mins['min_visibility_m']} m min")

    if wx.wind_speed_kt > mins.get("max_wind_kt", 18) or wx.wind_gust_kt > mins.get("max_gust_kt", 24):
        status = "NO-GO"
        reasons.append(
            f"Wind {wx.wind_speed_kt:.0f}G{wx.wind_gust_kt:.0f} kt exceeds limit "
            f"({mins['max_wind_kt']}/{mins['max_gust_kt']} kt)"
        )

    if rwy["crosswind_kt"] > mins.get("max_crosswind_kt", 10):
        status = "NO-GO"
        reasons.append(
            f"Crosswind {rwy['crosswind_kt']} kt on Rwy {rwy['runway']} > {mins['max_crosswind_kt']} kt limit"
        )

    # 2. Soaring Quality Assessment (Separate from Launch Safety)
    min_bl = mins.get("min_boundary_layer_ft", 2500)
    shear_kt = round(abs(wx.wind_925hpa_kt - wx.wind_speed_kt), 1)
    max_shear = mins.get("max_wind_shear_kt", 15)
    is_downs_ridge = (180 <= wx.wind_dir_deg <= 230) and (12 <= wx.wind_speed_kt <= 22)

    if wx.boundary_layer_ft >= 4000 and wx.cape_j_kg >= 150 and shear_kt <= max_shear:
        soaring_status = "GREAT"
        notes.append(f"Strong thermal depth ~{wx.boundary_layer_ft} ft (CAPE {wx.cape_j_kg:.0f} J/kg)")
    elif wx.boundary_layer_ft >= min_bl and shear_kt <= max_shear:
        soaring_status = "GOOD"
        notes.append(f"Workable thermal depth ~{wx.boundary_layer_ft} ft (CAPE {wx.cape_j_kg:.0f} J/kg)")
    elif is_downs_ridge:
        soaring_status = "GOOD (RIDGE)"
        notes.append(f"Southerly wind ({int(wx.wind_dir_deg)}° @ {wx.wind_speed_kt:.0f} kt) favors South Downs ridge lift")
    elif wx.boundary_layer_ft >= 1800:
        soaring_status = "MARGINAL"
        notes.append(f"Modest thermal top ~{wx.boundary_layer_ft} ft — local soaring possible")
    else:
        soaring_status = "SLEDS ONLY"
        notes.append(f"Low thermal top ~{wx.boundary_layer_ft} ft (min {min_bl} ft) — circuits/sled rides likely")

    if shear_kt > max_shear:
        notes.append(f"Strong wind shear aloft ({shear_kt} kt diff at 925 hPa) — broken/wind-sheared thermals")

    if wx.past_rain_24h_mm > 6.0:
        notes.append(f"{wx.past_rain_24h_mm} mm rain in past 24h — check winch track / field drainage")

    return EvaluationResult(
        airfield_name=target.name,
        airfield_code=target.code,
        mode="GLIDING",
        status=status,
        soaring_status=soaring_status,
        runway_info=rwy,
        reasons=reasons,
        notes=notes,
    )
