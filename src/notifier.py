from src.weather_clients import WeatherSnapshot
from src.evaluators import EvaluationResult


def format_report(res: EvaluationResult, wx: WeatherSnapshot) -> str:
    """Builds a human-readable briefing block for console logs."""
    rwy = res.runway_info
    lines = [
        "=" * 60,
        f" {res.airfield_name} ({res.airfield_code}) | {res.mode}",
        f" Window: {wx.timestamp_local} Local | Verdict: [{res.status}]",
        "=" * 60,
        f" • Best Runway : Rwy {rwy['runway']} (Wind {int(wx.wind_dir_deg):03d}° @ {wx.wind_speed_kt:.0f}G{wx.wind_gust_kt:.0f} kt)",
        f" • Components  : Headwind {rwy['headwind_kt']} kt | Max Crosswind {rwy['crosswind_kt']} kt",
        f" • Cloud / Vis : Est. Base ~{wx.est_cloud_base_ft} ft AGL | Vis {int(wx.visibility_m)} m | T/Td {wx.temp_c}°C/{wx.dewpoint_c}°C",
    ]

    if res.mode == "GLIDING":
        lines.append(
            f" • Upper Air   : Boundary Layer ~{wx.boundary_layer_ft} ft | "
            f"925hPa Wind {int(wx.wind_925hpa_dir):03d}° @ {wx.wind_925hpa_kt:.0f} kt"
        )
    else:
        lines.append(f" • Surface     : {wx.past_rain_24h_mm} mm precipitation in past 24h")

    if res.reasons:
        lines.append(" • Flags:")
        for reason in res.reasons:
            lines.append(f"    [!] {reason}")

    if res.notes:
        lines.append(" • Notes:")
        for note in res.notes:
            lines.append(f"    [-] {note}")

    if wx.nearby_metars:
        lines.append(" • Nearby Live METARs:")
        for m in wx.nearby_metars[:3]:
            lines.append(f"    > {m.get('rawOb', '').strip()}")

    return "\n".join(lines)
