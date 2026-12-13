"""Tests for the Qt-free chart helpers in chart_common."""

import re
from datetime import date

import chart_common as cc
import pytest


def test_nice_step():
    assert cc.nice_step(0) == 1
    assert cc.nice_step(50) == 10
    assert cc.nice_step(100) == 20


def test_compute_y_axis():
    assert cc.compute_y_axis(0) == (1, 1)
    assert cc.compute_y_axis(50) == (10, 50)
    assert cc.compute_y_axis(96) == (20, 100)
    assert cc.compute_y_axis(210) == (50, 250)
    assert cc.compute_y_axis(1000) == (200, 1000)


def test_integer_axis_has_whole_steps():
    # Without integer=True these give steps of 2.5, 0.25 and 0.5, whose
    # labels were truncated to "0, 2, 5, 7, …" and "0, 0, 0, 1, …".
    assert cc.compute_y_axis(11, integer=True) == (5, 15)
    assert cc.compute_y_axis(1.1, integer=True) == (1, 2)
    assert cc.compute_y_axis(2.2, integer=True) == (1, 3)
    assert cc.compute_y_axis(96, integer=True) == (20, 100)
    assert cc.compute_y_axis(0, integer=True) == (1, 1)
    for value in (0.3, 1.1, 2.2, 7.3, 11, 12.5, 37, 96, 480, 1234):
        step, _y_max = cc.compute_y_axis(value, integer=True)
        assert step == int(step) and step >= 1


def test_axis_ticks():
    assert cc.axis_ticks(10, 2) == [0, 2, 4, 6, 8, 10]
    assert cc.axis_ticks(0.75, 0.25) == [0, 0.25, 0.5, 0.75]
    assert cc.axis_ticks(7.3, 2) == [0, 2, 4, 6]
    ticks = cc.axis_ticks(1.0, 0.1)
    assert len(ticks) == 11 and ticks[-1] == pytest.approx(1.0)


def test_tick_decimals_and_format():
    assert cc.tick_decimals(5) == 0
    assert cc.tick_decimals(2.5) == 1
    assert cc.tick_decimals(0.25) == 2
    assert cc.tick_decimals(1 / 3) == 3
    assert cc.format_number(1.5, 1, ',') == '1,5'
    assert cc.format_number(1.25, 2) == '1.25'
    assert cc.format_number(7, 0, ',') == '7'


def test_compute_y_axis_small_value():
    step, y_max = cc.compute_y_axis(1)
    assert step == pytest.approx(0.2)
    assert y_max == pytest.approx(1.0)


def test_year_tick_step():
    assert cc.year_tick_step(3) == 1
    assert cc.year_tick_step(5) == 1
    assert cc.year_tick_step(5.5) == 2
    assert cc.year_tick_step(15) == 2
    assert cc.year_tick_step(15.5) == 5
    assert cc.year_tick_step(40) == 5
    assert cc.year_tick_step(41) == 10


def test_zoom_view_in_narrows_and_scales_y():
    fit_x_min = date(2024, 1, 1)
    fit_x_max = date(2025, 1, 1)  # 366 days
    nx_min, nx_max, ny_max = cc.zoom_view(
        fit_x_min, fit_x_max, 100.0,
        fit_x_min, fit_x_max, 100.0, fx=0.5, factor=1.25)
    assert nx_min >= fit_x_min
    assert nx_max <= fit_x_max
    assert (nx_max - nx_min).days < 366
    assert ny_max == pytest.approx(80.0)


def test_zoom_view_out_clamps_to_fit():
    fit_x_min = date(2024, 1, 1)
    fit_x_max = date(2025, 1, 1)
    result = cc.zoom_view(
        fit_x_min, fit_x_max, 100.0,
        fit_x_min, fit_x_max, 100.0, fx=0.5, factor=0.8)
    assert result == (fit_x_min, fit_x_max, 100.0)


def test_zoom_view_left_and_right_anchor():
    fit_x_min = date(2024, 1, 1)
    fit_x_max = date(2025, 1, 1)
    nx_min, _, _ = cc.zoom_view(
        fit_x_min, fit_x_max, 100.0,
        fit_x_min, fit_x_max, 100.0, fx=0.0, factor=1.25)
    assert nx_min == fit_x_min
    _, nx_max, _ = cc.zoom_view(
        fit_x_min, fit_x_max, 100.0,
        fit_x_min, fit_x_max, 100.0, fx=1.0, factor=1.25)
    assert nx_max == fit_x_max


