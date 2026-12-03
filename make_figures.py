"""Create the seven report figures from saved analysis tables.

Run python run_analysis.py first, then python make_figures.py. No statistical
calculations are hidden in a notebook. Each plot has a numbered filename.
"""

from pathlib import Path
import calendar
import json
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import PercentFormatter


ROOT = Path(__file__).resolve().parent
TABLES = ROOT / "outputs" / "tables"
FIGURES = ROOT / "outputs" / "figures"
BLUE = "#245f8c"
RED = "#b84a32"
MONTHS = [calendar.month_abbr[month] for month in range(1, 13)]


def finish(fig, name):
    """Use the same output resolution and close completed figures."""
    fig.savefig(FIGURES / name, dpi=220)
    plt.close(fig)
    print(f"Saved {name}")


def month_axis(ax):
    ax.set_xticks(range(1, 13), MONTHS)
    ax.set_xlabel("Calendar month")


def date_axis(ax):
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.set_xlim(pd.Timestamp("2025-01-01"), pd.Timestamp("2025-12-31"))
    ax.set_xlabel("Month in 2025")


def main():
    FIGURES.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.size": 12, "axes.titlesize": 14,
                         "axes.titlepad": 12, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.grid": True,
                         "grid.alpha": 0.18, "legend.frameon": False,
                         "axes.axisbelow": True})
    daily = pd.read_csv(TABLES / "daily_clean.csv", parse_dates=["date"])
    target = daily[daily["year"].eq(2025)]
    monthly = pd.read_csv(TABLES / "monthly_summary.csv")
    extremes = pd.read_csv(TABLES / "extremes_2025.csv", parse_dates=["date"])
    monthly_extremes = pd.read_csv(TABLES / "monthly_extremes.csv")
    sensitivity = pd.read_csv(TABLES / "sensitivity.csv")
    annual = pd.read_csv(TABLES / "annual_summary.csv")
    results = json.loads((ROOT / "outputs" / "results.json").read_text())

    # 1. A time-series line and shaded daily minimum-to-maximum band.
    fig, ax = plt.subplots(figsize=(9, 4.5), layout="constrained")
    ax.fill_between(target["date"], target["tmin"], target["tmax"],
                    color="#c2ddeb", label="Daily minimum to maximum")
    ax.plot(target["date"], target["tmean"], color=BLUE, lw=0.65, alpha=0.65, label="Daily mean")
    ax.plot(target["date"], target["tmean"].rolling(7, min_periods=7).mean(),
            color=RED, lw=1.8, label="Trailing 7-day mean (complete windows)")
    ax.axhline(0, color="gray", linestyle="--", lw=0.7)
    ax.set(title="Daily temperatures at St. John's airport, 2025", ylabel="Temperature (°C)")
    date_axis(ax)
    ax.legend(loc="upper left", fontsize=10)
    finish(fig, "01_daily_temperatures.png")

    # 2. Boxplots display seasonal changes without claiming a long-term trend.
    fig, ax = plt.subplots(figsize=(9, 4.5), layout="constrained")
    groups = [target.loc[target["month"].eq(month), "tmean"].dropna() for month in range(1, 13)]
    boxes = ax.boxplot(groups, patch_artist=True, widths=0.6)
    for box in boxes["boxes"]:
        box.set_facecolor("#c2ddeb")
    for median in boxes["medians"]:
        median.set_color(RED)
    month_axis(ax)
    ax.set(title="Monthly distributions of daily mean temperature, 2025", ylabel="Daily mean temperature (°C)")
    ax.set_ylim(-16, 28)
    ax.text(0.01, 0.98, "Box: middle 50%; line: median; whiskers: within 1.5 × IQR",
            transform=ax.transAxes, va="top", fontsize=10)
    finish(fig, "02_monthly_distributions.png")

    # 3. Our tested derived function, DTR, with descriptive spread, not a CI.
    fig, ax = plt.subplots(figsize=(9, 4.5), layout="constrained")
    dtr = monthly[monthly["year"].eq(2025) & monthly["variable"].eq("dtr")]
    ax.errorbar(dtr["month"], dtr["mean"], yerr=dtr["std"], fmt="o-",
                color=BLUE, capsize=4, label="Monthly mean ± one sample SD")
    month_axis(ax)
    ax.set(title="Daily temperature range by month, 2025", ylabel="Maximum minus minimum (°C)")
    ax.set_ylim(bottom=0)
    ax.legend(fontsize=11)
    finish(fig, "03_daily_temperature_range.png")

    # 4. Scatter around reference thresholds makes unusual dates visible.
    fig, axes = plt.subplots(2, 1, figsize=(9, 5.5), sharex=True, layout="constrained")
    for ax, variable, threshold, label, color in [
        (axes[0], "tmax", "warm_threshold", "Maximum minus monthly 95th percentile", RED),
        (axes[1], "tmin", "cold_threshold", "Minimum minus monthly 5th percentile", BLUE),
    ]:
        departure = extremes[variable] - extremes[threshold]
        # Light dots show all valid days; filled dots mark strict exceedances.
        is_extreme = departure > 0 if variable == "tmax" else departure < 0
        ax.scatter(extremes["date"], departure, s=12, color="#929ba3", alpha=0.55)
        ax.scatter(extremes.loc[is_extreme, "date"], departure[is_extreme],
                   s=22, color=color, label="Warm extreme" if variable == "tmax" else "Cold extreme")
        ax.axhline(0, color="black", lw=1)
        ax.set(ylabel="Departure (°C)", title=label)
        ax.legend(loc="upper right", fontsize=10)
    date_axis(axes[1])
    fig.suptitle("2025 departures from 2015–2024 calendar-month thresholds", fontsize=13)
    finish(fig, "04_threshold_departures.png")

    # 5. Fractions use valid classified days, not all calendar days.
    fig, ax = plt.subplots(figsize=(9, 4.5), layout="constrained")
    for label, shift, color in [("warm", -0.19, RED), ("cold", 0.19, BLUE)]:
        rows = monthly_extremes[monthly_extremes["kind"].eq(label)]
        bars = ax.bar(rows["month"] + shift, rows["fraction"], width=0.37,
                      color=color, label=f"{label.capitalize()} days")
        for bar, count, n in zip(bars, rows["extreme_days"], rows["valid_days"]):
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.008,
                    f"{count}/{n}", ha="center", va="bottom", fontsize=9, rotation=90)
    month_axis(ax)
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.set(title="Warm and cold extremes by month, 2025 (95th/5th)", ylabel="Extreme-day fraction")
    ax.set_ylim(0, max(0.2, monthly_extremes["fraction"].max() + 0.12))
    ax.text(0.01, 0.98, "Bar labels: extreme days / valid days", transform=ax.transAxes, va="top", fontsize=10)
    ax.legend(loc="upper right", fontsize=10)
    finish(fig, "05_monthly_extremes.png")

    # 6. The same baseline and target year are used for every threshold pair.
    fig, ax = plt.subplots(figsize=(9, 4.5))
    # Leave explicit margins for the long paired-percentile tick labels.
    fig.subplots_adjust(left=0.13, right=0.96, bottom=0.20, top=0.86)
    for label, color in [("warm", RED), ("cold", BLUE)]:
        rows = sensitivity[sensitivity["kind"].eq(label)]
        ax.plot(rows["upper_quantile"] * 100, rows["fraction"], "o-", color=color,
                label=f"{label.capitalize()} days")
        for _, row in rows.iterrows():
            ax.annotate(f"{int(row['extreme_days'])}/{int(row['valid_days'])}",
                        (row["upper_quantile"] * 100, row["fraction"]),
                        xytext=(0, 9), textcoords="offset points", ha="center", fontsize=11)
    ax.set_xticks([90, 95, 97.5], ["90th / 10th", "95th / 5th", "97.5th / 2.5th"])
    ax.set(xlabel="Warm upper / cold lower reference percentiles", ylabel="Extreme-day fraction",
           title="Sensitivity of 2025 extreme counts to threshold definition")
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.set_ylim(0, sensitivity["fraction"].max() + 0.04)
    ax.set_xlim(89, 98.5)
    ax.legend(fontsize=11)
    finish(fig, "06_threshold_sensitivity.png")

    # 7. Fit annual summaries, never a straight line through seasonal daily data.
    fig, ax = plt.subplots(figsize=(9, 4.5), layout="constrained")
    eligible = annual[annual["eligible"]]
    ax.plot(eligible["year"], eligible["mean_temperature"], "o-", color=BLUE,
            label="Eligible annual mean")
    trend = results["annual_trend"]
    if "slope_c_per_year" in trend:
        x = eligible["year"]
        ax.plot(x, trend["intercept"] + trend["slope_c_per_year"] * x,
                "--", color=RED, label="Exploratory ordinary least-squares fit")
        ax.text(0.02, 0.98,
                f"Slope: {trend['slope_c_per_year']:.3f} °C/year\n"
                f"Unadjusted 95% CI: [{trend['slope_ci_low']:.3f}, {trend['slope_ci_high']:.3f}]\n"
                f"Eligible years: {trend['n_years']}; short record, no climate attribution",
                transform=ax.transAxes, va="top", fontsize=10)
    else:
        ax.text(0.02, 0.98, trend["reason"], transform=ax.transAxes, va="top", fontsize=9)
    ax.set(title="Annual mean temperature at St. John's airport, 2015–2025",
           xlabel="Year", ylabel="Annual mean temperature (°C)")
    ax.set_xticks(range(2015, 2026), [str(year) for year in range(2015, 2026)], rotation=45)
    ax.margins(y=0.28)
    ax.legend(loc="lower right", fontsize=10)
    finish(fig, "07_annual_trend.png")


if __name__ == "__main__":
    main()
