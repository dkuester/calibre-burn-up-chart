"""Tests for the texts of the TBR widget in the status bar."""

from datetime import date

import pytest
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
        'This month: −3 (goal reached) · last month: +8 (goal missed)',
        'Read this month: 14 (24-month record: 14)',
        'Reduction streak: 1 month · record: 1',
        'Next milestone: TBR 1600 (15 to go)']


def test_month_goal_lines_counts_books_to_go():
    rows = GOAL_ROWS[:3] + [(date(2026, 11, 27), 2090, 458, 1622)]
    assert ss.month_goal_lines(rows, _tr)[0] == (
        'This month: +4 (4 to go) · last month: +8 (goal missed)')


def test_month_goal_lines_even_counts_as_reached():
    rows = GOAL_ROWS[:3] + [(date(2026, 11, 27), 2070, 452, 1618)]
    assert ss.month_goal_lines(rows, _tr)[0] == (
        'This month: ±0 (goal reached) · last month: +8 (goal missed)')


def test_goal_line_leaves_out_what_cannot_be_compared():
    # only one month of history: no last month to name
    rows = [(date(2026, 10, 31), 10, 8, 2), (date(2026, 11, 3), 12, 8, 4)]
    assert ss.goal_lines(rows, _tr) == ['This month: +2 (2 to go)']
    # younger than a month: nothing
    assert ss.goal_lines([(date(2026, 11, 3), 10, 2, 8)], _tr) == []


def test_month_goal_lines_young_library_has_none():
    # only the milestone: there is no earlier month to compare with
    assert ss.month_goal_lines([(date(2026, 11, 3), 10, 2, 8)], _tr) == [
        'Next milestone: TBR 0 (8 to go)']


