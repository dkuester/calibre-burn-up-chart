"""The toolbar action (main.py) with a stand-in main window: menu, status
bar, the ``show_*`` actions, menu settings, the report and the library
listener.

Skipped without PyQt6 (``pip install -r requirements-qt.txt``).
"""

import json
import os

import pytest

pytest.importorskip("PyQt6")
import qt_support  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402


def _names(shown):
    return [type(d).__name__ for d in shown]


# --- menu -------------------------------------------------------------------

def test_menu_lists_every_feature(act):
    action, _gui, _shown = act
    menu = action.qaction.menu()
    assert qt_support.menu_entries(menu) == [
        "Burn-up chart", "Reading goal",
        "Time between purchase and reading",
        "Purchase rate vs. reading rate", "Books per year",
        "Year in review", "Forecast in hindsight", "Age of the TBR",
        "Started series", "TBR by series", "TBR by tag",
        "Check data quality", "Save report…",
        "Show forecast line", "Show the TBR in the status bar",
        "Show the monthly goal in the tooltip", "Goals", "Settings…",
    ]
    assert qt_support.menu_entries(menu.actions()[-2].menu()) == [
        "Target date…", "Gentle reduction…", "Target purchase rate…"]


def test_the_button_has_the_plugin_icon(act):
    action, _gui, _shown = act
    assert not action.qaction.icon().isNull()


def test_clicking_the_button_opens_the_burn_up_chart(act):
    action, _gui, shown = act
    action.qaction.trigger()
    assert _names(shown) == ["ChartDialog"]


@pytest.mark.parametrize("entry, dialog", [
    ("Burn-up chart", "ChartDialog"),
    ("Time between purchase and reading", "DelayChartDialog"),
    ("Purchase rate vs. reading rate", "RatesChartDialog"),
    ("Books per year", "YearChartDialog"),
    ("Year in review", "YearReviewDialog"),
    ("Forecast in hindsight", "ForecastReviewDialog"),
    ("Age of the TBR", "AgeChartDialog"),
    ("Started series", "StartedSeriesDialog"),
    ("TBR by series", "SeriesBacklogDialog"),
    ("TBR by tag", "TagChartDialog"),
    ("Check data quality", "QualityDialog"),
])
def test_menu_entries_open_their_dialog(act, entry, dialog):
    action, gui, shown = act
    qt_support.trigger(action.qaction.menu(), entry)
    # a library without problems shows a message instead of the quality
    # dialog; the fake library has bulk-import and series findings
    assert _names(shown) == [dialog]
    assert qt_support.ERRORS == []
    shown[0].close()


def test_dialogs_show_books_in_the_library(act):
    action, gui, shown = act
    qt_support.trigger(action.qaction.menu(), "Time between purchase and reading")
    shown[0].on_show([3, 5])
    assert gui.search.searches == ["id:3 or id:5"]


# --- columns and empty libraries ------------------------------------------

def test_unusable_columns_are_reported_not_opened(act):
    action, gui, shown = act
    action.env.config["read_column"] = "#missing"
    qt_support.trigger(action.qaction.menu(), "Books per year")
    assert shown == []
    call = action.env.messages.calls[-1]
    assert call[0] == "error_dialog"
    assert call[1][1] == "Column not usable"
    assert "#missing" in call[1][2]


def test_an_empty_library_says_so(act):
    action, gui, shown = act
    gui.current_db.new_api.books.clear()
    qt_support.trigger(action.qaction.menu(), "Time between purchase and reading")
    assert shown == []
    assert "No data available for this analysis." in gui.status_bar.messages


def test_a_failing_library_shows_an_error(act, monkeypatch):
    action, gui, shown = act

    def broken(*args):
        raise RuntimeError("database locked")

    monkeypatch.setattr(gui.current_db.new_api, "all_book_ids", broken)
    qt_support.trigger(action.qaction.menu(), "Books per year")
    assert shown == []
    call = action.env.messages.calls[-1]
    assert call[0] == "error_dialog"
    assert call[1][1] == "Export failed"


