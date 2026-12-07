"""Qt-/Calibre-free validation of the settings dialogs.

The settings page and the toolbar-menu dialogs hand their raw widget values
to these functions; what ends up in the config is decided here so it is
unit-testable. This module must not import ``calibre`` or ``qt``.
"""

from datetime import date

try:  # pragma: no cover - only inside calibre (plugin namespace)
    from calibre_plugins.readingprogress.config_helpers import (
        DEFAULT_GENRE_COLUMN,
        DEFAULT_LOAN_COLUMN,
        DEFAULT_LOAN_VALUES,
        DEFAULT_PAGES_COLUMN,
    )
except ImportError:  # tests import the modules flat
    from config_helpers import (
        DEFAULT_GENRE_COLUMN,
        DEFAULT_LOAN_COLUMN,
        DEFAULT_LOAN_VALUES,
        DEFAULT_PAGES_COLUMN,
    )

# Target date used when the stored one cannot be read
FALLBACK_DATE = (2050, 9, 4)


def parse_iso_date(text):
    """``(year, month, day)`` of a ``YYYY-MM-DD`` string, or
    :data:`FALLBACK_DATE` if it is not a real date."""
    try:
        year, month, day = (int(x) for x in text.split("-"))
        date(year, month, day)
    except (ValueError, AttributeError):
        return FALLBACK_DATE
    return year, month, day


def target_settings(config):
    """``(target_date, reduction_factor)`` from the settings; an
    unreadable date falls back to :data:`FALLBACK_DATE`."""
    return date(*parse_iso_date(config["target_date"])), float(
        config["reduction_factor"])


def edit_matters(kind, field, read_column, last_read_column):
    """True if a library change should recount the status-bar TBR.

    :param kind: ``'metadata'`` (one field of a book changed), ``'books'``
        (books added or removed) or anything else (ignored)
    :param field: the changed field, for ``'metadata'``
    """
    if kind == "metadata":
        return field in (read_column, last_read_column, "timestamp")
    return kind == "books"


def switch_needs_refresh(key):
    """Whether changing the menu switch ``key`` recounts the status-bar
    TBR (the charts read ``show_forecast`` when they are opened)."""
    return key != "show_forecast"


def purchase_rate_setting(enabled, rate):
    """The ``target_buy_rate`` config value: the rate, or ``None`` (off)."""
    return rate if enabled else None


def format_iso_date(year, month, day):
    """``YYYY-MM-DD`` with zero padding."""
    return f"{year:04d}-{month:02d}-{day:02d}"


def color_setting(text, modified):
    """The config value of a series color: the chosen ``text`` if the user
    changed it, else ``''`` (follow the theme)."""
    return text if modified else ""


def _text(value, default=""):
    """``value`` stripped, or ``default`` if nothing is left."""
    return value.strip() or default


def normalize_settings(form):
    """The config entries for the raw values of the settings page.

    :param form: dict of widget values (see the keys read below); the
        colors and series groups are handled by the dialog itself.
    """
    return {
        "target_date": format_iso_date(*form["date"]),
        "reduction_factor": float(form["factor"]),
        "show_forecast": bool(form["show_forecast"]),
        "show_status_tbr": bool(form["show_status_tbr"]),
        "show_month_goal": bool(form["show_month_goal"]),
        "count_usage": bool(form["count_usage"]),
        "read_column": _text(form["read_column"], "#gelesen"),
        "last_read_column": _text(form["last_read_column"], "#last_read"),
        "pages_column": _text(form["pages_column"], DEFAULT_PAGES_COLUMN),
        "target_buy_rate": (float(form["target_buy_rate"])
                            if form["target_buy_enabled"] else None),
        "status_column": _text(form["status_column"]),
        "status_reading": _text(form["status_reading"]),
        "status_paused": _text(form["status_paused"]),
        "progress_column": _text(form["progress_column"]),
        "genre_column": _text(form["genre_column"], DEFAULT_GENRE_COLUMN),
        "loan_enabled": bool(form["loan_enabled"]),
        "loan_column": _text(form["loan_column"], DEFAULT_LOAN_COLUMN),
        "loan_source_column": _text(form["loan_source_column"]),
        "loan_values": _text(form["loan_values"], DEFAULT_LOAN_VALUES),
        "loan_aliases": _text(form["loan_aliases"]),
    }
