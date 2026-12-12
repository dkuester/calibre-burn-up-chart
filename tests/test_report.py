"""Tests for the Markdown/HTML report."""

from datetime import date

import pytest
import report


def _tr(text):
    return text


def _pace(target, read_needed, max_added, added_rate, read_rate,
          status='ok'):
    return {'status': status, 'target_backlog': target,
            'read_needed': read_needed, 'max_added': max_added,
            'reduction': read_needed - added_rate,
            'added_rate': added_rate, 'read_rate': read_rate}


def _forecast(**overrides):
    fc = {'status': 'ok', 'ok': True, 'months': 24, 'start': 150,
          'slope': -2.0, 'zero_date': date(2032, 1, 1),
          'zero_early': date(2031, 5, 1), 'zero_late': date(2034, 11, 1)}
    fc.update(overrides)
    return fc


def _data(**overrides):
    data = {
        'total': 200, 'read': 50, 'backlog': 150,
        'last12': {'added': 30, 'read': 12},
        'target_date': date(2050, 9, 4), 'target_tbr': 75,
        'forecast': _forecast(),
        'pace': _pace(0, 4.0, 1.5, 2.5, 1.0),
        'pace_soft': _pace(75, 3.2, 2.3, 2.5, 1.0),
        'delay': {'count': 40, 'mean': 300.4, 'median': 120.0,
                  'min': 0, 'max': 2000},
        'age': {'median_years': 2.4, 'max_years': 10, 'counts': [60, 90]},
        'quality': {'missing': 3, 'before_added': 4, 'series_names': 0,
                    'series_duplicates': 0, 'series_gaps': 0},
    }
    data.update(overrides)
    return data


def test_markdown_contains_all_sections():
    text = report.build_report(_data(), report.MARKDOWN, _tr, '%d.%m.%Y',
                               ',', title='Report')
    assert text.startswith('# Report\n')
    for heading in ('## Library', '## Last 12 months', '## Goal and forecast',
                    '## Time between purchase and reading',
                    '## Age of the TBR', '## Data quality'):
        assert heading in text
    assert '| Read | 50 (25 %) |' in text
    assert '| Unread (TBR) | 150 (75 %) |' in text
    assert '| Change of the TBR | +18 |' in text
    assert ('| Forecast (typical month of the last 24 months) | TBR = 0 '
            'between 05.2031 and 11.2034 |') in text
    assert '| Gentle reduction | TBR = 75 on 04.09.2050 |' in text
    assert ('| Required pace (TBR = 0) | Read 4,0 books/month (buying '
            'stays at 2,5) or buy at most 1,5 books/month (reading stays '
            'at 1,0) |') in text
    assert ('| Required pace (TBR = 75) | Read 3,2 books/month (buying '
            'stays at 2,5) or buy at most 2,3 books/month (reading stays '
            'at 1,0) |') in text
    assert ('Required pace at the typical purchase rate (2,5) and reading '
            'rate (1,0) per month: mean of the last 24 full months') in text
    assert '| Median | 120 days |' in text
    assert '| Mean | 300 days |' in text
    assert '| Time in the TBR | Books | Share |' in text
    assert '|---|---:|---:|' in text
    assert '| 1–2 years | 90 | 60 % |' in text
    assert 'Median age: 2,4 years' in text


@pytest.mark.parametrize('overrides, label, text', [
    ({'status': 'none', 'ok': False, 'months': 2}, 'Forecast',
     'Not enough data for a forecast (2 of 3 full months).'),
    ({'status': 'preliminary', 'months': 5},
     'Forecast (preliminary, 5 months)', 'TBR = 0 between 2031-05 and 2034-11'),
    ({'zero_late': None}, None, 'TBR = 0 at the earliest in 2031-05'),
    ({'slope': 5.75, 'zero_date': None}, None,
     'TBR grows by about 5.8 books/month'),
    ({'slope': 0.0, 'zero_date': None}, None,
     'The TBR is not shrinking at the current rate.'),
    ({'start': 0}, None, 'The TBR is already empty.'),
])
def test_forecast_variants(overrides, label, text):
    fc = _forecast(**overrides)
    assert report.forecast_text(fc, _tr, '%Y-%m-%d') == text
    if label is not None:
        assert report.forecast_label(fc, _tr) == label


