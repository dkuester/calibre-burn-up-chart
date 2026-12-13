"""Exporting charts (PNG file, clipboard) and the time-range box.

Skipped without PyQt6 (``pip install -r requirements-qt.txt``).
"""

import pytest

pytest.importorskip("PyQt6")
import qt_dialogs as dialogs  # noqa: E402
import qt_support  # noqa: E402
from PyQt6.QtCore import QPoint  # noqa: E402
from PyQt6.QtGui import QImage  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import (  # noqa: E402
    QApplication,
    QComboBox,
    QPushButton,
    QToolTip,
)

CHARTS = [
    ("burn-up", dialogs.burn_up),
    ("delay", dialogs.delay),
    ("rates", dialogs.rates),
    ("tbr-age", dialogs.age),
    ("tbr-by-series", dialogs.series_backlog),
    ("tbr-by-tag", dialogs.tags),
]
IDS = [c[0] for c in CHARTS]


@pytest.fixture
def chart_env(qt):
    qt.reset()
    return qt


def _button(dialog, text):
    for button in dialog.findChildren(QPushButton):
        if button.text().replace("&", "") == text:
            return button
    raise AssertionError(f"no button {text!r}")


def _open(dialog):
    del qt_support.ERRORS[:]
    dialog.resize(900, 600)
    dialog.show()
    QTest.qWaitForWindowExposed(dialog)
    return dialog


@pytest.mark.parametrize("kind, build", CHARTS, ids=IDS)
def test_a_chart_is_saved_as_a_png(chart_env, tmp_path, kind, build):
    dialog = _open(build(chart_env))
    target = tmp_path / "chart"                       # no suffix
    chart_env.messages.results["choose_save_file"] = str(target)
    _button(dialog, "Save as PNG…").click()

    call = [c for c in chart_env.messages.calls
            if c[0] == "choose_save_file"][-1]
    suggested = call[2]["initial_filename"]
    assert suggested.startswith(f"reading-progress-{kind}-")
    assert suggested.endswith(".png")

    image = QImage(str(target) + ".png")
    assert not image.isNull()
    assert image.width() > 100 and image.height() > 100
    assert qt_support.ERRORS == []
    dialog.close()


def test_an_existing_png_suffix_is_kept(chart_env, tmp_path):
    dialog = _open(dialogs.age(chart_env))
    target = tmp_path / "Chart.PNG"
    chart_env.messages.results["choose_save_file"] = str(target)
    _button(dialog, "Save as PNG…").click()
    assert target.exists()
    assert not (tmp_path / "Chart.PNG.png").exists()
    dialog.close()


def test_cancelling_the_png_dialog_writes_nothing(chart_env, tmp_path):
    dialog = _open(dialogs.age(chart_env))
    chart_env.messages.results["choose_save_file"] = None
    _button(dialog, "Save as PNG…").click()
    assert list(tmp_path.iterdir()) == []
    assert not [c for c in chart_env.messages.calls
                if c[0] == "error_dialog"]
    dialog.close()


def test_an_unwritable_png_path_is_reported(chart_env, tmp_path):
    dialog = _open(dialogs.age(chart_env))
    chart_env.messages.results["choose_save_file"] = str(
        tmp_path / "no-such-folder" / "chart.png")
    _button(dialog, "Save as PNG…").click()
    call = chart_env.messages.calls[-1]
    assert call[0] == "error_dialog"
    assert call[1][1] == "Export failed"
    dialog.close()


@pytest.mark.parametrize("kind, build", CHARTS, ids=IDS)
def test_a_chart_is_copied_to_the_clipboard(chart_env, monkeypatch, kind,
                                            build):
    texts = []
    monkeypatch.setattr(
        QToolTip, "showText",
        staticmethod(lambda pos, text, widget=None, *rest:
                     texts.append(text)))
    dialog = _open(build(chart_env))
    QApplication.clipboard().clear()
    _button(dialog, "Copy to clipboard").click()
    pixmap = QApplication.clipboard().pixmap()
    assert not pixmap.isNull()
    assert pixmap.width() > 100
    assert texts == ["Chart copied to clipboard"]
    dialog.close()


@pytest.mark.parametrize("kind, build", CHARTS, ids=IDS)
def test_copying_is_confirmed_by_the_button_text_too(chart_env, monkeypatch,
                                                      kind, build):
    module = chart_env.load("chart_dialog")
    monkeypatch.setattr(module, "COPIED_MS", 20)
    dialog = _open(build(chart_env))
    button = _button(dialog, "Copy to clipboard")
    label = button.text()
    button.click()
    assert button.text() == "Copied"
    QTest.qWait(120)
    assert button.text() == label
    dialog.close()


# --- time range -------------------------------------------------------------

TIME_RANGE_CHARTS = [
    ("burn-up", dialogs.burn_up),
    ("delay", dialogs.delay),
    ("rates", dialogs.rates),
]


@pytest.mark.parametrize("kind, build", TIME_RANGE_CHARTS,
                         ids=[c[0] for c in TIME_RANGE_CHARTS])
def test_the_time_range_box_switches_the_chart(chart_env, kind, build):
    chosen = []
    dialog = _open(build(chart_env, on_time_range_changed=chosen.append))
    box = dialog.findChild(QComboBox)
    assert box.currentData() == "all"
    assert [box.itemText(i) for i in range(box.count())] == [
        "All time", "Last 5 years", "Last 2 years"]
    before = dialog.chart.grab().toImage()

    box.setCurrentIndex(box.findData("2y"))
    assert chosen == ["2y"]
    assert dialog.chart.time_range == "2y"
    assert dialog.chart.grab().toImage() != before
    assert qt_support.ERRORS == []

    box.setCurrentIndex(box.findData("all"))
    assert chosen == ["2y", "all"]
    assert dialog.chart.grab().toImage() == before
    dialog.close()


def test_an_unknown_stored_time_range_selects_all_time(chart_env):
    module = chart_env.load("chart_dialog")
    from PyQt6.QtWidgets import QHBoxLayout, QWidget
    parent = QWidget()
    row = QHBoxLayout()

    class Chart:
        def set_time_range(self, key):
            self.key = key

    chart = Chart()
    module.add_time_range_box(parent, row, chart, "bogus", None)
    box = [row.itemAt(i).widget() for i in range(row.count())
           if isinstance(row.itemAt(i).widget(), QComboBox)][0]
    assert box.currentData() == "all"
    box.setCurrentIndex(1)                  # no callback: still works
    assert chart.key == "5y"
    assert QPoint(0, 0) is not None
