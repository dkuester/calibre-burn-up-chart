"""
Text and tooltip of the TBR widget in Calibre's status bar.

Qt-/Calibre-free: the caller reads the library and passes the
translation function, so the module stays unit-testable. Tests import
it flat (see ``tests/conftest.py``).
"""

import calendar

# Months back for the trend in the status bar and the tooltip
TREND_MONTHS = 12


def _signed(n):
    if n > 0:
        return '+{}'.format(n)
    if n < 0:
        return '−{}'.format(-n)
    return '±0'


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


def _backlog_at(rows, day):
    """TBR at the end of ``day`` (the last snapshot at or before it), or
    ``None`` if the library has no snapshot that old."""
    older = [row for row in rows if row[0] <= day]
    return older[-1][3] if older else None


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


def month_goal_lines(rows, tr):
    """Tooltip lines for the monthly goal "read at least as many books as
    you add" (net change of the TBR ≤ 0): this month and last month."""
    current, previous = month_nets(rows)
    lines = []
    if current is not None:
        if current <= 0:
            lines.append(tr("This month: {net} · monthly goal reached")
                         .format(net=_signed(current)))
        else:
            lines.append(tr("This month: {net} · {count} to go").format(
                net=_signed(current), count=current))
    if previous is not None:
        lines.append(tr("Last month: {net} · monthly goal {result}").format(
            net=_signed(previous),
            result=tr("reached") if previous <= 0 else tr("missed")))
    return lines


def _hint(tr):
    return tr("Whole library · click to open the burn-up chart")


def status_summary(rows, tr, pace_lines=(), month_goal=False):
    """``(text, tooltip)`` for the snapshots ``rows`` (see
    :func:`backlog_trend`). ``pace_lines`` are the required-pace
    sentences of the burn-up chart, appended to the tooltip;
    ``month_goal`` adds the monthly-goal lines (:func:`month_goal_lines`)
    after the share of the TBR."""
    _day, total, read, backlog = rows[-1]
    text = tr("TBR: {backlog}").format(backlog=backlog)
    lines = [tr("{total} books, {read} of them read ({percent} %)").format(
            total=total, read=read, percent=_share(read, total)),
        tr("TBR: {backlog} ({percent} % of the library)").format(
            backlog=backlog, percent=_share(backlog, total))]
    if month_goal:
        lines.extend(month_goal_lines(rows, tr))
    trend = backlog_trend(rows)
    if trend is not None:
        then, change = trend
        if change:
            text += ' {}{}'.format('▲' if change > 0 else '▼', abs(change))
        lines.append(tr("{months} months ago: {backlog} ({change})").format(
            months=TREND_MONTHS, backlog=then, change=_signed(change)))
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
