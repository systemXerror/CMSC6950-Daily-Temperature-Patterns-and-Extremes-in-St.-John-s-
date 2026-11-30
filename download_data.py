"""Download annual daily-temperature files directly from ECCC.

Example: python download_data.py --years 2025
Run without --years to retrieve the 2025 study year. Existing validated
files are reused; --refresh deliberately retrieves new copies.
"""

import argparse
from datetime import datetime, timezone
import hashlib
from io import BytesIO
import json
from pathlib import Path
from urllib.request import urlopen
import pandas as pd
from data_processing import clean_year


ROOT = Path(__file__).resolve().parent


def source_url(year):
    return ("https://climate.weather.gc.ca/climate_data/bulk_data_e.html"
            f"?format=csv&stationID=50089&Year={year}&Month=1&Day=1"
            "&timeframe=2&submit=Download+Data")


def download_year(year, folder, refresh=False):
    """Validate before saving; retain URL, retrieval time and file fingerprint."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"st_johns_{year}.csv"
    metadata_path = path.with_suffix(".source.json")
    cached = path.exists() and not refresh
    content = path.read_bytes() if cached else urlopen(source_url(year), timeout=60).read()
    raw = pd.read_csv(BytesIO(content), encoding="utf-8-sig", dtype={"Climate ID": str})
    _, quality = clean_year(raw, year)
    if quality["source_rows"] != quality["expected_days"]:
        raise ValueError(f"{year}: incomplete annual response; file not saved")
    fingerprint = hashlib.sha256(content).hexdigest()
    if cached and metadata_path.exists():
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        if metadata.get("sha256") != fingerprint:
            raise ValueError(f"{path.name} differs from its recorded SHA256")
    else:
        if not cached:
            path.write_bytes(content)
        metadata = {
            "url": source_url(year), "station_id": 50089,
            "climate_id": "8403505", "sha256": fingerprint,
            "retrieved_at_utc": None if cached else datetime.now(timezone.utc).isoformat(),
            "note": "Existing local file; original retrieval time unknown" if cached else "Downloaded directly from ECCC",
        }
        metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(f"{'Checked cached' if cached else 'Downloaded'} {path.name}: "
          f"{quality['source_rows']} dated rows, {quality['tmean_valid_days']} valid mean temperatures")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--years", nargs="+", type=int, default=[2025])
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    if any(year < 2015 or year > 2025 for year in args.years):
        parser.error("This project uses years 2015 through 2025")
    for year in args.years:
        download_year(year, ROOT / "data" / "raw", args.refresh)


if __name__ == "__main__":
    main()
