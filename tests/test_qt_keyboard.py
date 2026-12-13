"""Keyboard control and the table view of the bar charts (WCAG 2.1.1).

Drives the dialogs with simulated key events (offscreen PyQt6, see
``test_qt_smoke.py``). Skipped without PyQt6.
"""

import pytest

pytest.importorskip("PyQt6")
import qt_dialogs as dialogs  # noqa: E402
import qt_support  # noqa: E402
from PyQt6.QtCore import Qt  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import (  # noqa: E402
    QLabel,
    QPushButton,
    QTableWidget,
    QToolTip,
)

TAB = Qt.FocusReason.TabFocusReason
MOUSE = Qt.FocusReason.MouseFocusReason

BAR_CHARTS = [
    pytest.param(dialogs.age, "books ·", id="age"),
    pytest.param(dialogs.series_backlog, "% of the TBR", id="series"),
    pytest.param(dialogs.tags, "% unread", id="tags"),
]


@pytest.fixture
def shown(monkeypatch):
    """The texts QToolTip was asked to show (``None`` = hidden)."""
    texts = []
    monkeypatch.setattr(
        QToolTip, "showText",
        staticmethod(lambda pos, text, widget=None, *rest:
                     texts.append(text)))
    monkeypatch.setattr(QToolTip, "hideText",
                        staticmethod(lambda: texts.append(None)))
    return texts


def _open(dialog):
    del qt_support.ERRORS[:]
    dialog.resize(1000, 650)
    dialog.show()
    QTest.qWaitForWindowExposed(dialog)
    return dialog


def _focus(chart, reason=TAB):
    chart.clearFocus()
    chart.setFocus(reason)


def _key(chart, key, modifier=Qt.KeyboardModifier.NoModifier):
    QTest.keyClick(chart, key, modifier)


def _last(shown):
    return [t for t in shown if t][-1]


@pytest.mark.parametrize("build, needle", BAR_CHARTS)
def test_tab_focus_selects_the_first_bar_and_says_what_it_is(
        qt, shown, build, needle):
    dialog = _open(build(qt))
    chart = dialog.chart
    del shown[:]
    _focus(chart)
    assert needle in _last(shown)
    assert chart.accessibleDescription() == _last(shown)
    assert qt_support.ERRORS == []
    dialog.close()


@pytest.mark.parametrize("build, needle", BAR_CHARTS)
def test_a_click_into_the_chart_does_not_open_a_tooltip(
        qt, shown, build, needle):
    dialog = _open(build(qt))
    chart = dialog.chart
    del shown[:]
    _focus(chart, MOUSE)
    assert [t for t in shown if t] == []
    dialog.close()


@pytest.mark.parametrize("build, needle", BAR_CHARTS)
def test_arrows_home_and_end_move_through_the_bars(qt, shown, build,
                                                    needle):
    dialog = _open(build(qt))
    chart = dialog.chart
    _focus(chart)
    first = _last(shown)
    _key(chart, Qt.Key.Key_Right)
    second = _last(shown)
    assert second != first
    _key(chart, Qt.Key.Key_Left)
    assert _last(shown) == first
    _key(chart, Qt.Key.Key_End)
    last = _last(shown)
    assert last != first
    _key(chart, Qt.Key.Key_Right)           # stops at the end
    assert _last(shown) == last
    _key(chart, Qt.Key.Key_Home)
    assert _last(shown) == first
    _key(chart, Qt.Key.Key_Down)
    assert _last(shown) == second
    _key(chart, Qt.Key.Key_Up)
    assert _last(shown) == first
    assert qt_support.ERRORS == []
    dialog.close()


@pytest.mark.parametrize("build, needle", BAR_CHARTS)
def test_the_current_bar_is_highlighted_and_framed(qt, shown, build,
                                                    needle):
    dialog = _open(build(qt))
    chart = dialog.chart
    plain = chart.grab().toImage()
    _focus(chart)
    assert chart.grab().toImage() != plain
    _key(chart, Qt.Key.Key_End)
    assert chart.grab().toImage() != plain
    assert qt_support.ERRORS == []
    dialog.close()


@pytest.mark.parametrize("build, needle", BAR_CHARTS)
def test_enter_and_space_show_the_books_like_a_click(qt, shown, build,
                                                      needle):
    clicked = []
    dialog = _open(build(qt, on_show=clicked.append))
    chart = dialog.chart
    _focus(chart)
    _key(chart, Qt.Key.Key_Return)
    assert len(clicked) == 1
    assert clicked[0] and all(isinstance(i, int) for i in clicked[0])
    assert not dialog.isVisible()

    clicked2 = []
    dialog = _open(build(qt, on_show=clicked2.append))
    _focus(dialog.chart)
    _key(dialog.chart, Qt.Key.Key_Space)
    assert len(clicked2) == 1


