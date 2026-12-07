"""Smoke test: every dialog opens and draws without an error.

Runs the plugin's Qt dialogs with a plain PyQt6 (offscreen) and stand-ins
for calibre's GUI modules (``qt_shims.py``). It does not judge how
anything looks, only that building and drawing raises nothing – the kind
of breakage that otherwise shows up only when a user opens the dialog.

Skipped without PyQt6 (``pip install -r requirements-qt.txt``).
"""


import export_reading_status as ers
import pytest

pytest.importorskip("PyQt6")
import qt_dialogs as dialogs  # noqa: E402
from qt_support import TODAY  # noqa: E402
from qt_support import draw as _draw  # noqa: E402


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
    _draw(dialogs.burn_up(qt))


def test_burn_up_chart_without_forecast_and_with_purchase_target(qt):
    _draw(dialogs.burn_up(qt, show_forecast=False, target_buy_rate=3.0,
                          time_range="2y", date_format="%d.%m.%Y",
                          decimal_sep=",", hint="hint"))


def test_delay_chart_draws(qt):
    _draw(dialogs.delay(qt))


def test_rates_chart_draws(qt):
    _draw(dialogs.rates(qt))


def test_books_per_year_chart_draws(qt):
    _draw(dialogs.years(qt))


def test_settings_page_builds_and_saves(qt):
    module = qt.load("config_dialog")
    widget = module.ConfigWidget()
    _draw(widget, 700, 900)
    widget.save_settings()
    assert qt.config["read_column"] == "#gelesen"


def test_age_chart_draws(qt):
    _draw(dialogs.age(qt))


def test_series_backlog_chart_draws(qt):
    _draw(dialogs.series_backlog(qt))


def test_tag_chart_draws(qt):
    _draw(dialogs.tags(qt))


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


@pytest.mark.parametrize("compare", [False, True])
def test_reading_goal_chart_draws(qt, compare):
    _draw(dialogs.goal(qt, compare=compare), 1200, 800)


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
