# Retrieve and check the 2025 observations

## What this first stage uses

Environment and Climate Change Canada (ECCC), daily data for **ST. JOHN'S INTL A**,
Newfoundland and Labrador. Station ID **50089**, climate ID **8403505**, year **2025**.
The three measurements are maximum, minimum and mean temperature in degrees Celsius.
The approved 2015-2024 reference data will be published in a later stage.

## Website route

1. Open [ECCC Historical Data](https://climate.weather.gc.ca/historical_data/search_historic_data_e.html).
2. Under **Search by Station Name**, enter `JOHN`, choose **contains**, and search
   for stations with data available in 2025.
3. Find **ST. JOHN'S INTL A**, province **NL**. Select the **Daily** interval,
   year **2025**, and January, then choose **Go**. Check station ID **50089**
   and climate ID **8403505**; similarly named stations are different datasets.
4. Above the daily table, choose **Download Data** and the **CSV** format.
5. Save the original file as `data/raw/st_johns_2025.csv` inside this project.
   Do not resave the file through Excel, which can alter dates or values.

The search page and [official FAQ](https://climate.weather.gc.ca/FAQ_e.html)
describe this route; the complete click sequence was not browser-tested during
preparation. The FAQ says that a daily CSV download covers one year even when
the displayed table shows one month.

If station search is confusing, this [tested direct CSV download](https://climate.weather.gc.ca/climate_data/bulk_data_e.html?format=csv&stationID=50089&Year=2025&Month=1&Day=1&timeframe=2&submit=Download+Data)
selects the required station, daily interval and year explicitly.

## Run it in VS Code

Open the project folder, select **Terminal > New Terminal**, and use the
environment setup in README.md. Then run:

```powershell
.\.venv\Scripts\python.exe download_data.py --years 2025
```

The script downloads missing files, validates them, and writes a `.source.json`
record with the URL and SHA256 fingerprint. An unchanged existing CSV is
validated and reused. A manually supplied file's original retrieval time is
recorded as unknown if no source record exists. To intentionally replace the
cached CSV with a new official download, add `--refresh`.

## Check the result

1. Expand `data/raw` in VS Code. Check for `st_johns_2025.csv` and
   `st_johns_2025.source.json`.
2. Open the CSV as text. Check the station name and climate ID above. The dates
   must run from **2025-01-01** to **2025-12-31**, with 365 dated rows plus a header.
3. In the supplied download there are **360 valid temperatures per variable**.
   A dated row is not necessarily a measured temperature. The script should say:

```text
Checked cached st_johns_2025.csv: 365 dated rows, 360 valid mean temperatures
```

4. Run the tests:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_data_processing.py -q
```

Expected result for this package: **11 passed**. The tests use small artificial
examples with known answers; the downloader separately validates the real CSV.

## What the two code files do

- `download_data.py` builds the official URL, obtains or reuses the CSV, calls
  the checks, and records its source and fingerprint.
- `data_processing.py` reads the original data, verifies the station and dates,
  keeps missing values missing, excludes flagged measurements, and prepares a
  complete calendar. It rejects duplicate dates and inverted maximum/minimum
  pairs. The raw CSV is never changed by cleaning.

Future analysis will use these checked observations to calculate daily
temperature range and compare 2025 with the approved reference period.
