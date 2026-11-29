"""Tests for the texts of the TBR widget in the status bar."""

from datetime import date

import status_summary as ss


def _tr(text):
    return text


HINT = 'Whole library · click to open the burn-up chart'

# Owner's library on 2026-10-27 (two snapshots of export_snapshots())
OWNER_ROWS = [
    (date(2025, 9, 30), 1860, 390, 1470),
    (date(2025, 10, 31), 1878, 398, 1480),
    (date(2026, 9, 30), 2100, 470, 1630),
    (date(2026, 10, 27), 2125, 473, 1652),
]


def test_owner_example():
    text, tooltip = ss.status_summary(OWNER_ROWS, _tr, ['Pace line.'])
    assert text == 'TBR: 1652 ▲172'
    assert tooltip.split('\n') == [
        '2125 books, 473 of them read (22 %)',
        'TBR: 1652 (78 % of the library)',
        '12 months ago: 1480 (+172)',
        'Pace line.',
        HINT,
    ]


def test_shrinking_backlog():
    rows = [(date(2025, 1, 31), 100, 10, 90),
            (date(2026, 1, 15), 100, 30, 70)]
    text, tooltip = ss.status_summary(rows, _tr)
    assert text == 'TBR: 70 ▼20'
    assert '12 months ago: 90 (−20)' in tooltip


def test_unchanged_backlog_has_no_arrow():
    rows = [(date(2025, 1, 31), 100, 10, 90),
            (date(2026, 1, 15), 100, 10, 90)]
    text, tooltip = ss.status_summary(rows, _tr)
    assert text == 'TBR: 90'
    assert '12 months ago: 90 (±0)' in tooltip


def test_gap_uses_last_older_snapshot():
    # No events in the trend month: the snapshot before still holds.
    rows = [(date(2024, 6, 30), 50, 0, 50),
            (date(2026, 3, 31), 80, 10, 70),
            (date(2026, 4, 2), 80, 10, 70)]
    assert ss.backlog_trend(rows) == (50, 20)


def test_young_library_has_no_trend():
    rows = [(date(2026, 3, 31), 10, 1, 9), (date(2026, 4, 2), 10, 2, 8)]
    assert ss.backlog_trend(rows) is None
    text, tooltip = ss.status_summary(rows, _tr)
    assert text == 'TBR: 8'
    assert tooltip.split('\n') == ['10 books, 2 of them read (20 %)',
                                    'TBR: 8 (80 % of the library)', HINT]


def test_months_back_clamps_day_and_crosses_year():
    assert ss._months_back(date(2026, 2, 10), 12) == date(2025, 2, 28)
    assert ss._months_back(date(2026, 1, 31), 1) == date(2025, 12, 31)
    assert ss._months_back(date(2024, 3, 1), 1) == date(2024, 2, 29)


def test_no_books_counts_zero_percent():
    text, tooltip = ss.status_summary([(date(2026, 1, 1), 0, 0, 0)], _tr)
    assert text == 'TBR: 0'
    assert tooltip.startswith('0 books, 0 of them read (0 %)\n'
                              'TBR: 0 (0 % of the library)')


def test_empty_summary():
    assert ss.empty_summary(_tr) == (
        'TBR: 0', 'No data available for this analysis.\n' + HINT)


def test_problem_summary():
    text, tooltip = ss.problem_summary(('Column #x is missing.',), _tr)
    assert text == 'TBR: –'
    assert tooltip.split('\n') == [
        'Column #x is missing.',
        'You can change the column names in the plugin settings.']


def test_error_summary():
    assert ss.error_summary(_tr) == ('TBR: ?', 'Could not read the library.')


# --- Monthly goal -------------------------------------------------------

# End of September 1610, end of October 1618, today (27 Nov) 1615
GOAL_ROWS = [
    (date(2026, 8, 31), 2050, 450, 1600),
    (date(2026, 9, 30), 2060, 450, 1610),
    (date(2026, 10, 31), 2070, 452, 1618),
    (date(2026, 11, 27), 2081, 466, 1615),
]


def test_month_nets():
    assert ss.month_nets(GOAL_ROWS) == (-3, 8)


def test_month_nets_without_older_snapshots():
    rows = [(date(2026, 11, 3), 10, 2, 8)]
    assert ss.month_nets(rows) == (None, None)
    # Only one month of history: last month has nothing to compare with.
    rows = [(date(2026, 10, 31), 10, 2, 8), (date(2026, 11, 3), 12, 2, 10)]
    assert ss.month_nets(rows) == (2, None)


