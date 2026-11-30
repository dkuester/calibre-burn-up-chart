"""
Key-figures report as Markdown or HTML.

Qt-/Calibre-free: the caller collects the figures (see ``build_report``)
and passes the translation function, so the module stays unit-testable.
Tests import it flat (see ``tests/conftest.py``).
"""

import html
import re
from datetime import date

MARKDOWN = 'md'
HTML = 'html'


def _number(value, decimals, decimal_sep):
    return '{:.{}f}'.format(value, decimals).replace('.', decimal_sep)


def percent(part, whole, decimal_sep='.'):
    """``part`` as a whole-number share of ``whole``, e.g. '37 %';
    '–' if ``whole`` is 0."""
    if not whole:
        return '–'
    return _number(100 * part / whole, 0, decimal_sep) + ' %'


def pace_number(value, decimal_sep='.'):
    """Books per month with one decimal; tiny positive values as '< 0.1'
    instead of a misleading '0.0'."""
    if 0 < value < 0.05:
        return '< ' + _number(0.1, 1, decimal_sep)
    return _number(value, 1, decimal_sep)


def pace_text(pace, tr, decimal_sep='.'):
    """What to do to reach the goal of ``pace``, a dict from
    ``export_reading_status.required_pace()`` – e.g. 'read 4.6 books/month
    (buying stays at 3.2) or buy at most 2.1 books/month (reading stays
    at 2.1)'. Each half names the rate it holds constant, so the
    assumption behind it is visible without guessing. ``tr`` translates
    the templates."""
    if pace['status'] == 'reached':
        return tr("already reached")
    if pace['status'] == 'too_close':
        return tr("target date too close – choose a later date in the "
                  "settings")
    if pace['read_needed'] is None:
        return tr("reduce the TBR by {reduction} books/month").format(
            reduction=pace_number(pace['reduction'], decimal_sep))
    read = pace_number(pace['read_needed'], decimal_sep)
    added = pace_number(pace['added_rate'], decimal_sep)
    read_rate = pace_number(pace['read_rate'], decimal_sep)
    if pace['max_added'] > 0:
        return tr("read {read} books/month (buying stays at {added}) or "
                  "buy at most {max} books/month (reading stays at "
                  "{read_rate})").format(
            read=read, added=added,
            max=pace_number(pace['max_added'], decimal_sep),
            read_rate=read_rate)
    return tr("read {read} books/month (buying stays at {added}) or buy "
              "nothing and still read {reduction} books/month").format(
        read=read, added=added,
        reduction=pace_number(pace['reduction'], decimal_sep))


def target_pace_text(pace, tr, decimal_sep='.'):
    """What to do at a fixed purchase target (``pace`` from
    ``export_reading_status.pace_for_target()``): read the target plus
    the required reduction."""
    if pace['status'] == 'reached':
        return tr("already reached")
    if pace['status'] == 'too_close':
        return tr("target date too close – choose a later date in the "
                  "settings")
    return tr("read {read} books/month at a purchase target of {buy}").format(
        read=pace_number(pace['read_needed'], decimal_sep),
        buy=pace_number(pace['added_rate'], decimal_sep))


def adherence_text(adh, tr, decimal_sep='.'):
    """The purchase target compared to the actual rate (``adh`` from
    ``export_reading_status.purchase_adherence()``), for the report and
    the rates chart's header."""
    return tr("Target ≤ {target} books/month — {actual}/month over the "
              "last {months} months, {over} over plan").format(
        target=pace_number(adh['target'], decimal_sep),
        actual=pace_number(adh['actual'], decimal_sep),
        months=adh['months'],
        over=_number(adh['over_plan'], 0, decimal_sep))


def pace_tooltip_lines(goals, target_buy_rate, tr, decimal_sep='.'):
    """One sentence per goal for the status-bar tooltip, from the
    ``(target_backlog, pace)`` pairs of ``pace_goals()`` – e.g.
    'TBR = 0: read 16.6 books/month (buying stays at 10.9) or buy at
    most 0.3 books/month (reading stays at 6.1)'."""
    lines = []
    for target, pace in goals:
        label = tr("TBR = {tbr}").format(tbr=target)
        text = (target_pace_text(pace, tr, decimal_sep)
                if target_buy_rate is not None
                else pace_text(pace, tr, decimal_sep))
        lines.append('{}: {}'.format(label, _capitalize(text)))
    return lines