def test_pan_view_clamps_to_fit():
    fit_x_min = date(2024, 1, 1)
    fit_x_max = date(2024, 4, 1)   # 91 days (leap-year Feb)
    view_min = date(2024, 2, 1)
    view_max = date(2024, 3, 1)    # 29-day window
    # pan far right -> pinned to the right edge
    nx_min, nx_max, ny_max = cc.pan_view(
        view_min, view_max, 50.0, fit_x_min, fit_x_max, shift_days=1000)
    assert nx_max == fit_x_max
    assert (nx_max - nx_min).days == (view_max - view_min).days
    assert ny_max == 50.0
    # pan far left -> pinned to the left edge
    nx_min, nx_max, _ = cc.pan_view(
        view_min, view_max, 50.0, fit_x_min, fit_x_max, shift_days=-1000)
    assert nx_min == fit_x_min
    assert (nx_max - nx_min).days == (view_max - view_min).days


def test_zoom_view_empty_fit_range():
    fit = date(2024, 1, 1)
    result = cc.zoom_view(fit, fit, 100.0, fit, fit, 100.0, fx=0.5, factor=0.8)
    assert result == (fit, fit, 100.0)


def test_zoom_view_left_clamp():
    # zooming out with the cursor right of the left edge pulls the window
    # past fit_x_min -> the left edge is clamped back to the fit range.
    fit_x_min = date(2024, 1, 1)
    fit_x_max = date(2025, 1, 1)          # 366 days
    view_min = date(2024, 1, 1)           # == fit_x_min
    view_max = date(2024, 7, 1)           # 182 days
    result = cc.zoom_view(
        view_min, view_max, 100.0,
        fit_x_min, fit_x_max, 100.0, fx=0.3, factor=0.8)
    assert result.x_min == fit_x_min            # clamped
    assert result.x_max < fit_x_max             # not a full fit
    assert (result.x_max - result.x_min).days == round(182 / 0.8)


def test_zoom_view_right_clamp():
    # zooming out with the cursor left of the right edge pulls the window
    # past fit_x_max -> the right edge is clamped back to the fit range.
    fit_x_min = date(2024, 1, 1)
    fit_x_max = date(2025, 1, 1)          # 366 days
    view_min = date(2024, 7, 1)
    view_max = date(2025, 1, 1)           # == fit_x_max, 184 days
    result = cc.zoom_view(
        view_min, view_max, 100.0,
        fit_x_min, fit_x_max, 100.0, fx=0.7, factor=0.8)
    assert result.x_max == fit_x_max            # clamped
    assert result.x_min > fit_x_min             # not a full fit
    assert (result.x_max - result.x_min).days == round(184 / 0.8)


def test_default_colors_keys_and_format():
    assert list(cc.DEFAULT_COLORS) == ['total', 'read', 'backlog', 'goal',
                                       'stable', 'soft', 'forecast']
    for value in cc.DEFAULT_COLORS.values():
        assert re.match(r'^#[0-9a-fA-F]{6}$', value)


def test_view_is_namedtuple():
    fit_x_min = date(2024, 1, 1)
    fit_x_max = date(2025, 1, 1)
    result = cc.zoom_view(
        fit_x_min, fit_x_max, 100.0,
        fit_x_min, fit_x_max, 100.0, fx=0.5, factor=0.8)
    assert result == (fit_x_min, fit_x_max, 100.0)   # tuple-compatible
    assert result.x_min == fit_x_min                   # named fields
    assert result.x_max == fit_x_max
    assert result.y_max == 100.0


def test_is_dark_background():
    assert cc.is_dark_background((255, 255, 255)) is False
    assert cc.is_dark_background((200, 200, 200)) is False
    assert cc.is_dark_background((0, 0, 0)) is True
    assert cc.is_dark_background((40, 40, 40)) is True


def test_chrome_colors():
    light = cc.chrome_colors((255, 255, 255))
    dark = cc.chrome_colors((20, 20, 20))
    assert light['text'] == '#222222'
    assert light['box_bg'] == (255, 255, 255)
    assert dark['text'] == '#dddddd'
    assert dark['box_bg'] == (58, 58, 58)
    assert dark['grid'] == '#404040'


def test_delay_colors():
    light = cc.delay_colors((255, 255, 255))
    dark = cc.delay_colors((20, 20, 20))
    assert light['median'] == '#264653'
    assert dark['median'] == '#8fc3d9'