def test_a_missing_tag_column_is_reported(act):
    action, gui, shown = act
    action.env.config["genre_column"] = "#nogenre"
    library = gui.current_db.new_api
    original = library.all_field_for

    def all_field_for(name, ids):
        if name == "#nogenre":
            raise KeyError(name)
        return original(name, ids)

    library.all_field_for = all_field_for
    qt_support.trigger(action.qaction.menu(), "TBR by tag")
    assert shown == []
    call = action.env.messages.calls[-1]
    assert call[0] == "error_dialog"
    assert "#nogenre" in call[1][2]


# --- reading goal ---------------------------------------------------------

def _write_goal_file(env):
    import qt_dialogs
    reading_goal = env.load("reading_goal")
    years = qt_dialogs._goal_years(reading_goal)
    assert years
    raw = {}
    for year in (2024, 2025):
        entries = {}
        for i in range(1, 15):
            day = f"{year}-{1 + i % 12:02d}-{1 + i % 27:02d}"
            entries[str(i)] = {
                "authors": ["A"], "challenges": ["Annual"],
                "date": {"__class__": "datetime.datetime",
                         "__value__": f"{day}T12:00:00+00:00"},
                "genre": [], "last_year_pages": 0, "page_count": 300,
                "read_pages": 300, "records": {}, "reread_count": 0,
                "series": None, "shelf": "Read", "status": 100,
                "title": f"Book {i}", "title_sort": f"Book {i}"}
        entries["summary"] = {"goal_books_count": 30}
        raw[str(year)] = entries
    folder = os.path.join(env.config_dir, "plugins")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "Reading_Goal_Data_test-library.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(raw, f)
    return path


def test_the_goal_entry_is_only_shown_with_goal_data(act):
    action, gui, shown = act
    menu = action.qaction.menu()
    menu.aboutToShow.emit()
    assert action.goal_action.isVisible() is False
    path = _write_goal_file(action.env)
    try:
        menu.aboutToShow.emit()
        assert action.goal_action.isVisible() is True
    finally:
        os.remove(path)


def test_the_goal_dialog_opens_with_goal_data(act):
    action, gui, shown = act
    path = _write_goal_file(action.env)
    try:
        qt_support.trigger(action.qaction.menu(), "Reading goal")
    finally:
        os.remove(path)
    assert _names(shown) == ["YearGoalDialog"]


def test_the_goal_dialog_without_data_says_so(act):
    action, gui, shown = act
    qt_support.trigger(action.qaction.menu(), "Reading goal")
    assert shown == []
    assert any("Reading Goal plugin" in m for m in gui.status_bar.messages)


# --- status bar -----------------------------------------------------------

def test_the_status_button_shows_the_tbr(act):
    action, gui, _shown = act
    button = gui.status_bar.widgets[0]
    assert button.text().startswith("TBR: ")
    assert "books" in button.toolTip()
    assert not button.isHidden()


def test_the_status_button_hides_with_its_switch(act):
    action, gui, _shown = act
    button = gui.status_bar.widgets[0]
    action.env.config["show_status_tbr"] = False
    action.refresh_status_tbr()
    assert button.isHidden()
    action.env.config["show_status_tbr"] = True
    action.refresh_status_tbr()
    assert not button.isHidden()


def test_refresh_without_a_button_does_nothing(qt):
    qt.reset()
    main = qt.load("main")
    gui = qt_support.make_gui(qt)
    action = main.ReadingProgressAction(gui)
    action.genesis()
    action.refresh_status_tbr()            # no status button yet


def test_clicking_the_status_button_opens_the_chart_and_counts_it(act):
    action, gui, shown = act
    config = action.env.config
    config["count_usage"] = True
    gui.status_bar.widgets[0].click()
    assert _names(shown) == ["ChartDialog"]
    counts = config["usage_counts"]
    assert set(counts) == {"status_bar", "burn_up_chart"}
    assert all(sum(months.values()) == 1 for months in counts.values())


def test_nothing_is_counted_by_default(act):
    action, gui, shown = act
    gui.status_bar.widgets[0].click()
    assert action.env.config["usage_counts"] == {}