def test_no_rate_note_without_enough_data():
    pace = dict(_pace(0, 4.0, 1.5, 2.5, 1.0), added_rate=None,
                read_rate=None, read_needed=None, max_added=None)
    sections = report.build_sections(
        _data(forecast=_forecast(status='none', ok=False, months=1),
              pace=pace, pace_soft=pace), _tr, '%Y-%m-%d')
    assert sections[2]['note'] is None
    assert ('Required pace (TBR = 0)',
            'Reduce the TBR by 1.5 books/month') in sections[2]['rows']


@pytest.mark.parametrize('fmt, expected', [
    ('%d.%m.%Y', '%m.%Y'), ('%Y-%m-%d', '%Y-%m'), ('%m/%d/%Y', '%m/%Y'),
])
def test_month_format(fmt, expected):
    assert report.month_format(fmt) == expected


def test_optional_sections_left_out():
    sections = report.build_sections(
        _data(delay=None, age={'median_years': None, 'max_years': 10,
                              'counts': [0]},
              quality={'missing': 0, 'before_added': 0, 'series_names': 0,
                       'series_duplicates': 0, 'series_gaps': 0},
              total=0, read=0),
        _tr, '%Y-%m-%d')
    headings = [s['heading'] for s in sections]
    assert headings == ['Library', 'Last 12 months', 'Goal and forecast']
    assert ('Read', '0 (–)') in sections[0]['rows']


def _quality_section(**quality):
    counts = {'missing': 0, 'before_added': 0, 'series_names': 0,
              'series_duplicates': 0, 'series_gaps': 0}
    counts.update(quality)
    sections = report.build_sections(_data(quality=counts), _tr, '%Y-%m-%d')
    return next(s for s in sections if s['heading'] == 'Data quality')


def test_quality_lists_only_nonzero_counts():
    section = _quality_section(missing=3, series_names=6, series_gaps=5)
    assert section['rows'] == [
        ('Read books without a read date', '3'),
        ('Series under several names', '6'),
        ('Series with gaps', '5'),
    ]
    assert 'read on the day they were added' in section['note']


def test_quality_series_only_has_no_read_date_note():
    section = _quality_section(series_duplicates=32)
    assert section['rows'] == [('Series with duplicate volume numbers', '32')]
    assert 'note' not in section


def test_html_escapes_and_embeds_images():
    data = _data(age={'median_years': 1.0, 'max_years': 10,
                      'counts': [1, 0]})
    text = report.build_report(data, report.HTML, lambda t: '<b>' + t,
                               '%Y-%m-%d',
                               title='A & B',
                               images=[('Chart <1>', 'QUJD')])
    assert text.startswith('<!DOCTYPE html>')
    assert '<title>A &amp; B</title>' in text
    assert '<td>&lt;b&gt;&lt; 1 year</td>' in text
    assert '<th class="num">&lt;b&gt;Books</th>' in text
    assert '<p class="note">' in text
    assert 'alt="Chart &lt;1&gt;" src="data:image/png;base64,QUJD"' in text
    assert text.rstrip().endswith('</body></html>')


def test_markdown_ignores_images():
    text = report.build_report(_data(), report.MARKDOWN, _tr, '%Y-%m-%d',
                               images=[('Chart', 'QUJD')])
    assert 'base64' not in text


def test_report_format():
    assert report.report_format('/x/report.md') == report.MARKDOWN
    assert report.report_format('/x/report.MARKDOWN') == report.MARKDOWN
    assert report.report_format('/x/report.html') == report.HTML
    assert report.report_format('/x/report') == report.HTML


