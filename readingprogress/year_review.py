"""
Year in review: the figures of one calendar year.

Qt-/Calibre-free: the caller reads the library and passes the figures of
``export_reading_status`` (``reads_by_year``, ``export_snapshots`` rows,
``book_pages``, ``read_outliers_by_year``), so the module stays
unit-testable. Nothing here is new data: it only cuts the existing
figures down to one year. Tests import it flat (see ``tests/conftest.py``).
"""

from datetime import date

try:  # inside Calibre the plugin is a package; the tests import it flat
    from calibre_plugins.readingprogress.status_summary import (
        _backlog_at,
        _months_back,
        _value_at,
        net_months,
    )
except ImportError:
    from status_summary import _backlog_at, _months_back, _value_at, net_months

# Shortest run of falling months that counts as a series
MIN_STREAK = 2


def _month_end(year, month):
    return _months_back(date(year, month, 1), 0)


def _is_complete(year, today):
    return today >= date(year, 12, 31)


def _through_month(year, today):
    """Last month of ``year`` that is over (or ends today), 12 for a
    finished year; 0 if none of the year is over yet."""
    if _is_complete(year, today):
        return 12
    if today.year != year:
        return 0
    if today == _month_end(today.year, today.month):
        return today.month
    return today.month - 1


def _read_through(rows, year, month):
    """Books read from January to the end of ``month`` of ``year`` (from
    the cumulative counts of ``rows``), or ``None`` without a snapshot
    from before the year to compare with."""
    if month < 1:
        return None
    start = _value_at(rows, date(year - 1, 12, 31), 2)
    end = _value_at(rows, _month_end(year, month), 2)
    return None if start is None or end is None else end - start


def _pages(ids, pages, median):
    """Pages of the books ``ids``: ``{"total", "books", "known"}``; books
    without a page count are estimated with ``median``. ``None`` if no
    book has a page count."""
    known = [pages[b] for b in ids if b in pages]
    if not known:
        return None
    total = sum(known) + (len(ids) - len(known)) * (median or 0)
    return {"total": total, "books": len(ids), "known": len(known)}


def _record_month(rows, year, last_month, outliers):
    """``(month, books read, is an outlier month)`` of the month with the
    most books read in the year (the earliest on a tie), or ``None``."""
    found = None
    flagged = {m for m, _count in outliers.get(year, ())}
    for month in range(1, last_month + 1):
        start = _value_at(rows, _month_end(year, month - 1)
                          if month > 1 else date(year - 1, 12, 31), 2)
        end = _value_at(rows, _month_end(year, month), 2)
        if start is None or end is None or end - start <= 0:
            continue
        if found is None or end - start > found[1]:
            found = (month, end - start, month in flagged)
    return found


def _streak(rows, year):
    """``(months, first month, last month)`` of the longest run of
    months in the year in which the TBR fell, or ``None`` below
    :data:`MIN_STREAK` months."""
    best = None
    run = []
    for day, net in net_months(rows) + [(None, 0)]:
        if day is not None and day.year == year and net < 0:
            run.append(day.month)
            continue
        if len(run) >= MIN_STREAK and (best is None or len(run) > best[0]):
            best = (len(run), run[0], run[-1])
        run = []
    return best


def review(rows, years, pages, median, titles, outliers, year, today,
           read_rows=None, loans=None):
    """All figures of the review of ``year``.

    ``rows`` are the snapshots of ``export_snapshots()``, ``years`` is
    :func:`reads_by_year`, ``pages`` is ``{book id: pages}`` from
    ``book_pages()``, ``median`` is ``median_pages()`` of it (the
    estimate for books without a page count), ``titles`` is
    ``{book id: title}`` (at least for the books of the year) and
    ``outliers`` is ``read_outliers_by_year()``.

    With borrowed books (see ``loans.py``) ``rows`` hold the own stock only,
    which is what the TBR figures need, while ``years`` and ``read_rows``
    (the snapshots of the whole library, default ``rows``) count every
    book read; ``loans`` is ``{year: [book ids]}`` of the borrowed ones
    among them.

    :return: dict with ``year``, ``complete``, ``through`` (last month
        that is compared with the previous year, 12 for a finished
        year), ``book_ids``, ``books``, ``estimated``, ``previous``
        (``{"current", "books", "through"}`` or ``None``: the books of
        the same months of both years), ``pages``,
        ``previous_pages`` (only for a finished year), ``record``,
        ``streak``, ``backlog`` (``{"start", "end", "added", "read",
        "previous_change"}`` with ``None`` where unknown) and
        ``thickest`` (``{"title", "pages"}`` or ``None``) and ``loans``
        (books of the year that were borrowed).
    """
    read_rows = rows if read_rows is None else read_rows
    entry = years.get(year, {"known": [], "estimated": []})
    ids = entry["known"] + entry["estimated"]
    complete = _is_complete(year, today)
    through = _through_month(year, today)
    # The month in progress counts for the record, not for the comparison
    last_month = 12 if complete else today.month if today.year == year else 0

    previous = None
    if years and year - 1 >= min(years):
        if complete:
            before = years.get(year - 1)
            count = len(before["known"]) + len(before["estimated"]) \
                if before else 0
            previous = {"current": len(ids), "books": count,
                        "through": None}
        else:
            then = _read_through(read_rows, year - 1, through)
            now = _read_through(read_rows, year, through)
            if then is not None and now is not None:
                previous = {"current": now, "books": then,
                            "through": through}

    previous_pages = None
    if complete and year - 1 in years:
        before = years[year - 1]
        previous_pages = _pages(before["known"] + before["estimated"],
                                pages, median)

    start = _backlog_at(rows, date(year - 1, 12, 31))
    end = _backlog_at(rows, date(year, 12, 31))
    backlog = {"start": start, "end": end, "added": None, "read": None,
               "previous_change": None}
    if start is not None and end is not None:
        added = (_value_at(rows, date(year, 12, 31), 1)
                 - _value_at(rows, date(year - 1, 12, 31), 1))
        backlog["added"] = added
        backlog["read"] = added - (end - start)
    before_start = _backlog_at(rows, date(year - 2, 12, 31))
    if before_start is not None and start is not None:
        backlog["previous_change"] = start - before_start

    with_pages = [b for b in ids if b in pages]
    thickest = None
    if with_pages:
        book = max(with_pages, key=lambda b: (pages[b], -b))
        thickest = {"title": titles.get(book) or "", "pages": pages[book]}

    return {
        "year": year, "complete": complete, "through": through,
        "book_ids": ids, "books": len(ids),
        "estimated": len(entry["estimated"]),
        "previous": previous,
        "pages": _pages(ids, pages, median),
        "previous_pages": previous_pages,
        "record": _record_month(read_rows, year, last_month, outliers),
        "streak": _streak(rows, year),
        "backlog": backlog,
        "thickest": thickest,
        "loans": len((loans or {}).get(year, ())),
    }
