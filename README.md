# Daily Temperature Patterns and Extremes in St. John's

CMSC6950, Fall 2026. Wasif Azraf.

## Current stage: reference data and tested calculations

The project examines daily maximum, minimum and reported mean temperature at
ST. JOHN'S INTL A, ECCC station 50089 (climate ID 8403505). The study year is
2025; observations from 2015-2024 provide a ten-year reference. This reference
is not a standard climate normal.

| Published stage | Included work |
|---|---|
| Day 01 - November 29 | 2025 observations, download/validation code, 11 validation tests, source records and setup instructions |
| Day 02 - November 30 | 2015-2024 reference observations, analysis functions, 11 additional tests, methods and updated dependencies |

This stage contains reusable calculations and tests. The script that saves
full-study result tables, plotting scripts, figures and report are planned
for later stages. Files may be prepared locally before their publication;
these dates describe reviewed repository releases.

## Set up in VS Code on Windows

Open the repository folder and select **Terminal > New Terminal**. Use Python
3.14. If continuing from Day 01, keep the existing `.venv` and skip its creation.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The requirements pin the package versions used for verification, retaining
pandas 3.1.1 from the Day 01 setup. They add NumPy for numerical calculations and SciPy for
the exploratory linear trend. Pandas handles tables and pytest runs the tests.
Environment activation is not necessary with these explicit Python paths.

## Retrieve or validate the full dataset

```powershell
.\.venv\Scripts\python.exe download_data.py --years 2015 2016 2017 2018 2019 2020 2021 2022 2023 2024 2025
```

Existing unchanged files are checked and reused. Missing files are downloaded
directly from ECCC. Add `--refresh` only to deliberately obtain revised copies.
Each CSV has a matching `.source.json` with the source URL, retrieval time (or
an explicit unknown time for manually supplied files) and SHA256 fingerprint.
The included reference files were retrieved November 29 and added to this
repository stage November 30; their original provenance is preserved.

Expect eleven CSV files and eleven source records in `data/raw`, containing
4,018 dated rows altogether. Years 2016, 2020 and 2024 have 366 rows; the other
years have 365. Dates with missing temperatures still have a row. The included
2025 data has 360 usable observations for each temperature variable.

## Calculations and tests

| Calculation | Meaning |
|---|---|
| Daily temperature range (DTR) | Maximum minus minimum; for example 8 - 3 = 5 degrees C |
| Monthly summaries | Mean, median and sample standard deviation; at least 90% of calendar days must be valid |
| Reference thresholds | Calendar-month percentiles from eligible 2015-2024 observations only; at least eight eligible reference years |
| Warm/cold extremes | Maximum strictly above the 95th reference percentile; minimum strictly below the 5th |
| Threshold sensitivity | Repeat at 90th/10th and 97.5th/2.5th percentile pairs |
| Extreme fractions | Extreme count divided by days with a valid observation and reference threshold |
| Annual mean | Calendar-day-weighted monthly estimates, requiring all twelve months to meet coverage rules |
| Exploratory trend | Linear fit across eligible annual means, with an unadjusted 95% slope interval |

The trend interval assumes independent, approximately normal residuals with
constant variance. It is not adjusted for serial dependence; eleven years at
one station cannot establish a long-term regional climate trend or its cause.
Missing or flagged temperature observations are never replaced with zero.

Run only the new calculation tests:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_temperature_analysis.py -q
```

Expected: **11 passed**. Then check both stages together:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Expected: **22 passed**. Tests cover hand-checkable arithmetic, missing values,
invalid pairs, exact coverage cutoffs, strict threshold comparisons, baseline
separation, denominators, annual weighting and a known linear slope. These are
controlled examples; the downloader separately validates the original CSVs.

## Files and source

- `download_data.py`: retrieve or verify original annual CSVs and provenance.
- `data_processing.py`: validate identifiers/dates and clean temperature fields.
- `temperature_analysis.py`: reusable scientific calculations.
- `tests/`: validation and calculation tests.
- [Data retrieval](docs/DATA_RETRIEVAL.md): website and VS Code instructions.
- [Methods](docs/METHODS.md): definitions, coverage rules and limitations.

Source: Environment and Climate Change Canada, [Historical Climate Data](https://climate.weather.gc.ca/historical_data/search_historic_data_e.html).

Next stage: run the calculations together and save reproducible data-quality,
monthly-summary, extreme-event, sensitivity and annual-trend tables.
