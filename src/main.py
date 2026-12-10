import argparse
import json
import os
import sys
from datetime import datetime, timezone
from src.airfields import load_favorites, lookup_airfield, AirfieldTarget
from src.weather_clients import fetch_weather_snapshot
from src.evaluators.powered import evaluate_powered
from src.evaluators.gliding import evaluate_gliding
from src.notifier import format_report


def evaluate_target(target: AirfieldTarget, hour: int) -> tuple[str, dict]:
    wx = fetch_weather_snapshot(target.lat, target.lon, target_hour=hour)
    if target.mode.lower() == "gliding":
        result = evaluate_gliding(target, wx)
    else:
        result = evaluate_powered(target, wx)

    report = format_report(result, wx)
    payload = {
        "name": target.name,
        "code": target.code,
        "mode": result.mode,
        "status": result.status,
        "soaring_status": result.soaring_status,
        "best_runway": result.runway_info["runway"],
        "headwind_kt": result.runway_info["headwind_kt"],
        "crosswind_kt": result.runway_info["crosswind_kt"],
        "wind_speed_kt": round(wx.wind_speed_kt, 1),
        "wind_gust_kt": round(wx.wind_gust_kt, 1),
        "wind": f"{int(wx.wind_dir_deg):03d}° @ {wx.wind_speed_kt:.0f} kt (G{wx.wind_gust_kt:.0f} kt)",
        "est_cloud_base_ft": wx.est_cloud_base_ft,
        "visibility_m": int(wx.visibility_m),
        "flags": result.reasons,
        "notes": result.notes,
    }
    return report, payload


def main():
    parser = argparse.ArgumentParser(description="UK VFR & Gliding Go/No-Go Weather Evaluator")
    parser.add_argument("airfields", nargs="*", help="Optional ICAO codes.")
    parser.add_argument("--hour", type=int, default=11, help="Target local flight hour (0-23).")
    parser.add_argument("--mode", choices=["powered", "gliding"], default="powered")
    parser.add_argument("--json-out", default="docs/status.json", help="Path to write JSON output.")
    args = parser.parse_args()

    targets = []
    if args.airfields:
        for code in args.airfields:
            try:
                targets.append(lookup_airfield(code, mode=args.mode))
            except ValueError as err:
                print(f"Error: {err}", file=sys.stderr)
    else:
        targets = load_favorites()
        if not targets:
            print("No favourites found in config/favorites.json.", file=sys.stderr)
            sys.exit(1)

    full_reports = []
    json_results = {}

    for target in targets:
        try:
            report, payload = evaluate_target(target, args.hour)
            full_reports.append(report)
            json_results[target.code.lower()] = payload
        except Exception as e:
            print(f"Failed to evaluate {target.code}: {e}", file=sys.stderr)

    print("\n\n".join(full_reports))

    if args.json_out and json_results:
        os.makedirs(os.path.dirname(args.json_out) or ".", exist_ok=True)
        with open(args.json_out, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "updated_utc": datetime.now(timezone.utc).isoformat(),
                    "target_hour_local": args.hour,
                    "airfields": json_results,
                },
                f,
                indent=2,
            )
        print(f"\nSaved JSON output to {args.json_out}")


if __name__ == "__main__":
    main()
