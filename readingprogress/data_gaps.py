"""
Months that skew the forecast: far more books added than usual (a bulk
purchase or import), or many read books without a read date.

The forecast takes the typical month of the last
:data:`export_reading_status.FORECAST_MAX_MONTHS` full months. Such a
month moves the rates although it says little about the usual pace, so
the data quality check names it. Only months inside that window count –
older ones no longer touch the forecast. A strong reading month is not
listed (it is real), nor a month with few additions or reads. Nothing
here changes book data or the forecast; the user checks the books.

Qt-/Calibre-free, so it is unit-testable (tests import it flat, see
``tests/conftest.py``).
"""

import statistics

try:        # inside calibre
    from calibre_plugins.readingprogress import export_reading_status as ers
except ImportError:      # the tests import the modules flat
    import export_reading_status as ers

# Kinds of ``gap_months()``
GAP_ADDED = "added"
GAP_NO_READ_DATE = "no_read_date"

# A month has many read books without a read date at this number ...
MIN_MISSING = 10
# ... and at this share of the month's read books (they all count in
# the month they were added, which shifts the reading rate)
MISSING_SHARE = 0.5


def _window(rates):
    """``(date, added, read)`` of the full months the forecast uses."""
    months = [(day, added, read) for i, (day, added, read, *_)
              in enumerate(rates)
              if i and day >= ers.month_end(day.year, day.month)]
    return months[-ers.FORECAST_MAX_MONTHS:]


def added_by_month(db_api):
    """``{(year, month): [book ids]}`` by date added."""
    ids = db_api.all_book_ids()
    added_map = db_api.all_field_for("timestamp", ids)
    by_month = {}
    for book_id in ids:
        day = ers.to_date(added_map.get(book_id))
        if day is not None:
            by_month.setdefault((day.year, day.month), []).append(book_id)
    return by_month


def gap_months(rates, problems=(), import_days=(), by_month=None):
    """Months in the forecast window that skew the rates.

    ``rates`` is the list from :func:`export_reading_status.compute_rates`,
    ``problems`` the list of ``find_date_problems()`` (read books without
    a read date), ``import_days`` that of ``find_import_days()`` and
    ``by_month`` that of :func:`added_by_month` (book ids of an
    "added" month; without it they are empty).

    :return: list of dicts sorted by month, then kind: ``month`` (date
        of ``rates``), ``kind`` (:data:`GAP_ADDED`: a month that
        :func:`export_reading_status.outlier_months` finds, or
        :data:`GAP_NO_READ_DATE`), ``added``, ``read``, ``usual`` (median
        of the books added per month in the window), ``excess`` (added
        above that, ``None`` for the other kind), ``missing`` (read
        books without a read date, ``None`` for the other kind),
        ``import_days`` (days of the month that look like a bulk import)
        and ``book_ids``.
    """
    months = _window(rates)
    if not months:
        return []
    usual = statistics.median(added for _, added, _ in months)
    outliers = ers.outlier_months(rates)["added"]
    missing = {}
    for p in problems:
        if p["problem"] == ers.MISSING_LAST_READ:
            missing.setdefault((p["added"].year, p["added"].month),
                               []).append(p["book_id"])
    by_month = by_month or {}

    gaps = []
    for day, added, read in months:
        key = (day.year, day.month)
        found = {
            "month": day, "added": added, "read": read, "usual": usual,
            "import_days": sum(1 for d in import_days
                               if (d["added"].year, d["added"].month) == key),
        }
        if day in outliers:
            gaps.append(dict(found, kind=GAP_ADDED, excess=added - usual,
                             missing=None,
                             book_ids=list(by_month.get(key, []))))
        lacking = missing.get(key, [])
        if len(lacking) >= MIN_MISSING and len(lacking) >= MISSING_SHARE * read:
            gaps.append(dict(found, kind=GAP_NO_READ_DATE, excess=None,
                             missing=len(lacking), book_ids=list(lacking)))
    return gaps


def gap_month_count(gaps):
    """Number of different months in ``gaps``."""
    return len({g["month"] for g in gaps})


def forecast_effect(rates, gaps):
    """What the forecast would be without the excess of the "added"
    months of ``gaps``: ``{"slope", "slope_without"}``, the TBR change
    per month (typical added − typical read) as it is and without them;
    ``None`` without such a month."""
    exclude = {(g["month"].year, g["month"].month): g["excess"]
               for g in gaps if g["kind"] == GAP_ADDED}
    if not exclude:
        return None
    result = {}
    for key, rule in (("slope", None), ("slope_without", exclude)):
        fc = ers.robust_rates(rates, rule)
        result[key] = fc["added"] - fc["read"]
    return result


def gap_csv_rows(gaps, date_format, labels):
    """Rows for a CSV export of :func:`gap_months`; ``labels`` maps the
    kinds to (translated) text."""
    return [[g["month"].strftime(date_format), labels[g["kind"]],
             g["added"], g["read"], round(g["usual"], 1),
             "" if g["missing"] is None else g["missing"],
             g["import_days"], " ".join(str(i) for i in g["book_ids"])]
            for g in gaps]
