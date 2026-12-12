"""Builders for the chart dialogs, fed from the fake library, shared by
``test_qt_smoke.py`` and ``test_qt_interaction.py``."""

from datetime import date

import export_reading_status as ers
from qt_support import TODAY


def _noop(*args):
    return None


def snapshots(qt):
    return ers.export_snapshots(qt.db, "#gelesen", "#last_read",
                                today=TODAY)


def burn_up(qt, show_forecast=True, target_buy_rate=None, time_range="all",
            date_format="%Y-%m-%d", decimal_sep=".", hint=None,
            on_time_range_changed=_noop):
    module = qt.load("chart_dialog")
    info = snapshots(qt)
    forecast = (ers.forecast_backlog(info["rows"]) if show_forecast
                else None)
    return module.ChartDialog(
        info["rows"], date(2030, 1, 1), 0.5, date_format, None,
        show_forecast=show_forecast, forecast=forecast, colors={},
        time_range=time_range, on_time_range_changed=on_time_range_changed,
        decimal_sep=decimal_sep, target_buy_rate=target_buy_rate,
        forecast_hint=hint)


def delay(qt, on_show=_noop, on_time_range_changed=_noop):
    module = qt.load("delay_dialog")
    info = ers.compute_reading_time(qt.db, "#gelesen", "#last_read")
    ids = [p[2] for p in info["points"]]
    titles = qt.db.all_field_for("title", ids)
    books = {i: (titles[i], "Author") for i in ids}
    return module.DelayChartDialog(
        info["points"], "%Y-%m-%d", ".", None, books=books, colors={},
        time_range="all", on_time_range_changed=on_time_range_changed,
        on_show=on_show)


def rates(qt, target=2.0, on_time_range_changed=_noop):
    module = qt.load("rates_dialog")
    rows = ers.compute_rates(snapshots(qt)["rows"])
    return module.RatesChartDialog(
        rows, ".", None, colors={}, time_range="all",
        on_time_range_changed=on_time_range_changed, target=target,
        adherence=(ers.purchase_adherence(rows, target)
                   if target is not None else None), speed=None)


def years(qt, on_show=_noop):
    module = qt.load("year_dialog")
    by_year = ers.reads_by_year(qt.db, "#gelesen", "#last_read")
    outliers = ers.read_outliers_by_year(
        ers.compute_rates(snapshots(qt)["rows"]))
    return module.YearChartDialog(
        by_year, ers.yearly_summary(by_year), outliers, ".", None,
        colors={}, on_show=on_show, loans={})


def age(qt, on_show=_noop):
    module = qt.load("age_dialog")
    ages = ers.backlog_ages(qt.db, "#gelesen")
    summary = {"median_years": ers.median_age_years(ages),
               "oldest_year": min(a[1] for a in ages).year}
    return module.AgeChartDialog(
        ers.age_buckets(ages), ers.MAX_AGE_YEARS, summary, ".", None,
        colors={}, on_show=on_show, pages_line="1000 pages")


def series_backlog(qt, on_show=_noop):
    module = qt.load("series_backlog_dialog")
    series = qt.load("series")
    data = series.backlog_by_series(series.merge_series(
        series.collect_series(qt.db, "#gelesen"), []))
    return module.SeriesBacklogDialog(
        data, len(ers.backlog_ages(qt.db, "#gelesen")), ".", None,
        colors={}, on_show=on_show)


def tags(qt, on_show=_noop):
    module = qt.load("tag_dialog")
    data = qt.load("tag_stats").tag_breakdown(qt.db, "#gelesen", "tags")
    return module.TagChartDialog(data, ".", None, colors={},
                                 on_show=on_show)
