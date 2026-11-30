# Daily Temperature Patterns and Extremes in St. John's

CMSC6950, Fall 2026. Wasif Azraf.

## Published stage: data acquisition and validation

This release publishes the data-retrieval and validation portion of the approved
project, with official 2025 observations. The broader project studies daily
maximum, minimum and mean temperature at ST. JOHN'S INTL A, ECCC station 50089
(climate ID 8403505), using 2015-2024 as a reference for 2025. Later code and
report outputs will be published in subsequent reviewed stages.

## Set up in VS Code on Windows

Open this repository folder in VS Code and choose **Terminal > New Terminal**.
Use Python 3.12. These PowerShell commands do not require environment activation:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe download_data.py --years 2025
.\.venv\Scripts\python.exe -m pytest tests/test_data_processing.py -q
```

The requirements file contains only pandas and pytest for this first stage.
This stage contains `download_data.py`, `data_processing.py`, the loader tests,
and `data/raw/st_johns_2025.csv` with its `.source.json` record. Valid cached
downloads are reused. To deliberately retrieve a fresh copy, add `--refresh`.

## Data and checks

Source: Environment and Climate Change Canada, [Historical Climate Data](https://climate.weather.gc.ca/historical_data/search_historic_data_e.html).
The source JSON stores the exact request and file hash. The 2025 calendar has
365 daily rows and 360 usable observations for each of the three temperature
variables in the included download. Five observations per variable are missing;
missing temperature observations are not replaced with zero. The missing dates
are February 27, April 17, July 2, July 21 and August 6, 2025.
Validation checks identifiers, dates, expected columns and inconsistent values.
All nonempty temperature quality flags are excluded conservatively from the
cleaned values; the original CSV is preserved. The 11 tests cover leap years,
missing values/dates, flags, incorrect station identifiers, invalid dates,
duplicate dates, nonnumeric values, and maximum temperatures below minimums.
See [data retrieval instructions](docs/DATA_RETRIEVAL.md) for the website route.

This stage does not contain final figures or claim completed report results.
Next: add the ten reference years and tested temperature-analysis functions.