def test_resolve_series_colors():
    # no overrides -> theme defaults
    assert cc.resolve_series_colors(False, {})['goal'] == '#264653'
    assert cc.resolve_series_colors(True, {})['goal'] == '#8fc3d9'
    # empty-string override = follow theme
    assert cc.resolve_series_colors(True, {'goal': ''})['goal'] == '#8fc3d9'
    # explicit override wins
    assert cc.resolve_series_colors(True, {'goal': '#123456'})['goal'] == '#123456'
    # missing override key -> theme default
    assert cc.resolve_series_colors(True, {'goal': '#123456'})['total'] == '#b8b8b8'
    # light theme, explicit override
    assert cc.resolve_series_colors(False, {'total': '#000000'})['total'] == '#000000'


def test_export_filename():
    assert cc.export_filename('burn-up', date(2026, 10, 26)) == \
        'reading-progress-burn-up-2026-10-26.png'


def test_export_filename_defaults_to_today():
    name = cc.export_filename('delay')
    assert name == 'reading-progress-delay-{}.png'.format(
        date.today().isoformat())


def test_ensure_png_suffix():
    assert cc.ensure_png_suffix('/tmp/chart') == '/tmp/chart.png'
    assert cc.ensure_png_suffix('/tmp/chart.png') == '/tmp/chart.png'
    assert cc.ensure_png_suffix('/tmp/chart.PNG') == '/tmp/chart.PNG'


def test_years_before():
    assert cc.years_before(date(2026, 10, 26), 2) == date(2024, 10, 26)
    assert cc.years_before(date(2028, 2, 29), 5) == date(2023, 2, 28)


def test_fit_x_range_all():
    first, today, target = date(2010, 1, 31), date(2026, 10, 31), \
        date(2050, 9, 4)
    assert cc.fit_x_range(first, today, target, 'all') == (first, target)


def test_fit_x_range_unknown_key_means_all():
    first, today, target = date(2010, 1, 31), date(2026, 10, 31), \
        date(2050, 9, 4)
    assert cc.fit_x_range(first, today, target, 'bogus') == (first, target)


def test_fit_x_range_limited_ends_today():
    first, today, target = date(2010, 1, 31), date(2026, 10, 31), \
        date(2050, 9, 4)
    assert cc.fit_x_range(first, today, target, '2y') == \
        (date(2024, 10, 31), today)
    assert cc.fit_x_range(first, today, target, '5y') == \
        (date(2021, 10, 31), today)


def test_fit_x_range_never_before_first():
    first, today, target = date(2025, 6, 30), date(2026, 10, 31), \
        date(2050, 9, 4)
    assert cc.fit_x_range(first, today, target, '5y') == (first, today)


def test_visible_y_max():
    rows = [
        (date(2020, 1, 31), 10, 2, 8),
        (date(2024, 1, 31), 50, 30, 20),
        (date(2026, 1, 31), 60, 45, 15),
    ]
    assert cc.visible_y_max(rows, date(2023, 1, 1), date(2026, 12, 31)) == 60
    assert cc.visible_y_max(rows, date(2019, 1, 1), date(2021, 1, 1)) == 10
    # No row inside the window: fall back to all rows.
    assert cc.visible_y_max(rows, date(2027, 1, 1), date(2028, 1, 1)) == 60


def test_delay_unit():
    assert cc.delay_unit(0) == ('days', 1.0)
    assert cc.delay_unit(90) == ('days', 1.0)
    assert cc.delay_unit(91)[0] == 'months'
    assert cc.delay_unit(730) == ('months', pytest.approx(1 / 30.44))
    assert cc.delay_unit(731) == ('years', pytest.approx(1 / 365.25))


def test_covered_points_samples_along_segments():
    line = [(0, 50), (100, 50)]          # horizontal, 21 samples
    assert cc.covered_points((0, 0, 100, 100), [line]) == 21
    assert cc.covered_points((40, 40, 60, 60), [line]) == 5
    assert cc.covered_points((0, 60, 100, 100), [line]) == 0
    assert cc.covered_points((0, 0, 9, 9), [[(5, 5)]]) == 0


def test_legend_on_left():
    left, right = (0, 0, 50, 50), (150, 0, 200, 50)
    rising = [(0, 100), (200, 0)]        # ends in the top right
    falling = [(0, 0), (200, 100)]       # starts in the top left
    assert cc.legend_on_left(left, right, [rising]) is True
    assert cc.legend_on_left(left, right, [falling]) is False
    assert cc.legend_on_left(left, right, []) is True