def pace_table(tr, goals, target_buy_rate, decimal_sep='.'):
    """Compact pace table for the burn-up chart: one row per goal, one
    column per way, so the goal is named once instead of in every
    sentence.

    ``goals`` is a list of ``(target_backlog, pace)`` where ``pace`` is
    from ``export_reading_status.required_pace()`` (its ``mix_*`` fields
    fill the mixed column) or, with a ``target_buy_rate``, from
    ``pace_for_target()`` (then there is a single column).

    :return: ``(columns, rows)`` – the header labels and, per goal,
        ``(label, [cell, …])``, all ready to draw as strings.
    """
    if target_buy_rate is not None:
        columns = [tr("Read (purchase target {buy}/month)").format(
            buy=pace_number(target_buy_rate, decimal_sep))]
    else:
        columns = [tr("Only read more"), tr("Only buy less"),
                   tr("Mixed (buy → read)")]
    rows = []
    for target, pace in goals:
        label = tr("TBR = {tbr}").format(tbr=target)
        if pace['status'] == 'reached':
            cells = [tr("already reached")] + [''] * (len(columns) - 1)
        elif pace['status'] == 'too_close' or pace['read_needed'] is None:
            cells = ['–'] + [''] * (len(columns) - 1)
        elif target_buy_rate is not None:
            cells = [pace_number(pace['read_needed'], decimal_sep)]
        else:
            cells = [
                pace_number(pace['read_needed'], decimal_sep),
                pace_number(pace['max_added'], decimal_sep),
                tr("{buy} → {read}").format(
                    buy=pace_number(pace['mix_added'], decimal_sep),
                    read=pace_number(pace['mix_read_needed'], decimal_sep)),
            ]
        rows.append((label, cells))
    return columns, rows


def pace_help(rates, tr, decimal_sep='.'):
    """Plain-text explanation of how the pace lines and the forecast are
    calculated, for the burn-up chart's info button. ``rates`` is the
    ``export_reading_status.robust_rates()`` dict."""
    parts = [tr("The purchase and reading rates are a typical month: the "
                "capped mean of the last {months} full months, where the "
                "10 % highest and lowest months count only as much as "
                "their neighbours, so bulk imports barely count.").format(months=rates.get('months', 24))]
    if rates.get('added') is not None and rates.get('read') is not None:
        parts.append(tr("Currently that is {added} bought / {read} read "
                        "per month.").format(
            added=pace_number(rates['added'], decimal_sep),
            read=pace_number(rates['read'], decimal_sep)))
    parts.append(tr("Each recommendation has two halves with different "
                    "assumptions: 'read N books/month' assumes you keep "
                    "buying at the typical rate, 'buy at most M "
                    "books/month' assumes you keep reading at the typical "
                    "rate."))
    parts.append(tr("The forecast line continues today's TBR from these "
                    "rates, with a band that covers 80 % of cases."))
    return '\n\n'.join(parts)


def month_format(date_format):
    """``date_format`` without the day: '%d.%m.%Y' -> '%m.%Y',
    '%Y-%m-%d' -> '%Y-%m'."""
    return re.sub(r'%d[-./ ]|[-./ ]?%d', '', date_format, count=1)


def forecast_label(fc, tr):
    """Name of the forecast ``fc`` (from ``forecast_backlog()``) for the
    legend and the report."""
    if fc['status'] == 'none':
        return tr("Forecast")
    if fc['status'] == 'preliminary':
        return tr("Forecast (preliminary, {months} months)").format(
            months=fc['months'])
    return tr("Forecast (typical month of the last {months} months)").format(
        months=fc['months'])


def forecast_text(fc, tr, date_format, decimal_sep='.'):
    """Outcome of the forecast ``fc`` as a month range rather than an
    exact day, e.g. 'TBR = 0 between 03.2031 and 11.2034' or 'TBR grows
    by about 5.8 books/month'."""
    if fc['status'] == 'none':
        return tr("Not enough data for a forecast ({months} of {needed} "
                  "full months).").format(months=fc['months'], needed=3)
    if fc['start'] <= 0:
        return tr("The TBR is already empty.")
    if fc['slope'] > 0:
        return tr("TBR grows by about {books} books/month").format(
            books=pace_number(fc['slope'], decimal_sep))
    if fc['zero_date'] is None:
        return tr("The TBR is not shrinking at the current rate.")
    fmt = month_format(date_format)
    if fc['zero_late'] is None:
        return tr("TBR = 0 at the earliest in {early}").format(
            early=fc['zero_early'].strftime(fmt))
    return tr("TBR = 0 between {early} and {late}").format(
        early=fc['zero_early'].strftime(fmt),
        late=fc['zero_late'].strftime(fmt))


