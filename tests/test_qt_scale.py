"""The charts follow a larger application font (WCAG 1.4.4): drawing,
mouse hit testing and window sizes zoom together. Skipped without PyQt6."""

import pytest

pytest.importorskip("PyQt6")
import qt_dialogs as dialogs  # noqa: E402
import qt_support  # noqa: E402
from PyQt6.QtCore import QPoint, Qt  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import QApplication, QToolTip  # noqa: E402

CHARTS = [
    pytest.param(dialogs.burn_up, id="burn-up"),
    pytest.param(dialogs.rates, id="rates"),
    pytest.param(dialogs.delay, id="delay"),
    pytest.param(dialogs.age, id="age"),
    pytest.param(dialogs.series_backlog, id="series"),
    pytest.param(dialogs.tags, id="tags"),
]


@pytest.fixture
def big_text(qt, monkeypatch):
    """The application font 1.5 times the system's."""
    module = qt.load("chart_dialog")
    monkeypatch.setattr(module, "ui_scale", lambda: 1.5)
    return module


@pytest.fixture
def shown(monkeypatch):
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


def test_ui_scale_follows_the_application_font(qt):
    module = qt.load("chart_dialog")
    original = QApplication.font()
    try:
        bigger = QApplication.font()
        bigger.setPointSizeF(original.pointSizeF() * 1.5)
        QApplication.setFont(bigger)
        assert module.ui_scale() > 1.2
        smaller = QApplication.font()
        smaller.setPointSizeF(5)
        QApplication.setFont(smaller)
        assert module.ui_scale() == 1.0
    finally:
        QApplication.setFont(original)


def test_window_sizes_grow_but_stay_on_the_screen(qt, big_text):
    width, height = big_text.scaled_size(1200, 750)
    available = QApplication.primaryScreen().availableGeometry()
    assert width <= available.width() and height <= available.height()
    small = big_text.scaled_size(100, 60)
    assert small == (150, 90)


@pytest.mark.parametrize("build", CHARTS)
def test_charts_draw_larger_without_errors(qt, big_text, shown, build):
    dialog = _open(build(qt))
    larger = dialog.chart.grab().toImage()
    assert qt_support.ERRORS == []
    big_text.ui_scale = lambda: 1.0
    assert dialog.chart.grab().toImage() != larger
    dialog.close()


@pytest.mark.parametrize("build", [dialogs.age, dialogs.series_backlog,
                                   dialogs.tags],
                         ids=["age", "series", "tags"])
def test_the_mouse_still_hits_the_bars_when_zoomed(qt, big_text, shown,
                                                    build):
    clicked = []
    dialog = _open(build(qt, on_show=clicked.append))
    chart = dialog.chart
    hit = None
    for y in range(0, chart.height(), 9):
        for x in range(0, chart.width(), 9):
            del shown[:]
            QTest.mouseMove(chart, QPoint(x, y))
            if [t for t in shown if t]:
                hit = QPoint(x, y)
                break
        if hit:
            break
    assert hit is not None
    QTest.mouseClick(chart, Qt.MouseButton.LeftButton, pos=hit)
    assert len(clicked) == 1 and clicked[0]


@pytest.mark.parametrize("build", CHARTS)
def test_keyboard_cursor_works_zoomed(qt, big_text, shown, build):
    dialog = _open(build(qt))
    chart = dialog.chart
    chart.clearFocus()
    chart.setFocus(Qt.FocusReason.TabFocusReason)
    QTest.keyClick(chart, Qt.Key.Key_Right)
    assert [t for t in shown if t]
    assert chart.grab().toImage() is not None
    assert qt_support.ERRORS == []
    dialog.close()