def test_the_status_button_follows_library_changes(act):
    action, gui, _shown = act
    before = gui.status_bar.widgets[0].text()
    gui.current_db.new_api.books[999] = {
        "timestamp": qt_support.TODAY, "#gelesen": False}
    action.library_changed(gui.current_db)
    assert gui.status_bar.widgets[0].text() != before


# --- library listener -----------------------------------------------------

def test_the_listener_follows_the_library(act):
    action, gui, _shown = act
    library = gui.current_db.new_api
    assert library.listeners == [action._db_listener]
    action.library_about_to_change(None, gui.current_db)
    assert library.listeners == []
    action.library_changed(gui.current_db)
    assert library.listeners == [action._db_listener]
    assert action.shutting_down() is True
    assert library.listeners == []


def test_listening_survives_a_listener_that_is_already_gone(act):
    action, gui, _shown = act
    gui.current_db.new_api.listeners.clear()
    action._listen_to(None)                # remove_listener raises inside


def _events(action):
    count = []
    action._library_edited.connect(lambda: count.append(1))
    return count


@pytest.mark.parametrize("kind, data, relevant", [
    ("metadata_changed", ("#gelesen", None), True),
    ("metadata_changed", ("#last_read", None), True),
    ("metadata_changed", ("timestamp", None), True),
    ("metadata_changed", ("title", None), False),
    ("book_created", (), True),
    ("books_removed", (), True),
    ("format_added", (), False),
])
def test_only_relevant_library_events_are_flagged(act, kind, data,
                                                  relevant):
    action, _gui, _shown = act
    from calibre.db.listeners import EventType
    seen = _events(action)
    action._on_db_event(EventType[kind], "lib", data)
    QTest.qWait(10)
    assert bool(seen) is relevant


def test_bulk_edits_start_one_delayed_recount(act):
    action, gui, _shown = act
    assert action._status_timer.isSingleShot()
    assert action._status_timer.interval() == 1000
    action._library_edited.emit()
    assert action._status_timer.isActive()
    action._status_timer.stop()


# --- menu settings --------------------------------------------------------

def test_switches_show_and_store_the_settings(act):
    action, gui, _shown = act
    config = action.env.config
    menu = action.qaction.menu()
    config["show_forecast"] = False
    menu.aboutToShow.emit()
    switch = [a for a in menu.actions() if a.text() == "Show forecast line"][0]
    assert switch.isChecked() is False
    switch.trigger()
    assert config["show_forecast"] is True
    assert switch.isChecked() is True


def test_the_status_switch_recounts_but_the_forecast_switch_does_not(act):
    action, gui, _shown = act
    button = gui.status_bar.widgets[0]
    menu = action.qaction.menu()
    switch = [a for a in menu.actions()
              if a.text() == "Show the TBR in the status bar"][0]
    menu.aboutToShow.emit()
    assert switch.isChecked()
    switch.trigger()                       # off: the button hides
    assert action.env.config["show_status_tbr"] is False
    assert button.isHidden()
    switch.trigger()
    assert not button.isHidden()

    button.setText("untouched")
    forecast = [a for a in menu.actions()
                if a.text() == "Show forecast line"][0]
    forecast.trigger()
    assert button.text() == "untouched"


def test_goal_dialogs_store_their_values(act, monkeypatch):
    action, gui, _shown = act
    config = action.env.config
    quick = action.env.load("quick_settings")
    from calibre_plugins.readingprogress import main
    monkeypatch.setattr(quick, "ask_target_date",
                        lambda parent, current: "2031-05-06")
    monkeypatch.setattr(quick, "ask_factor", lambda parent, current: 0.3)
    monkeypatch.setattr(quick, "ask_purchase_target",
                        lambda parent, current: (True, 2.5))
    goals = [a for a in action.qaction.menu().actions()
             if a.text() == "Goals"][0].menu()
    qt_support.trigger(goals, "Target date…")
    qt_support.trigger(goals, "Gentle reduction…")
    qt_support.trigger(goals, "Target purchase rate…")
    assert config["target_date"] == "2031-05-06"
    assert config["reduction_factor"] == 0.3
    assert config["target_buy_rate"] == 2.5
    monkeypatch.setattr(quick, "ask_purchase_target",
                        lambda parent, current: (False, 2.5))
    qt_support.trigger(goals, "Target purchase rate…")
    assert config["target_buy_rate"] is None
    assert main is not None