def _capitalize(text):
    return text[:1].upper() + text[1:]


def pace_rows(data, tr, decimal_sep='.'):
    """Report rows for the required pace, one per goal. With a configured
    purchase target the row names the reading rate at that target;
    otherwise it names the two computed ways and the mixed way."""
    if data.get('target_buy_rate') is not None:
        paces = [data['pace_target']]
        if (data['pace_target_soft']['target_backlog']
                != data['pace_target']['target_backlog']):
            paces.append(data['pace_target_soft'])
        return [(tr("Required pace (TBR = {tbr})").format(
                    tbr=p['target_backlog']),
                 _capitalize(target_pace_text(p, tr, decimal_sep)))
                for p in paces]
    paces = [data['pace']]
    if data['pace_soft']['target_backlog'] != data['pace']['target_backlog']:
        paces.append(data['pace_soft'])
    return [(tr("Required pace (TBR = {tbr})").format(
                tbr=pace['target_backlog']),
             _capitalize(pace_text(pace, tr, decimal_sep)))
            for pace in paces]


def adherence_rows(data, tr, decimal_sep='.'):
    """Report row for the purchase target vs. the actual rate, or nothing
    without a target or enough data."""
    adh = data.get('adherence')
    if not adh or adh['status'] == 'none':
        return []
    return [(tr("Purchase target"), adherence_text(adh, tr, decimal_sep))]


def speed_rows(speed, tr, decimal_sep='.'):
    """Report rows for the reading speed ``speed`` (from
    ``export_reading_status.reading_speed()``)."""
    return [
        (tr("Read"), tr("{pages} pages/month ({per_day} per day)").format(
            pages=_number(speed['pages_per_month'], 0, decimal_sep),
            per_day=_number(speed['pages_per_day'], 0, decimal_sep))),
        (tr("Based on"), tr(
            "{known} of {read} read books with a page count ({percent})"
        ).format(known=speed['known_books'], read=speed['read_books'],
                 percent=percent(speed['known_books'], speed['read_books'],
                                  decimal_sep))),
    ]


def speed_line(speed, tr, decimal_sep='.'):
    """One line with the reading speed for a chart header, or ``None``
    if ``speed`` (``export_reading_status.reading_speed()``) is missing or
    has no figures."""
    if not speed or speed.get('pages_per_month') is None:
        return None
    return tr("Reading speed: {pages} pages/month ({per_day} per day)").format(
        pages=_number(speed['pages_per_month'], 0, decimal_sep),
        per_day=_number(speed['pages_per_day'], 0, decimal_sep))


def _grouped(value, decimal_sep='.'):
    """``value`` as a whole number with thousands separators: 491,000 or,
    with a decimal comma, 491.000."""
    text = '{:,.0f}'.format(value)
    return text.replace(',', '.') if decimal_sep == ',' else text


def _round_pages(value):
    """``value`` rounded to hundreds below 10,000 pages, else to
    thousands – an estimate must not look more exact than it is."""
    step = 100 if value < 10000 else 1000
    return int(round(value / step)) * step


def tbr_years(tbr_pages, speed):
    """Years to read the pages in the TBR at the reading speed, or
    ``None`` without either (``tbr_pages`` from
    ``export_reading_status.tbr_pages()``, ``speed`` from
    ``reading_speed()``)."""
    if not tbr_pages or not speed or not speed.get('pages_per_month'):
        return None
    return tbr_pages['estimated_pages'] / speed['pages_per_month'] / 12


def tbr_pages_rows(tbr_pages, speed, tr, decimal_sep='.'):
    """Report rows for the pages in the TBR and how long they last at the
    reading speed; none without page counts."""
    if not tbr_pages:
        return []
    rows = [(tr("Pages in the TBR"), tr(
        "≈ {pages} (page count known for {known} of {books} books, the "
        "rest estimated at {median} pages)").format(
        pages=_grouped(_round_pages(tbr_pages['estimated_pages']),
                       decimal_sep),
        known=tbr_pages['known_books'], books=tbr_pages['books'],
        median=_number(tbr_pages['median_pages'], 0, decimal_sep)))]
    years = tbr_years(tbr_pages, speed)
    if years is not None:
        rows.append((tr("At the reading speed"), tr(
            "≈ {years} years ({pages} pages/month)").format(
            years=_number(years, 1, decimal_sep),
            pages=_grouped(speed['pages_per_month'], decimal_sep))))
    return rows


