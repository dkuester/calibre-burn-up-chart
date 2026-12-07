"""Messages and selections of the settings and quality dialogs
(dialog_logic.py)."""

import pytest
from dialog_logic import (
    column_pending,
    column_state,
    column_state_message,
    column_warning_problems,
    describe_series_problem,
    merge_group,
    numbers_text,
    series_group_warning,
    signed_text,
    unmerged_variants,
)


def _tr(text):
    return text


# --- quality dialog -------------------------------------------------------

def test_numbers_text_formats_volumes():
    assert numbers_text([1.0, 2.0, 2.5]) == "1, 2, 2.5"


def test_numbers_text_can_be_limited():
    assert numbers_text([1.0, 2.0, 3.0, 4.0], 2) == "1, 2, …"
    assert numbers_text([1.0, 2.0], 2) == "1, 2"
    assert numbers_text([1.0, 2.0], 5) == "1, 2"


@pytest.mark.parametrize("value, sep, expected", [
    (3, ".", "+3.0"), (3.5, ",", "+3,5"), (-3.5, ",", "\u22123,5"),
    (0, ".", "+0.0"), (-0.06, ".", "\u22120.1"),
    # tiny values read "< 0.1" (pace_number); the sign rounds to one decimal
    (-0.04, ".", "+< 0.1"), (0.04, ",", "+< 0,1"),
])
def test_signed_text(value, sep, expected):
    assert signed_text(value, sep) == expected


def test_describe_name_variants():
    problem = {"kind": "name_variants", "series": ["a", "b", "c"]}
    assert describe_series_problem(problem, _tr) == "{count} names".format(
        count=3)


def test_describe_duplicate_index():
    problem = {"kind": "duplicate_index", "indices": [2.0, 3.0]}
    assert describe_series_problem(problem, _tr) == \
        "Volume 2, 3 more than once"


def test_describe_gap_with_limit():
    problem = {"kind": "gap", "indices": [1.0, 2.0, 3.0], "max_read": 5.0}
    assert describe_series_problem(problem, _tr, limit=2) == \
        "Volume 1, 2, … unread, read up to 5"


def test_unmerged_variants_keeps_the_selected_unmerged_ones_once():
    a = {"kind": "name_variants", "series": ["x", "X"], "display": "x"}
    b = {"kind": "name_variants", "series": ["y", "Y"], "display": "y"}
    gap = {"kind": "gap", "indices": [1.0], "max_read": 2.0}
    assert unmerged_variants([a, a, gap, b], merged=[b]) == [a]
    assert unmerged_variants([], merged=[]) == []


def test_unmerged_variants_compares_by_identity():
    a = {"kind": "name_variants", "series": ["x", "X"], "display": "x"}
    same_content = dict(a)
    assert unmerged_variants([same_content], merged=[a]) == [same_content]


def test_merge_group_starts_with_the_displayed_name():
    problem = {"display": "Dune", "series": ["dune", "Dune", "DUNE"]}
    assert merge_group(problem) == ["Dune", "dune", "DUNE"]


# --- settings dialog ------------------------------------------------------

def test_no_series_group_warning_without_problems():
    assert series_group_warning({"single": [], "repeated": []}, _tr) == ""


def test_series_group_warning_lists_each_kind():
    text = series_group_warning(
        {"single": ["A", "B"], "repeated": ["C"]}, _tr)
    assert text.splitlines() == [
        "Lines with only one name are ignored: A, B",
        "Names in more than one line only count for the first: C",
    ]


def test_series_group_warning_single_kind():
    assert series_group_warning(
        {"single": [], "repeated": ["C"]}, _tr) == \
        "Names in more than one line only count for the first: C"


TYPES = {"#gelesen": "bool", "#last_read": "datetime", "#pages": "int"}


def test_column_warning_problems_none_when_all_usable():
    assert column_warning_problems(
        TYPES, "#gelesen", "#last_read", "#pages") == []


def test_column_warning_problems_adds_the_pages_problem():
    problems = column_warning_problems(
        TYPES, "#gelesen", "#last_read", "#gelesen")
    assert len(problems) == 1
    assert problems[0][0] == "#gelesen"


def test_column_warning_problems_lists_read_columns_first():
    problems = column_warning_problems(
        TYPES, "#missing", "#last_read", "#gone")
    assert [p[0] for p in problems] == ["#missing", "#gone"]


@pytest.mark.parametrize("has_library, keys, pending, expected", [
    (False, [], False, "no_library"),
    (False, ["#x"], True, "no_library"),
    (True, ["#x"], True, "exists"),
    (True, [], True, "pending"),
    (True, [], False, "free"),
])
def test_column_state(has_library, keys, pending, expected):
    assert column_state(has_library, "#x", keys, pending) == expected


def test_column_state_messages():
    assert column_state_message("no_library", "#x", _tr) == \
        "Only available while a library is open."
    assert column_state_message("exists", "#x", _tr) == \
        "Column #x exists in this library."
    assert column_state_message("pending", "#x", _tr) == \
        "Column #x created. Restart calibre to see it."
    assert column_state_message("free", "#x", _tr) == ""


def test_column_pending_reads_the_labels():
    rows = [("days_in_tbr",), ("other",)]
    assert column_pending(lambda sql: rows, "days_in_tbr") is True
    assert column_pending(lambda sql: rows, "loan") is False


def test_column_pending_asks_for_the_labels():
    seen = []

    def execute(sql):
        seen.append(sql)
        return []

    assert column_pending(execute, "x") is False
    assert seen == ["SELECT label FROM custom_columns"]


def test_column_pending_is_false_when_the_query_fails():
    def execute(sql):
        raise RuntimeError("no database")

    assert column_pending(execute, "x") is False
