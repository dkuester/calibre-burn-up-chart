"""
Text and tooltip of the TBR widget in Calibre's status bar.

Qt-/Calibre-free: the caller reads the library and passes the
translation function, so the module stays unit-testable. Tests import
it flat (see ``tests/conftest.py``).
"""

import calendar
import statistics

# Months back for the trend in the status bar and the tooltip
TREND_MONTHS = 12
# Months of the short-term trend next to the forecast, and the fewest full
# months it is shown for
SHORT_TREND_MONTHS = 6
SHORT_TREND_MIN_MONTHS = 3


def _signed(n):
    if n > 0:
        return '+{}'.format(n)
    if n < 0:
        return '−{}'.format(-n)
    return '±0'


def _signed_decimal(value, decimal_sep='.'):
    """``value`` with one decimal and a sign, e.g. ``+8,5``."""
    value = round(value, 1)
    if value > 0:
        text = '+{:.1f}'.format(value)
    elif value < 0:
        text = '−{:.1f}'.format(-value)
    else:
        text = '±0.0'
    return text.replace('.', decimal_sep)


def _share(part, total):
    """Whole-number percent of ``total``; 0 for an empty library."""
    return round(100 * part / total) if total else 0


def _months_back(day, months):
    """End of the month ``months`` before the month of ``day``."""
    index = day.year * 12 + day.month - 1 - months
    year, month = divmod(index, 12)
    month += 1
    return day.replace(year=year, month=month,
                       day=calendar.monthrange(year, month)[1])


def backlog_trend(rows, months=TREND_MONTHS):
    """Change of the TBR against the end of the month ``months`` back.

    ``rows`` are the monthly snapshots of ``export_snapshots()``
    ``(date, total, read, backlog)``; months without events are missing,
    so the last row at or before that month end holds its value.

    :return: ``(backlog_then, change)``, or ``None`` if the library has
        no snapshot that old.
    """
    cutoff = _months_back(rows[-1][0], months)
    older = [row for row in rows if row[0] <= cutoff]
    if not older:
        return None
    then = older[-1][3]
    return then, rows[-1][3] - then


def _value_at(rows, day, index):
    """Field ``index`` of the last snapshot at or before ``day``, or
    ``None`` if the library has no snapshot that old."""
    older = [row for row in rows if row[0] <= day]
    return older[-1][index] if older else None


def _backlog_at(rows, day):
    """TBR at the end of ``day``, or ``None`` (see :func:`_value_at`)."""
    return _value_at(rows, day, 3)


def month_nets(rows):
    """Net TBR change of the current and of the previous month.

    Net = TBR at the end of the month (today for the current one) minus
    the TBR at the end of the month before; at most 0 reaches the monthly
    goal. ``rows`` are the monthly snapshots of ``export_snapshots()``.

    :return: ``(current, previous)``; each is ``None`` where the library
        has no snapshot before that month to compare with.
    """
    today = rows[-1][0]
    end_prev = _months_back(today, 1)
    start = _backlog_at(rows, end_prev)
    current = None if start is None else rows[-1][3] - start
    end_before = _months_back(today, 2)
    before = _backlog_at(rows, end_before)
    previous = (None if before is None or start is None
                else start - before)
    return current, previous


def net_months(rows):
    """``(first day of the month, net TBR change)`` of every month from
    the first snapshot's month to the current one, oldest first; months
    without an earlier snapshot to compare with are left out. The last
    entry is the current month."""
    today = rows[-1][0]
    nets = []
    day = rows[0][0].replace(day=1)
    while (day.year, day.month) <= (today.year, today.month):
        start = _backlog_at(rows, _months_back(day, 1))
        if start is not None:
            nets.append((day, _backlog_at(rows, _months_back(day, 0))
                         - start))
        day = _months_back(day, -1).replace(day=1)
    return nets


def net_series(rows):
    """Net TBR change of every month (see :func:`net_months`), oldest
    first. The last entry is the current month."""
    return [net for _day, net in net_months(rows)]


def reduction_streak(rows):
    """Months in a row in which the TBR fell, and the longest such run.

    A month counts if its net change (:func:`net_series`) is below 0, so
    a month in which the TBR only stayed level – or in which nothing
    happened – ends the run. The current month counts once it is below 0
    and does not end a run while it is not (it is not over yet).

    :return: ``(streak, record)``; the record is never below the streak.
    """
    nets = net_series(rows)
    if not nets:
        return 0, 0
    record = run = 0
    for net in nets:
        run = run + 1 if net < 0 else 0
        record = max(record, run)
    streak = 0
    for net in reversed(nets[:-1]):
        if net >= 0:
            break
        streak += 1
    if nets[-1] < 0:
        streak += 1
    return streak, max(record, streak)


RECORD_MONTHS = 24