def tbr_pages_line(tbr_pages, speed, tr, decimal_sep='.'):
    """One line for a chart header – the pages in the TBR and, with a
    reading speed, how long they last – or ``None`` without page counts."""
    if not tbr_pages:
        return None
    pages = _grouped(_round_pages(tbr_pages['estimated_pages']), decimal_sep)
    years = tbr_years(tbr_pages, speed)
    if years is None:
        return tr("≈ {pages} pages in the TBR").format(pages=pages)
    return tr("≈ {pages} pages in the TBR · ≈ {years} years at the "
              "reading speed").format(
        pages=pages, years=_number(years, 0, decimal_sep))


def speed_note(speed, tr):
    """Explanation of the reading-speed figures for the report."""
    return tr("Pages read per month, from books with a known page count; "
              "books without one are estimated with the median, and "
              "months without reading count as 0.")


def bucket_label(tr, index, bucket_count, max_years):
    """Label of age bucket ``index`` (see ``age_buckets()``): '< 1 year',
    '2–3 years' or, for a capped last bucket, '10+ years'."""
    if index == 0:
        return tr("< 1 year")
    if index == max_years and index == bucket_count - 1:
        return tr("{years}+ years").format(years=index)
    return tr("{start}–{end} years").format(start=index, end=index + 1)


# Month abbreviations, translated where they are shown
MONTH_NAMES = ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
               "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")

# |ahead| below this counts as on target (books)
ON_TARGET = 0.05


def month_name(tr, month):
    """Translated abbreviation of ``month`` (1–12)."""
    return tr(MONTH_NAMES[month - 1])


def goal_title(summary, tr, decimal_sep='.'):
    """'Reading goal 2026: 22 of 30 books (73 %)' for a
    ``reading_goal.year_summary()``."""
    return tr("Reading goal {year}: {read} of {goal} books "
              "({percent})").format(
        year=summary['year'], read=summary['read'], goal=summary['goal'],
        percent=percent(summary['read'], summary['goal'], decimal_sep))


def goal_status_text(summary, tr, decimal_sep='.'):
    """Where the goal stands: ahead of or behind the target for today,
    or how a finished year ended."""
    if summary['state'] == 'planned':
        return tr("the year has not started yet")
    if summary['state'] == 'finished':
        missing = summary['goal'] - summary['read']
        if missing <= 0:
            return tr("goal reached")
        return tr("{books} books short of the goal").format(books=missing)
    ahead = summary['ahead']
    if ahead >= ON_TARGET:
        return tr("{books} books ahead of the target").format(
            books=_number(ahead, 1, decimal_sep))
    if ahead <= -ON_TARGET:
        return tr("{books} books behind the target").format(
            books=_number(-ahead, 1, decimal_sep))
    return tr("on target")


def goal_pace_text(summary, tr, date_format, decimal_sep='.'):
    """Books per month still needed by 31 December, or ``None`` once the
    year is over."""
    needed = summary['needed_per_month']
    if needed is None:
        return None
    if needed == 0:
        return tr("goal already reached")
    return tr("{books} books/month until {date}").format(
        books=pace_number(needed, decimal_sep),
        date=date(summary['year'], 12, 31).strftime(date_format))


def goal_pages_text(summary, tr, decimal_sep='.'):
    """'7574 of 12140 pages (62 %)', plus the pages per day still
    needed while the year runs."""
    text = tr("{read} of {goal} pages ({percent})").format(
        read=summary['read_pages'], goal=summary['goal_pages'],
        percent=percent(summary['read_pages'], summary['goal_pages'],
                         decimal_sep))
    if summary['pages_per_day']:
        text += ', ' + tr("{pages} pages/day needed").format(
            pages=_number(summary['pages_per_day'], 0, decimal_sep))
    return text


def goal_own_text(summary, tr):
    """'58 books, 22 of them from the list' (own data)."""
    return tr("{books} books, {on_list} of them from the list").format(
        books=summary['own_read'], on_list=summary['own_on_list'])


