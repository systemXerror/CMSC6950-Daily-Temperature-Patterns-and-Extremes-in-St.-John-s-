"""Small, tested calculations used by the analysis and figure scripts."""

import numpy as np
import pandas as pd
from scipy.stats import linregress, t


VARIABLES = ["tmax", "tmin", "tmean", "dtr"]


def daily_temperature_range(maximum, minimum):
    """Subtract minimum from maximum; missing values remain missing."""
    if not maximum.index.equals(minimum.index):
        raise ValueError("Maximum and minimum must refer to the same dates")
    result = maximum - minimum
    if (result.dropna() < 0).any():
        raise ValueError("Maximum temperature cannot be below minimum")
    return result


def monthly_summary(daily, minimum_coverage=0.90):
    """Summarise each variable; suppress statistics for low-coverage months.

    Coverage is valid observations / calendar days, including inserted missing
    dates. Standard deviation uses the sample definition (ddof=1).
    """
    if not 0 < minimum_coverage <= 1:
        raise ValueError("Coverage must be between zero and one")
    rows = []
    for (year, month), group in daily.groupby(["year", "month"]):
        expected = pd.Timestamp(year=int(year), month=int(month), day=1).days_in_month
        for variable in VARIABLES:
            values = group[variable].dropna()
            coverage = len(values) / expected
            eligible = coverage >= minimum_coverage
            rows.append({
                "year": year, "month": month, "variable": variable,
                "valid_days": len(values), "expected_days": expected,
                "coverage": coverage, "eligible": eligible,
                "mean": values.mean() if eligible else np.nan,
                "median": values.median() if eligible else np.nan,
                "std": values.std(ddof=1) if eligible else np.nan,
            })
    return pd.DataFrame(rows)


def baseline_thresholds(daily, monthly, upper_quantiles=(0.90, 0.95, 0.975),
                        start_year=2015, end_year=2024, minimum_years=8):
    """Pool eligible baseline months, never the 2025 study observations.

    Each variable uses its own eligible years. At least eight eligible years
    and 90% pooled coverage are required for a calendar-month threshold.
    Quantiles use linear interpolation; later comparisons are strict > or <.
    """
    if start_year > end_year or minimum_years < 1:
        raise ValueError("Invalid baseline years")
    if any(q <= 0.5 or q >= 1 for q in upper_quantiles):
        raise ValueError("Upper quantiles must be between 0.5 and 1")
    baseline = daily[daily["year"].between(start_year, end_year)]
    rows = []
    for q in upper_quantiles:
        for month in range(1, 13):
            row = {"month": month, "upper_quantile": q, "lower_quantile": 1 - q}
            for label, variable, quantile in [("warm", "tmax", q), ("cold", "tmin", 1 - q)]:
                selected = monthly[
                    monthly["year"].between(start_year, end_year)
                    & monthly["month"].eq(month)
                    & monthly["variable"].eq(variable)
                    & monthly["eligible"]]
                years = selected["year"].tolist()
                values = baseline.loc[baseline["month"].eq(month)
                                      & baseline["year"].isin(years), variable].dropna()
                expected = int(selected["expected_days"].sum())
                coverage = len(values) / expected if expected else 0.0
                eligible = len(years) >= minimum_years and coverage >= 0.90
                row[label + "_threshold"] = values.quantile(quantile, interpolation="linear") if eligible else np.nan
                row[label + "_baseline_n"] = len(values)
                row[label + "_baseline_expected"] = expected
                row[label + "_baseline_years"] = len(years)
                row[label + "_year_list"] = ";".join(str(int(year)) for year in years)
                row[label + "_baseline_coverage"] = coverage
            rows.append(row)
    return pd.DataFrame(rows)


def classify_extremes(target, thresholds, upper_quantile=0.95):
    """Attach monthly thresholds and nullable extreme flags to target dates."""
    selected = thresholds[np.isclose(thresholds["upper_quantile"], upper_quantile)]
    if len(selected) != 12 or selected["month"].duplicated().any():
        raise ValueError("Exactly one threshold row per calendar month is required")
    result = target.merge(selected[["month", "warm_threshold", "cold_threshold"]],
                          on="month", how="left", validate="many_to_one")
    for label, variable, comparison in [("warm", "tmax", "above"), ("cold", "tmin", "below")]:
        threshold = result[label + "_threshold"]
        valid = result[variable].notna() & threshold.notna()
        flags = result[variable] > threshold if comparison == "above" else result[variable] < threshold
        result[label + "_extreme"] = flags.astype("boolean").where(valid)
    return result


def extreme_counts(flags):
    """Count extreme days without treating missing values as ordinary days."""
    valid = flags.dropna()
    n = len(valid)
    count = int(valid.sum())
    return {"valid_days": n, "extreme_days": count,
            "fraction": count / n if n else np.nan}


def monthly_extreme_summary(classified):
    rows = []
    for month, group in classified.groupby("month"):
        for label in ["warm", "cold"]:
            counts = extreme_counts(group[label + "_extreme"])
            rows.append({"month": month, "kind": label, **counts})
    return pd.DataFrame(rows)


def threshold_sensitivity(target, thresholds):
    rows = []
    for quantile in sorted(thresholds["upper_quantile"].unique()):
        classified = classify_extremes(target, thresholds, quantile)
        for label in ["warm", "cold"]:
            counts = extreme_counts(classified[label + "_extreme"])
            rows.append({"upper_quantile": quantile, "lower_quantile": 1 - quantile,
                         "kind": label, **counts})
    return pd.DataFrame(rows)


def annual_summary(monthly):
    """Day-weight monthly means; only years with 12 eligible months qualify.

    Calendar-day weights prevent February and July from receiving equal weight.
    This estimates a full-calendar-year mean from observed monthly means.
    """
    rows = []
    mean_rows = monthly[monthly["variable"].eq("tmean")]
    for year, group in mean_rows.groupby("year"):
        eligible = len(group) == 12 and group["eligible"].all()
        annual_mean = np.average(group["mean"], weights=group["expected_days"]) if eligible else np.nan
        rows.append({"year": year, "valid_days": int(group["valid_days"].sum()),
                     "expected_days": int(group["expected_days"].sum()),
                     "eligible_months": int(group["eligible"].sum()),
                     "eligible": bool(eligible), "mean_temperature": annual_mean})
    return pd.DataFrame(rows)


def linear_trend(annual):
    """Exploratory OLS trend with an unadjusted 95% t interval.

    The interval assumes independent, approximately normal residuals with
    constant variance. Eleven annual observations cannot establish a climate
    trend; temporal dependence and station changes are not adjusted here.
    """
    valid = annual.loc[annual["eligible"], ["year", "mean_temperature"]].dropna()
    if len(valid) < 3 or valid["year"].nunique() != len(valid):
        raise ValueError("Trend requires at least three distinct eligible years")
    fit = linregress(valid["year"], valid["mean_temperature"])
    margin = t.ppf(0.975, len(valid) - 2) * fit.stderr
    return {"n_years": len(valid), "first_year": int(valid["year"].min()),
            "last_year": int(valid["year"].max()), "slope_c_per_year": float(fit.slope),
            "intercept": float(fit.intercept), "r_squared": float(fit.rvalue ** 2),
            "slope_ci_low": float(fit.slope - margin),
            "slope_ci_high": float(fit.slope + margin), "p_value": float(fit.pvalue)}
