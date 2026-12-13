"""Flows through the data-quality dialog and the settings page: marking
borrowed books, merging series names, CSV export, creating columns,
colors, saving.

Skipped without PyQt6 (``pip install -r requirements-qt.txt``).
"""

import csv
from datetime import datetime

import pytest

pytest.importorskip("PyQt6")
import qt_support  # noqa: E402
from PyQt6.QtCore import Qt  # noqa: E402
from PyQt6.QtGui import QColor  # noqa: E402
from PyQt6.QtWidgets import QColorDialog, QDialog  # noqa: E402

D = datetime


# --- data-quality dialog ----------------------------------------------------

def _problem_library(action, gui):
    """Adds what the quality dialog has tabs for: placeholders of borrowed
    books, several spellings of a series, status problems, a source
    column and a bulk-import day."""
    library = gui.current_db.new_api
    books = library.books
    for n in range(1, 4):
        books[100 + n] = {
            "title": f"Borrowed {n}", "authors": (f"Author {n}",),
            "timestamp": D(2024, 3, 1 + n), "#gelesen": True,
            "#last_read": D(2024, 3, 1 + n), "formats": (),
            "#quelle": "", "#abo": False, "tags": ()}
    books[110] = {                            # borrowed by its source
        "title": "Subscription book", "authors": ("Z",),
        "timestamp": D(2024, 4, 1), "#gelesen": True,
        "#last_read": D(2024, 5, 1), "formats": ("EPUB",),
        "#quelle": "KU", "#abo": False, "tags": ()}
    for n, name in enumerate(("Dune", "dune ", "DUNE")):
        books[200 + n] = {
            "title": f"Dune {n}", "authors": ("Frank",),
            "timestamp": D(2023, 5, 1), "#gelesen": n == 0,
            "#last_read": D(2023, 6, 1) if n == 0 else None,
            "series": name, "series_index": float(n + 1), "formats": ("EPUB",),
            "#quelle": "Kauf", "#abo": False, "tags": ()}
    books[300] = {
        "title": "Done but shown as reading", "authors": ("X",),
        "timestamp": D(2023, 1, 1), "#gelesen": True,
        "#last_read": D(2023, 2, 1), "#status": "wird gelesen",
        "formats": ("EPUB",), "#quelle": "Kauf", "#abo": False, "tags": ()}
    books[301] = {
        "title": "No read date", "authors": ("Y",),
        "timestamp": D(2023, 1, 1), "#gelesen": True, "#last_read": None,
        "formats": ("EPUB",), "tags": ()}
    for i in range(25):                       # a bulk-import day
        books[400 + i] = {
            "title": f"Imported {i}", "authors": (f"Importer {i}",),
            "timestamp": D(2022, 2, 2), "#gelesen": i % 2 == 0,
            "#last_read": D(2022, 9, 1 + i % 20) if i % 2 == 0 else None,
            "formats": ("EPUB",), "tags": ()}
    library.field_metadata.types.update({
        "#abo": "bool", "#quelle": "text"})
    config = action.env.config
    config["loan_enabled"] = True
    config["loan_column"] = "#abo"
    config["loan_source_column"] = "#quelle"
    config["loan_values"] = "Kindle Unlimited"
    config["loan_aliases"] = "KU = Kindle Unlimited"


@pytest.fixture
def quality(act):
    action, gui, shown = act
    _problem_library(action, gui)
    qt_support.trigger(action.qaction.menu(), "Check data quality")
    assert [type(d).__name__ for d in shown] == ["QualityDialog"]
    return action, gui, shown[0]


def _tab_titles(dialog):
    return [dialog.tabs.tabText(i) for i in range(dialog.tabs.count())]


def _go_to(dialog, title):
    dialog.tabs.setCurrentIndex(_tab_titles(dialog).index(title))
    return dialog._page()[0]


def test_every_kind_of_problem_has_its_tab(quality):
    _action, _gui, dialog = quality
    titles = _tab_titles(dialog)
    for expected in ("Subscription/loan", "Sources", "Bulk imports"):
        assert expected in titles
    assert len(titles) >= 5