def test_month_nets_gap_uses_last_older_snapshot():
    # No event in October: the end of October still holds September's TBR.
    rows = [(date(2026, 8, 31), 50, 10, 40),
            (date(2026, 9, 30), 55, 10, 45),
            (date(2026, 11, 20), 57, 14, 43)]
    assert ss.month_nets(rows) == (-2, 0)


def test_month_goal_lines_reached_and_missed():
    assert ss.month_goal_lines(GOAL_ROWS, _tr) == [
        'This month: −3 · monthly goal reached',
        'Last month: +8 · monthly goal missed',
        'Reduction streak: 1 month · record: 1']


def test_month_goal_lines_counts_books_to_go():
    rows = GOAL_ROWS[:3] + [(date(2026, 11, 27), 2090, 458, 1622)]
    assert ss.month_goal_lines(rows, _tr)[0] == 'This month: +4 · 4 to go'


def test_month_goal_lines_even_counts_as_reached():
    rows = GOAL_ROWS[:3] + [(date(2026, 11, 27), 2070, 452, 1618)]
    assert ss.month_goal_lines(rows, _tr)[0] == (
        'This month: ±0 · monthly goal reached')


def test_month_goal_lines_young_library_has_none():
    assert ss.month_goal_lines([(date(2026, 11, 3), 10, 2, 8)], _tr) == []


def test_status_summary_adds_month_goal_only_when_asked():
    _text, plain = ss.status_summary(GOAL_ROWS, _tr)
    assert 'monthly goal' not in plain
    _text, tooltip = ss.status_summary(GOAL_ROWS, _tr, month_goal=True)
    lines = tooltip.split('\n')
    assert lines[2:5] == ['This month: −3 · monthly goal reached',
                          'Last month: +8 · monthly goal missed',
                          'Reduction streak: 1 month · record: 1']
    assert lines[0].startswith('2081 books')
    assert lines[-1] == HINT


# --- Reduction streak ---------------------------------------------------

def _month_rows(*backlogs, today=date(2026, 11, 15)):
    """One snapshot per month end, oldest first, the last one ``today``;
    ``backlogs`` are the TBR values, so the first month has no net."""
    rows = []
    n = len(backlogs)
    for i, backlog in enumerate(backlogs):
        day = ss._months_back(today, n - 1 - i)
        rows.append((today if i == n - 1 else day, 100 + backlog, 0, backlog))
    return rows


def test_net_series():
    # first month: no earlier snapshot, so no net
    assert ss.net_series(_month_rows(50, 48, 55, 40)) == [-2, 7, -15]
    assert ss.net_series([(date(2026, 11, 3), 10, 2, 8)]) == []


def test_streak_counts_months_in_a_row_with_current_month():
    rows = _month_rows(50, 49, 45, 40, 38)         # four falling months
    assert ss.reduction_streak(rows) == (4, 4)


def test_streak_current_month_does_not_break_a_run():
    # The current month is still level or up: the run so far stays alive.
    assert ss.reduction_streak(_month_rows(50, 49, 45, 45)) == (2, 2)
    assert ss.reduction_streak(_month_rows(50, 49, 45, 47)) == (2, 2)


def test_streak_level_month_ends_the_run():
    # 50 → 49 → 49 (level) → 47 → 46: runs of 1 and 2.
    assert ss.reduction_streak(_month_rows(50, 49, 49, 47, 46)) == (2, 2)
    assert ss.reduction_streak(_month_rows(50, 49, 49, 47, 47, 48)) == (0, 1)


def test_streak_record_survives_a_broken_run():
    rows = _month_rows(60, 58, 56, 54, 60, 59)
    assert ss.reduction_streak(rows) == (1, 3)


def test_streak_month_without_events_ends_the_run():
    rows = [(date(2026, 8, 31), 100, 0, 50), (date(2026, 9, 30), 100, 0, 48),
            (date(2026, 11, 15), 100, 0, 46)]       # nothing in October
    assert ss.reduction_streak(rows) == (1, 1)      # Nov falls; Oct is level


def test_streak_young_library_and_no_falls():
    assert ss.reduction_streak([(date(2026, 11, 3), 10, 2, 8)]) == (0, 0)
    assert ss.reduction_streak(_month_rows(50, 51, 52)) == (0, 0)


def test_streak_line_shows_plural_and_zero():
    lines = ss.month_goal_lines(_month_rows(60, 58, 56, 59, 61), _tr)
    assert lines[-1] == 'Reduction streak: 0 months · record: 2'
    lines = ss.month_goal_lines(_month_rows(60, 58, 56, 54), _tr)
    assert lines[-1] == 'Reduction streak: 3 months · record: 3'