def test_cancelled_goal_dialogs_change_nothing(act, monkeypatch):
    action, gui, _shown = act
    config = action.env.config
    quick = action.env.load("quick_settings")
    for name in ("ask_target_date", "ask_factor", "ask_purchase_target"):
        monkeypatch.setattr(quick, name, lambda parent, current: None)
    goals = [a for a in action.qaction.menu().actions()
             if a.text() == "Goals"][0].menu()
    for entry in ("Target date…", "Gentle reduction…",
                  "Target purchase rate…"):
        qt_support.trigger(goals, entry)
    assert config["target_date"] == "2050-09-04"
    assert config["reduction_factor"] == 0.5
    assert config["target_buy_rate"] is None


def test_the_settings_entry_opens_the_plugin_settings(act):
    action, gui, _shown = act
    qt_support.trigger(action.qaction.menu(), "Settings…")
    assert action.settings_opened == [gui]


def test_the_time_range_is_remembered(act):
    action, _gui, _shown = act
    action._save_time_range("5y")
    assert action.env.config["time_range"] == "5y"


# --- report ---------------------------------------------------------------

def _save_to(action, path):
    action.env.messages.results["choose_save_file"] = path


def test_the_report_is_written_as_html_with_charts(act, tmp_path):
    action, gui, _shown = act
    target = tmp_path / "report.html"
    _save_to(action, str(target))
    qt_support.trigger(action.qaction.menu(), "Save report…")
    text = target.read_text(encoding="utf-8")
    assert "<html" in text.lower()
    assert "Reading progress report" in text
    assert "data:image/png;base64," in text
    assert any(m.startswith("Report saved:")
               for m in gui.status_bar.messages)


def test_the_report_is_written_as_markdown(act, tmp_path):
    action, gui, _shown = act
    target = tmp_path / "report.md"
    _save_to(action, str(target))
    qt_support.trigger(action.qaction.menu(), "Save report…")
    text = target.read_text(encoding="utf-8")
    assert text.startswith("#")
    assert "data:image" not in text


def test_the_report_gets_the_html_suffix(act, tmp_path):
    action, gui, _shown = act
    _save_to(action, str(tmp_path / "plain"))
    qt_support.trigger(action.qaction.menu(), "Save report…")
    assert (tmp_path / "plain.html").exists()
    assert not (tmp_path / "plain").exists()


def test_a_cancelled_report_writes_nothing(act, tmp_path):
    action, gui, _shown = act
    _save_to(action, None)
    qt_support.trigger(action.qaction.menu(), "Save report…")
    assert list(tmp_path.iterdir()) == []
    assert not any(m.startswith("Report saved:")
                   for m in gui.status_bar.messages)


def test_an_unwritable_report_path_is_reported(act, tmp_path):
    action, gui, _shown = act
    _save_to(action, str(tmp_path / "missing-folder" / "report.md"))
    qt_support.trigger(action.qaction.menu(), "Save report…")
    call = action.env.messages.calls[-1]
    assert call[0] == "error_dialog"
    assert call[1][1] == "Export failed"


def test_the_report_includes_the_reading_goal_when_there_is_data(
        act, tmp_path):
    action, gui, _shown = act
    goal_file = _write_goal_file(action.env)
    target = tmp_path / "report.html"
    _save_to(action, str(target))
    try:
        qt_support.trigger(action.qaction.menu(), "Save report…")
    finally:
        os.remove(goal_file)
    assert "Reading goal" in target.read_text(encoding="utf-8")


def test_the_report_needs_usable_columns(act, tmp_path):
    action, gui, _shown = act
    action.env.config["read_column"] = "#missing"
    target = tmp_path / "report.md"
    _save_to(action, str(target))
    qt_support.trigger(action.qaction.menu(), "Save report…")
    assert not target.exists()
    assert action.env.messages.calls[-1][0] == "error_dialog"