def goal_header_lines(summary, tr, date_format, decimal_sep='.'):
    """Key-figure lines below the title of the yearly-goal chart."""
    status = goal_status_text(summary, tr, decimal_sep)
    if summary['state'] == 'running':
        first = tr("Target today: {expected} · {status}").format(
            expected=_number(summary['expected'], 1, decimal_sep),
            status=status)
    else:
        first = _capitalize(status)
    pace = goal_pace_text(summary, tr, date_format, decimal_sep)
    if pace is not None:
        first += ' · ' + tr("Required: {pace}").format(pace=pace)
    return [
        first,
        tr("Pages: {pages}").format(
            pages=goal_pages_text(summary, tr, decimal_sep)),
        tr("Read in {year} in total (own data): {own}").format(
            year=summary['year'], own=goal_own_text(summary, tr)),
    ]


def _period(challenge, date_format):
    if challenge['start'] is None or challenge['end'] is None:
        return '–'
    return '{} – {}'.format(challenge['start'].strftime(date_format),
                            challenge['end'].strftime(date_format))


def goal_sections(goal, tr, date_format, decimal_sep='.'):
    """Report sections for ``goal``, the dict from
    ``reading_goal.report_data()``."""
    s = goal['summary']
    year = s['year']
    rows = [
        (tr("Books on the list"), str(s['goal'])),
        (tr("Read"), '{} ({})'.format(
            s['read'], percent(s['read'], s['goal'], decimal_sep))),
    ]
    if s['state'] == 'running':
        rows.append((tr("Target today"),
                     _number(s['expected'], 1, decimal_sep)))
    rows.append((tr("Status"),
                 _capitalize(goal_status_text(s, tr, decimal_sep))))
    pace = goal_pace_text(s, tr, date_format, decimal_sep)
    if pace is not None:
        rows.append((tr("Required pace"), _capitalize(pace)))
    if s['projection'] is not None:
        rows.append((tr("Projection for {date}").format(
                        date=date(year, 12, 31).strftime(date_format)),
                     tr("{books} books").format(
                         books=_number(s['projection'], 0, decimal_sep))))
    rows.append((tr("Pages"), goal_pages_text(s, tr, decimal_sep)))
    rows.append((tr("Read in {year} in total (own data)").format(year=year),
                 goal_own_text(s, tr)))
    rows.append((tr("Read list books from the TBR"),
                 tr("{books} of {read} (added before {year})").format(
                     books=s['from_tbr'], read=len(s['read_books']),
                     year=year)))
    if s['delay_median'] is not None:
        rows.append((tr("Time between purchase and reading (median)"),
                     tr("{days} days").format(
                         days=int(round(s['delay_median'])))))
    note = tr("Reading Goal counts only the books on its yearly list; "
              "the figures marked as own data come from your library.")
    if s['date_mismatches']:
        note += ' ' + tr("{books} read list books have a different read "
                         "date in your library or are not marked as "
                         "read there.").format(books=s['date_mismatches'])
    sections = [{
        'heading': tr("Reading goal {year} (Reading Goal plugin)").format(
            year=year),
        'rows': rows,
        'note': note,
    }]

    if s['month_count']:
        sections.append({
            'heading': tr("Reading goal {year} by month").format(year=year),
            'table': (
                [tr("Month"), tr("From the list"), tr("Read in total"),
                 tr("Added"), tr("Change of the TBR")],
                [[month_name(tr, i + 1), str(m['list']), str(m['read']),
                  str(m['added']), '{:+d}'.format(m['added'] - m['read'])]
                 for i, m in enumerate(s['months'][:s['month_count']])],
            ),
            'note': tr("Read in total and added: own data. Read books "
                       "without a read date are not counted."),
        })

    if s['challenges']:
        sections.append({
            'heading': tr("Other challenges {year}").format(year=year),
            'table': (
                [tr("Challenge"), tr("Books"), tr("Progress"),
                 tr("Period")],
                [[c['name'], str(c['count']), '{} %'.format(c['progress']),
                  _period(c, date_format)] for c in s['challenges']],
            ),
        })

    sections.append({
        'heading': tr("Reading goals by year"),
        'table': (
            [tr("Year"), tr("Books on the list"), tr("Read"), tr("Share"),
             tr("Read in total (own data)")],
            [[str(r['year']), str(r['goal']), str(r['read']),
              percent(r['read'], r['goal'], decimal_sep),
              str(r['own_read'])] for r in goal['years']],
        ),
    })
    return sections


