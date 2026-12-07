"""Qt-/Calibre-free computation of the status-bar TBR.

``main.py`` only shows the result; what is counted, which settings apply
and how failures are handled lives here so it is unit-testable. This
module must not import ``calibre`` or ``qt``.
"""

import traceback
from datetime import date

try:  # pragma: no cover - only inside calibre (plugin namespace)
    from calibre_plugins.readingprogress import export_reading_status as ers
    from calibre_plugins.readingprogress.config_helpers import (
        column_problems,
        custom_column_types,
        describe_column_problems,
        parse_status_values,
    )
    from calibre_plugins.readingprogress.forecast_review import (
        month_key,
        record_forecast,
    )
    from calibre_plugins.readingprogress.report import pace_tooltip_lines
    from calibre_plugins.readingprogress.settings_form import target_settings
    from calibre_plugins.readingprogress.status_summary import (
        empty_summary,
        error_summary,
        problem_summary,
        status_summary,
    )
    from calibre_plugins.readingprogress.stock import stock_for_config
except ImportError:  # tests import the modules flat
    import export_reading_status as ers
    from config_helpers import (
        column_problems,
        custom_column_types,
        describe_column_problems,
        parse_status_values,
    )
    from forecast_review import month_key, record_forecast
    from report import pace_tooltip_lines
    from settings_form import target_settings
    from status_summary import (
        empty_summary,
        error_summary,
        problem_summary,
        status_summary,
    )
    from stock import stock_for_config


def record_forecast_once(config, rows, today=None,
                         on_error=traceback.print_exc):
    """Stores this month's forecast once (see ``forecast_review``); only
    three numbers per horizon, no book data. Never raises."""
    try:
        today = today or date.today()
        log = config["forecast_log"]
        if month_key(today) in log or not rows:
            return
        updated = record_forecast(log, ers.forecast_backlog(rows), today)
        if updated != log:
            config["forecast_log"] = updated
    except Exception:
        on_error()


def _reading_status(db_api, config, read_column, on_error):
    """Counts of the books being read, paused and begun for the tooltip,
    or ``None``: no status column set or usable. Never raises – the rest
    of the tooltip must not depend on it."""
    try:
        return ers.reading_status(
            db_api, config["status_column"].strip(),
            parse_status_values(config["status_reading"]),
            parse_status_values(config["status_paused"]),
            read_column, config["progress_column"].strip() or None)
    except Exception:
        on_error()
        return None


def compute_status(db_api, config, tr, decimal_sep, today=None,
                   on_error=traceback.print_exc):
    """``(text, tooltip)`` for the status bar; never shows a dialog.

    :param db_api: the library; borrowed books are left out if the
        settings say so (see ``stock.py``)
    :param config: dict-like with the plugin's options
    :param tr: the translation function
    :param on_error: called (no arguments, inside the handler) when
        something fails
    """
    try:
        db_api = stock_for_config(db_api, config, on_error)
        read_column = config["read_column"]
        last_read_column = config["last_read_column"]
        problems = column_problems(custom_column_types(db_api),
                                   read_column, last_read_column)
        if problems:
            return problem_summary(describe_column_problems(problems, tr),
                                   tr)
        rows = ers.export_snapshots(db_api, read_column, last_read_column,
                                    today=today)["rows"]
        record_forecast_once(config, rows, today, on_error)
        target_date, reduction_factor = target_settings(config)
        rates = (ers.robust_rates(ers.compute_rates(rows)) if len(rows) >= 2
                 else ers.robust_rates([]))
        goals = ers.pace_goals(rows, rates, target_date, reduction_factor,
                               config["target_buy_rate"])
        return status_summary(
            rows, tr, pace_tooltip_lines(
                goals, config["target_buy_rate"], tr, decimal_sep),
            month_goal=bool(config["show_month_goal"]),
            buy_target=config["target_buy_rate"],
            decimal_sep=decimal_sep,
            reading=_reading_status(db_api, config, read_column, on_error),
            forecast_slope=(None if rates["added"] is None
                            else rates["added"] - rates["read"]))
    except ers.NoDataError:
        return empty_summary(tr)
    except Exception:
        on_error()
        return error_summary(tr)
