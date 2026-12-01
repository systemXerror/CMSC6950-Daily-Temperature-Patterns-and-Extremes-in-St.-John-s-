"""Read and check the original ECCC CSV files before doing any analysis."""

from pathlib import Path
import pandas as pd


STATION_NAME = "ST. JOHN'S INTL A"
CLIMATE_ID = "8403505"


def clean_year(raw, year):
    """Return one full calendar year and a short data-quality summary.

    Missing dates are inserted as missing observations, never as zero. All
    non-empty temperature flags are excluded conservatively. The original
    observations and flags remain in the raw file.
    """
    required = ["Station Name", "Climate ID", "Date/Time"]
    for column in required:
        if column not in raw.columns:
            raise ValueError(f"Missing required column: {column}")
    if raw.empty:
        raise ValueError("The CSV contains no observations")
    if not raw["Station Name"].astype(str).str.strip().eq(STATION_NAME).all():
        raise ValueError("The CSV contains a different station name")
    if not raw["Climate ID"].astype(str).str.strip().eq(CLIMATE_ID).all():
        raise ValueError("The CSV contains a different climate ID")

    dates = pd.to_datetime(raw["Date/Time"], format="ISO8601", errors="raise")
    if dates.isna().any() or not dates.dt.year.eq(year).all():
        raise ValueError("Dates are missing or outside the requested year")
    if dates.duplicated().any():
        raise ValueError("Duplicate dates would count observations twice")
    if not dates.eq(dates.dt.normalize()).all():
        raise ValueError("Expected daily dates without a time component")

    clean = pd.DataFrame({"date": dates})
    quality = {"year": year, "source_rows": len(raw)}
    for short, label in [("tmax", "Max Temp"), ("tmin", "Min Temp"),
                         ("tmean", "Mean Temp")]:
        # Matching the prefix avoids problems with the degree-symbol encoding.
        columns = [name for name in raw.columns if name.startswith(label + " (")]
        if len(columns) != 1 or label + " Flag" not in raw.columns:
            raise ValueError(f"Cannot identify the {label} value/flag columns")
        text = raw[columns[0]].astype("string").fillna("").str.strip()
        values = pd.to_numeric(text.replace("", None), errors="coerce")
        if (text.ne("") & values.isna()).any():
            raise ValueError(f"Unexpected nonnumeric value in {label}")
        if values.dropna().isin([float("inf"), float("-inf")]).any():
            raise ValueError(f"Infinite value in {label}")
        flags = raw[label + " Flag"].astype("string").fillna("").str.strip()
        quality[short + "_missing_in_source"] = int(values.isna().sum())
        quality[short + "_flagged_rows"] = int(flags.ne("").sum())
        quality[short + "_flagged_numeric_excluded"] = int(
            (flags.ne("") & values.notna()).sum())
        clean[short] = values.mask(flags.ne(""))
        clean[short + "_flag"] = flags

    if (clean["tmax"] < clean["tmin"]).any():
        raise ValueError("Maximum temperature is below minimum temperature")
    full_dates = pd.date_range(f"{year}-01-01", f"{year}-12-31", freq="D")
    quality["expected_days"] = len(full_dates)
    quality["missing_date_rows"] = len(full_dates) - len(clean)
    clean = clean.set_index("date").reindex(full_dates)
    clean.index.name = "date"
    clean = clean.reset_index()
    clean["year"] = clean["date"].dt.year
    clean["month"] = clean["date"].dt.month
    for variable in ["tmax", "tmin", "tmean"]:
        quality[variable + "_valid_days"] = int(clean[variable].notna().sum())
        quality[variable + "_missing_after_cleaning"] = int(clean[variable].isna().sum())
    return clean, quality


def load_year(path, year):
    """Read a CSV without changing the downloaded file."""
    raw = pd.read_csv(Path(path), encoding="utf-8-sig", dtype={"Climate ID": str})
    return clean_year(raw, year)


def load_all_years(folder, years):
    """Combine the requested years and return their quality summaries."""
    frames = []
    summaries = []
    for year in years:
        path = Path(folder) / f"st_johns_{year}.csv"
        if not path.exists():
            raise FileNotFoundError(f"Missing {path.name}; run download_data.py first")
        frame, summary = load_year(path, year)
        frames.append(frame)
        summaries.append(summary)
    return pd.concat(frames, ignore_index=True), pd.DataFrame(summaries)