def test_bucket_label():
    assert report.bucket_label(_tr, 0, 11, 10) == '< 1 year'
    assert report.bucket_label(_tr, 3, 11, 10) == '3–4 years'
    assert report.bucket_label(_tr, 10, 11, 10) == '10+ years'
    # A last bucket below the cap is an ordinary one-year bucket
    assert report.bucket_label(_tr, 4, 5, 10) == '4–5 years'


def test_pace_rows_skip_soft_goal_equal_to_zero_goal():
    data = _data(pace_soft=_pace(0, 4.0, 1.5, 2.5, 1.0))
    assert report.pace_rows(data, _tr) == [
        ('Required pace (TBR = 0)',
         'Read 4.0 books/month (buying stays at 2.5) or buy at most 1.5 '
         'books/month (reading stays at 1.0)')]


def test_pace_rows_reached():
    data = _data(pace=_pace(0, 1.0, 2.5, 2.5, 1.0, status='reached'),
                 pace_soft=_pace(0, 1.0, 2.5, 2.5, 1.0, status='reached'))
    assert report.pace_rows(data, _tr) == [
        ('Required pace (TBR = 0)', 'Already reached')]


def test_reading_speed_section():
    data = _data(speed={'status': 'ok', 'months': 12,
                        'pages_per_month': 1234.0, 'pages_per_day': 41.2,
                        'read_books': 10, 'known_books': 8})
    sections = report.build_sections(data, _tr, '%d.%m.%Y')
    speed = next(s for s in sections if s['heading'] == 'Reading speed')
    assert speed['rows'] == [
        ('Read', '1234 pages/month (41 per day)'),
        ('Based on', '8 of 10 read books with a page count (80 %)'),
    ]
    assert speed['note'].startswith('Pages read per month')


def test_reading_speed_section_omitted_without_data():
    data = _data(speed={'status': 'none', 'months': 1,
                        'pages_per_month': None, 'pages_per_day': None,
                        'read_books': 0, 'known_books': 0})
    sections = report.build_sections(data, _tr, '%d.%m.%Y')
    assert all(s['heading'] != 'Reading speed' for s in sections)


def test_markdown_contains_reading_speed():
    data = _data(speed={'status': 'ok', 'months': 12,
                        'pages_per_month': 1234.0, 'pages_per_day': 41.2,
                        'read_books': 10, 'known_books': 8})
    text = report.build_report(data, report.MARKDOWN, _tr, '%d.%m.%Y', ',')
    assert '## Reading speed' in text
    assert '| Read | 1234 pages/month (41 per day) |' in text


def _target_pace(target, read_needed, added_rate, status='ok'):
    return {'status': status, 'target_backlog': target,
            'read_needed': read_needed, 'added_rate': added_rate,
            'reduction': (read_needed - added_rate
                          if read_needed is not None else 0.0),
            'months': 100.0}


def _adherence(**overrides):
    adh = {'status': 'ok', 'months': 12, 'target': 2.0, 'actual': 4.2,
           'difference': 2.2, 'over_plan': 26.0, 'over_months': 9}
    adh.update(overrides)
    return adh


def test_target_pace_text():
    pace = _target_pace(0, 9.0, 3.0)
    assert report.target_pace_text(pace, _tr) == \
        'read 9.0 books/month at a purchase target of 3.0'


def test_target_pace_text_reached_and_too_close():
    assert report.target_pace_text(
        _target_pace(0, 0.0, 3.0, 'reached'), _tr) == 'already reached'
    assert report.target_pace_text(
        _target_pace(0, None, 3.0, 'too_close'), _tr).startswith(
            'target date too close')


def test_adherence_text():
    assert report.adherence_text(_adherence(), _tr, ',') == (
        'Target ≤ 2,0 books/month — 4,2/month over the last 12 months, '
        '26 over plan')


