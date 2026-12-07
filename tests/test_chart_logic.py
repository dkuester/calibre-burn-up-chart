"""Geometry and hit-testing of the chart dialogs (chart_logic.py)."""

from datetime import date, timedelta

import export_reading_status as ers
import pytest
from chart_common import View, compute_y_axis
from chart_logic import (
    PlotScale,
    column_widths,
    cursor_fraction,
    fit_view,
    is_click,
    nearest_by_x,
    nearest_by_xy,
    pace_table_data,
    pan_shift_days,
    percent_text,
    slot_index,
    span_at,
    table_width,
)


class Rect:
    """The few QRectF methods PlotScale uses."""

    def __init__(self, left, top, width, height):
        self._l, self._t, self._w, self._h = left, top, width, height

    def left(self):
        return self._l

    def width(self):
        return self._w

    def height(self):
        return self._h

    def bottom(self):
        return self._t + self._h


def test_plot_scale_maps_dates_and_values():
    scale = PlotScale(Rect(50, 10, 400, 200), date(2024, 1, 1), 100, 20)
    assert scale.date_to_x(date(2024, 1, 1)) == 50
    assert scale.date_to_x(date(2024, 1, 1) + timedelta(days=50)) == 250
    assert scale.date_to_x(date(2024, 1, 1) + timedelta(days=100)) == 450
    assert scale.value_to_y(0) == 210
    assert scale.value_to_y(10) == 110
    assert scale.value_to_y(20) == 10


def test_plot_scale_keeps_the_given_fields():
    plot = Rect(0, 0, 10, 10)
    scale = PlotScale(plot, date(2024, 1, 1), 5, 7)
    assert (scale.plot, scale.x_min, scale.x_days, scale.y_max) == (
        plot, date(2024, 1, 1), 5, 7)


ROWS = [(date(2024, 1, 1), "a"), (date(2024, 1, 2), "b"),
        (date(2024, 1, 3), "c")]


def _x(row):
    return {"a": 10.0, "b": 20.0, "c": 30.0}[row[1]]


def test_nearest_by_x_picks_the_closest_within_radius():
    assert nearest_by_x(ROWS, _x, 21.0, 14.0) == ROWS[1]
    assert nearest_by_x(ROWS, _x, 29.0, 14.0) == ROWS[2]


def test_nearest_by_x_needs_to_be_strictly_inside_the_radius():
    assert nearest_by_x(ROWS, _x, 24.0, 4.0) is None
    assert nearest_by_x(ROWS, _x, 100.0, 14.0) is None
    assert nearest_by_x([], _x, 10.0, 14.0) is None


def test_nearest_by_x_keeps_the_first_of_equal_distances():
    assert nearest_by_x(ROWS, _x, 15.0, 14.0) == ROWS[0]


POINTS = [("p1", 10.0, 10.0), ("p2", 12.0, 30.0), ("p3", 100.0, 100.0)]


def _xy(point):
    return point[1], point[2]


def test_nearest_by_xy_uses_the_euclidean_distance():
    assert nearest_by_xy(POINTS, _xy, 11.0, 12.0, 14.0) == POINTS[0]
    assert nearest_by_xy(POINTS, _xy, 12.0, 28.0, 14.0) == POINTS[1]


def test_nearest_by_xy_outside_radius_or_empty():
    assert nearest_by_xy(POINTS, _xy, 50.0, 50.0, 14.0) is None
    assert nearest_by_xy([], _xy, 0.0, 0.0, 14.0) is None
    # exactly on the radius does not count
    assert nearest_by_xy([("p", 3.0, 4.0)], _xy, 0.0, 0.0, 5.0) is None


def test_fit_view_adds_a_margin_and_a_nice_y_axis():
    view = fit_view(date(2024, 1, 1), date(2024, 12, 31), 37, 1.0,
                    integer=True, margin_share=0.02)
    margin = timedelta(days=int(365 * 0.02))
    assert view == View(date(2024, 1, 1) - margin,
                        date(2024, 12, 31) + margin,
                        compute_y_axis(37, integer=True)[1])


def test_fit_view_margin_is_at_least_a_day():
    view = fit_view(date(2024, 1, 1), date(2024, 1, 1), 5, 1.0,
                    integer=True, margin_share=0.02)
    assert view.x_min == date(2023, 12, 31)
    assert view.x_max == date(2024, 1, 2)


def test_fit_view_scales_the_maximum_and_never_uses_less_than_one():
    scaled = fit_view(date(2024, 1, 1), date(2024, 2, 1), 100, 0.5,
                      integer=False, margin_share=0.02)
    assert scaled.y_max == compute_y_axis(50.0, integer=False)[1]
    tiny = fit_view(date(2024, 1, 1), date(2024, 2, 1), 0, 2.0,
                    integer=True, margin_share=0.02)
    assert tiny.y_max == compute_y_axis(2.0, integer=True)[1]