def test_status_summary_adds_month_goal_only_when_asked():
    _text, plain = ss.status_summary(GOAL_ROWS, _tr)
    assert 'goal' not in plain
    _text, tooltip = ss.status_summary(GOAL_ROWS, _tr, month_goal=True)
    lines = tooltip.split('\n')
    assert lines[2:5] == [
        'This month: −3 (goal reached) · last month: +8 (goal missed)',
        'Read this month: 14 (24-month record: 14)',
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
    def streak_line(*backlogs):
        lines = ss.month_goal_lines(_month_rows(*backlogs), _tr)
        return [x for x in lines if x.startswith('Reduction streak')]

    assert streak_line(60, 58, 56, 59, 61) == [
        'Reduction streak: 0 months · record: 2']
    assert streak_line(60, 58, 56, 54) == [
        'Reduction streak: 3 months · record: 3']


# --- Milestones and records ---------------------------------------------

@pytest.mark.parametrize('backlog, expected', [
    (1615, (1600, 15)), (1600, (1500, 100)), (501, (500, 1)),
    (500, (400, 100)), (499, (450, 49)), (100, (50, 50)), (99, (90, 9)),
    (10, (0, 10)), (8, (0, 8)), (1, (0, 1)), (0, None), (-3, None),
])
def test_milestone(backlog, expected):
    assert ss.milestone(backlog) == expected


def _read_rows(*reads, today=date(2026, 11, 15)):
    """One snapshot per month end with the cumulative ``reads``, the last
    one on ``today``; the TBR is 100 throughout."""
    n = len(reads)
    rows = []
    for i, read in enumerate(reads):
        day = today if i == n - 1 else ss._months_back(today, n - 1 - i)
        rows.append((day, 200, read, 100))
    return rows


def test_monthly_reads_counts_this_month_and_past_months():
    rows = _read_rows(0, 3, 4, 10, 12)       # reads: 3, 1, 6, 2 (current)
    assert ss.monthly_reads(rows) == (2, [3, 1, 6])


def test_monthly_reads_young_library():
    assert ss.monthly_reads([(date(2026, 11, 3), 10, 2, 8)]) == (None, [])
    assert ss.monthly_reads(_read_rows(5, 7)) == (2, [])


def test_monthly_reads_window_leaves_out_old_months():
    # a bulk import of 40 reads 30 months ago must not become the record
    reads = [0, 40] + [40 + i for i in range(1, 30)] + [75]
    rows = _read_rows(*reads)
    current, past = ss.monthly_reads(rows)
    assert current == 75 - reads[-2]
    assert len(past) == ss.RECORD_MONTHS and 40 not in past


def test_read_and_milestone_lines():
    rows = _read_rows(0, 3, 4, 10, 12)
    assert ss.milestone_lines(rows, _tr) == [
        'Next milestone: TBR 50 (50 to go)']
    assert ss.read_text(rows, _tr) == (
        'Read this month: 2 (24-month record: 6)')


def test_read_text_new_record_equals_this_month():
    rows = _read_rows(0, 3, 4, 10, 20)
    assert ss.read_text(rows, _tr) == (
        'Read this month: 10 (24-month record: 10)')


def test_read_text_and_milestone_without_reads_or_tbr():
    assert ss.read_text(_read_rows(0, 0, 0), _tr) is None
    rows = [(date(2026, 10, 31), 10, 10, 0), (date(2026, 11, 3), 10, 10, 0)]
    assert ss.milestone_lines(rows, _tr) == []
    assert ss.read_text([(date(2026, 11, 3), 10, 2, 8)], _tr) is None


# --- Purchase target ----------------------------------------------------

def test_purchases_this_month():
    assert ss.purchases_this_month(GOAL_ROWS) == 11      # 2081 − 2070
    assert ss.purchases_this_month([(date(2026, 11, 3), 10, 2, 8)]) is None


@pytest.mark.parametrize('target, expected', [
    (2, 'Bought this month: 11 (target 2: 9 over)'),
    (11, 'Bought this month: 11 (target 11: on target)'),
    (15, 'Bought this month: 11 (target 15: 4 left)'),
    (12.5, 'Bought this month: 11 (target 12.5: 1.5 left)'),
    (0, 'Bought this month: 11 (target 0: 11 over)'),
])
def test_buy_text(target, expected):
    assert ss.buy_text(GOAL_ROWS, _tr, target, first=True) == expected
    # not at the start of the line, "this month" is said by the first part
    assert ss.buy_text(GOAL_ROWS, _tr, target) == expected.replace(
        'Bought this month:', 'Bought:')


def test_buy_text_decimal_separator():
    assert ss.buy_text(GOAL_ROWS, _tr, 12.5, ',') == (
        'Bought: 11 (target 12,5: 1,5 left)')


def test_buy_text_needs_a_target_and_a_month_to_compare():
    assert ss.buy_text(GOAL_ROWS, _tr, None) is None
    assert ss.buy_text([(date(2026, 11, 3), 10, 2, 8)], _tr, 2) is None


def test_activity_line_joins_the_reads_and_the_purchases():
    lines = ss.month_goal_lines(GOAL_ROWS, _tr, buy_target=2)
    assert lines[1] == ('Read this month: 14 (24-month record: 14) · '
                        'Bought: 11 (target 2: 9 over)')
    assert not any('Bought' in x for x in ss.month_goal_lines(GOAL_ROWS, _tr))


def test_activity_line_with_only_purchases_or_nothing():
    # nothing read yet: the purchases start the line and say "this month"
    rows = [(date(2026, 10, 31), 10, 0, 10), (date(2026, 11, 10), 15, 0, 15)]
    assert ss.activity_lines(rows, _tr, 2) == [
        'Bought this month: 5 (target 2: 3 over)']
    assert ss.activity_lines(rows, _tr) == []


def test_status_summary_passes_the_target_on():
    _text, tooltip = ss.status_summary(GOAL_ROWS, _tr, month_goal=True,
                                       buy_target=2, decimal_sep=',')
    assert 'Bought: 11 (target 2: 9 over)' in tooltip
    _text, tooltip = ss.status_summary(GOAL_ROWS, _tr, buy_target=2)
    assert 'Bought' not in tooltip           # goal lines are off


# --- Short-term trend ---------------------------------------------------

def test_short_term_trend_is_the_median_of_the_last_full_months():
    # nets: +10 +2 +8 −1 +21 +5, then the current month (+1, not counted)
    rows = _month_rows(0, 10, 12, 20, 19, 40, 45, 46)
    assert ss.short_term_trend(rows) == 6.5            # (5 + 8) / 2


def test_short_term_trend_uses_only_the_last_six_months():
    rows = _month_rows(0, 500, 510, 512, 520, 519, 540, 545, 546)
    assert ss.short_term_trend(rows) == 6.5            # the +500 is too old


def test_short_term_trend_needs_three_full_months():
    assert ss.short_term_trend(_month_rows(0, 10, 12, 20)) is None
    assert ss.short_term_trend(_month_rows(0, 10, 12, 20, 19)) == 8
    assert ss.short_term_trend([(date(2026, 11, 3), 10, 2, 8)]) is None


@pytest.mark.parametrize('value, expected', [
    (8.5, '+8.5'), (-2, '−2.0'), (0, '±0.0'), (0.04, '±0.0'),
    (-0.04, '±0.0'), (4.94, '+4.9'),
])
def test_signed_decimal(value, expected):
    assert ss._signed_decimal(value) == expected


def test_signed_decimal_decimal_separator():
    assert ss._signed_decimal(8.5, ',') == '+8,5'


def test_trend_lines_compare_with_the_forecast():
    rows = _month_rows(0, 10, 12, 20, 19, 40, 45, 46)
    assert ss.trend_lines(rows, _tr, 4.94) == [
        'Last 6 months: +6.5 per month (typical) · forecast: +4.9']
    assert ss.trend_lines(rows, _tr, -1.26, ',') == [
        'Last 6 months: +6,5 per month (typical) · forecast: −1,3']


def test_trend_lines_without_forecast_or_trend():
    rows = _month_rows(0, 10, 12, 20, 19, 40, 45, 46)
    assert ss.trend_lines(rows, _tr) == [
        'Last 6 months: +6.5 per month (typical)']
    assert ss.trend_lines(_month_rows(0, 10), _tr, 4.9) == []


def test_status_summary_puts_the_trend_below_the_12_month_change():
    rows = _month_rows(*range(100, 120))                # 20 rising months
    _text, tooltip = ss.status_summary(rows, _tr, month_goal=True,
                                       forecast_slope=2.0)
    lines = tooltip.split('\n')
    at = next(i for i, x in enumerate(lines) if 'months ago' in x)
    assert lines[at + 1] == (
        'Last 6 months: +1.0 per month (typical) · forecast: +2.0')
    _text, tooltip = ss.status_summary(rows, _tr, forecast_slope=2.0)
    assert 'Last 6 months' not in tooltip               # goal lines are off