@pytest.mark.parametrize("build, needle", BAR_CHARTS)
def test_enter_without_a_selection_and_other_keys_do_nothing(
        qt, shown, build, needle):
    clicked = []
    dialog = _open(build(qt, on_show=clicked.append))
    chart = dialog.chart
    _focus(chart, MOUSE)
    _key(chart, Qt.Key.Key_Return)
    _key(chart, Qt.Key.Key_A)
    _key(chart, Qt.Key.Key_Plus)            # zoom does not exist here
    assert clicked == []
    assert dialog.isVisible()
    dialog.close()


@pytest.mark.parametrize("build, needle", BAR_CHARTS)
def test_leaving_the_chart_clears_the_selection(qt, shown, build, needle):
    dialog = _open(build(qt))
    chart = dialog.chart
    _focus(chart)
    del shown[:]
    chart.clearFocus()
    assert None in shown
    assert chart._kb_index is None
    dialog.close()


def test_age_chart_skips_empty_bars(qt, shown):
    dialog = _open(dialogs.age(qt))
    chart = dialog.chart
    _focus(chart)
    for _ in range(len(chart.buckets) + 2):
        _key(chart, Qt.Key.Key_Right)
        assert chart.buckets[chart._kb_index]
    dialog.close()


@pytest.mark.parametrize("build, needle", BAR_CHARTS)
def test_the_table_has_a_row_per_bar(qt, shown, monkeypatch, build, needle):
    dialog = _open(build(qt))
    chart = dialog.chart
    headers, rows = chart.table_headers(), chart.table_rows()
    assert rows and all(len(r) == len(headers) for r in rows)

    tables = []
    module = qt.load("chart_dialog")
    monkeypatch.setattr(module.ChartTableDialog, "exec",
                        lambda self: tables.append(self))
    button = [b for b in dialog.findChildren(QPushButton)
              if b.text().replace("&", "") == "Data as table"][0]
    button.click()
    assert len(tables) == 1
    table = tables[0].table
    assert isinstance(table, QTableWidget)
    assert table.rowCount() == len(rows)
    assert table.columnCount() == len(headers)
    assert table.accessibleName() == chart.accessibleName()
    assert tables[0].windowTitle() == chart.accessibleName()
    dialog.close()


def test_table_cells_sort_by_their_number(qt):
    module = qt.load("chart_dialog")
    dialog = module.ChartTableDialog(
        "T", ["Name", "Count"], [["a", (" 9", 9)], ["b", ("10", 10)]])
    table = dialog.table
    table.sortItems(1, Qt.SortOrder.AscendingOrder)
    assert [table.item(r, 0).text() for r in range(2)] == ["a", "b"]
    table.sortItems(1, Qt.SortOrder.DescendingOrder)
    assert [table.item(r, 0).text() for r in range(2)] == ["b", "a"]


# --- time series: burn-up, rates and the delay scatter plot ---------------

TIME_CHARTS = [
    pytest.param(dialogs.burn_up, "Total:", id="burn-up"),
    pytest.param(dialogs.rates, "Added:", id="rates"),
    pytest.param(dialogs.delay, "days until read", id="delay"),
]


@pytest.mark.parametrize("build, needle", TIME_CHARTS)
def test_time_chart_cursor_moves_and_shows_the_item(qt, shown, build,
                                                    needle):
    dialog = _open(build(qt))
    chart = dialog.chart
    del shown[:]
    _focus(chart)
    first = _last(shown)
    assert needle in first
    assert chart.accessibleDescription() == first
    _key(chart, Qt.Key.Key_Right)
    assert _last(shown) != first
    _key(chart, Qt.Key.Key_Left)
    assert _last(shown) == first
    _key(chart, Qt.Key.Key_End)
    last = _last(shown)
    assert last != first
    _key(chart, Qt.Key.Key_Right)
    assert _last(shown) == last
    _key(chart, Qt.Key.Key_PageUp)
    assert _last(shown) != last
    _key(chart, Qt.Key.Key_Home)
    assert _last(shown) == first
    _key(chart, Qt.Key.Key_PageDown)
    assert _last(shown) != first
    assert qt_support.ERRORS == []
    dialog.close()


@pytest.mark.parametrize("build, needle", TIME_CHARTS)
def test_time_chart_frames_the_current_item(qt, shown, build, needle):
    dialog = _open(build(qt))
    chart = dialog.chart
    plain = chart.grab().toImage()
    _focus(chart)
    framed = chart.grab().toImage()
    assert framed != plain
    _key(chart, Qt.Key.Key_End)
    assert chart.grab().toImage() != framed
    assert qt_support.ERRORS == []
    dialog.close()