def milestone(backlog):
    """``(milestone, to_go)``: the next round TBR below ``backlog`` and how
    many books are needed to reach it (TBR at or below it), or ``None``
    for an empty TBR. Round means a multiple of 100 from a TBR of 500,
    of 50 from 100 and of 10 below that, so the last milestone is 0."""
    if backlog <= 0:
        return None
    step = 100 if backlog >= 500 else 50 if backlog >= 100 else 10
    target = (backlog - 1) // step * step
    return target, backlog - target


def monthly_reads(rows, months=RECORD_MONTHS):
    """``(current, past)``: books read in the current month so far and in
    each of the ``months`` months before it (oldest first), from the
    cumulative read count of ``rows``. Months without an earlier snapshot
    to compare with are left out (``current`` is then ``None``)."""
    today = rows[-1][0]
    counts = []
    for back in range(months, -1, -1):
        start = _value_at(rows, _months_back(today, back + 1), 2)
        if start is None:
            counts.append(None)
        else:
            counts.append(_value_at(rows, _months_back(today, back), 2)
                          - start)
    return counts[-1], [c for c in counts[:-1] if c is not None]


def _months(tr, count):
    if count == 1:
        return tr("{count} month").format(count=count)
    return tr("{count} months").format(count=count)


def month_goal_lines(rows, tr, buy_target=None, decimal_sep='.'):
    """Tooltip lines for the monthly goal "read at least as many books as
    you add" (net change of the TBR ≤ 0) and what goes with it: this and
    last month in one line, the books read and – with a ``buy_target`` –
    bought this month in one line, the reduction streak once there is one
    or a record to beat, and the next TBR milestone."""
    lines = goal_lines(rows, tr)
    lines.extend(activity_lines(rows, tr, buy_target, decimal_sep))
    streak, record = reduction_streak(rows)
    if record:
        lines.append(tr("Reduction streak: {streak} · record: {record}")
                     .format(streak=_months(tr, streak), record=record))
    lines.extend(milestone_lines(rows, tr))
    return lines


def goal_lines(rows, tr):
    """The line for the monthly goal of this and of last month, e.g.
    "This month: −3 (goal reached) · last month: +8 (goal missed)"; last
    month is left out where there is nothing to compare with, and the
    whole line for a library younger than a month."""
    current, previous = month_nets(rows)
    parts = []
    if current is not None:
        status = (tr("goal reached") if current <= 0
                  else tr("{count} to go").format(count=current))
        parts.append(tr("This month: {net} ({status})").format(
            net=_signed(current), status=status))
    if previous is not None:
        parts.append(tr("last month: {net} ({result})").format(
            net=_signed(previous),
            result=tr("goal reached") if previous <= 0
            else tr("goal missed")))
    return [" · ".join(parts)] if parts else []


def activity_lines(rows, tr, buy_target=None, decimal_sep='.'):
    """The line for the books read this month (against the best month of
    the last :data:`RECORD_MONTHS` months) and, with a ``buy_target``,
    the books bought this month (against the target), e.g. "Read this
    month: 9 (24-month record: 16) · Bought: 6 (target 2: 4 over)". The
    parts that do not apply are left out, and so is the line."""
    read = read_text(rows, tr)
    bought = buy_text(rows, tr, buy_target, decimal_sep, first=read is None)
    parts = [part for part in (read, bought) if part]
    return [" · ".join(parts)] if parts else []


def short_term_trend(rows, months=SHORT_TREND_MONTHS):
    """Typical monthly change of the TBR over the last full months: the
    median of their net changes (:func:`net_series`), which a single
    bulk month hardly moves. ``None`` below
    :data:`SHORT_TREND_MIN_MONTHS` full months."""
    nets = net_series(rows)[:-1][-months:]
    if len(nets) < SHORT_TREND_MIN_MONTHS:
        return None
    return statistics.median(nets)


def trend_lines(rows, tr, forecast_slope=None, decimal_sep='.'):
    """The line comparing the short-term trend with the slope of the
    forecast (books per month, ``None`` without one), which rests on a
    much longer window and so lags behind a change in behaviour."""
    trend = short_term_trend(rows)
    if trend is None:
        return []
    text = tr("Last {months} months: {trend} per month (typical)").format(
        months=SHORT_TREND_MONTHS,
        trend=_signed_decimal(trend, decimal_sep))
    if forecast_slope is not None:
        text += tr(" · forecast: {forecast}").format(
            forecast=_signed_decimal(forecast_slope, decimal_sep))
    return [text]


def milestone_lines(rows, tr):
    """The line for the next TBR milestone (see :func:`milestone`)."""
    goal = milestone(rows[-1][3])
    if goal is None:
        return []
    return [tr("Next milestone: TBR {milestone} ({count} to go)").format(
        milestone=goal[0], count=goal[1])]