@pytest.mark.parametrize("x, expected", [
    (50, 0.0), (150, 0.5), (250, 1.0), (0, 0.0), (999, 1.0),
])
def test_cursor_fraction_is_clamped(x, expected):
    assert cursor_fraction(x, 50, 200) == expected


def test_pan_shift_days_follows_the_drag_backwards():
    assert pan_shift_days(100, 200, 400) == -50.0
    assert pan_shift_days(-40, 200, 400) == 20.0
    assert pan_shift_days(0, 200, 400) == 0


@pytest.mark.parametrize("x_days, width", [(0, 400), (-5, 400), (200, 0)])
def test_pan_shift_days_without_a_usable_axis(x_days, width):
    assert pan_shift_days(10, x_days, width) is None


class Pos:
    """The two QPointF methods is_click uses."""

    def __init__(self, x, y):
        self._x, self._y = x, y

    def x(self):
        return self._x

    def y(self):
        return self._y


def test_is_click_only_for_a_tiny_movement():
    assert is_click(Pos(10, 10), Pos(11, 12), 4.0) is True
    assert is_click(Pos(10, 10), Pos(10, 10), 4.0) is True
    assert is_click(Pos(10, 10), Pos(12, 12), 4.0) is False
    assert is_click(Pos(10, 10), Pos(30, 10), 4.0) is False


@pytest.mark.parametrize("offset, expected", [
    (0, 0), (9.9, 0), (10, 1), (25, 2), (39.9, 3), (40, None),
    (-0.5, None), (400, None),
])
def test_slot_index(offset, expected):
    assert slot_index(offset, 10.0, 4) == expected


def test_slot_index_without_slots():
    assert slot_index(5, 10.0, 0) is None
    assert slot_index(5, 0.0, 3) is None


SPANS = [(1, 0.0, 10.0), (2, 12.0, 22.0), (3, 24.0, 34.0)]


@pytest.mark.parametrize("x, expected", [
    (0, 1), (9.9, 1), (10, None), (11, None), (12, 2), (30, 3),
    (34, None), (-1, None),
])
def test_span_at(x, expected):
    assert span_at(x, SPANS) == expected


def test_span_at_without_spans():
    assert span_at(5, []) is None


@pytest.mark.parametrize("part, whole, expected", [
    (1, 3, "33"), (2, 3, "67"), (0, 5, "0"), (5, 5, "100"), (1, 0, "–"),
    (3, None, "–"),
])
def test_percent_text(part, whole, expected):
    assert percent_text(part, whole, ".") == expected


def test_percent_text_uses_the_decimal_separator():
    assert percent_text(1, 8, ",") == "12"  # rounds half to even, no decimals


def _tr(text):
    return text


def test_pace_table_data_without_usable_rows():
    assert pace_table_data(_tr, [], [], date(2030, 1, 1), 0.5, None,
                           ".") == (None, None)
    assert pace_table_data(_tr, [(date(2024, 1, 1), 1, 0, 1)], [],
                           date(2030, 1, 1), 0.5, None, ".") == (None, None)


def test_pace_table_data_names_every_goal_once():
    rows = [(date(2024, 1, 1), 100, 20, 80),
            (date(2024, 2, 1), 110, 30, 80)]
    rates = ers.robust_rates([])
    rates.update(added=10.0, read=2.0)
    columns, table = pace_table_data(
        _tr, rows, rates, date(2030, 1, 1), 0.5, None, ".")
    assert columns == ["Only read more", "Only buy less",
                       "Mixed (buy → read)"]
    assert [label for label, _cells in table] == ["TBR = 0", "TBR = 40"]


def test_pace_table_data_with_a_purchase_target_has_one_column():
    rows = [(date(2024, 1, 1), 100, 20, 80),
            (date(2024, 2, 1), 110, 30, 80)]
    columns, table = pace_table_data(
        _tr, rows, ers.robust_rates([]), date(2030, 1, 1), 0.5, 2.0, ".")
    assert len(columns) == 1
    assert len(table) == 2


class FakeMetrics:
    """Font metrics: every character is 10 pixels wide."""

    def horizontalAdvance(self, text):
        return 10 * len(text)


def test_column_widths_use_the_widest_header_or_cell():
    columns = ["Read", "Buy", "Mixed"]
    rows = [("TBR = 0", ["a", "much longer", "x"]),
            ("TBR = 4", ["abcdef", "b", ""])]
    assert column_widths(FakeMetrics().horizontalAdvance, columns, rows) == [
        60, 110, 50]


def test_table_width_adds_label_columns_and_gaps():
    columns = ["Read", "Buy"]
    rows = [("TBR = 0", ["a", "b"]), ("TBR = 400", ["cc", "d"])]
    # label 90 + gap + 40 + gap + 30
    assert table_width(FakeMetrics().horizontalAdvance, columns, rows,
                       gap=8) == 90 + 8 + 40 + 8 + 30


def test_table_width_with_one_column_has_no_inner_gap():
    assert table_width(FakeMetrics().horizontalAdvance, ["abc"],
                       [("ab", ["x"])], gap=8) == 20 + 8 + 30
