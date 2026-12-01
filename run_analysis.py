"""Run all calculations and save reproducible tables: python run_analysis.py."""

import json
import math
from pathlib import Path
import pandas as pd
from data_processing import load_all_years
from temperature_analysis import (
    daily_temperature_range, monthly_summary, baseline_thresholds,
    classify_extremes, monthly_extreme_summary, threshold_sensitivity,
    annual_summary, linear_trend, extreme_counts,
)


ROOT = Path(__file__).resolve().parent


def json_safe(value):
    """Represent an unavailable numeric result as JSON null, not NaN."""
    if isinstance(value, dict):
        return {key: json_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [json_safe(item) for item in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def main():
    tables = ROOT / "outputs" / "tables"
    tables.mkdir(parents=True, exist_ok=True)
    daily, quality = load_all_years(ROOT / "data" / "raw", range(2015, 2026))
    daily["dtr"] = daily_temperature_range(daily["tmax"], daily["tmin"])
    monthly = monthly_summary(daily)
    thresholds = baseline_thresholds(daily, monthly)
    target = daily[daily["year"].eq(2025)].copy()
    extremes = classify_extremes(target, thresholds)
    monthly_extremes = monthly_extreme_summary(extremes)
    sensitivity = threshold_sensitivity(target, thresholds)
    annual = annual_summary(monthly)
    # No claim is made if data coverage is too poor for an annual trend.
    try:
        trend = linear_trend(annual)
    except ValueError as error:
        trend = {"status": "unavailable", "reason": str(error)}

    # A useful 2025 summary needs at least one eligible monthly mean and DTR.
    target_months = monthly[
        monthly["year"].eq(2025) & monthly["variable"].eq("tmean")
    ].dropna(subset=["mean"])
    if target_months.empty or target["dtr"].dropna().empty:
        raise ValueError("2025 has no eligible monthly means or valid daily ranges; check the raw data")

    outputs = {
        "daily_clean": daily, "quality_by_year": quality,
        "monthly_summary": monthly, "baseline_thresholds": thresholds,
        "extremes_2025": extremes, "monthly_extremes": monthly_extremes,
        "sensitivity": sensitivity, "annual_summary": annual,
        "trend": pd.DataFrame([trend]),
    }
    for name, table in outputs.items():
        table.to_csv(tables / f"{name}.csv", index=False)

    warmest = target_months.loc[target_months["mean"].idxmax()]
    coldest = target_months.loc[target_months["mean"].idxmin()]
    results = {
        "station": "ST. JOHN'S INTL A", "station_id": 50089, "climate_id": "8403505",
        "target_year": 2025, "baseline_years": [2015, 2024],
        "calendar_rows_all_years": len(daily), "target_calendar_rows": len(target),
        "target_valid_days": {variable: int(target[variable].notna().sum())
                              for variable in ["tmax", "tmin", "tmean", "dtr"]},
        "target_mean_dtr": float(target["dtr"].mean()),
        "target_max_dtr": float(target["dtr"].max()),
        "target_max_dtr_date": target.loc[target["dtr"].idxmax(), "date"].strftime("%Y-%m-%d"),
        "warmest_eligible_month": {"month": int(warmest["month"]), "mean_c": float(warmest["mean"])},
        "coldest_eligible_month": {"month": int(coldest["month"]), "mean_c": float(coldest["mean"])},
        "warm_extremes_95": extreme_counts(extremes["warm_extreme"]),
        "cold_extremes_05": extreme_counts(extremes["cold_extreme"]),
        "sensitivity": sensitivity.to_dict(orient="records"),
        "annual_trend": trend,
        "methods": {
            "flags": "Exclude all nonempty temperature flags; retain originals in raw files",
            "monthly_coverage": "At least 90% of calendar days for each variable separately",
            "baseline": "Pool eligible 2015-2024 months; at least 8 eligible years per month and variable; >=90% pooled coverage",
            "quantiles": "Linear interpolation; strict > warm threshold and < cold threshold; equality is not extreme",
            "annual_mean": "Calendar-day-weighted monthly means, requiring all 12 months eligible",
            "trend_caution": "Exploratory OLS; 95% t interval assumes independent constant-variance approximately normal residuals; no autocorrelation adjustment or climate attribution",
        },
    }
    (ROOT / "outputs" / "results.json").write_text(
        json.dumps(json_safe(results), indent=2, allow_nan=False), encoding="utf-8")
    print(f"Saved {len(outputs)} tables in {tables}")
    print("Saved outputs/results.json")
    print(f"2025 valid daily ranges: {results['target_valid_days']['dtr']}")
    print(f"2025 mean daily temperature range: {results['target_mean_dtr']:.2f} C")
    for label, key in [("Warm extremes (95th)", "warm_extremes_95"),
                       ("Cold extremes (5th)", "cold_extremes_05")]:
        counts = results[key]
        if counts["valid_days"]:
            print(f"{label}: {counts['extreme_days']} / {counts['valid_days']} valid days "
                  f"({100 * counts['fraction']:.2f}%)")
        else:
            print(f"{label}: unavailable (no valid observation/threshold pairs)")


if __name__ == "__main__":
    main()