def test_pace_rows_with_target():
    data = _data(target_buy_rate=2.0,
                 pace_target=_target_pace(0, 9.0, 2.0),
                 pace_target_soft=_target_pace(75, 5.0, 2.0))
    assert report.pace_rows(data, _tr) == [
        ('Required pace (TBR = 0)',
         'Read 9.0 books/month at a purchase target of 2.0'),
        ('Required pace (TBR = 75)',
         'Read 5.0 books/month at a purchase target of 2.0')]


def test_pace_rows_with_target_single_goal():
    data = _data(target_buy_rate=2.0,
                 pace_target=_target_pace(0, 9.0, 2.0),
                 pace_target_soft=_target_pace(0, 9.0, 2.0))
    assert [row[0] for row in report.pace_rows(data, _tr)] == \
        ['Required pace (TBR = 0)']


def test_adherence_rows_present_and_absent():
    assert report.adherence_rows(_data(adherence=_adherence()), _tr) == [
        ('Purchase target',
         'Target ≤ 2.0 books/month — 4.2/month over the last 12 months, '
         '26 over plan')]
    assert report.adherence_rows(_data(), _tr) == []
    assert report.adherence_rows(
        _data(adherence=_adherence(status='none')), _tr) == []


def test_report_includes_purchase_target_row():
    data = _data(target_buy_rate=2.0,
                 pace_target=_target_pace(0, 9.0, 2.0),
                 pace_target_soft=_target_pace(75, 5.0, 2.0),
                 adherence=_adherence())
    sections = report.build_sections(data, _tr, '%d.%m.%Y')
    goal = next(s for s in sections if s['heading'] == 'Goal and forecast')
    assert ('Purchase target',
            'Target ≤ 2.0 books/month — 4.2/month over the last 12 months, '
            '26 over plan') in goal['rows']
    assert ('Required pace (TBR = 0)',
            'Read 9.0 books/month at a purchase target of 2.0') in goal['rows']


@pytest.mark.parametrize('part, whole, expected', [
    (240, 652, '37 %'), (412, 652, '63 %'), (0, 10, '0 %'), (5, 0, '–'),
])
def test_percent(part, whole, expected):
    assert report.percent(part, whole) == expected


def test_speed_line():
    speed = {'pages_per_month': 1661.19, 'pages_per_day': 54.58}
    assert report.speed_line(speed, _tr) == (
        'Reading speed: 1661 pages/month (55 per day)')
    assert report.speed_line(speed, _tr, ',') == (
        'Reading speed: 1661 pages/month (55 per day)')
    assert report.speed_line({'pages_per_month': 0.0, 'pages_per_day': 0.0},
                             _tr) == 'Reading speed: 0 pages/month (0 per day)'


def test_speed_line_without_figures():
    assert report.speed_line(None, _tr) is None
    assert report.speed_line({}, _tr) is None
    assert report.speed_line({'pages_per_month': None,
                              'pages_per_day': None}, _tr) is None


# --- Pages in the TBR ---------------------------------------------------

TBR_PAGES = {'books': 1615, 'known_books': 876, 'known_pages': 302680,
             'median_pages': 256.0, 'estimated_pages': 491864.0}
SPEED = {'pages_per_month': 1661.19, 'pages_per_day': 54.58}


def test_tbr_years():
    assert report.tbr_years(TBR_PAGES, SPEED) == pytest.approx(
        491864 / 1661.19 / 12)
    assert report.tbr_years(None, SPEED) is None
    assert report.tbr_years(TBR_PAGES, None) is None
    assert report.tbr_years(TBR_PAGES, {'pages_per_month': None}) is None
    assert report.tbr_years(TBR_PAGES, {'pages_per_month': 0}) is None


@pytest.mark.parametrize('value, expected', [
    (491864, 492000), (9949, 9900), (9950, 10000), (230, 200), (0, 0)])
def test_round_pages_to_hundreds_below_ten_thousand_else_thousands(
        value, expected):
    assert report._round_pages(value) == expected


def test_grouped_numbers_follow_the_decimal_separator():
    assert report._grouped(491864) == '491,864'
    assert report._grouped(491864, ',') == '491.864'
    assert report._grouped(900, ',') == '900'


