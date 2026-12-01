# Daily Temperature Patterns and Extremes in St. John's

CMSC6950, Fall 2026. Wasif Azraf.

## Current stage: reproducible analysis results

The study compares 2025 daily temperatures at ST. JOHN'S INTL A, ECCC station
50089 (climate ID 8403505), with observations from the same station in 2015-2024.
The ten-year reference is not a standard climate normal.

| Published stage | Included work |
|---|---|
| Day 01 - November 29 | 2025 data, retrieval and validation code, source records and 11 validation tests |
| Day 02 - November 30 | Reference data, calculation functions, methods, dependencies and 11 calculation tests |
| Day 03 - December 1 | Analysis runner, nine result tables, JSON summary and three runner tests |

These dates describe reviewed repository releases; files may be prepared
locally earlier. Figures and the report are planned for the next stage.

## Reproduce in VS Code on Windows

Use Python 3.14. Open the combined repository folder and select **Terminal >
New Terminal**. If continuing from Day 02, reuse the existing environment and
skip the first command. No new packages are required for Day 03.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe download_data.py --years 2015 2016 2017 2018 2019 2020 2021 2022 2023 2024 2025
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe run_analysis.py
```

The downloader validates and reuses the original CSVs. Each source record stores
the exact URL, retrieval time and file fingerprint. Use `--refresh` only when
deliberately retrieving revised data. The checked dataset contains 4,018 dated
rows and 3,975 usable observations per temperature variable over 2015-2025.

Expected test result: **25 passed**. The original 22 tests cover data validation
and individual calculations. Three new runner tests check the saved files and
known results, exact reproducibility, rejection of an entirely missing study
year, and correct unavailable-result handling. Tests write in temporary folders.
Day 03 also handles empty flag columns explicitly as text; the exclusion rules
and numerical methods are unchanged.

The regression checks for known results refer to the versioned data included
in this repository. If the official data are refreshed, investigate differences
and independently verify the results before changing expected test values.

## Results produced by the script

`run_analysis.py` uses the tested functions from `temperature_analysis.py`.
It saves nine CSVs and a readable JSON summary; it does not generate figures.

| File | Contents | Rows in the current dataset |
|---|---|---:|
| `outputs/tables/daily_clean.csv` | Daily dates, cleaned temperatures, flags and DTR for all eleven years | 4,018 |
| `outputs/tables/quality_by_year.csv` | Original rows, missing values, flags, exclusions and usable counts | 11 |
| `outputs/tables/monthly_summary.csv` | Mean, median, sample standard deviation and coverage for four variables | 528 |
| `outputs/tables/baseline_thresholds.csv` | Three percentile pairs for twelve calendar months, with reference sample sizes | 36 |
| `outputs/tables/extremes_2025.csv` | Daily observations, reference thresholds and warm/cold classifications | 365 |
| `outputs/tables/monthly_extremes.csv` | Monthly warm/cold counts, valid denominators and fractions | 24 |
| `outputs/tables/sensitivity.csv` | Warm/cold counts at each of the three percentile pairs | 6 |
| `outputs/tables/annual_summary.csv` | Calendar-day-weighted monthly estimates of annual mean temperature and coverage | 11 |
| `outputs/tables/trend.csv` | Exploratory annual regression statistics and slope interval | 1 |
| `outputs/results.json` | Key values and a compact description of the methods | JSON summary |

Blank numeric CSV cells mean unavailable, not zero. Unavailable JSON values
use `null`. An entirely unusable 2025 dataset stops the runner with an explanatory
error. Source CSVs are not modified. Re-running with the same inputs and package
versions reproduces the outputs; it overwrites the generated output files.

## Initial findings from the included data

There are 360 usable observations for each temperature variable in 2025.
The observed mean daily temperature range is **8.55 degrees C**. July has the
highest eligible monthly mean temperature (**18.42 degrees C**) and February
the lowest (**-4.59 degrees C**).

| Reference percentile pair (warm/cold) | Warm days | Cold days | Warm fraction | Cold fraction |
|---|---:|---:|---:|---:|
| 90th / 10th | 48 | 25 | 13.33% | 6.94% |
| 95th / 5th | 32 | 12 | 8.89% | 3.33% |
| 97.5th / 2.5th | 21 | 8 | 5.83% | 2.22% |

Every fraction above uses 360 valid observation/threshold pairs. An extreme
is strictly above the reference month's maximum-temperature percentile or
strictly below its minimum-temperature percentile. Values equal to a threshold
are not counted. These counts depend on the chosen definition, as the table shows.

The exploratory 2015-2025 annual slope is **+0.188 degrees C/year**, with an
unadjusted 95% interval of **+0.076 to +0.300 degrees C/year**. This interval
assumes independent, approximately normal residuals with constant variance;
it is not adjusted for serial dependence. The short record and single station
limit inference. This is not a regional long-term climate estimate or attribution.

## Methods and source

Daily temperature range is maximum minus minimum. Missing values and nonempty
temperature flags are excluded without interpolation. Monthly summaries require
at least 90% calendar coverage; reference thresholds require at least eight
eligible baseline years per calendar month and variable. Annual estimates
require all twelve months to qualify and weight monthly means by calendar days.

See [methods](docs/METHODS.md) and [data retrieval](docs/DATA_RETRIEVAL.md).
Source: Environment and Climate Change Canada,
[Historical Climate Data](https://climate.weather.gc.ca/historical_data/search_historic_data_e.html).

Next stage: create and inspect the seven figures from these tables, then
integrate the verified findings into the report and presentation preparation.
