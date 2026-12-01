"""Check the whole runner with the versioned original data, without network use."""

import json
from pathlib import Path
import shutil
import pandas as pd
import pytest
import run_analysis


PROJECT = Path(__file__).resolve().parents[1]


def prepare_copy(tmp_path, monkeypatch):
    """Write test outputs in pytest's temporary folder, keeping project files safe."""
    shutil.copytree(PROJECT / "data" / "raw", tmp_path / "data" / "raw")
    monkeypatch.setattr(run_analysis, "ROOT", tmp_path)


def test_runner_outputs_and_reproducibility(tmp_path, monkeypatch):
    prepare_copy(tmp_path, monkeypatch)
    run_analysis.main()

    expected_rows = {
        "daily_clean": 4018, "quality_by_year": 11, "monthly_summary": 528,
        "baseline_thresholds": 36, "extremes_2025": 365,
        "monthly_extremes": 24, "sensitivity": 6,
        "annual_summary": 11, "trend": 1,
    }
    tables = tmp_path / "outputs" / "tables"
    assert {file.stem for file in tables.glob("*.csv")} == set(expected_rows)
    for name, expected in expected_rows.items():
        assert len(pd.read_csv(tables / f"{name}.csv")) == expected

    results = json.loads((tmp_path / "outputs" / "results.json").read_text())
    # Independently checked values for the original data committed on Days 01/02.
    assert results["target_mean_dtr"] == pytest.approx(8.55)
    assert results["warm_extremes_95"]["extreme_days"] == 32
    assert results["cold_extremes_05"]["extreme_days"] == 12
    assert results["warm_extremes_95"]["valid_days"] == 360
    assert results["cold_extremes_05"]["valid_days"] == 360
    monthly = pd.read_csv(tables / "monthly_extremes.csv")
    assert monthly.loc[monthly["kind"].eq("warm"), "extreme_days"].sum() == 32
    assert monthly.loc[monthly["kind"].eq("cold"), "extreme_days"].sum() == 12

    # Identical inputs must reproduce identical output files.
    before = {file.relative_to(tmp_path): file.read_bytes()
              for file in (tmp_path / "outputs").rglob("*") if file.is_file()}
    run_analysis.main()
    for relative_path, contents in before.items():
        assert (tmp_path / relative_path).read_bytes() == contents


def test_runner_stops_if_study_year_has_no_valid_temperatures(tmp_path, monkeypatch):
    prepare_copy(tmp_path, monkeypatch)
    path = tmp_path / "data" / "raw" / "st_johns_2025.csv"
    raw = pd.read_csv(path, encoding="utf-8-sig")
    for prefix in ["Max Temp (", "Min Temp (", "Mean Temp ("]:
        column = next(name for name in raw.columns if name.startswith(prefix))
        raw[column] = float("nan")
    raw.to_csv(path, index=False)
    with pytest.raises(ValueError, match="no eligible monthly means"):
        run_analysis.main()
    assert not (tmp_path / "outputs" / "results.json").exists()


def test_unavailable_reference_is_saved_as_null_not_nan(tmp_path, monkeypatch):
    prepare_copy(tmp_path, monkeypatch)
    for year in range(2015, 2025):
        path = tmp_path / "data" / "raw" / f"st_johns_{year}.csv"
        raw = pd.read_csv(path, encoding="utf-8-sig")
        for prefix in ["Max Temp (", "Min Temp (", "Mean Temp ("]:
            column = next(name for name in raw.columns if name.startswith(prefix))
            raw[column] = float("nan")
        raw.to_csv(path, index=False)
    run_analysis.main()
    text = (tmp_path / "outputs" / "results.json").read_text()
    assert "NaN" not in text
    results = json.loads(text)
    assert results["warm_extremes_95"]["valid_days"] == 0
    assert results["warm_extremes_95"]["fraction"] is None
    assert results["cold_extremes_05"]["fraction"] is None
    assert results["annual_trend"]["status"] == "unavailable"
