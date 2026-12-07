"""Mouse interaction of the chart dialogs: tooltips, clicks, zoom, pan.

Drives the dialogs with simulated mouse events (offscreen PyQt6, see
``test_qt_smoke.py``). The tests look for the pixels where a tooltip
appears by sweeping the mouse over the chart, so they do not depend on
the chart's internal geometry.

Skipped without PyQt6 (``pip install -r requirements-qt.txt``).
"""

import pytest

pytest.importorskip("PyQt6")
import qt_dialogs as dialogs  # noqa: E402
import qt_support  # noqa: E402
from PyQt6.QtCore import QPoint, QPointF, Qt  # noqa: E402
from PyQt6.QtGui import QWheelEvent  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import QApplication, QToolTip  # noqa: E402

LEFT = Qt.MouseButton.LeftButton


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


def _open(dialog, width=1000, height=650):
    del qt_support.ERRORS[:]
    dialog.resize(width, height)
    dialog.show()
    QTest.qWaitForWindowExposed(dialog)
    return dialog


def _sweep(widget, shown, step=9):
    """``[(point, tooltip text)]`` for every point of a grid over
    ``widget`` where moving the mouse shows a tooltip."""
    hits = []
    for y in range(0, widget.height(), step):
        for x in range(0, widget.width(), step):
            del shown[:]
            QTest.mouseMove(widget, QPoint(x, y))
            texts = [t for t in shown if t]
            if texts:
                hits.append((QPoint(x, y), texts[-1]))
    return hits


def _image(widget):
    return widget.grab().toImage()


def _wheel(widget, point, delta):
    position = QPointF(point)
    QApplication.sendEvent(widget, QWheelEvent(
        position, widget.mapToGlobal(position), QPoint(0, 0),
        QPoint(0, delta), Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase,
        False))


