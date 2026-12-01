# Methods and choices

## Question and scope

How do daily air temperatures and daily temperature range vary during 2025 at
St. John's International Airport, and how does the chosen percentile cutoff
change the number of unusually warm and cold days?

Use original Environment and Climate Change Canada (ECCC) daily observations
for station 50089, ST. JOHN'S INTL A, climate identifier 8403505. The study year
is 2025. The reference period is 2015-2024 at that same station. Maximum,
minimum and reported mean temperature are separate measured variables, in
degrees Celsius. This ten-year reference is not a standard climate normal.

## Data checks before calculating results

Retain the raw download unchanged. Check the station name and identifier,
expected year, unique dates, complete daily calendar including leap days,
numeric temperature fields, and whether maximum is at least minimum.
An HTML error response must not be accepted as a CSV. Keep source URLs and
file hashes so another reader can identify the exact downloads.

Missing values are unknown observations. Do not replace them with zero or
interpolate them before counting extremes. Preserve quality flags in the raw
data. The analysis uses only temperatures whose quality flag is blank and
reports exclusions due to flags. An inconsistent maximum/minimum pair stops
processing with an error so it can be investigated, rather than being silently
included or discarded.
Monthly summaries require at least 90% valid days for the relevant variable;
the denominator is the number of calendar days in that month. A missing mean
temperature does not automatically invalidate an otherwise valid maximum.

## Main derived function

Daily temperature range (DTR) = daily maximum - daily minimum.

For example, a maximum of 8 C and a minimum of 3 C give a DTR of 5 C. A
maximum of -2 C and a minimum of -7 C also give 5 C. DTR is missing if either
temperature is missing. A maximum below the minimum is an invalid pair,
not a negative daily range to include in an average.

Monthly DTR means describe the typical daily difference between maximum
and minimum. Standard-deviation error bars show variation among days; they
are not confidence intervals for the monthly mean.

## Defining extremes fairly across seasons

Build thresholds from 2015-2024 only. Group reference observations by calendar
month: compare January 2025 with January reference observations, not with the
whole year's temperature distribution. The study year must not leak into
the reference thresholds.

The primary definition is:

- Warm day: maximum temperature strictly greater than the reference month's
  95th percentile of maximum temperatures.
- Cold day: minimum temperature strictly less than the reference month's
  5th percentile of minimum temperatures.

A value exactly equal to the threshold is not counted as extreme. Percentiles
use linear interpolation. For each variable and calendar month, first retain
baseline year-months with at least 90% valid days. A threshold requires at least
eight such years and at least 90% pooled coverage across those retained months.
The code records sample sizes, eligible-year counts and actual year lists.
Months without enough reference observations do not acquire a guessed threshold.

For each comparison, report both the extreme count and the number of valid
days for which a threshold was available. Divide the count by that valid-day
denominator, not automatically by 365 or the month's length. Warm and cold
comparisons may have different denominators.

Repeat the analysis at 90th/10th and 97.5th/2.5th percentile pairs. This is a
sensitivity analysis: stricter thresholds should not increase the number
of qualifying events when the underlying valid-day set stays the same.

## Seasonal and annual patterns

The daily series and monthly summaries describe seasonal changes. A trailing
seven-day mean requires seven valid consecutive calendar days. Reindexing to
the daily calendar prevents a missing date from silently turning a seven-row
window into a longer time interval.

Annual summaries require all twelve months to meet the 90% coverage rule for
mean temperature. Each eligible monthly mean is weighted by that month's
number of calendar days; the result estimates a full-calendar-year mean from
the observed monthly means, rather than weighting months equally. Valid-day
counts and eligible-month counts are retained.

An exploratory ordinary least-squares straight-line fit across eligible annual
means examines the direction and size of change over 2015-2025. Its unadjusted
95% t confidence interval assumes independent, approximately normal residuals
with constant variance. The short record, one station, missing observations,
potential serial dependence and possible station/instrument changes limit
interpretation. A fitted slope does not establish a regional long-term climate
trend or its cause.

## Reproducibility and testing

Keep analysis calculations separate from figure styling. Unit tests check
known arithmetic examples, missing values, invalid pairs, threshold equality,
denominators, reference-period separation and coverage handling. Figure
scripts are regenerated and inspected visually. Every reported figure is
created by a Python script rather than a notebook.

The report must describe the actual implemented coverage rules and use the
generated tables as its numerical source. If a calculation or coverage rule
changes, rerun the analysis, regenerate the affected figures, and revise the
report together.

## Source

Environment and Climate Change Canada. Historical Climate Data, daily
observations, station 50089 (climate identifier 8403505).
https://climate.weather.gc.ca/historical_data/search_historic_data_e.html
Exact requests and file identities are stored alongside the raw files.