@pytest.mark.parametrize("build, needle", TIME_CHARTS)
def test_time_chart_table_has_a_row_per_item(qt, shown, build, needle):
    dialog = _open(build(qt))
    chart = dialog.chart
    headers, rows = chart.table_headers(), chart.table_rows()
    assert rows and all(len(r) == len(headers) for r in rows)
    module = qt.load("chart_dialog")
    shown_table = module.ChartTableDialog(chart.accessibleName(), headers,
                                          rows)
    assert shown_table.table.rowCount() == len(rows)
    assert [b for b in dialog.findChildren(QPushButton)
            if b.text().replace("&", "") == "Data as table"]
    dialog.close()


@pytest.mark.parametrize("build", [dialogs.burn_up, dialogs.rates,
                                   dialogs.delay],
                         ids=["burn-up", "rates", "delay"])
def test_a_new_time_range_drops_the_cursor(qt, shown, build):
    dialog = _open(build(qt))
    chart = dialog.chart
    _focus(chart)
    assert chart._kb_index is not None
    chart.set_time_range("2y")
    assert chart._kb_index is None
    _key(chart, Qt.Key.Key_Right)           # and the chart still works
    assert qt_support.ERRORS == []
    dialog.close()


@pytest.mark.parametrize("build", [dialogs.burn_up, dialogs.delay],
                         ids=["burn-up", "delay"])
def test_zoom_pan_and_reset_by_keyboard(qt, shown, build):
    dialog = _open(build(qt))
    chart = dialog.chart
    _focus(chart)
    assert chart._view is None
    for _step in range(4):
        _key(chart, Qt.Key.Key_Plus)
    zoomed = chart._view
    assert zoomed is not None
    assert (zoomed.x_max - zoomed.x_min) < (
        chart._fit_x_range()[1] - chart._fit_x_range()[0]
        if build is dialogs.burn_up
        else chart._fit_view().x_max - chart._fit_view().x_min)
    assert chart._kb_valid(chart._kb_index)     # the cursor stays in view

    _key(chart, Qt.Key.Key_Right, Qt.KeyboardModifier.ShiftModifier)
    panned = chart._view
    assert panned.x_min > zoomed.x_min
    _key(chart, Qt.Key.Key_Left, Qt.KeyboardModifier.ShiftModifier)
    assert chart._view.x_min == zoomed.x_min
    assert chart._kb_valid(chart._kb_index)

    _key(chart, Qt.Key.Key_Minus)
    assert (chart._view is None
            or chart._view.x_max - chart._view.x_min
            > zoomed.x_max - zoomed.x_min)
    _key(chart, Qt.Key.Key_0)
    assert chart._view is None
    assert qt_support.ERRORS == []
    dialog.close()


def test_burn_up_zoom_without_a_cursor_zooms_to_the_middle(qt, shown):
    dialog = _open(dialogs.burn_up(qt))
    chart = dialog.chart
    _focus(chart, MOUSE)
    assert chart._kb_index is None
    _key(chart, Qt.Key.Key_Equal)
    assert chart._view is not None
    dialog.close()


def test_rates_chart_ignores_zoom_keys(qt, shown):
    dialog = _open(dialogs.rates(qt))
    chart = dialog.chart
    _focus(chart)
    before = _last(shown)
    _key(chart, Qt.Key.Key_Plus)
    _key(chart, Qt.Key.Key_Left, Qt.KeyboardModifier.ShiftModifier)
    assert _last(shown) == before
    assert qt_support.ERRORS == []
    dialog.close()


def test_delay_enter_shows_the_book(qt, shown):
    clicked = []
    dialog = _open(dialogs.delay(qt, on_show=clicked.append))
    chart = dialog.chart
    _focus(chart)
    text = _last(shown)
    _key(chart, Qt.Key.Key_Return)
    assert len(clicked) == 1 and len(clicked[0]) == 1
    assert f"Book {clicked[0][0]}" in text
    assert not dialog.isVisible()


@pytest.mark.parametrize("build", [dialogs.burn_up, dialogs.rates,
                                   dialogs.delay, dialogs.age,
                                   dialogs.series_backlog, dialogs.tags],
                         ids=["burn-up", "rates", "delay", "age", "series",
                              "tags"])
def test_every_chart_dialog_explains_the_keyboard(qt, build):
    dialog = build(qt)
    texts = [label.text() for label in dialog.findChildren(QLabel)]
    assert any("arrow keys" in t or "\u2190/\u2192" in t for t in texts)
    dialog.close()
