"""Small hand-checkable cases for the data loading/cleaning rules."""

import pandas as pd
import pytest
from data_processing import clean_year


def example_raw():
    return pd.DataFrame({
        "Station Name": ["ST. JOHN'S INTL A"] * 3,
        "Climate ID": ["8403505"] * 3,
        "Date/Time": ["2024-02-28", "2024-02-29", "2024-03-01"],
        "Max Temp (°C)": [6, 8, 10], "Max Temp Flag": ["", "", ""],
        "Min Temp (°C)": [-2, 0, 2], "Min Temp Flag": ["", "", ""],
        "Mean Temp (°C)": [2, 4, 6], "Mean Temp Flag": ["", "", ""],
    })


def test_leap_year_and_missing_calendar_dates():
    daily, quality = clean_year(example_raw(), 2024)
    assert len(daily) == 366
    assert quality["missing_date_rows"] == 363
    assert quality["tmean_valid_days"] == 3
    assert daily.loc[daily["date"].eq("2024-02-29"), "tmean"].iloc[0] == 4
    assert daily.loc[daily["date"].eq("2024-01-01"), "tmean"].isna().all()


def test_all_nonempty_flags_are_excluded_per_variable():
    raw = example_raw()
    raw.loc[0, "Max Temp Flag"] = "E"
    raw.loc[1, "Min Temp Flag"] = "M"
    daily, quality = clean_year(raw, 2024)
    assert quality["tmax_flagged_numeric_excluded"] == 1
    assert quality["tmin_flagged_rows"] == 1
    assert quality["tmax_valid_days"] == 2
    assert quality["tmean_valid_days"] == 3


def test_numeric_missing_is_not_zero():
    raw = example_raw()
    raw.loc[0, "Mean Temp (°C)"] = float("nan")
    daily, quality = clean_year(raw, 2024)
    assert quality["tmean_missing_in_source"] == 1
    assert daily.loc[daily["date"].eq("2024-02-28"), "tmean"].isna().all()


@pytest.mark.parametrize("column,value,message", [
    ("Station Name", "OTHER STATION", "station name"),
    ("Climate ID", "1234567", "climate ID"),
    ("Date/Time", "2025-01-01", "outside"),
    ("Date/Time", "2024-02-28 06:00:00", "time component"),
    ("Max Temp (°C)", "bad", "nonnumeric"),
])
def test_wrong_metadata_dates_or_values_are_rejected(column, value, message):
    raw = example_raw().astype(object)
    raw.loc[0, column] = value
    with pytest.raises(ValueError, match=message):
        clean_year(raw, 2024)


def test_duplicate_dates_rejected():
    raw = example_raw()
    raw.loc[1, "Date/Time"] = raw.loc[0, "Date/Time"]
    with pytest.raises(ValueError, match="Duplicate"):
        clean_year(raw, 2024)


def test_inverted_temperature_pair_rejected():
    raw = example_raw()
    raw.loc[0, "Min Temp (°C)"] = 7
    with pytest.raises(ValueError, match="below"):
        clean_year(raw, 2024)


def test_missing_required_column_rejected():
    raw = example_raw().drop(columns=["Climate ID"])
    with pytest.raises(ValueError, match="Missing required"):
        clean_year(raw, 2024)
