"""Smoke test: every dialog opens and draws without an error.

Runs the plugin's Qt dialogs with a plain PyQt6 (offscreen) and stand-ins
for calibre's GUI modules (``qt_shims.py``). It does not judge how
anything looks, only that building and drawing raises nothing – the kind
of breakage that otherwise shows up only when a user opens the dialog.

Skipped without PyQt6 (``pip install -r requirements-qt.txt``).
"""

import importlib
import os
import sys
from datetime import date, timedelta

import pytest

pytest.importorskip("PyQt6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import export_reading_status as ers  # noqa: E402
import qt_shims  # noqa: E402
from config_setup import config_defaults  # noqa: E402

PREFIX = qt_shims.PREFIX
TODAY = date(2025, 10, 1)

# Errors raised while drawing. PyQt6 aborts the whole process when an
# exception escapes a Qt callback, so they are collected here (the
# plugin's own paint-error handler and sys.excepthook) and checked after
# each drawing instead.
ERRORS = []


class FakeLibrary:
    """Enough of calibre's ``new_api`` for the data functions."""

    def __init__(self, books):
        self.books = books

    def all_book_ids(self):
        return sorted(self.books)

    def all_field_for(self, field, ids):
        return {b: self.books[b].get(field) for b in ids if b in self.books}


def _books():
    """A small library over three years: read, unread, series, tags."""
    books = {}
    start = date(2022, 1, 10)
    for i in range(1, 61):
        added = start + timedelta(days=i * 17)
        read = i % 3 != 0
        books[i] = {
            "title": f"Book {i}",
            "authors": (f"Author {i % 7}",),
            "timestamp": added,
            "#gelesen": read,
            "#last_read": (added + timedelta(days=20 + i * 3)
                           if read else None),
            "series": f"Series {i % 5}" if i % 4 else None,
            "series_index": float(i % 9 + 1),
            "tags": (f"Tag {i % 4}", f"Tag {i % 6}"),
            "pages": 150 + i * 7,
            "formats": ("EPUB",),
        }
    return books


@pytest.fixture(scope="module")
def qt():
    """Shims in ``sys.modules``, one QApplication, paint errors raised."""
    config = config_defaults()
    modules, recorder = qt_shims.install(config)
    patch = pytest.MonkeyPatch()
    for name, module in modules.items():
        patch.setitem(sys.modules, name, module)
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    patch.setattr(sys, "excepthook",
                  lambda kind, error, trace: ERRORS.append(error))

    class Env:
        pass

    env = Env()
    env.config = config
    env.messages = recorder
    env.app = app
    env.db = FakeLibrary(_books())
    env.load = lambda name: _load(name, patch)
    yield env
    qt_shims.forget_plugin_modules()
    patch.undo()


def _load(name, patch):
    """Imports a plugin module under the shims; its paint-error handler
    records the error, so a drawing failure fails the test instead of
    only being logged to a file."""
    module = importlib.import_module(f"{PREFIX}.{name}")
    if hasattr(module, "show_paint_error"):
        patch.setattr(module, "show_paint_error",
                      lambda widget, error: ERRORS.append(error))
    return module


def _draw(widget, width=900, height=600):
    del ERRORS[:]
    widget.resize(width, height)
    widget.show()
    image = widget.grab()
    widget.close()
    assert ERRORS == []
    assert not image.isNull()
    return image


def test_all_dialog_modules_import(qt):
    for name in ("age_dialog", "chart_dialog", "config_dialog",
                 "delay_dialog", "forecast_dialog", "goal_dialog",
                 "quality_dialog", "quick_settings", "rates_dialog",
                 "series_backlog_dialog", "started_dialog", "tag_dialog",
                 "usage_dialog", "year_dialog", "year_review_dialog"):
        assert qt.load(name) is not None


def _snapshots(qt):
    return ers.export_snapshots(qt.db, "#gelesen", "#last_read",
                                today=TODAY)


def test_burn_up_chart_draws(qt):
    module = qt.load("chart_dialog")
    info = _snapshots(qt)
    forecast = ers.forecast_backlog(info["rows"])
    dialog = module.ChartDialog(
        info["rows"], date(2030, 1, 1), 0.5, "%Y-%m-%d", None,
        show_forecast=True, forecast=forecast, colors={},
        time_range="all", on_time_range_changed=lambda key: None,
        decimal_sep=".", target_buy_rate=None, forecast_hint=None)
    _draw(dialog)


def test_burn_up_chart_without_forecast_and_with_purchase_target(qt):
    module = qt.load("chart_dialog")
    info = _snapshots(qt)
    dialog = module.ChartDialog(
        info["rows"], date(2030, 1, 1), 0.5, "%d.%m.%Y", None,
        show_forecast=False, forecast=None, colors={}, time_range="2y",
        on_time_range_changed=lambda key: None, decimal_sep=",",
        target_buy_rate=3.0, forecast_hint="hint")
    _draw(dialog)


def test_delay_chart_draws(qt):
    module = qt.load("delay_dialog")
    info = ers.compute_reading_time(qt.db, "#gelesen", "#last_read")
    ids = [p[2] for p in info["points"]]
    books = {i: (f"Book {i}", "Author") for i in ids}
    dialog = module.DelayChartDialog(
        info["points"], "%Y-%m-%d", ".", None, books=books, colors={},
        time_range="all", on_time_range_changed=lambda key: None,
        on_show=lambda ids: None)
    _draw(dialog)


def test_rates_chart_draws(qt):
    module = qt.load("rates_dialog")
    rates = ers.compute_rates(_snapshots(qt)["rows"])
    dialog = module.RatesChartDialog(
        rates, ".", None, colors={}, time_range="all",
        on_time_range_changed=lambda key: None, target=2.0,
        adherence=ers.purchase_adherence(rates, 2.0), speed=None)
    _draw(dialog)


def test_books_per_year_chart_draws(qt):
    module = qt.load("year_dialog")
    years = ers.reads_by_year(qt.db, "#gelesen", "#last_read")
    outliers = ers.read_outliers_by_year(
        ers.compute_rates(_snapshots(qt)["rows"]))
    dialog = module.YearChartDialog(
        years, ers.yearly_summary(years), outliers, ".", None, colors={},
        on_show=lambda ids: None, loans={})
    _draw(dialog)


def test_settings_page_builds_and_saves(qt):
    module = qt.load("config_dialog")
    widget = module.ConfigWidget()
    _draw(widget, 700, 900)
    widget.save_settings()
    assert qt.config["read_column"] == "#gelesen"


def test_age_chart_draws(qt):
    module = qt.load("age_dialog")
    ages = ers.backlog_ages(qt.db, "#gelesen")
    summary = {"median_years": ers.median_age_years(ages),
               "oldest_year": min(a[1] for a in ages).year}
    dialog = module.AgeChartDialog(
        ers.age_buckets(ages), ers.MAX_AGE_YEARS, summary, ".", None,
        colors={}, on_show=lambda ids: None, pages_line="1000 pages")
    _draw(dialog)


def test_series_backlog_chart_draws(qt):
    module = qt.load("series_backlog_dialog")
    series = qt.load("series")
    data = series.backlog_by_series(series.merge_series(
        series.collect_series(qt.db, "#gelesen"), []))
    dialog = module.SeriesBacklogDialog(
        data, len(ers.backlog_ages(qt.db, "#gelesen")), ".", None,
        colors={}, on_show=lambda ids: None)
    _draw(dialog)


def test_tag_chart_draws(qt):
    module = qt.load("tag_dialog")
    tag_stats = qt.load("tag_stats")
    data = tag_stats.tag_breakdown(qt.db, "#gelesen", "tags")
    dialog = module.TagChartDialog(data, ".", None, colors={},
                                   on_show=lambda ids: None)
    _draw(dialog)


def test_started_series_dialog_builds(qt):
    module = qt.load("started_dialog")
    series = qt.load("series")
    started = series.started_series(series.merge_series(
        series.collect_series(qt.db, "#gelesen", "#last_read"), []))
    dialog = module.StartedSeriesDialog(started, "%Y-%m-%d", None,
                                        on_show=lambda ids: None)
    _draw(dialog)


def test_forecast_review_dialog_draws(qt):
    module = qt.load("forecast_dialog")
    review = qt.load("forecast_review").review
    results, summary, verdict = review(
        _snapshots(qt)["rows"], {}, TODAY)
    dialog = module.ForecastReviewDialog(results, summary, verdict, ".",
                                         None)
    _draw(dialog)


def test_year_review_dialog_draws(qt):
    module = qt.load("year_review_dialog")
    review = qt.load("year_review").review
    years = ers.reads_by_year(qt.db, "#gelesen", "#last_read")
    rows = _snapshots(qt)["rows"]
    pages = ers.book_pages(qt.db, "pages")
    ids = [b for y in years.values() for b in y["known"] + y["estimated"]]
    titles = qt.db.all_field_for("title", ids)
    outliers = ers.read_outliers_by_year(ers.compute_rates(rows))
    shown = sorted(years, reverse=True)
    dialog = module.YearReviewDialog(
        shown,
        lambda y: review(rows, years, pages, ers.median_pages(pages),
                         titles, outliers, y, TODAY, read_rows=rows,
                         loans={}),
        shown[0], ".", None, on_show=lambda ids: None)
    _draw(dialog)


def test_usage_dialog_builds(qt):
    module = qt.load("usage_dialog")
    qt.config["usage_counts"] = {"2025-10": {"chart": 3}}
    _draw(module.UsageDialog())


def test_quality_dialog_draws(qt):
    module = qt.load("quality_dialog")
    data_gaps = qt.load("data_gaps")
    import_days = qt.load("import_days")
    series = qt.load("series")
    problems = ers.find_date_problems(qt.db, "#gelesen", "#last_read")
    series_problems = series.find_series_problems(
        series.collect_series(qt.db, "#gelesen"), [])
    days = import_days.find_import_days(qt.db, "#gelesen", "#last_read")
    rates = ers.compute_rates(_snapshots(qt)["rows"])
    gaps = data_gaps.gap_months(rates, problems, days,
                                data_gaps.added_by_month(qt.db))
    dialog = module.QualityDialog(
        problems, 40, "%Y-%m-%d", None, on_show=lambda ids: None,
        series_problems=series_problems, import_days=days,
        on_merge=lambda names: None, status_problems=[], gap_months=gaps,
        forecast_effect=data_gaps.forecast_effect(rates, gaps),
        decimal_sep=".", loan_candidates=[], loan_sources=[])
    _draw(dialog)


def _goal_years(reading_goal):
    def book(day, title):
        return {
            "authors": ["A"], "challenges": ["Annual"],
            "date": {"__class__": "datetime.datetime",
                     "__value__": f"{day}T12:00:00+00:00"},
            "genre": [], "last_year_pages": 0, "page_count": 300,
            "read_pages": 300, "records": {}, "reread_count": 0,
            "series": None, "shelf": "Read", "status": 100, "title": title,
            "title_sort": title,
        }

    raw = {}
    for year, goal in ((2024, 20), (2025, 30)):
        entries = {str(i): book(f"{year}-{1 + i % 12:02d}-{1 + i % 27:02d}",
                                f"Book {i}") for i in range(1, 15)}
        entries["summary"] = {"goal_books_count": goal}
        raw[str(year)] = entries
    return reading_goal.parse_goal_data(raw)


@pytest.mark.parametrize("compare", [False, True])
def test_reading_goal_chart_draws(qt, compare):
    module = qt.load("goal_dialog")
    reading_goal = qt.load("reading_goal")
    years = _goal_years(reading_goal)
    events = reading_goal.library_events(qt.db, "#gelesen", "#last_read")
    dialog = module.YearGoalDialog(years, events, TODAY, "%Y-%m-%d", ".",
                                   None, colors={},
                                   on_show=lambda ids: None)
    if compare:
        dialog.chart.set_year(2025)
        dialog.chart.set_compare(True)
    _draw(dialog, 1200, 800)


def test_menu_dialogs_return_their_values(qt, monkeypatch):
    module = qt.load("quick_settings")
    from PyQt6.QtWidgets import QDialog
    monkeypatch.setattr(QDialog, "exec",
                        lambda self: QDialog.DialogCode.Accepted)
    assert module.ask_target_date(None, "2031-02-03") == "2031-02-03"
    assert module.ask_target_date(None, "garbage") == "2050-09-04"
    assert module.ask_factor(None, 0.25) == 0.25
    assert module.ask_purchase_target(None, None) == (False, 0.0)
    assert module.ask_purchase_target(None, 2.5) == (True, 2.5)


def test_menu_dialogs_return_nothing_when_cancelled(qt, monkeypatch):
    module = qt.load("quick_settings")
    from PyQt6.QtWidgets import QDialog
    monkeypatch.setattr(QDialog, "exec",
                        lambda self: QDialog.DialogCode.Rejected)
    assert module.ask_target_date(None, "2031-02-03") is None
    assert module.ask_factor(None, 0.25) is None
    assert module.ask_purchase_target(None, None) is None