def build_sections(data, tr, date_format, decimal_sep='.'):
    """Report content as a list of sections.

    Each section is a dict with ``heading`` and either ``rows`` (label,
    value pairs) or ``table`` (header list, row lists), plus an optional
    ``note``. ``data`` holds the figures:

    - ``total``, ``read``, ``backlog``: current library counts
    - ``tbr_pages`` (optional): dict from ``tbr_pages()`` or ``None``;
      with ``speed`` (from ``reading_speed()``) it adds the pages in the
      TBR and how long they last to the "Library" section
    - ``last12``: dict with ``added`` and ``read`` of the last 12 months
    - ``target_date``, ``target_tbr``: goal from the settings
    - ``forecast``: dict from ``forecast_backlog()``
    - ``pace``, ``pace_soft``: dicts from ``required_pace()`` for TBR = 0
      and for the gentle reduction
    - ``delay``: dict from ``delay_statistics()`` or ``None``
    - ``age``: dict with ``median_years`` (or ``None``), ``max_years``
      and ``counts``, the number of books per ``age_buckets()`` bucket
    - ``quality``: dict with ``missing`` and ``before_added`` (read
      dates) and ``series_names``, ``series_duplicates`` and
      ``series_gaps`` (optional, from ``series.problem_counts()``); only
      non-zero counts are listed
    - ``goal`` (optional): dict from ``reading_goal.report_data()``, or
      ``None`` without Reading Goal data (see :func:`goal_sections`)
    """
    sections = []

    sections.append({
        'heading': tr("Library"),
        'rows': [
            (tr("Books in total"), str(data['total'])),
            (tr("Read"), '{} ({})'.format(
                data['read'],
                percent(data['read'], data['total'], decimal_sep))),
            (tr("Unread (TBR)"), '{} ({})'.format(
                data['backlog'],
                percent(data['backlog'], data['total'], decimal_sep))),
        ] + tbr_pages_rows(data.get('tbr_pages'), data.get('speed'), tr,
                           decimal_sep),
    })

    added, read = data['last12']['added'], data['last12']['read']
    sections.append({
        'heading': tr("Last 12 months"),
        'rows': [
            (tr("Books added"), str(added)),
            (tr("Read"), str(read)),
            (tr("Change of the TBR"), '{:+d}'.format(added - read)),
        ],
    })

    speed = data.get('speed')
    if speed and speed['status'] != 'none':
        sections.append({
            'heading': tr("Reading speed"),
            'rows': speed_rows(speed, tr, decimal_sep),
            'note': speed_note(speed, tr),
        })

    fc = data['forecast']
    pace = data['pace']
    if pace['added_rate'] is None:
        note = None
    else:
        note = tr("Required pace at the typical purchase rate ({added}) "
                  "and reading rate ({read}) per month: mean of the last "
                  "{months} full months, where the 10 % highest and "
                  "lowest months count only as much as their "
                  "neighbours, so bulk imports barely count. The "
                  "forecast uses the same rates.").format(
            added=pace_number(pace['added_rate'], decimal_sep),
            read=pace_number(pace['read_rate'], decimal_sep),
            months=fc['months'])
    sections.append({
        'heading': tr("Goal and forecast"),
        'rows': [
            (tr("Goal"), tr("TBR = 0 on {date}").format(
                date=data['target_date'].strftime(date_format))),
            (tr("Gentle reduction"), tr("TBR = {tbr} on {date}").format(
                tbr=data['target_tbr'],
                date=data['target_date'].strftime(date_format))),
            (forecast_label(fc, tr),
             forecast_text(fc, tr, date_format, decimal_sep)),
        ] + pace_rows(data, tr, decimal_sep)
            + adherence_rows(data, tr, decimal_sep),
        'note': note,
    })

    if data.get('goal'):
        sections += goal_sections(data['goal'], tr, date_format,
                                  decimal_sep)

    delay = data['delay']
    if delay is not None:
        sections.append({
            'heading': tr("Time between purchase and reading"),
            'rows': [
                (tr("Median"), tr("{days} days").format(
                    days=int(round(delay['median'])))),
                (tr("Mean"), tr("{days} days").format(
                    days=int(round(delay['mean'])))),
                (tr("Range"), tr("{min}–{max} days").format(
                    min=delay['min'], max=delay['max'])),
                (tr("Books"), str(delay['count'])),
            ],
        })

    age = data['age']
    if age['median_years'] is not None:
        counts = age['counts']
        buckets = [(bucket_label(tr, i, len(counts), age['max_years']), n)
                   for i, n in enumerate(counts)]
        total = sum(counts)
        sections.append({
            'heading': tr("Age of the TBR"),
            'table': (
                [tr("Time in the TBR"), tr("Books"), tr("Share")],
                [[label, str(count), percent(count, total, decimal_sep)]
                 for label, count in buckets],
            ),
            'note': tr("Median age: {years} years").format(
                years=_number(age['median_years'], 1, decimal_sep)),
        })

    q = data['quality']
    rows = [(label, str(q.get(key, 0))) for key, label in (
        ('missing', tr("Read books without a read date")),
        ('before_added', tr("Read before being added")),
        ('series_names', tr("Series under several names")),
        ('series_duplicates', tr("Series with duplicate volume numbers")),
        ('series_gaps', tr("Series with gaps")),
    ) if q.get(key)]
    if rows:
        section = {'heading': tr("Data quality"), 'rows': rows}
        if q['missing'] or q['before_added']:
            section['note'] = tr("The charts count books without a usable "
                                 "read date as read on the day they were "
                                 "added.")
        sections.append(section)

    return sections


