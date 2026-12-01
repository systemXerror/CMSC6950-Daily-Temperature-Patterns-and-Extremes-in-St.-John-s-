# Retrieve the official weather data

## Which data to select

| Field | Required value |
|---|---|
| Provider | Environment and Climate Change Canada (ECCC) |
| Website | https://climate.weather.gc.ca/historical_data/search_historic_data_e.html |
| Station | ST. JOHN'S INTL A, Newfoundland and Labrador |
| Station ID | 50089 |
| Climate ID | 8403505 |
| Interval | Daily |
| Study year | 2025 |
| Reference years | 2015-2024 |
| Measurements | Daily maximum, minimum and mean temperature, degrees Celsius |

Do not substitute Saint John, New Brunswick, another St. John's station or
another station identifier just because the names look similar.

## Option A: download through the website

The official search page and FAQ were checked. ECCC's FAQ describes selecting
a station, date and data interval, choosing **Go**, and downloading CSV above
the data table. Daily downloads cover one year. The exact station search/result
click sequence below is guidance rather than an end-to-end browser verification;
the automated browser connection was unavailable during preparation. No separate
screenshots were attached; the approved proposal contains the initial data plot.

1. Open the Historical Data website listed above.
2. Under **Search by Station Name**, enter `JOHN` and choose **contains**.
   Select **with data available between**, with start year 2015 and end year
   2025, then submit the station search.
3. Find **ST. JOHN'S INTL A** in **NL**. Select **Daily** as the data interval,
   year **2025**, and January as the initial displayed month, then choose
   **Go**. If several similarly named stations appear, verify station ID
   **50089** and climate ID **8403505** before using the data.
4. Above the daily table, choose **Download Data** and the **CSV** option.
   The displayed table may show one month, but ECCC documents the daily CSV
   download as a whole year. Confirm this by checking the first and last dates.
5. Save the file in the project folder `data/raw` as `st_johns_2025.csv`.
   Keep the original contents; do not open and resave it in Excel.
6. Repeat for each year **2015 through 2024**, naming files
   `st_johns_2015.csv`, ..., `st_johns_2024.csv`.

If the station search is confusing, use the verified direct request below.
It selects the station and daily interval explicitly:

https://climate.weather.gc.ca/climate_data/bulk_data_e.html?format=csv&stationID=50089&Year=2025&Month=1&Day=1&timeframe=2&submit=Download+Data

Change only `Year=2025` to the desired year. `timeframe=2` requests daily data.
The request was used successfully to obtain all eleven yearly files for this
project. Website availability and future revisions are outside the project.

Official download guidance: https://climate.weather.gc.ca/FAQ_e.html

## Option B: run the beginner-friendly downloader in VS Code

Open the project folder in VS Code and select **Terminal > New Terminal**.
After the Python environment setup in the README, start with one year:

```powershell
.\.venv\Scripts\python.exe download_data.py --years 2025
```

Then request the complete approved period:

```powershell
.\.venv\Scripts\python.exe download_data.py --years 2015 2016 2017 2018 2019 2020 2021 2022 2023 2024 2025
```

The program saves `data/raw/st_johns_YYYY.csv` and a corresponding
`st_johns_YYYY.source.json`. The JSON records where the file came from and
its SHA256 identity. Valid existing files are reused, so a normal rerun does
not silently replace your data. To deliberately obtain a fresh copy, use
`--refresh`; record that change and rerun downstream analysis.

For manually downloaded files, run the downloader without `--refresh` to check
the cache and generate any missing metadata. A metadata generation timestamp
does not prove the original retrieval time of a manually supplied file.

## How to tell whether retrieval worked

1. In VS Code's Explorer, expand `data/raw`. There should be eleven CSV files
   and eleven matching source JSON records after the complete download.
2. Open a CSV as text. The header should include **Station Name**, **Climate
   ID**, **Date/Time**, **Max Temp**, **Min Temp** and **Mean Temp**. The file
   must not contain a website login/error page instead of data.
3. Check station **ST. JOHN'S INTL A** and climate ID **8403505**. For each
   file, dates should run from January 1 through December 31 of its named year,
   with one row per date.
4. Expect **366 rows in 2016, 2020 and 2024**, and **365 rows in other years**,
   excluding the header. Across 2015-2025 that is **4,018 dated rows**. A dated
   row can still have a missing temperature, so row count is not completeness.
5. Run the data-processing tests:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_data_processing.py -q
```

6. Once the analysis runner is included in your published stage, run:

```powershell
.\.venv\Scripts\python.exe run_analysis.py
```

Inspect `outputs/tables/quality_by_year.csv` and
`outputs/tables/monthly_summary.csv`. These tables expose missing/flagged
observations and coverage rather than hiding gaps in a plot. The original
2025 proposal download had five missing values in each temperature variable;
a later official download may differ, so use the current audit rather than
assuming the old count remains correct.

## If something fails

- **Python is not found:** install Python 3.14 and reopen the terminal; then
  recreate `.venv` using the README instructions.
- **No module named ...:** use the environment's Python to install
  `requirements.txt`; do not mix a different Python interpreter with this one.
- **Network or website error:** retain existing raw files and retry later.
  You can use Option A. Do not substitute data from Kaggle.
- **Wrong station/date or invalid CSV:** stop and correct the source before
  generating results. The checks are designed to prevent a plausible-looking
  plot from being made from the wrong station or an incomplete response.
