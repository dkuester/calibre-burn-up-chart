#!/usr/bin/env python3
"""Back-tests the forecast against the history of a library.

A development tool, not part of the plugin (the release zip holds only
``readingprogress/``). It answers two questions with a library's own data:

* Which way of estimating the monthly TBR change predicts best, 3, 6 and
  12 months ahead? The plugin uses a trimmed mean of up to 24 months.
* Does the forecast band hold the actual TBR in 80 % of the cases, and if
  not, what factor would? ``BAND_CALIBRATION`` in
  ``export_reading_status.py`` comes from this kind of run.

Every month end of the last years is treated as "today": the forecast is
made from the data up to then and compared with the TBR that really
followed. Needs only the monthly snapshots, as CSV with the columns
``date,total,read,backlog`` – the file the standalone export writes::

    calibre-debug -e readingprogress/export_reading_status.py
    python3 tools/backtest_forecast.py /tmp/readingprogress_log.csv

The snapshots hold counts only, no book data. Neighbouring forecasts
overlap, so the number of independent forecasts is smaller than the
printed ``n``; differences of a few books between methods are noise.
"""

import argparse
import csv
import statistics
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent
                       / "readingprogress"))

import export_reading_status as ers  # noqa: E402

HORIZONS = (3, 6, 12)
# Fewest full months of history a forecast needs to be made at all
MIN_MONTHS = ers.FORECAST_MIN_MONTHS
BAND_COVERAGE = 0.8


def _wins_mean(values, share):
    """Mean with the ``share`` highest and lowest values capped (not
    dropped) at their neighbours."""
    n = len(values)
    if n < 3:
        return sum(values) / n
    cut = max(1, int(n * share))
    ordered = sorted(values)
    capped = ([ordered[cut]] * cut + ordered[cut:n - cut]
              + [ordered[n - cut - 1]] * cut)
    return sum(capped) / n


def _weighted_mean(values, half_life):
    """Mean with exponentially falling weights, the newest value last."""
    n = len(values)
    weights = [0.5 ** ((n - 1 - i) / half_life) for i in range(n)]
    return sum(v * w for v, w in zip(values, weights)) / sum(weights)


def _slope(added_fn, read_fn=None):
    """A method from a function turning a list of monthly counts into a
    typical monthly count: ``months`` of ``(added, read)`` give
    ``added - read`` in typical books."""
    read_fn = read_fn or added_fn

    def slope(months):
        return (added_fn([a for a, _ in months])
                - read_fn([r for _, r in months]))
    return slope


def _last(n, fn):
    return lambda values: fn(values[-n:])


# name -> books per month the TBR changes by, from the ``(added, read)`` of
# the full months up to "today" (oldest first)
METHODS = {
    "no change": lambda months: 0.0,
    "current: trimmed mean, 24 months": _slope(
        _last(24, ers.trimmed_mean)),
    "trimmed mean, 12 months": _slope(_last(12, ers.trimmed_mean)),
    "capped (winsorized) mean 10 %, 24 months": _slope(
        _last(24, lambda v: _wins_mean(v, 0.1))),
    "mean, 12 months": _slope(_last(12, statistics.mean)),
    "mean, 6 months": _slope(_last(6, statistics.mean)),
    "median, 12 months": _slope(_last(12, statistics.median)),
    "weighted, half-life 6 months": _slope(
        _last(24, lambda v: _weighted_mean(v, 6))),
}
CURRENT = "current: trimmed mean, 24 months"


def load_snapshots(path):
    """``[(date, total, read, backlog), …]`` from the CSV of the
    standalone export, oldest first."""
    with open(path, newline="", encoding="utf-8") as f:
        rows = [(date.fromisoformat(r["date"]), int(r["total"]),
                 int(r["read"]), int(r["backlog"]))
                for r in csv.DictReader(f)]
    rows.sort()
    return rows


def _add_months(day, count):
    year, month = divmod(day.year * 12 + day.month - 1 + count, 12)
    return ers.month_end(year, month + 1)


def _backlog_at(rows, day):
    older = [r for r in rows if r[0] <= day]
    return older[-1][3] if older else None


def _quantile(values, p):
    ordered = sorted(values)
    pos = (len(ordered) - 1) * p
    low = int(pos)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (pos - low)


def _last_full_month(today):
    end = ers.month_end(today.year, today.month)
    return end if today >= end else _add_months(end, -1)