def read_text(rows, tr):
    """The books read this month against the best month of the last
    :data:`RECORD_MONTHS` months (the current month counts too), or
    ``None`` while nothing has been read."""
    current, past = monthly_reads(rows)
    record = max(past + [current] if current is not None else past,
                 default=0)
    if current is None or not record:
        return None
    return tr("Read this month: {count} ({months}-month record: "
              "{record})").format(count=current, months=RECORD_MONTHS,
                                  record=record)


def purchases_this_month(rows):
    """Books added in the current month so far, or ``None`` if the
    library has no snapshot before this month to compare with."""
    start = _value_at(rows, _months_back(rows[-1][0], 1), 1)
    return None if start is None else rows[-1][1] - start


def _number(value, decimal_sep):
    return '{:g}'.format(value).replace('.', decimal_sep)


def buy_text(rows, tr, target, decimal_sep='.', first=False):
    """The books bought this month against the monthly purchase
    ``target``, or ``None`` without a target or a month to compare.
    ``first``: it starts the line and so says "this month" itself."""
    count = purchases_this_month(rows)
    if target is None or count is None:
        return None
    if count > target:
        result = tr("{diff} over").format(
            diff=_number(count - target, decimal_sep))
    elif count == target:
        result = tr("on target")
    else:
        result = tr("{diff} left").format(
            diff=_number(target - count, decimal_sep))
    template = (tr("Bought this month: {count} (target {target}: {result})")
                if first else
                tr("Bought: {count} (target {target}: {result})"))
    return template.format(count=count, target=_number(target, decimal_sep),
                           result=result)


def reading_status_lines(reading, tr):
    """The line for the books being read, paused and begun (see
    ``export_reading_status.reading_status``): only the non-zero parts,
    none if there are no such books or ``reading`` is ``None``."""
    if not reading:
        return []
    parts = []
    if reading["reading"]:
        parts.append(tr("In progress: {count}").format(
            count=reading["reading"]))
    if reading["paused"]:
        parts.append(tr("paused: {count}").format(count=reading["paused"]))
    if reading["started"]:
        parts.append(tr("started: {count}").format(count=reading["started"]))
    return [" · ".join(parts)] if parts else []


def _hint(tr):
    return tr("Whole library · click to open the burn-up chart")


def status_summary(rows, tr, pace_lines=(), month_goal=False,
                   buy_target=None, decimal_sep='.', reading=None,
                   forecast_slope=None):
    """``(text, tooltip)`` for the snapshots ``rows`` (see
    :func:`backlog_trend`). ``pace_lines`` are the required-pace
    sentences of the burn-up chart, appended to the tooltip;
    ``month_goal`` adds the monthly-goal lines (:func:`month_goal_lines`)
    after the share of the TBR; ``buy_target`` (books per month, or
    ``None``) adds the purchase line to them; ``reading`` (the counts of
    ``export_reading_status.reading_status()``) adds the line for the
    books in progress below the share of the TBR. With ``month_goal``,
    ``forecast_slope`` (books per month, or ``None``) is compared with the
    short-term trend (:func:`trend_lines`) below the change against 12
    months ago."""
    _day, total, read, backlog = rows[-1]
    text = tr("TBR: {backlog}").format(backlog=backlog)
    lines = [tr("{total} books, {read} of them read ({percent} %)").format(
            total=total, read=read, percent=_share(read, total)),
        tr("TBR: {backlog} ({percent} % of the library)").format(
            backlog=backlog, percent=_share(backlog, total))]
    lines.extend(reading_status_lines(reading, tr))
    if month_goal:
        lines.extend(month_goal_lines(rows, tr, buy_target, decimal_sep))
    trend = backlog_trend(rows)
    if trend is not None:
        then, change = trend
        if change:
            text += ' {}{}'.format('▲' if change > 0 else '▼', abs(change))
        lines.append(tr("{months} months ago: {backlog} ({change})").format(
            months=TREND_MONTHS, backlog=then, change=_signed(change)))
    if month_goal:
        lines.extend(trend_lines(rows, tr, forecast_slope, decimal_sep))
    lines.extend(pace_lines)
    lines.append(_hint(tr))
    return text, '\n'.join(lines)


def empty_summary(tr):
    """``(text, tooltip)`` for a library without usable books."""
    return (tr("TBR: {backlog}").format(backlog=0),
            '\n'.join([tr("No data available for this analysis."),
                       _hint(tr)]))


def problem_summary(problem_lines, tr):
    """``(text, tooltip)`` when the configured columns are unusable;
    ``problem_lines`` come from ``describe_column_problems()``."""
    return (tr("TBR: {backlog}").format(backlog='–'),
            '\n'.join(list(problem_lines) + [
                tr("You can change the column names in the plugin "
                   "settings.")]))


def error_summary(tr):
    """``(text, tooltip)`` when reading the library failed."""
    return (tr("TBR: {backlog}").format(backlog='?'),
            tr("Could not read the library."))
