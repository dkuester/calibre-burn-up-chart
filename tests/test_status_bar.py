"""The status-bar TBR and its helpers (status_bar.py, settings_form.py)."""

from datetime import date

import export_reading_status as ers
import pytest
from config_setup import config_defaults
from settings_form import (
    edit_matters,
    purchase_rate_setting,
    switch_needs_refresh,
    target_settings,
)
from status_bar import compute_status, record_forecast_once

TODAY = date(2024, 9, 1)

BOOKS = {
    1: {"timestamp": date(2024, 1, 15), "#gelesen": True,
        "#last_read": date(2024, 3, 1)},
    2: {"timestamp": date(2024, 2, 10), "#gelesen": False},
    3: {"timestamp": date(2024, 6, 1), "#gelesen": False},
}


class _Meta:
    def __init__(self, types):
        self.types = types

    def custom_field_keys(self):
        return list(self.types)

    def __getitem__(self, key):
        return {"datatype": self.types[key]}


def _tr(text):
    return text


@pytest.fixture
def config():
    return config_defaults()


@pytest.fixture
def db(make_db):
    database = make_db(BOOKS)
    database.field_metadata = _Meta(
        {"#gelesen": "bool", "#last_read": "datetime"})
    return database


def test_status_text_and_tooltip(db, config):
    text, tooltip = compute_status(db, config, _tr, ".", today=TODAY)
    assert text == "TBR: 2"
    assert "3 books, 1 of them read (33 %)" in tooltip
    assert "TBR: 2 (67 % of the library)" in tooltip


def test_unusable_columns_are_reported(db, config):
    db.field_metadata = _Meta({"#gelesen": "text"})
    text, tooltip = compute_status(db, config, _tr, ".", today=TODAY)
    assert text == "TBR: –"
    assert "#gelesen" in tooltip
    assert "#last_read" in tooltip
    assert "plugin settings" in tooltip


def test_empty_library(make_db, config):
    db = make_db({})
    db.field_metadata = _Meta(
        {"#gelesen": "bool", "#last_read": "datetime"})
    assert compute_status(db, config, _tr, ".", today=TODAY)[0] == "TBR: 0"


def test_failure_shows_the_error_summary_and_reports(config):
    errors = []
    result = compute_status(object(), config, _tr, ".", today=TODAY,
                            on_error=lambda: errors.append(1))
    assert result[0] == "TBR: ?"
    assert result[1] == "Could not read the library."
    assert errors == [1]


def test_failure_prints_the_traceback_by_default(config, capsys):
    assert compute_status(object(), config, _tr, ".")[0] == "TBR: ?"
    assert "Traceback" in capsys.readouterr().err


def test_the_forecast_of_the_month_is_recorded(db, config):
    compute_status(db, config, _tr, ".", today=TODAY)
    assert list(config["forecast_log"]) == ["2024-09"]


def test_borrowed_books_are_left_out_when_enabled(make_db, config):
    books = {**BOOKS, 4: {"timestamp": date(2024, 7, 1), "#gelesen": False,
                          "#abo": True}}
    db = make_db(books)
    db.field_metadata = _Meta({"#gelesen": "bool", "#last_read": "datetime",
                               "#abo": "bool"})
    config.update(loan_enabled=True, loan_column="#abo")
    assert compute_status(db, config, _tr, ".", today=TODAY)[0] == "TBR: 2"
    config["loan_enabled"] = False
    assert compute_status(db, config, _tr, ".", today=TODAY)[0] == "TBR: 3"


def test_reading_status_goes_into_the_tooltip(make_db, config):
    books = {**BOOKS}
    books[2] = {**books[2], "#status": "wird gelesen"}
    db = make_db(books)
    db.field_metadata = _Meta({"#gelesen": "bool", "#last_read": "datetime",
                               "#status": "enumeration"})
    config.update(status_column="#status")
    _text, tooltip = compute_status(db, config, _tr, ".", today=TODAY)
    assert "1" in tooltip.splitlines()[2]


def test_reading_status_failure_does_not_break_the_summary(db, config):
    original = db.all_field_for

    def broken(field, ids):
        if field == "#status":
            raise RuntimeError("no such column")
        return original(field, ids)

    db.all_field_for = broken
    errors = []
    config.update(status_column="#status")
    text, _tooltip = compute_status(
        db, config, _tr, ".", today=TODAY,
        on_error=lambda: errors.append(1))
    assert text == "TBR: 2"
    assert errors == [1]


def test_month_goal_lines_follow_the_switch(db, config):
    config["show_month_goal"] = False
    _text, off = compute_status(db, config, _tr, ".", today=TODAY)
    config["show_month_goal"] = True
    _text, on = compute_status(db, config, _tr, ".", today=TODAY)
    assert len(on.splitlines()) >= len(off.splitlines())


# --- record_forecast_once -------------------------------------------------

def _rows(db):
    return ers.export_snapshots(db, "#gelesen", "#last_read",
                                today=TODAY)["rows"]


def test_record_forecast_stores_once_per_month(db, config):
    record_forecast_once(config, _rows(db), TODAY)
    assert list(config["forecast_log"]) == ["2024-09"]
    snapshot = dict(config["forecast_log"])
    record_forecast_once(config, _rows(db), TODAY)
    assert config["forecast_log"] == snapshot


def test_record_forecast_ignores_empty_rows(config):
    record_forecast_once(config, [], TODAY)
    assert config["forecast_log"] == {}


def test_record_forecast_never_raises(config):
    errors = []
    record_forecast_once(config, [("not", "a", "row", "!")], TODAY,
                         on_error=lambda: errors.append(1))
    assert errors == [1]
    assert config["forecast_log"] == {}


# --- settings_form helpers ------------------------------------------------

def test_target_settings_reads_date_and_factor():
    cfg = {"target_date": "2031-02-03", "reduction_factor": "0.25"}
    assert target_settings(cfg) == (date(2031, 2, 3), 0.25)


def test_target_settings_fall_back_for_a_broken_date():
    cfg = {"target_date": "oops", "reduction_factor": 0.5}
    assert target_settings(cfg) == (date(2050, 9, 4), 0.5)


@pytest.mark.parametrize("kind, field, expected", [
    ("metadata", "#gelesen", True),
    ("metadata", "#last_read", True),
    ("metadata", "timestamp", True),
    ("metadata", "title", False),
    ("books", None, True),
    ("other", None, False),
    (None, "#gelesen", False),
])
def test_edit_matters(kind, field, expected):
    assert edit_matters(kind, field, "#gelesen", "#last_read") is expected


def test_edit_matters_follows_the_configured_columns():
    assert edit_matters("metadata", "#mine", "#mine", "#l") is True
    assert edit_matters("metadata", "#gelesen", "#mine", "#l") is False


@pytest.mark.parametrize("key, expected", [
    ("show_forecast", False), ("show_status_tbr", True),
    ("show_month_goal", True),
])
def test_switch_needs_refresh(key, expected):
    assert switch_needs_refresh(key) is expected


def test_purchase_rate_setting():
    assert purchase_rate_setting(True, 2.5) == 2.5
    assert purchase_rate_setting(False, 2.5) is None