# Share of estimated read dates from which the year review says so
ESTIMATED_NOTE_SHARE = 0.2


def _delta(value, decimal_sep='.'):
    """``value`` with its sign (a real minus) and thousands separators."""
    return ('+' if value >= 0 else '−') + _grouped(abs(value), decimal_sep)


def year_review_sections(rv, tr, decimal_sep='.'):
    """Sections of the year review (see ``year_review.review``):
    what was read, then what happened to the TBR."""
    year = rv['year']
    reading = []
    books = str(rv['books'])
    if rv['estimated']:
        books += ' ' + tr("({n} of them with an estimated year)").format(
            n=rv['estimated'])
    if rv.get('loans'):
        books += ' ' + tr("({n} of them borrowed)").format(n=rv['loans'])
    reading.append((tr("Books read"), books))
    prev = rv['previous']
    if prev is not None:
        change = prev['current'] - prev['books']
        if prev['through'] is None:
            label = tr("Previous year")
            value = '{} ({})'.format(prev['books'], _delta(change))
        else:
            label = tr("Previous year until the end of {month}").format(
                month=month_name(tr, prev['through']))
            value = tr("{then} against {now} this year ({change})").format(
                then=prev['books'], now=prev['current'],
                change=_delta(change))
        reading.append((label, value))
    pages = rv['pages']
    if pages is not None:
        reading.append((tr("Pages read"), _grouped(pages['total'],
                                                   decimal_sep)))
        before = rv['previous_pages']
        if before is not None:
            reading.append((tr("Pages in the previous year"), '{} ({})'.format(
                _grouped(before['total'], decimal_sep),
                _delta(round(pages['total'] - before['total']),
                       decimal_sep))))
    record = rv['record']
    if record is not None:
        month, count, outlier = record
        text = tr("{month} {year}: {count} books").format(
            month=month_name(tr, month), year=year, count=count)
        if outlier:
            text += ' ' + tr("(bulk import?)")
        reading.append((tr("Best month"), text))
    thickest = rv['thickest']
    if thickest is not None:
        reading.append((tr("Thickest book"), tr("{title} ({pages} pages)")
                        .format(title=thickest['title'] or '–',
                                pages=_grouped(thickest['pages'],
                                               decimal_sep))))
    notes = []
    if rv['books'] and rv['estimated'] / rv['books'] >= ESTIMATED_NOTE_SHARE:
        notes.append(tr("{share} of the books have no usable read date; "
                        "they count in the year they were added.").format(
            share=percent(rv['estimated'], rv['books'], decimal_sep)))
    if pages is not None and pages['known'] < pages['books']:
        notes.append(tr("{known} of {books} books have a page count; the "
                        "others are estimated with the median of the "
                        "library.").format(known=pages['known'],
                                           books=pages['books']))
    if not rv['complete']:
        notes.append(tr("The year is not over yet; the comparison covers "
                        "the months that are."))
    sections = [{'heading': tr("Year in review {year}").format(year=year),
                 'rows': reading,
                 'note': ' '.join(notes) or None}]

    backlog = rv['backlog']
    tbr = []
    if backlog['start'] is not None and backlog['end'] is not None:
        tbr.append((tr("TBR"), '{} → {} ({})'.format(
            backlog['start'], backlog['end'],
            _delta(backlog['end'] - backlog['start']))))
        tbr.append((tr("Books added"), str(backlog['added'])))
        tbr.append((tr("Books read"), str(backlog['read'])))
        if backlog['previous_change'] is not None:
            tbr.append((tr("Change in the previous year"),
                        _delta(backlog['previous_change'])))
    streak = rv['streak']
    if streak is not None:
        months, first, last = streak
        tbr.append((tr("Longest reduction streak"),
                    tr("{months} months ({first}–{last})").format(
                        months=months, first=month_name(tr, first),
                        last=month_name(tr, last))))
    if tbr:
        sections.append({'heading': tr("TBR in {year}").format(year=year),
                         'rows': tbr})
    return sections


