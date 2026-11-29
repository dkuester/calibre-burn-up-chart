"""
Review of the forecast: did the actual TBR stay inside the band?

Qt-/Calibre-free, so it is unit-testable (tests import it flat, see
``tests/conftest.py``).

Two sources of forecasts are compared with what really followed:

* **recorded** forecasts: once a month the plugin stores the forecast of
  that day (:func:`forecast_entry`, :func:`record_forecast`) – three
  numbers (low, middle, high) for each of :data:`HORIZONS`, no book data;
* **history**: forecasts calculated afterwards from the monthly snapshots
  as they were at every month end of the last :data:`HISTORY_YEARS` years
  (:func:`history_entries`), with today's method. They are a look back,
  not a record, and a recorded forecast replaces the one of its month
  (:func:`merge_entries`).

:func:`evaluate` compares them with the TBR that followed,
:func:`summarize` gives the hit rate and the mean error, and
:func:`band_verdict` says whether the band looks too narrow or too wide.
"""

try:        # inside calibre
    from calibre_plugins.readingprogress import export_reading_status as ers
except ImportError:      # the tests import the modules flat
    import export_reading_status as ers

# Months ahead that are stored and compared
HORIZONS = (3, 6, 12)
# Years of history that are calculated afterwards
HISTORY_YEARS = 5
# Months of recorded forecasts that are kept
MAX_RECORDED = 120
# The band is meant to hold the actual TBR in this share of the cases
TARGET_SHARE = 0.8
# Judging the band needs at least this many compared forecasts ...
MIN_COMPARED = 20
# ... and a hit rate below / above these shares says it is off
NARROW_BELOW = 0.7
WIDE_ABOVE = 0.95

SOURCE_RECORDED = "recorded"
SOURCE_HISTORY = "history"

BAND_NARROW = "narrow"
BAND_WIDE = "wide"

INSIDE = "inside"
BELOW = "below"
ABOVE = "above"


def month_key(day):
    """``'2026-11'`` for a date in November 2026."""
    return "{:04d}-{:02d}".format(day.year, day.month)


def _origin(key):
    """The last day of the month ``key`` (``'2026-11'``)."""
    year, month = key.split("-")
    return ers.month_end(int(year), int(month))


def _add_months(day, count):
    year, month = divmod(day.year * 12 + day.month - 1 + count, 12)
    return ers.month_end(year, month + 1)


def _last_full_month(today):
    end = ers.month_end(today.year, today.month)
    return end if today >= end else _add_months(end, -1)


def _backlog_at(rows, day):
    older = [r for r in rows if r[0] <= day]
    return older[-1][3] if older else None


def forecast_entry(fc, source):
    """The stored form of forecast ``fc`` (:func:`forecast_backlog`):
    ``{"source", "bands": {"3": [low, middle, high], …}}``, or ``None``
    if there is no forecast."""
    if not fc["ok"]:
        return None
    return {"source": source,
            "bands": {str(h): [round(v, 1) for v in ers.forecast_at(fc, h)]
                      for h in HORIZONS}}


def record_forecast(log, fc, today):
    """A copy of ``log`` (``{"YYYY-MM": entry}``) with the forecast of
    this month, unless the month has one already or there is no
    forecast. Only the :data:`MAX_RECORDED` newest months are kept."""
    key = month_key(today)
    updated = dict(log)
    entry = forecast_entry(fc, SOURCE_RECORDED)
    if key in updated or entry is None:
        return updated
    updated[key] = entry
    for old in sorted(updated)[:-MAX_RECORDED]:
        del updated[old]
    return updated


def history_entries(rows, today, years=HISTORY_YEARS):
    """Forecasts as they would have been made at every month end of the
    last ``years`` years, from the snapshots ``rows`` up to then.

    :return: ``{"YYYY-MM": entry}`` for the months that had enough data.
    """
    if not rows:
        return {}
    last = _last_full_month(today)
    entries = {}
    origin = _add_months(last, -12 * years)
    while origin <= last:
        sub = [r for r in rows if r[0] <= origin]
        if sub:
            rates = ers.compute_rates(sub)
            if len(ers.full_months(rates)) >= ers.FORECAST_MIN_MONTHS:
                entry = forecast_entry(ers.forecast_backlog(sub, rates),
                                       SOURCE_HISTORY)
                entries[month_key(origin)] = entry
        origin = _add_months(origin, 1)
    return entries


def merge_entries(history, recorded):
    """``history`` with the recorded forecasts put over it."""
    merged = dict(history)
    merged.update(recorded)
    return merged


def evaluate(entries, rows, today):
    """Every stored band whose month has come, against the actual TBR.

    :return: list of dicts, newest forecast first and by horizon, with
        ``key`` (month of the forecast), ``horizon``, ``target`` (the
        month end it was for), ``low``, ``mid``, ``high``, ``actual``,
        ``error`` (``mid - actual``), ``verdict`` (:data:`INSIDE`,
        :data:`BELOW` or :data:`ABOVE`: where the actual TBR was) and
        ``source``.
    """
    last = _last_full_month(today)
    results = []
    for key in sorted(entries, reverse=True):
        entry = entries[key]
        for horizon in HORIZONS:
            target = _add_months(_origin(key), horizon)
            actual = _backlog_at(rows, target) if target <= last else None
            if actual is None:
                continue
            low, mid, high = entry["bands"][str(horizon)]
            results.append({
                "key": key, "horizon": horizon, "target": target,
                "low": low, "mid": mid, "high": high, "actual": actual,
                "error": mid - actual,
                "verdict": (BELOW if actual < low
                            else ABOVE if actual > high else INSIDE),
                "source": entry["source"]})
    return results


def summarize(results):
    """Hit rate and mean error of the :func:`evaluate` results.

    :return: dict with ``total`` and ``inside`` (all horizons),
        ``share`` (``None`` without results), ``recorded`` (results from
        recorded forecasts), and per horizon ``by_horizon`` (``{h:
        (inside, total)}``) and ``error`` (``{h: mean absolute error in
        books or None}``).
    """
    inside = sum(r["verdict"] == INSIDE for r in results)
    by_horizon = {}
    error = {}
    for h in HORIZONS:
        part = [r for r in results if r["horizon"] == h]
        by_horizon[h] = (sum(r["verdict"] == INSIDE for r in part),
                         len(part))
        error[h] = (sum(abs(r["error"]) for r in part) / len(part)
                    if part else None)
    return {"total": len(results), "inside": inside,
            "share": inside / len(results) if results else None,
            "recorded": sum(r["source"] == SOURCE_RECORDED
                            for r in results),
            "by_horizon": by_horizon, "error": error}


def band_verdict(summary):
    """:data:`BAND_NARROW` or :data:`BAND_WIDE` if the compared
    forecasts say so, else ``None`` (also with too few of them)."""
    if summary["total"] < MIN_COMPARED:
        return None
    if summary["share"] < NARROW_BELOW:
        return BAND_NARROW
    if summary["share"] > WIDE_ABOVE:
        return BAND_WIDE
    return None


def review(rows, recorded, today):
    """Everything the dialog shows: ``(results, summary, verdict)`` for
    the history and the recorded forecasts (``recorded`` is the stored
    log) against the snapshots ``rows``."""
    entries = merge_entries(history_entries(rows, today), recorded)
    results = evaluate(entries, rows, today)
    summary = summarize(results)
    return results, summary, band_verdict(summary)