def backtest(rows, years=5, today=None):
    """Forecasts from every month end of the last ``years`` years against
    what followed.

    :return: dict with ``forecasts`` (origins with a forecast),
        ``methods`` (``{name: {horizon: {n, mae, bias}}}``), ``halves``
        (``{name: (mae, mae)}`` for the first and second half of the
        origins at the longest horizon), ``coverage`` (``{horizon:
        (inside, total)}`` of the forecast band), ``k`` (the pooled factor
        that would make the band hold ``BAND_COVERAGE``, in units of the
        raw band, or ``None``) and ``k_halves``.
    """
    if today is None:
        today = rows[-1][0]
    last_full = _last_full_month(today)
    first = _add_months(last_full, -12 * years)
    origins = []
    day = first
    while day <= last_full:
        origins.append(day)
        day = _add_months(day, 1)

    errors = {name: {h: [] for h in HORIZONS} for name in METHODS}
    inside = {h: [] for h in HORIZONS}
    ratios = {h: [] for h in HORIZONS}
    forecasts = 0
    for index, origin in enumerate(origins):
        sub = [r for r in rows if r[0] <= origin]
        if not sub:
            continue
        rates = ers.compute_rates(sub)
        months = ers.full_months(rates)
        if len(months) < MIN_MONTHS:
            continue
        forecasts += 1
        start = sub[-1][3]
        fc = ers.forecast_backlog(sub, rates)
        for h in HORIZONS:
            target = _add_months(origin, h)
            if target > last_full:
                continue
            actual = _backlog_at(rows, target)
            for name, method in METHODS.items():
                errors[name][h].append(
                    (index, start + method(months) * h - actual))
            if fc["ok"]:
                low, mid, high = ers.forecast_at(fc, h)
                half = (high - low) / 2 / ers.BAND_CALIBRATION
                inside[h].append(low <= actual <= high)
                ratios[h].append((index, abs(actual - mid) / half
                                  if half else 0.0))

    methods = {name: {h: _summary(errors[name][h]) for h in HORIZONS}
               for name in METHODS}
    longest = HORIZONS[-1]
    halves = {}
    for name in METHODS:
        e = errors[name][longest]
        mid_index = len(e) // 2
        halves[name] = (_mae(e[:mid_index]), _mae(e[mid_index:]))
    pooled = [z for h in HORIZONS for _, z in ratios[h]]
    split = len(origins) // 2
    early = [z for h in HORIZONS for i, z in ratios[h] if i < split]
    late = [z for h in HORIZONS for i, z in ratios[h] if i >= split]
    return {
        "forecasts": forecasts,
        "methods": methods,
        "halves": halves,
        "coverage": {h: (sum(inside[h]), len(inside[h])) for h in HORIZONS},
        "k": _quantile(pooled, BAND_COVERAGE) if pooled else None,
        "k_halves": (_quantile(early, BAND_COVERAGE) if early else None,
                     _quantile(late, BAND_COVERAGE) if late else None),
    }


def _mae(pairs):
    return (statistics.mean(abs(e) for _, e in pairs) if pairs else None)


def _summary(pairs):
    if not pairs:
        return {"n": 0, "mae": None, "bias": None}
    errors = [e for _, e in pairs]
    return {"n": len(errors), "mae": statistics.mean(abs(e) for e in errors),
            "bias": statistics.mean(errors)}


def _fmt(value, spec):
    return "-" if value is None else format(value, spec)


def format_report(result):
    """The result of :func:`backtest` as text."""
    lines = ["Forecast back-test: %d forecasts" % result["forecasts"], ""]
    for h in HORIZONS:
        n = result["methods"][CURRENT][h]["n"]
        lines.append("--- %d months ahead (n = %d), mean error in books"
                     % (h, n))
        ranked = sorted(
            METHODS, key=lambda m: (result["methods"][m][h]["mae"] is None,
                                    result["methods"][m][h]["mae"] or 0))
        for name in ranked:
            s = result["methods"][name][h]
            lines.append("%-44s error %7s   bias %7s"
                         % (name, _fmt(s["mae"], ".1f"),
                            _fmt(s["bias"], "+.1f")))
        lines.append("")
    lines.append("First / second half of the period, %d months ahead:"
                 % HORIZONS[-1])
    for name in METHODS:
        first, second = result["halves"][name]
        lines.append("%-44s %7s / %7s"
                     % (name, _fmt(first, ".1f"), _fmt(second, ".1f")))
    lines.append("")
    lines.append("Forecast band (target: %d %% of the actual TBR inside)"
                 % round(100 * BAND_COVERAGE))
    for h in HORIZONS:
        inside, total = result["coverage"][h]
        share = "-" if not total else "%.0f %%" % (100 * inside / total)
        lines.append("  %2d months ahead: %s (%d of %d)"
                     % (h, share, inside, total))
    k = result["k"]
    early, late = result["k_halves"]
    lines.append("BAND_CALIBRATION is %s; these data suggest %s "
                 "(first half %s, second half %s)."
                 % (ers.BAND_CALIBRATION, _fmt(k, ".2f"),
                    _fmt(early, ".2f"), _fmt(late, ".2f")))
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Back-test the TBR forecast against a library's "
                    "monthly snapshots.")
    parser.add_argument("csv", help="snapshots: date,total,read,backlog")
    parser.add_argument("--years", type=int, default=5,
                        help="how many years to go back (default: 5)")
    args = parser.parse_args(argv)
    rows = load_snapshots(args.csv)
    if not rows:
        parser.error("%s holds no snapshots" % args.csv)
    print(format_report(backtest(rows, args.years)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
