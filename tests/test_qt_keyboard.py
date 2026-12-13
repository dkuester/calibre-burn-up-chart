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
from PyQt6.QtWidgets import QPushButton, QTableWidget, QToolTip  # noqa: E402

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