def _center(widget):
    return QPoint(widget.width() // 2, widget.height() // 2)


# --- tooltips and clicks on bar charts ------------------------------------

BAR_CHARTS = [
    ("age", dialogs.age, "books ·", "Click to show them in calibre"),
    ("series", dialogs.series_backlog, "% of the TBR", "Click to show"),
    ("tags", dialogs.tags, "% unread", "Click to show"),
    ("years", dialogs.years, "", ""),
]


@pytest.mark.parametrize("name, build, needle, hint", BAR_CHARTS,
                         ids=[c[0] for c in BAR_CHARTS])
def test_bar_chart_tooltips_and_clicks(qt, shown, name, build, needle,
                                       hint):
    clicked = []
    dialog = _open(build(qt, on_show=clicked.append))
    chart = dialog.chart
    hits = _sweep(chart, shown)
    assert hits, "no bar reacts to the mouse"
    assert needle in hits[0][1]
    assert hint in hits[0][1]
    assert qt_support.ERRORS == []

    QTest.mouseClick(chart, LEFT, pos=hits[0][0])
    assert len(clicked) == 1
    assert clicked[0], "the click passes the book ids"
    assert all(isinstance(i, int) for i in clicked[0])
    assert not dialog.isVisible()       # the dialog closes before showing


@pytest.mark.parametrize("name, build, needle, hint", BAR_CHARTS,
                         ids=[c[0] for c in BAR_CHARTS])
def test_bar_chart_ignores_clicks_on_empty_space(qt, shown, name, build,
                                                 needle, hint):
    clicked = []
    dialog = _open(build(qt, on_show=clicked.append))
    QTest.mouseClick(dialog.chart, LEFT, pos=QPoint(2, 2))
    QTest.mouseClick(dialog.chart, Qt.MouseButton.RightButton,
                     pos=QPoint(5, 5))
    assert clicked == []
    assert dialog.isVisible()
    dialog.close()


@pytest.mark.parametrize("build", [dialogs.age, dialogs.series_backlog,
                                   dialogs.tags, dialogs.years],
                         ids=["age", "series", "tags", "years"])
def test_bar_chart_hover_highlight_follows_the_mouse(qt, shown, build):
    dialog = _open(build(qt))
    chart = dialog.chart
    hits = _sweep(chart, shown)
    plain = _image(chart)
    QTest.mouseMove(chart, hits[0][0])
    assert _image(chart) != plain           # the hovered bar is highlighted
    QTest.mouseMove(chart, QPoint(1, 1))
    QTest.mouseMove(chart, QPoint(1, 1))
    assert _image(chart) == plain
    dialog.close()


# --- burn-up chart ----------------------------------------------------------

def test_burn_up_tooltip_shows_the_snapshot(qt, shown):
    dialog = _open(dialogs.burn_up(qt))
    hits = _sweep(dialog.chart, shown)
    assert hits
    text = hits[0][1]
    assert "Total:" in text and "Read:" in text and "Backlog:" in text
    assert "%" in text
    dialog.close()


def test_burn_up_zoom_pan_and_reset(qt, shown):
    dialog = _open(dialogs.burn_up(qt))
    chart = dialog.chart
    fitted = _image(chart)

    _wheel(chart, _center(chart), 120)               # zoom in
    zoomed = _image(chart)
    assert zoomed != fitted

    QTest.mousePress(chart, LEFT, pos=_center(chart))
    QTest.mouseMove(chart, _center(chart) + QPoint(120, 0))
    QTest.mouseRelease(chart, LEFT, pos=_center(chart) + QPoint(120, 0))
    assert _image(chart) != zoomed                   # panned

    QTest.mouseDClick(chart, LEFT, pos=_center(chart))
    assert _image(chart) == fitted                   # back to the fit
    assert qt_support.ERRORS == []
    dialog.close()


def test_burn_up_zoom_out_never_leaves_the_fitted_view(qt):
    dialog = _open(dialogs.burn_up(qt))
    chart = dialog.chart
    fitted = _image(chart)
    _wheel(chart, _center(chart), -120)
    assert _image(chart) == fitted
    dialog.close()


# --- delay chart ------------------------------------------------------------

def test_delay_tooltip_names_the_book_and_click_shows_it(qt, shown):
    clicked = []
    dialog = _open(dialogs.delay(qt, on_show=clicked.append))
    chart = dialog.chart
    hits = _sweep(chart, shown, step=7)
    assert hits
    point, text = hits[0]
    assert "Book " in text
    assert "days until read" in text
    assert "Click to show it in calibre" in text

    QTest.mouseClick(chart, LEFT, pos=point)
    assert len(clicked) == 1 and len(clicked[0]) == 1
    assert f"Book {clicked[0][0]}" in text


def test_delay_dragging_does_not_count_as_a_click(qt, shown):
    clicked = []
    dialog = _open(dialogs.delay(qt, on_show=clicked.append))
    chart = dialog.chart
    for _step in range(3):                        # zoom in, so it can pan
        _wheel(chart, _center(chart), 120)
    # Drag from a point to a place where the panned chart shows another
    # point: that release must not click it.
    for dx in (40, -40, 25, -25):
        hits = _sweep(chart, shown, step=5)
        assert hits
        point = hits[len(hits) // 2][0]
        QTest.mousePress(chart, LEFT, pos=point)
        QTest.mouseMove(chart, point + QPoint(dx, 0))
        QTest.mouseRelease(chart, LEFT, pos=point + QPoint(dx, 0))
        assert clicked == [], f"a drag of {dx}px counted as a click"
    dialog.close()


def test_delay_zoom_pan_and_reset(qt, shown):
    dialog = _open(dialogs.delay(qt))
    chart = dialog.chart
    fitted = _image(chart)

    _wheel(chart, _center(chart), 120)
    zoomed = _image(chart)
    assert zoomed != fitted
    QTest.mousePress(chart, LEFT, pos=_center(chart))
    QTest.mouseMove(chart, _center(chart) + QPoint(90, 0))
    QTest.mouseRelease(chart, LEFT, pos=_center(chart) + QPoint(90, 0))
    assert _image(chart) != zoomed
    QTest.mouseDClick(chart, LEFT, pos=_center(chart))
    assert _image(chart) == fitted
    assert qt_support.ERRORS == []
    dialog.close()


def test_delay_wheel_without_movement_does_nothing(qt):
    dialog = _open(dialogs.delay(qt))
    chart = dialog.chart
    fitted = _image(chart)
    _wheel(chart, _center(chart), 0)
    assert _image(chart) == fitted
    dialog.close()


# --- rates chart ------------------------------------------------------------

def test_rates_tooltip_shows_the_month(qt, shown):
    dialog = _open(dialogs.rates(qt))
    hits = _sweep(dialog.chart, shown)
    assert hits
    text = hits[0][1]
    assert "Added:" in text and "Read:" in text and "average" in text
    dialog.close()


# --- reading goal -----------------------------------------------------------

def test_goal_tooltips_name_months_and_books(qt, shown):
    clicked = []
    dialog = _open(dialogs.goal(qt, on_show=clicked.append), 1200, 800)
    chart = dialog.chart
    hits = _sweep(chart, shown, step=6)
    assert hits
    texts = [t for _p, t in hits]
    assert any("Read in total:" in t for t in texts)      # month strip
    book_hits = [(p, t) for p, t in hits if " of " in t and "books" in t]
    assert book_hits
    assert "Book " in book_hits[0][1]

    QTest.mouseClick(chart, LEFT, pos=book_hits[0][0])
    assert len(clicked) == 1 and clicked[0]
    assert qt_support.ERRORS == []