def test_a_clean_library_shows_a_message_instead(act):
    action, gui, shown = act
    gui.current_db.new_api.books.clear()
    gui.current_db.new_api.books.update({
        1: {"timestamp": D(2024, 1, 1), "#gelesen": True,
            "#last_read": D(2024, 3, 1), "formats": ("EPUB",)},
        2: {"timestamp": D(2024, 2, 1), "#gelesen": False,
            "formats": ("EPUB",)},
    })
    qt_support.trigger(action.qaction.menu(), "Check data quality")
    assert shown == []
    call = action.env.messages.calls[-1]
    assert call[0] == "info_dialog"
    assert call[1][1] == "Data quality"


def test_marking_borrowed_books_after_confirmation(quality):
    action, gui, dialog = quality
    table = _go_to(dialog, "Subscription/loan")
    assert dialog.mark_btn.isEnabled() is False        # nothing selected
    table.selectAll()
    assert dialog.mark_btn.isEnabled() is True
    dialog.mark_btn.click()

    library = gui.current_db.new_api
    assert [c for c, _m in library.set_fields] == ["#abo"]
    marked = library.set_fields[0][1]
    assert set(marked) == {101, 102, 103}
    assert all(value is True for value in marked.values())
    assert sorted(gui.refreshed[0]) == [101, 102, 103]
    # the rows are done: greyed out and not selectable any more
    for row in range(table.rowCount()):
        for column in range(table.columnCount()):
            assert table.item(row, column).flags() == \
                Qt.ItemFlag.NoItemFlags
        # and they say so in words, not only by being grey
        assert table.item(row, 0).text().startswith("Marked: ")
    assert dialog.mark_btn.isEnabled() is False


def test_declining_the_confirmation_marks_nothing(quality):
    action, gui, dialog = quality
    action.env.messages.results["question_dialog"] = False
    _go_to(dialog, "Subscription/loan").selectAll()
    dialog.mark_btn.click()
    assert gui.current_db.new_api.set_fields == []
    assert gui.refreshed == []


def test_a_failing_mark_is_reported_and_leaves_the_rows(quality):
    action, gui, dialog = quality
    gui.current_db.new_api.fail_set_field = True
    table = _go_to(dialog, "Subscription/loan")
    table.selectAll()
    dialog.mark_btn.click()
    call = action.env.messages.calls[-1]
    assert call[0] == "error_dialog"
    assert call[1][1] == "Could not mark the books"
    assert table.item(0, 0).flags() != Qt.ItemFlag.NoItemFlags


def test_mark_button_only_on_the_loan_tab(quality):
    _action, _gui, dialog = quality
    _go_to(dialog, "Subscription/loan")
    assert dialog.mark_btn.isHidden() is False
    _go_to(dialog, "Sources")
    assert dialog.mark_btn.isHidden() is True


def test_merging_several_names_of_a_series(quality):
    action, gui, dialog = quality
    table = _go_to(dialog, "Series")
    assert dialog.merge_btn.isEnabled() is False
    variants = [r for r in range(table.rowCount())
                if table.item(r, 0).problem["kind"] == "name_variants"]
    assert variants
    table.selectRow(variants[0])
    assert dialog.merge_btn.isEnabled() is True
    dialog.merge_btn.click()

    groups = action.env.config["series_merge"]
    assert len(groups) == 1
    assert {name.strip().lower() for name in groups[0]} == {"dune"}
    text = table.item(variants[0], 2).text()
    assert "Merged as" in text
    assert "next time the check runs" in text      # not only a tooltip
    assert dialog.merge_btn.isEnabled() is False        # already merged


def test_showing_selected_and_all_books_closes_the_dialog(quality):
    action, gui, dialog = quality
    table = _go_to(dialog, "Subscription/loan")
    table.selectRow(0)
    dialog.show_selected_btn.click()
    assert gui.search.searches
    assert gui.search.searches[-1].startswith("id:")
    assert dialog.result() == QDialog.DialogCode.Accepted


def test_double_clicking_a_row_shows_its_books(quality):
    _action, gui, dialog = quality
    table = _go_to(dialog, "Sources")
    table.itemDoubleClicked.emit(table.item(0, 0))
    assert gui.search.searches


