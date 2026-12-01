"""Numerical and boundary tests for the scientific calculations."""

import numpy as np
import pandas as pd
import pytest
from temperature_analysis import (
    daily_temperature_range, monthly_summary, baseline_thresholds,
    classify_extremes, extreme_counts, monthly_extreme_summary,
    threshold_sensitivity, annual_summary, linear_trend,
)


def example_daily(start="2015-01-01", end="2025-12-31"):
    dates = pd.date_range(start, end)
    return pd.DataFrame({"date": dates, "year": dates.year, "month": dates.month,
                         "tmax": 10.0, "tmin": 0.0, "tmean": 5.0, "dtr": 10.0})


def simple_thresholds():
    return pd.DataFrame({"month": range(1, 13), "upper_quantile": 0.95,
                         "warm_threshold": 10.0, "cold_threshold": 0.0})


def test_dtr_values_missing_and_inverted_pairs():
    answer = daily_temperature_range(pd.Series([8., -3., np.nan]), pd.Series([2., -7., 1.]))
    assert answer.iloc[:2].tolist() == [6., 4.]
    assert pd.isna(answer.iloc[2])
    with pytest.raises(ValueError):
        daily_temperature_range(pd.Series([1.]), pd.Series([2.]))


def test_dtr_requires_matching_dates():
    with pytest.raises(ValueError, match="same dates"):
        daily_temperature_range(pd.Series([3.], index=[1]), pd.Series([1.], index=[2]))


def test_exact_90_percent_is_eligible_and_less_is_not():
    daily = example_daily("2025-04-01", "2025-04-30")
    daily.loc[:2, "tmean"] = np.nan  # 27 of 30 = exactly 90%.
    summary = monthly_summary(daily)
    assert summary.loc[summary.variable.eq("tmean"), "eligible"].iloc[0]
    daily.loc[3, "tmean"] = np.nan
    summary = monthly_summary(daily)
    row = summary[summary.variable.eq("tmean")].iloc[0]
    assert not row.eligible and pd.isna(row["mean"])


def test_monthly_sample_standard_deviation():
    daily = example_daily("2025-04-01", "2025-04-30")
    daily["tmean"] = np.arange(30.)
    row = monthly_summary(daily).query("variable == 'tmean'").iloc[0]
    assert row["mean"] == pytest.approx(14.5)
    assert row["std"] == pytest.approx(np.std(np.arange(30.), ddof=1))


def test_baseline_excludes_target_year_and_uses_linear_quantiles():
    daily = example_daily()
    daily.loc[daily.year.eq(2025), ["tmax", "tmin"]] = [1000., -1000.]
    january = daily.year.between(2015, 2024) & daily.month.eq(1)
    daily.loc[january, "tmax"] = np.arange(int(january.sum()))
    thresholds = baseline_thresholds(daily, monthly_summary(daily))
    row = thresholds.query("month == 1 and upper_quantile == 0.95").iloc[0]
    assert row.warm_threshold == pytest.approx(np.quantile(np.arange(310), .95))
    assert row.cold_threshold == 0
    assert row.warm_baseline_years == 10
    assert "2025" not in row.warm_year_list


def test_baseline_needs_at_least_eight_eligible_years():
    daily = example_daily()
    bad = daily.year.isin([2015, 2016, 2017]) & daily.month.eq(1)
    daily.loc[bad, "tmax"] = np.nan
    row = baseline_thresholds(daily, monthly_summary(daily)).query("month == 1").iloc[0]
    assert row.warm_baseline_years == 7
    assert pd.isna(row.warm_threshold)
    assert row.cold_baseline_years == 10 and row.cold_threshold == 0
    daily.loc[daily.year.eq(2017) & daily.month.eq(1), "tmax"] = 10
    row = baseline_thresholds(daily, monthly_summary(daily)).query("month == 1").iloc[0]
    assert row.warm_baseline_years == 8 and row.warm_threshold == 10


def test_strict_boundary_missing_threshold_and_denominators():
    target = example_daily("2025-01-01", "2025-01-04")
    target["tmax"] = [10., 11., 9., np.nan]
    target["tmin"] = [0., -1., 1., np.nan]
    classified = classify_extremes(target, simple_thresholds())
    expected = {"valid_days": 3, "extreme_days": 1, "fraction": 1/3}
    assert extreme_counts(classified.warm_extreme) == expected
    assert extreme_counts(classified.cold_extreme) == expected
    thresholds = simple_thresholds()
    thresholds.loc[0, "warm_threshold"] = np.nan
    result = extreme_counts(classify_extremes(target, thresholds).warm_extreme)
    assert result["valid_days"] == 0 and np.isnan(result["fraction"])


def test_monthly_counts_add_to_overall_counts():
    target = example_daily("2025-01-01", "2025-02-28")
    target.loc[:4, "tmax"] = 11
    target.loc[10:11, "tmax"] = np.nan
    classified = classify_extremes(target, simple_thresholds())
    monthly = monthly_extreme_summary(classified)
    warm = monthly[monthly.kind.eq("warm")]
    assert warm.extreme_days.sum() == 5
    assert warm.valid_days.sum() == 57


def test_threshold_sensitivity_never_increases_counts_for_stricter_thresholds():
    daily = example_daily()
    baseline = daily.year.lt(2025)
    daily.loc[baseline, "tmax"] = np.tile(np.arange(20.), int(np.ceil(baseline.sum()/20)))[:baseline.sum()]
    target = daily[daily.year.eq(2025)].copy()
    target["tmax"] = np.linspace(10, 20, len(target))
    thresholds = baseline_thresholds(daily, monthly_summary(daily))
    sensitivity = threshold_sensitivity(target, thresholds)
    counts = sensitivity.query("kind == 'warm'").extreme_days.tolist()
    assert counts == sorted(counts, reverse=True)


def test_annual_mean_weights_calendar_days_and_requires_all_months():
    daily = example_daily("2025-01-01", "2025-12-31")
    daily.loc[daily.month.eq(2), "tmean"] = 15
    monthly = monthly_summary(daily)
    row = annual_summary(monthly).iloc[0]
    assert row.mean_temperature == pytest.approx((28*15 + (365-28)*5)/365)
    monthly.loc[monthly.month.eq(2) & monthly.variable.eq("tmean"), "eligible"] = False
    row = annual_summary(monthly).iloc[0]
    assert not row.eligible and pd.isna(row.mean_temperature)


def test_known_linear_trend_and_insufficient_years():
    annual = pd.DataFrame({"year": [2015, 2016, 2017, 2018],
                           "mean_temperature": [4., 4.2, 4.4, 4.6], "eligible": True})
    fit = linear_trend(annual)
    assert fit["slope_c_per_year"] == pytest.approx(.2)
    assert fit["r_squared"] == pytest.approx(1.)
    assert fit["slope_ci_low"] <= .2 <= fit["slope_ci_high"] + 1e-12
    with pytest.raises(ValueError, match="three distinct"):
        linear_trend(annual.iloc[:2])
