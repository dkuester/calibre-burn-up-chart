"""Tests for the local counting of opened features."""

import re
from datetime import date

import pytest
import usage_stats as us

NOV = date(2026, 11, 29)


def test_month_key():
    assert us.month_key(date(2026, 3, 1)) == "2026-03"
    assert us.month_key(date(2026, 12, 31)) == "2026-12"


def test_record_counts_per_feature_and_month():
    counts = {}
    counts = us.record(counts, "burn_up_chart", NOV)
    counts = us.record(counts, "burn_up_chart", NOV)
    counts = us.record(counts, "burn_up_chart", date(2026, 12, 2))
    counts = us.record(counts, "age", NOV)
    assert counts == {"burn_up_chart": {"2026-11": 2, "2026-12": 1},
                      "age": {"2026-11": 1}}


def test_record_does_not_change_its_input_and_ignores_unknown_features():
    counts = {"age": {"2026-11": 1}}
    updated = us.record(counts, "age", NOV)
    assert counts == {"age": {"2026-11": 1}}
    assert updated == {"age": {"2026-11": 2}}
    assert us.record(counts, "not_a_feature", NOV) == counts


def test_prune_keeps_twelve_months_including_the_current_one():
    counts = {"age": {"2025-11": 3, "2025-12": 2, "2026-11": 1}}
    # twelve months from 2025-12 to 2026-11: 2025-11 is dropped
    assert us.prune(counts, NOV) == {"age": {"2025-12": 2, "2026-11": 1}}
    # ... and across a new year
    assert us.prune(counts, date(2027, 1, 5)) == {
        "age": {"2026-11": 1}}


def test_prune_drops_unknown_features_and_empty_ones():
    counts = {"old_feature": {"2026-11": 5}, "age": {"2020-01": 1}}
    assert us.prune(counts, NOV) == {}


def test_summarize_in_menu_order():
    counts = {"age": {"2026-02": 1, "2026-11": 2},
              "burn_up_chart": {"2026-10": 7}}
    rows, since = us.summarize(counts, NOV)
    assert [r["feature"] for r in rows] == [k for k, _ in us.FEATURES]
    by_key = {r["feature"]: r for r in rows}
    assert (by_key["burn_up_chart"]["count"],
            by_key["burn_up_chart"]["last"]) == (7, "2026-10")
    assert (by_key["age"]["count"], by_key["age"]["last"]) == (3, "2026-11")
    assert (by_key["delay"]["count"], by_key["delay"]["last"]) == (0, None)
    assert since == "2026-02"


def test_summarize_nothing_counted():
    rows, since = us.summarize({}, NOV)
    assert since is None and not any(r["count"] for r in rows)


def _get(settings):
    return lambda key: settings.get(key, "")


def test_option_flags_report_only_whether_something_is_set():
    settings = {"show_forecast": True, "show_status_tbr": False,
                "show_month_goal": True, "target_buy_rate": 2.0,
                "status_column": "#status", "progress_column": " ",
                "series_merge": [["A", "B"]], "color_total": "",
                "color_read": "#112233"}
    flags = dict(us.option_flags(_get(settings), ["total", "read"]))
    assert flags == {
        "forecast line": True, "TBR in the status bar": False,
        "monthly goal and records in its tooltip": True,
        "target purchase rate": True, "status column": True,
        "progress column": False, "merged series": True,
        "custom colors": True}
    plain = {"show_forecast": False, "show_status_tbr": False,
             "show_month_goal": False, "target_buy_rate": None,
             "status_column": "", "progress_column": "",
             "series_merge": [], "color_total": ""}
    assert not any(on for _label, on in us.option_flags(
        _get(plain), ["total"]))


def test_report_text_lists_every_feature_and_the_settings():
    counts = {"burn_up_chart": {"2026-10": 7, "2026-11": 7},
              "age": {"2026-02": 1}}
    flags = [("forecast line", True), ("status column", False)]
    text = us.report_text(counts, NOV, flags, "1.10.0")
    lines = text.split("\n")
    assert lines[0] == "Reading Progress 1.10.0 - usage summary"
    assert lines[1] == ("Counted on this computer in the last 12 months "
                        "(first count: 2026-02). Nothing is sent anywhere.")
    assert lines[3].split() == ["Feature", "Opened", "Last", "month"]
    assert "Burn-up chart" in lines[4] and lines[4].split()[-2:] == [
        "14", "2026-11"]
    assert lines[-3].startswith("Not opened: Status-bar button")
    assert lines[-1] == ("Settings in use: forecast line yes, "
                         "status column no")


def test_report_text_without_counts_or_unused_features():
    text = us.report_text({}, NOV, [], "1.10.0")
    assert "(first count" not in text
    assert "Settings in use: " in text
    everything = {key: {"2026-11": 1} for key, _ in us.FEATURES}
    assert "Not opened: none" in us.report_text(everything, NOV, [], "1")


def test_report_text_holds_nothing_but_counts_labels_and_months():
    # The text must not carry anything from the library: only the known
    # labels, numbers, months and the fixed sentences.
    counts = {key: {"2026-11": 3} for key, _ in us.FEATURES}
    flags = us.option_flags(
        _get({"show_forecast": True, "target_buy_rate": 2.0,
              "status_column": "#my_secret_column"}), [])
    text = us.report_text(counts, NOV, flags, "1.10.0")
    assert "my_secret_column" not in text and "#" not in text
    for line in text.split("\n")[4:4 + len(us.FEATURES)]:
        assert re.fullmatch(r".+? +\d+  (\d{4}-\d{2}|-)", line)


@pytest.mark.parametrize("feature", [k for k, _ in us.FEATURES])
def test_every_feature_can_be_recorded(feature):
    assert us.record({}, feature, NOV) == {feature: {"2026-11": 1}}
