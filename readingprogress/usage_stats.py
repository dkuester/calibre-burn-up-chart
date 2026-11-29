"""
Local counting of which features of the plugin are opened.

Qt-/Calibre-free, so it is unit-testable (tests import it flat, see
``tests/conftest.py``). It is off unless the user turns it on, and it
never leaves the computer: nothing here opens a connection.

What is kept, per feature and calendar month, for the last
:data:`MONTHS_KEPT` months, is only a number: how often the feature was
opened. Never a title, an author, a column name, a number from the
library (such as the size of the TBR), a path, a device, a time of day
or an identifier. The text :func:`report_text` builds is exactly what
the "Copy" button puts on the clipboard, so a user who wants to share
it sees all of it first.
"""

# (key, label) of every feature that is counted, in the order of the
# plugin's menu. The labels are English on purpose: the text is meant to
# be pasted into an issue, where one language is easier to read.
FEATURES = (
    ("burn_up_chart", "Burn-up chart"),
    ("status_bar", "Status-bar button (opens the burn-up chart)"),
    ("reading_goal", "Reading goal"),
    ("delay", "Time between purchase and reading"),
    ("rates", "Purchase rate vs. reading rate"),
    ("books_per_year", "Books per year"),
    ("year_review", "Year in review"),
    ("forecast_review", "Forecast in hindsight"),
    ("age", "Age of the TBR"),
    ("started_series", "Started series"),
    ("series_backlog", "TBR by series"),
    ("tags", "TBR by tag"),
    ("quality", "Check data quality"),
    ("report", "Save report"),
)

# Months of counts that are kept; older ones are dropped
MONTHS_KEPT = 12

_KNOWN = {key for key, _label in FEATURES}


def month_key(day):
    """``'2026-11'`` for a date in November 2026."""
    return "{:04d}-{:02d}".format(day.year, day.month)


def _month_index(key):
    year, month = key.split("-")
    return int(year) * 12 + int(month) - 1


def prune(counts, today):
    """``counts`` without the months older than :data:`MONTHS_KEPT`
    (the current month included) and without unknown features.

    ``counts`` is ``{feature: {"YYYY-MM": number of openings}}``.
    """
    oldest = _month_index(month_key(today)) - (MONTHS_KEPT - 1)
    pruned = {}
    for feature, months in counts.items():
        if feature not in _KNOWN:
            continue
        kept = {m: n for m, n in months.items() if _month_index(m) >= oldest}
        if kept:
            pruned[feature] = kept
    return pruned


def record(counts, feature, today):
    """A copy of ``counts`` with one more opening of ``feature`` this
    month; an unknown feature changes nothing."""
    updated = {f: dict(months) for f, months in counts.items()}
    if feature in _KNOWN:
        months = updated.setdefault(feature, {})
        key = month_key(today)
        months[key] = months.get(key, 0) + 1
    return prune(updated, today)


def summarize(counts, today):
    """One row per feature, in menu order, for the kept months.

    :return: ``(rows, since)``; a row is a dict with ``feature``,
        ``label``, ``count`` (openings) and ``last`` (the last month it was
        opened, or ``None``); ``since`` is the first month with any count
        (or ``None``).
    """
    counts = prune(counts, today)
    rows = []
    for feature, label in FEATURES:
        months = counts.get(feature, {})
        rows.append({"feature": feature, "label": label,
                     "count": sum(months.values()),
                     "last": max(months) if months else None})
    firsts = [min(months) for months in counts.values()]
    return rows, (min(firsts) if firsts else None)


def option_flags(get, color_keys):
    """``[(label, yes or no), …]``: which optional settings are in use.

    ``get(key)`` reads a setting. Only whether something is set is
    reported, never what – no column names, no values, no colors.
    """
    return [
        ("forecast line", bool(get("show_forecast"))),
        ("TBR in the status bar", bool(get("show_status_tbr"))),
        ("monthly goal and records in its tooltip",
         bool(get("show_month_goal"))),
        ("target purchase rate", get("target_buy_rate") is not None),
        ("status column", bool(str(get("status_column")).strip())),
        ("progress column", bool(str(get("progress_column")).strip())),
        ("merged series", bool(get("series_merge"))),
        ("custom colors", any(get("color_" + key) for key in color_keys)),
    ]


def report_text(counts, today, flags, version):
    """The plain text shown by the usage dialog and copied by its button."""
    rows, since = summarize(counts, today)
    lines = ["Reading Progress {} - usage summary".format(version),
             "Counted on this computer in the last {} months{}. Nothing is "
             "sent anywhere.".format(
                 MONTHS_KEPT,
                 " (first count: {})".format(since) if since else ""),
             "",
             "{:<46} {:>6}  {}".format("Feature", "Opened", "Last month")]
    for row in rows:
        lines.append("{:<46} {:>6}  {}".format(
            row["label"], row["count"], row["last"] or "-"))
    unused = [row["label"] for row in rows if not row["count"]]
    lines.append("")
    lines.append("Not opened: {}".format(", ".join(unused) if unused
                                         else "none"))
    lines.append("")
    lines.append("Settings in use: " + ", ".join(
        "{} {}".format(label, "yes" if on else "no") for label, on in flags))
    return "\n".join(lines)
