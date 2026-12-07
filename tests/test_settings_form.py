"""Validation of the settings dialogs (settings_form.py).

The dialogs hand their raw widget values to these functions; what ends up
in the config is decided here, without Qt.
"""

import pytest
from config_helpers import (
    DEFAULT_GENRE_COLUMN,
    DEFAULT_LOAN_COLUMN,
    DEFAULT_LOAN_VALUES,
    DEFAULT_PAGES_COLUMN,
)
from settings_form import (
    FALLBACK_DATE,
    color_setting,
    format_iso_date,
    normalize_settings,
    parse_iso_date,
)


@pytest.mark.parametrize("text, expected", [
    ("2030-01-31", (2030, 1, 31)),
    ("2050-09-04", (2050, 9, 4)),
    ("2030-1-5", (2030, 1, 5)),
])
def test_parse_iso_date(text, expected):
    assert parse_iso_date(text) == expected


@pytest.mark.parametrize("text", [
    "", "garbage", "2030-01", "2030-01-02-03", "a-b-c", None, 20300101,
    "2030-13-01", "2030-02-30", "0000-01-01",
])
def test_unusable_date_falls_back(text):
    assert parse_iso_date(text) == FALLBACK_DATE == (2050, 9, 4)


def test_format_iso_date_pads():
    assert format_iso_date(2030, 1, 5) == "2030-01-05"
    assert format_iso_date(987, 12, 31) == "0987-12-31"


def test_date_roundtrip():
    assert parse_iso_date(format_iso_date(2031, 7, 9)) == (2031, 7, 9)


def test_color_setting_follows_theme_unless_modified():
    assert color_setting("#123456", True) == "#123456"
    assert color_setting("#123456", False) == ""


def _form(**overrides):
    form = {
        "date": (2030, 6, 1),
        "factor": 0.25,
        "show_forecast": True,
        "show_status_tbr": False,
        "show_month_goal": True,
        "count_usage": False,
        "read_column": "#r",
        "last_read_column": "#l",
        "pages_column": "#p",
        "target_buy_enabled": True,
        "target_buy_rate": 2.5,
        "status_column": "#s",
        "status_reading": "reading",
        "status_paused": "paused",
        "progress_column": "#prog",
        "genre_column": "#genre",
        "loan_enabled": True,
        "loan_column": "#loan",
        "loan_source_column": "#src",
        "loan_values": "a, b",
        "loan_aliases": "x=y",
    }
    form.update(overrides)
    return form


def test_normalize_maps_every_option():
    assert normalize_settings(_form()) == {
        "target_date": "2030-06-01",
        "reduction_factor": 0.25,
        "show_forecast": True,
        "show_status_tbr": False,
        "show_month_goal": True,
        "count_usage": False,
        "read_column": "#r",
        "last_read_column": "#l",
        "pages_column": "#p",
        "target_buy_rate": 2.5,
        "status_column": "#s",
        "status_reading": "reading",
        "status_paused": "paused",
        "progress_column": "#prog",
        "genre_column": "#genre",
        "loan_enabled": True,
        "loan_column": "#loan",
        "loan_source_column": "#src",
        "loan_values": "a, b",
        "loan_aliases": "x=y",
    }


def test_text_is_stripped():
    result = normalize_settings(_form(
        read_column="  #r  ", status_reading=" reading ",
        loan_aliases=" x=y\n", loan_source_column="  "))
    assert result["read_column"] == "#r"
    assert result["status_reading"] == "reading"
    assert result["loan_aliases"] == "x=y"
    assert result["loan_source_column"] == ""


@pytest.mark.parametrize("key, option, default", [
    ("read_column", "read_column", "#gelesen"),
    ("last_read_column", "last_read_column", "#last_read"),
    ("pages_column", "pages_column", DEFAULT_PAGES_COLUMN),
    ("genre_column", "genre_column", DEFAULT_GENRE_COLUMN),
    ("loan_column", "loan_column", DEFAULT_LOAN_COLUMN),
    ("loan_values", "loan_values", DEFAULT_LOAN_VALUES),
])
@pytest.mark.parametrize("blank", ["", "   ", "\t\n"])
def test_blank_required_fields_fall_back_to_default(
        key, option, default, blank):
    assert normalize_settings(_form(**{key: blank}))[option] == default


@pytest.mark.parametrize("key", [
    "status_column", "status_reading", "status_paused", "progress_column",
    "loan_source_column", "loan_aliases",
])
def test_blank_optional_fields_stay_empty(key):
    assert normalize_settings(_form(**{key: "  "}))[key] == ""


def test_purchase_target_is_none_when_off():
    result = normalize_settings(
        _form(target_buy_enabled=False, target_buy_rate=3.0))
    assert result["target_buy_rate"] is None


def test_values_are_coerced_to_plain_types():
    result = normalize_settings(_form(
        factor=1, show_forecast=1, show_status_tbr=0,
        target_buy_rate=2))
    assert isinstance(result["reduction_factor"], float)
    assert result["show_forecast"] is True
    assert result["show_status_tbr"] is False
    assert isinstance(result["target_buy_rate"], float)