def _valid_hex(text):
    return text.startswith("#") and len(text) == 7


def test_valid_series_colors_keeps_valid_overrides():
    result = cc.valid_series_colors(False, {"read": "#123456"}, _valid_hex)
    assert result["read"] == "#123456"
    assert result["total"] == cc.DEFAULT_COLORS["total"]
    assert set(result) == set(cc.DEFAULT_COLORS)


def test_valid_series_colors_replaces_invalid_ones_by_the_theme_default():
    overrides = {"read": "nonsense", "goal": "#12"}
    light = cc.valid_series_colors(False, overrides, _valid_hex)
    dark = cc.valid_series_colors(True, overrides, _valid_hex)
    assert light["read"] == cc.DEFAULT_COLORS["read"]
    assert light["goal"] == cc.DEFAULT_COLORS["goal"]
    assert dark["read"] == cc.DARK_DEFAULT_COLORS["read"]
    assert dark["goal"] == cc.DARK_DEFAULT_COLORS["goal"]


def test_valid_series_colors_without_overrides_uses_the_theme():
    assert cc.valid_series_colors(True, None, _valid_hex) == \
        cc.DARK_DEFAULT_COLORS
    assert cc.valid_series_colors(False, {}, _valid_hex) == cc.DEFAULT_COLORS


# --- Accessibility: WCAG 1.4.11 non-text contrast (>= 3:1) -----------------

def test_default_series_colors_have_enough_contrast():
    for colors, background in ((cc.DEFAULT_COLORS, "#ffffff"),
                               (cc.DARK_DEFAULT_COLORS, "#2b2b2b")):
        for key, color in colors.items():
            assert cc.contrast_ratio(color, background) >= 3.0, key


def test_delay_colors_have_enough_contrast():
    for dark, background in ((False, "#ffffff"), (True, "#2b2b2b")):
        for key, color in cc.DELAY_COLORS[dark].items():
            assert cc.contrast_ratio(color, background) >= 3.0, key


def test_read_and_backlog_differ_in_lightness():
    """Not only in hue, so they stay apart for red-green color blindness."""
    for colors in (cc.DEFAULT_COLORS, cc.DARK_DEFAULT_COLORS):
        assert cc.contrast_ratio(colors["read"], colors["backlog"]) >= 1.5


def test_contrast_ratio_extremes():
    assert round(cc.contrast_ratio("#000000", "#ffffff")) == 21
    assert cc.contrast_ratio("#777777", "#777777") == 1.0


# --- Accessibility: markers and text size ----------------------------------

def test_markers_are_spread_over_the_visible_points():
    xs = list(range(100))
    picked = cc.marker_indexes(xs, 20, 80, count=10)
    assert len(picked) == 10
    assert picked[0] == 20 and picked[-1] == 80
    assert picked == sorted(picked)
    assert all(20 <= xs[i] <= 80 for i in picked)


def test_few_points_all_get_a_marker():
    assert cc.marker_indexes([5, 10, 15], 0, 100) == [0, 1, 2]
    assert cc.marker_indexes([5, 10, 15], 6, 14) == [1]
    assert cc.marker_indexes([], 0, 10) == []


def test_marker_shapes_differ_per_series():
    assert len({cc.MARKER_TOTAL, cc.MARKER_READ, cc.MARKER_BACKLOG}) == 3


@pytest.mark.parametrize("app, system, expected", [
    (13, 13, 1.0), (9, 13, 1.0), (16, 13, 1.23), (18, 9, 2.0),
    (40, 9, cc.MAX_FONT_SCALE), (0, 13, 1.0), (13, 0, 1.0),
    (-1, 13, 1.0),
])
def test_font_scale(app, system, expected):
    assert cc.font_scale(app, system) == expected


def test_low_contrast_keys_names_the_colors_that_are_hard_to_see():
    colors = {"a": "#ffffff", "b": "#000000", "c": "#eeeeee", "d": "nope"}
    assert cc.low_contrast_keys(colors, "#ffffff") == ["a", "c"]
    assert cc.low_contrast_keys(colors, "#ffffff", minimum=1.0) == []
    assert cc.low_contrast_keys({}, "#ffffff") == []


def test_the_default_colors_pass_on_usual_backgrounds():
    assert cc.low_contrast_keys(cc.DEFAULT_COLORS, "#ececec") == []
    assert cc.low_contrast_keys(cc.DARK_DEFAULT_COLORS, "#2b2b2b") == []