def render_markdown(title, sections):
    lines = ['# ' + title, '']
    for section in sections:
        lines += ['## ' + section['heading'], '']
        if 'rows' in section:
            lines += ['| | |', '|---|---:|']
            lines += ['| {} | {} |'.format(label, value)
                      for label, value in section['rows']]
        else:
            headers, rows = section['table']
            lines.append('| ' + ' | '.join(headers) + ' |')
            lines.append('|---|' + '---:|' * (len(headers) - 1))
            lines += ['| ' + ' | '.join(row) + ' |' for row in rows]
        if section.get('note'):
            lines += ['', section['note']]
        lines.append('')
    return '\n'.join(lines)


_HTML_STYLE = (
    'body{font-family:-apple-system,"Segoe UI",Helvetica,Arial,sans-serif;'
    'max-width:920px;margin:2em auto;padding:0 1em;color:#222;'
    'background:#fff;line-height:1.45}'
    'h1{font-size:1.6em}h2{font-size:1.2em;margin-top:1.8em}'
    'table{border-collapse:collapse;min-width:24em}'
    'td,th{border-bottom:1px solid #ddd;padding:.3em .8em;text-align:left}'
    'td.num,th.num{text-align:right}'
    'img{max-width:100%;border:1px solid #ddd;margin:.5em 0}'
    '.note{color:#666}'
)


def render_html(title, sections, images=None):
    """HTML page; ``images`` is a list of (caption, base64 PNG)."""
    esc = html.escape
    parts = ['<!DOCTYPE html>', '<html><head><meta charset="utf-8">',
             '<title>{}</title>'.format(esc(title)),
             '<style>{}</style>'.format(_HTML_STYLE), '</head><body>',
             '<h1>{}</h1>'.format(esc(title))]
    for section in sections:
        parts.append('<h2>{}</h2>'.format(esc(section['heading'])))
        parts.append('<table>')
        if 'rows' in section:
            for label, value in section['rows']:
                parts.append('<tr><td>{}</td><td class="num">{}</td></tr>'
                             .format(esc(label), esc(value)))
        else:
            headers, rows = section['table']
            parts.append('<tr>' + ''.join(
                '<th{}>{}</th>'.format(' class="num"' if i else '', esc(h))
                for i, h in enumerate(headers)) + '</tr>')
            for row in rows:
                parts.append('<tr>' + ''.join(
                    '<td{}>{}</td>'.format(' class="num"' if i else '',
                                           esc(c))
                    for i, c in enumerate(row)) + '</tr>')
        parts.append('</table>')
        if section.get('note'):
            parts.append('<p class="note">{}</p>'.format(
                esc(section['note'])))
    for caption, png_base64 in images or ():
        parts.append('<h2>{}</h2>'.format(esc(caption)))
        parts.append('<img alt="{}" src="data:image/png;base64,{}">'.format(
            esc(caption), png_base64))
    parts.append('</body></html>')
    return '\n'.join(parts) + '\n'


def build_report(data, fmt, tr, date_format, decimal_sep='.', title='',
                 images=None):
    """Complete report text in ``fmt`` (:data:`MARKDOWN` or :data:`HTML`).

    Images are only embedded in HTML.
    """
    sections = build_sections(data, tr, date_format, decimal_sep)
    if fmt == HTML:
        return render_html(title, sections, images)
    return render_markdown(title, sections)


def report_format(path):
    """:data:`MARKDOWN` for a .md/.markdown path, else :data:`HTML`."""
    lower = path.lower()
    if lower.endswith('.md') or lower.endswith('.markdown'):
        return MARKDOWN
    return HTML