def test_the_loan_list_is_saved_as_csv(quality, tmp_path):
    action, gui, dialog = quality
    path = tmp_path / "loans"
    action.env.messages.results["choose_save_file"] = str(path)
    _go_to(dialog, "Subscription/loan")
    dialog._page()[2]()
    with open(str(path) + ".csv", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f, delimiter=";"))
    assert rows[0] == ["ID", "Title", "Author(s)", "Added", "Read"]
    assert {r[1] for r in rows[1:]} == {
        "Borrowed 1", "Borrowed 2", "Borrowed 3"}


@pytest.mark.parametrize("title", ["Sources", "Bulk imports"])
def test_every_tab_can_save_its_csv(quality, tmp_path, title):
    action, _gui, dialog = quality
    path = tmp_path / f"{title}.csv"
    action.env.messages.results["choose_save_file"] = str(path)
    _go_to(dialog, title)
    dialog._page()[2]()
    assert path.read_text(encoding="utf-8-sig").count("\n") >= 2


def test_cancelling_the_csv_dialog_writes_nothing(quality, tmp_path):
    _action, _gui, dialog = quality
    _go_to(dialog, "Sources")
    dialog._page()[2]()
    assert list(tmp_path.iterdir()) == []


def test_an_unwritable_csv_path_is_reported(quality, tmp_path):
    action, _gui, dialog = quality
    action.env.messages.results["choose_save_file"] = str(
        tmp_path / "no-such-folder" / "x.csv")
    _go_to(dialog, "Sources")
    dialog._page()[2]()
    assert action.env.messages.calls[-1][1][1] == "Export failed"


# --- settings page ----------------------------------------------------------

@pytest.fixture
def settings(act):
    action, gui, shown = act
    module = action.env.load("config_dialog")
    widget = module.ConfigWidget()
    return widget, action, gui, shown


def test_the_page_shows_the_stored_settings(settings):
    widget, action, _gui, _shown = settings
    config = action.env.config
    assert widget.read_column_edit.text() == config["read_column"]
    assert widget.last_read_column_edit.text() == config["last_read_column"]
    assert widget.forecast_check.isChecked() is True
    assert widget.status_tbr_check.isChecked() is True
    assert widget.count_usage_check.isChecked() is False
    assert widget.target_buy_check.isChecked() is False
    assert widget.factor_edit.value() == 0.5
    assert widget.date_edit.date().toString("yyyy-MM-dd") == "2050-09-04"


def test_saving_stores_every_edited_setting(settings):
    widget, action, _gui, _shown = settings
    config = action.env.config
    widget.factor_edit.setValue(0.25)
    widget.forecast_check.setChecked(False)
    widget.month_goal_check.setChecked(False)
    widget.count_usage_check.setChecked(True)
    widget.read_column_edit.setText("  #gelesen  ")
    widget.pages_column_edit.setText("pages")
    widget.target_buy_check.setChecked(True)
    widget.target_buy_spin.setValue(4.5)
    widget.loan_check.setChecked(True)
    widget.loan_values_edit.setText("KU")
    widget.save_settings()

    assert config["reduction_factor"] == 0.25
    assert config["show_forecast"] is False
    assert config["show_month_goal"] is False
    assert config["count_usage"] is True
    assert config["read_column"] == "#gelesen"
    assert config["target_buy_rate"] == 4.5
    assert config["loan_enabled"] is True
    assert config["loan_values"] == "KU"


def test_blank_columns_fall_back_to_their_defaults_when_saving(settings):
    widget, action, _gui, _shown = settings
    widget.read_column_edit.setText("   ")
    widget.last_read_column_edit.setText("")
    widget.loan_column_edit.setText("")
    widget.save_settings()
    config = action.env.config
    assert config["read_column"] == "#gelesen"
    assert config["last_read_column"] == "#last_read"
    assert config["loan_column"] == "#abo_leihe"


def test_saving_refreshes_the_status_bar(settings):
    widget, action, gui, _shown = settings
    button = gui.status_bar.widgets[0]
    assert not button.isHidden()
    widget.status_tbr_check.setChecked(False)
    widget.save_settings()
    assert button.isHidden()


def test_saving_without_a_library_still_works(settings):
    widget, action, _gui, _shown = settings
    qt_support.shims_gui(None)
    widget.save_settings()
    assert action.env.messages.calls == []