def test_tbr_pages_rows():
    assert report.tbr_pages_rows(TBR_PAGES, SPEED, _tr) == [
        ('Pages in the TBR', '≈ 492,000 (page count known for 876 of 1615 '
                             'books, the rest estimated at 256 pages)'),
        ('At the reading speed', '≈ 24.7 years (1,661 pages/month)')]
    german = report.tbr_pages_rows(TBR_PAGES, SPEED, _tr, ',')
    assert german[0][1].startswith('≈ 492.000 (') and (
        german[1][1] == '≈ 24,7 years (1.661 pages/month)')


def test_tbr_pages_rows_without_speed_or_pages():
    rows = report.tbr_pages_rows(TBR_PAGES, None, _tr)
    assert [label for label, _ in rows] == ['Pages in the TBR']
    assert report.tbr_pages_rows(None, SPEED, _tr) == []


def test_tbr_pages_line():
    assert report.tbr_pages_line(TBR_PAGES, SPEED, _tr) == (
        '≈ 492,000 pages in the TBR · ≈ 25 years at the reading speed')
    assert report.tbr_pages_line(TBR_PAGES, None, _tr) == (
        '≈ 492,000 pages in the TBR')
    assert report.tbr_pages_line(None, SPEED, _tr) is None


def test_library_section_lists_the_pages_in_the_tbr():
    speed = dict(SPEED, status='ok', months=24, read_books=151,
                 known_books=132, median_pages=256.0)
    data = _data(tbr_pages=TBR_PAGES, speed=speed)
    text = report.build_report(data, report.MARKDOWN, _tr, '%d.%m.%Y', ',',
                               title='Report')
    assert '| Pages in the TBR | ≈ 492.000 (page count known for 876' in text
    assert '| At the reading speed | ≈ 24,7 years (1.661 pages/month) |' in text
    plain = report.build_report(_data(), report.MARKDOWN, _tr, '%d.%m.%Y',
                                ',', title='Report')
    assert 'Pages in the TBR' not in plain


# (month end, books in total, read, TBR) as from export_snapshots()
_YEAR_ROWS = [
    (date(2023, 11, 30), 10, 2, 8),
    (date(2023, 12, 31), 14, 3, 11),
    (date(2024, 3, 31), 20, 9, 11),
    (date(2024, 8, 31), 26, 20, 6),
    (date(2025, 2, 28), 30, 22, 8),
]


def test_tbr_by_year_cuts_the_snapshots_at_the_year_ends():
    assert report.tbr_by_year(_YEAR_ROWS) == [
        (2023, 14, 3, 11, 11),      # the first year starts from nothing
        (2024, 12, 17, -5, 6),
        (2025, 4, 2, 2, 8),
    ]


def test_tbr_by_year_without_snapshots():
    assert report.tbr_by_year([]) == []


def _year_section(rows):
    sections = report.build_sections(_data(rows=rows), _tr, '%Y-%m-%d',
                                     ',')
    return next((s for s in sections if s['heading'] == 'TBR per year'),
                None)


def test_the_report_has_a_tbr_per_year_table():
    section = _year_section(_YEAR_ROWS)
    assert section['table'] == (
        ['Year', 'Added', 'Read', 'Change', 'TBR at year end'],
        [['2023', '14', '3', '+11', '11'],
         ['2024', '12', '17', '−5', '6'],
         ['2025', '4', '2', '+2', '8']])
    assert 'current year' in section['note']


def test_a_change_of_zero_has_no_sign():
    rows = [(date(2024, 5, 31), 5, 0, 5), (date(2025, 5, 31), 8, 3, 5)]
    assert _year_section(rows)['table'][1][1][3] == '0'


def test_no_tbr_per_year_without_snapshots():
    assert _year_section([]) is None
    sections = report.build_sections(_data(), _tr, '%Y-%m-%d')
    assert 'TBR per year' not in [s['heading'] for s in sections]