def test_an_unusable_column_is_warned_about_after_saving(settings):
    widget, action, _gui, _shown = settings
    widget.read_column_edit.setText("#missing")
    widget.pages_column_edit.setText("#nopages")
    widget.save_settings()
    call = action.env.messages.calls[-1]
    assert call[0] == "warning_dialog"
    assert call[1][1] == "Column not usable"
    assert "#missing" in call[1][2] and "#nopages" in call[1][2]


def test_usable_columns_are_not_warned_about(settings):
    widget, action, _gui, _shown = settings
    widget.save_settings()
    assert [c for c in action.env.messages.calls
            if c[0] == "warning_dialog"] == []


def test_series_merge_lines_are_stored_and_doubtful_ones_warned(settings):
    widget, action, _gui, _shown = settings
    widget.series_merge_edit.setPlainText(
        "Dune = Dune (1965)\nLonely\nDune Messiah = Dune\n")
    widget.save_settings()
    groups = action.env.config["series_merge"]
    assert ["Dune", "Dune (1965)"] in groups
    assert ["Lonely"] in groups
    warnings = [c for c in action.env.messages.calls
                if c[0] == "warning_dialog" and c[1][1] == "Merge series"]
    assert len(warnings) == 1
    text = warnings[0][1][2]
    assert "Lines with only one name are ignored: Lonely" in text
    assert "only count for the first" in text


def test_colors_are_stored_only_when_changed(settings, monkeypatch):
    widget, action, _gui, _shown = settings
    monkeypatch.setattr(QColorDialog, "getColor",
                        staticmethod(lambda current, parent: QColor("#112233")))
    widget._pick_color("read")
    assert widget._color_buttons["read"].text() == "#112233"
    widget.save_settings()
    config = action.env.config
    assert config["color_read"] == "#112233"
    assert config["color_total"] == ""          # untouched: follows theme


def test_a_cancelled_color_dialog_changes_nothing(settings, monkeypatch):
    widget, action, _gui, _shown = settings
    monkeypatch.setattr(QColorDialog, "getColor",
                        staticmethod(lambda current, parent: QColor()))
    before = widget._color_buttons["read"].text()
    widget._pick_color("read")
    assert widget._color_buttons["read"].text() == before
    assert widget._color_modified["read"] is False


def test_resetting_the_colors_follows_the_theme_again(settings, monkeypatch):
    widget, action, _gui, _shown = settings
    monkeypatch.setattr(QColorDialog, "getColor",
                        staticmethod(lambda current, parent: QColor("#112233")))
    widget._pick_color("read")
    widget._reset_colors()
    widget.save_settings()
    assert action.env.config["color_read"] == ""


def test_the_usage_button_opens_the_usage_dialog(settings):
    widget, _action, _gui, shown = settings
    widget.usage_btn.click()
    assert [type(d).__name__ for d in shown] == ["UsageDialog"]


# --- creating columns -------------------------------------------------------

def test_the_loan_column_is_created_after_confirmation(settings):
    widget, action, gui, _shown = settings
    widget.loan_column_btn.click()
    created = gui.current_db.new_api.created
    assert [c[:4] for c in created] == [
        ("abo_leihe", "Subscription/loan", "bool", False)]
    assert widget.loan_column_btn.isEnabled() is False
    assert "Restart calibre" in widget.loan_column_status.text()
    assert action.env.messages.calls[-1][0] == "info_dialog"


def test_declining_creates_no_column(settings):
    widget, action, gui, _shown = settings
    action.env.messages.results["question_dialog"] = False
    widget.loan_column_btn.click()
    widget.tbr_column_btn.click()
    assert gui.current_db.new_api.created == []


def test_a_failing_column_creation_is_reported(settings):
    widget, action, gui, _shown = settings
    gui.current_db.new_api.fail_create = True
    widget.loan_column_btn.click()
    call = action.env.messages.calls[-1]
    assert call[0] == "error_dialog"
    assert call[1][1] == "Could not create the column"
    assert widget.loan_column_btn.isEnabled() is True


def test_the_days_in_tbr_column_gets_its_template(settings):
    widget, _action, gui, _shown = settings
    widget.tbr_column_btn.click()
    created = gui.current_db.new_api.created
    assert len(created) == 1
    label, name, datatype, _multiple, extra = created[0]
    assert (label, name, datatype) == ("days_in_tbr", "Days in TBR",
                                       "composite")
    template = extra["display"]["composite_template"]
    assert "#gelesen" in template and "#last_read" in template
    assert widget.tbr_column_btn.isEnabled() is False


def test_the_days_in_tbr_column_needs_usable_read_columns(settings):
    widget, action, gui, _shown = settings
    widget.read_column_edit.setText("#missing")
    widget.tbr_column_btn.click()
    assert gui.current_db.new_api.created == []
    call = action.env.messages.calls[-1]
    assert call[0] == "error_dialog"
    assert call[1][1] == "Column not usable"


def test_a_failing_days_in_tbr_creation_is_reported(settings):
    widget, action, gui, _shown = settings
    gui.current_db.new_api.fail_create = True
    widget.tbr_column_btn.click()
    assert action.env.messages.calls[-1][1][1] == \
        "Could not create the column"


def test_column_buttons_do_nothing_without_a_library(settings):
    widget, action, _gui, _shown = settings
    qt_support.shims_gui(None)
    widget.tbr_column_btn.click()
    widget.loan_column_btn.click()
    assert action.env.messages.calls == []


def test_column_state_without_a_library(act):
    action, _gui, _shown = act
    qt_support.shims_gui(None)
    widget = action.env.load("config_dialog").ConfigWidget()
    assert widget.loan_column_btn.isEnabled() is False
    assert widget.loan_column_status.text() == \
        "Only available while a library is open."
    assert widget.tbr_column_btn.isEnabled() is False


def test_column_state_when_the_columns_exist_or_wait_for_a_restart(act):
    action, gui, _shown = act
    library = gui.current_db.new_api
    library.field_metadata.types["#days_in_tbr"] = "composite"
    library.backend.labels.append("abo_leihe")       # created, not loaded
    widget = action.env.load("config_dialog").ConfigWidget()
    assert "exists" in widget.tbr_column_status.text()
    assert widget.tbr_column_btn.isEnabled() is False
    assert "Restart calibre" in widget.loan_column_status.text()
    assert widget.loan_column_btn.isEnabled() is False


def test_an_unchecked_purchase_target_is_stored_as_off(settings):
    widget, action, _gui, _shown = settings
    widget.target_buy_spin.setValue(3.0)
    widget.target_buy_check.setChecked(False)
    widget.save_settings()
    assert action.env.config["target_buy_rate"] is None


# --- settings: help text and color contrast (WCAG 1.3.1, 1.4.11) -------------

HELPED_FIELDS = ["count_usage_check", "genre_column_edit", "loan_check",
                 "loan_column_edit", "loan_source_edit", "loan_values_edit",
                 "loan_aliases_edit"]


@pytest.mark.parametrize("name", HELPED_FIELDS)
def test_a_field_help_is_not_only_a_tooltip(settings, name):
    from PyQt6.QtWidgets import QLabel

    widget, _action, _gui, _shown = settings
    field = getattr(widget, name)
    text = field.toolTip()
    assert text
    assert field.accessibleDescription() == text
    labels = [label for label in widget.findChildren(QLabel)
              if label.text() == text]
    assert len(labels) == 1
    assert labels[0].wordWrap() is True


def test_usual_colors_give_no_contrast_warning(settings):
    widget, _action, _gui, _shown = settings
    assert widget.color_warning.isHidden() is True


def test_a_color_that_is_hard_to_see_is_warned_about(settings, monkeypatch):
    from PyQt6.QtGui import QPalette

    widget, _action, _gui, _shown = settings
    background = widget.palette().color(QPalette.ColorRole.Window)
    monkeypatch.setattr(QColorDialog, "getColor",
                        staticmethod(lambda current, parent: background))
    widget._pick_color("read")
    assert widget.color_warning.isHidden() is False
    text = widget.color_warning.text()
    assert "Low contrast" in text and "Read (cumulative) color" in text
    assert "Total library color" not in text
    widget.save_settings()                  # a warning, not a block
    assert settings[1].env.config["color_read"] == background.name()

    widget._reset_colors()
    assert widget.color_warning.isHidden() is True
