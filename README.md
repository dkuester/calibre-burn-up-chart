<div align="center">

# Reading Progress for calibre

**See how your library, your read books and your to-be-read pile grow over time, right inside calibre.**

[![Release](https://img.shields.io/github/v/release/dkuester/calibre-burn-up-chart?label=release)](https://github.com/dkuester/calibre-burn-up-chart/releases/latest)
[![CI](https://github.com/dkuester/calibre-burn-up-chart/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/dkuester/calibre-burn-up-chart/actions/workflows/ci.yml)
[![calibre](https://img.shields.io/badge/calibre-9.3.1%2B-informational)](#requirements)
[![License](https://img.shields.io/github/license/dkuester/calibre-burn-up-chart)](LICENSE)

[Installation](#installation) · [Features](#features) · [Configuration](#configuration) · [Development](#development) · [Changelog](CHANGELOG.md) · [Roadmap](ROADMAP.md) · [Deutsch](README.de.md)

</div>

Reading Progress is a calibre plugin that draws your reading progress as a
burn-up chart. It reconstructs the history from your library's metadata (the
date a book was added and two custom columns) and shows how the total library,
the books you have read and your backlog (TBR) developed month by month, back
to the oldest book in the library. Everything runs inside calibre; no extra
Python installation is needed.

---

## Features

| Feature | Description |
|---|---|
| **Burn-up chart** | Total library, cumulative books read and backlog over time, as monthly snapshots. |
| **Target date** | A goal line "TBR = 0 on …" with a date you choose. |
| **Gentle reduction** | A second, more realistic reference line, e.g. TBR halved by the target date (adjustable factor). |
| **Required pace** | Below the title, as a compact table (one row per goal, one column per way): how many books per month to read, or at most to buy, to reach the goal (TBR = 0 and gentle reduction) by the target date. The ways are "only read more", "only buy less" and a mixed one (halve the buying and read the rest); with a purchase target set, one column. The info button explains the calculation, including the typical purchase and reading rates it rests on. |
| **Forecast** | Continues today's TBR with the typical month (mean of the last 24 full months, the 10 % highest and lowest months capped at their neighbours, so bulk imports barely count) as a dashed line, with a shaded band for 80 % of cases and the realistic month range for TBR = 0 – or how fast it grows. Needs 3 full months; marked as preliminary below 12. |
| **Yearly reading goal** | With the separately installed [Reading Goal](https://www.mobileread.com/forums/showthread.php?t=355769) plugin: list books read against the target over the year, projection, required pace, pages, monthly figures, previous-year comparison and all books read according to your own data. Reading Goal's data is only read. |
| **Purchase rate vs. reading rate** | Books added and books read per month as 12-month averages, with the reading speed (pages per month and per day) in the header; the area between them shows whether the backlog shrinks or grows. Months with far more books added or read than the months around them (by at least 20 books, e.g. a bulk purchase or import) are marked with a grey strip and noted in the hover tooltip, so a jump in an average is easy to explain. |
| **Forecast in hindsight** | Checks the forecast against what followed: the share of forecasts whose band held the actual TBR, per horizon (3, 6, 12 months), the mean error in books and a table of the single forecasts. The first months are calculated afterwards from your monthly counts with today's method (a look back, marked "calculated"); from this version on the plugin also records each month's forecast, which then replaces the calculated one ("recorded"). With at least 20 comparisons the dialog says if the band looks too narrow or too wide. |
| **Books per year** | Books read per calendar year as bars, with the part whose read date is only estimated (no last-read date, so the date added stands in) drawn lighter. The header gives the average of the last five full years and the best year; the current year is marked as year to date. The tooltip names the books with an estimated date and any outlier month; a click on a bar shows that year's books in calibre. |
| **Year in review** | A short report on one calendar year (the current one, in January the one just ended): books read with the previous-year comparison (a running year is compared with the same months of the year before), pages read, best month, thickest book, the change of the TBR with books added and read, and the longest series of months in which the TBR fell. A note says how many read dates are only estimated and how many books have no page count. "Show … books in calibre" lists the year's books; the report can be saved as HTML or Markdown. All of it is calculated from the figures the other dialogs use. |
| **Purchase target** | An optional cap on books bought per month. The burn-up chart then shows the reading rate that target implies (instead of the two computed ways), and the purchase-rate chart adds a dashed target line with the deviation from it (a trimmed average over a rolling 12 months, and how many books over plan). |
| **Reading speed** | Pages read per month and per day in the report, from the books with a known page count (only full months, so one month with a few long books does not skew it). It says on how many read books a page count was available; books without one are estimated with the median page count. |
| **Subscription and library books** | Books from Kindle Unlimited, Skoobe, Onleihe or a library count as read, but not as added: they leave the total, the TBR, the purchase rate, the forecast, the reading delay and the age of the TBR (taking them out of the total alone would make the TBR too small). Books per year, the year in review and the reading speed still count them and name how many were borrowed. A Yes/No column marks them (the plugin can create it), optionally also a source column with its values and aliases. The data quality check lists likely placeholders (added on the day they were read, no file) and marks the ones you select, after your confirmation; its "Sources" tab shows the values of the source column. Off by default. |
| **Days in TBR column** | One click in the settings adds a calibre column with each book's days in the TBR, always up to date and sortable. |
| **Age of the TBR** | Unread books by whole years since they were added; click a bar to show those books in calibre. The header also gives the pages in the TBR (page counts of its books, the rest estimated with the median) and how long they last at your reading speed. The report's "Library" section has the same two figures. |
| **TBR by tag** | The 20 tags (or genres) with the most unread books as horizontal bars, unread and – lighter – read, with the unread share; a tag whose share is above the library's average is marked (▲), so you see which genres pile up. Tags with fewer than five books are left out. A book has several tags, so the bars do not add up to the number of books; the header says how many books have no tag. A click on a bar shows that tag's unread books in calibre. The tag field is calibre's `tags` or a custom column of tags (setting "Tag column"). |
| **Age of the TBR** | Unread books by whole years since they were added; click a bar to show those books in calibre. |
| **Started series** | Series begun but not finished, with progress, the next unread volume and when the series was last read, stalled ones first; shows the next volume in calibre. |
| **TBR by series** | The 20 series with the most unread books as bars, with their share of the TBR; click a bar to show the series' unread books in calibre. |
| **TBR in the status bar** | Permanently "TBR: 1652 ▲172" with the change against 12 months ago; tooltip with read/total, books in progress, the monthly goal, milestone, records, the short-term trend and the required pace, click opens the burn-up chart. Can be turned off. |
| **Merge series names** | One series under several names, e.g. read partly in German and partly in English (`Die Nebelgeborenen = Mistborn`), counts as one in the series analyses; a volume read in one language counts as read. Groups from the data quality check can be taken over with one click. The series names in calibre stay unchanged. |
| **Report** | Saves the key figures as Markdown or as a single HTML page with the burn-up and rate charts, plus the yearly goal with Reading Goal. |
| **Data quality check** | Lists read books without a read date or read before being added, and series problems: one series under several names, duplicate volume numbers and gaps (an earlier volume unread although a later one is read), plus days that look like a bulk import (many books from many series and authors), whose date added is probably wrong, and an "Unusual months" tab for months in the forecast window with far more books added than usual or many read books without a read date, which can skew the forecast (the burn-up chart then adds a line to the forecast legend; nothing is left out of the forecast). With a status column set, a "Status" tab lists books whose status does not fit: marked as read but "in progress" or "paused", begun (progress above 0 %) without a matching status, and "in progress" without any progress. Shows the books in calibre's book list for fixing. |
| **Reading delay** | For each book marked as read: the time between adding it to calibre and reading it, as a scatter plot with median and mean; hover names the book, click shows it in calibre. |
| **Time range** | Show all time, or only the last 5 or 2 years up to today. |
| **Interactive** | Tooltips in every chart. In the burn-up and reading-delay charts, zoom with the mouse wheel, pan by dragging, double-click to reset. |
| **Export** | Save any chart as a PNG or copy it to the clipboard, exactly as shown (zoom, pan, theme). |
| **Your colors, your theme** | Every series and reference line can be recolored. Charts follow calibre's light or dark theme. |
| **Bilingual** | English and German interface, following calibre's language. More languages can be added in `translations/<lang>/`. |

## Requirements

- calibre 9.3.1 or newer
- Two custom columns in your library (names can be changed in the settings):

| Column | Type | Purpose |
|---|---|---|
| `#gelesen` | Yes/No | Marks a book as read |
| `#last_read` | Date | Date the book was last read |

## Installation

1. Download `ReadingProgress-<version>.zip` from the [latest release](https://github.com/dkuester/calibre-burn-up-chart/releases/latest).
2. In calibre: *Preferences → Advanced → Plugins → Load plugin from file*, select the zip.
3. Restart calibre.
4. Add the button to the toolbar: *Preferences → Interface → Toolbars & menus →
   The main toolbar*, then add **Burn-up Chart** from the available actions.

> [!TIP]
> Installing from a clone works too:
> `calibre-customize -b <path-to-clone>/readingprogress`.

## Usage

The toolbar button opens a menu with five charts (six with Reading Goal), the started series, a data check and a report:

- **Burn-up chart**: library size, books read and backlog over time.
- **Reading goal**: progress of the Reading Goal plugin's yearly list against the target. Shown only when the plugin has data for the current library.
- **Time between purchase and reading**: the reading delay per book.
- **Purchase rate vs. reading rate**: books added and read per month.
- **Books per year**: books read per calendar year; a click on a bar shows that year's books in calibre.
- **Year in review**: the key figures of one year, to save as a report.
- **Forecast in hindsight**: how often the actual TBR stayed inside the forecast band 3, 6 and 12 months later (it should be 80 % of the time), with the mean error and every single comparison.
- **Age of the TBR**: unread books by years since they were added, with the pages in the TBR and how long they last at your reading speed in the header.
- **TBR by tag**: the tags (genres) with the most unread books and their unread share; a click shows the books.
- **Age of the TBR**: unread books by years since they were added.
- **Started series**: series begun but not finished, with the next volume to read.
- **TBR by series**: the series with the most unread books.
- **Check data quality**: read books without a usable read date, series problems (several names, duplicate volume numbers, gaps), bulk-import days and books whose status does not fit, to fix them in calibre; series under several names can be merged from there.
- **Save report…**: the key figures as Markdown, or as an HTML page with charts.

The right of the status bar permanently shows the TBR, e.g. "TBR: 1652 ▲172"
(arrow: change against 12 months ago). The tooltip gives read/total and the
required pace; a click opens the burn-up chart. It also shows the monthly
goal in one line, e.g. "This month: −3 (goal reached) · last month: +8 (goal
missed)": the net change of the TBR (TBR today minus TBR at the end of the month
before). At most 0, i.e. reading at least as many books as you add, reaches the
goal. A second line compares the books read this month with the best month of the
last 24 and, with a target purchase rate set, the books bought with it, e.g.
"Read this month: 9 (24-month record: 16) · Bought: 6 (target 2: 4 over)". Below
that, the reduction streak counts the months in a row in which the TBR fell (the
current month counts once it is below 0), with your record, and the next milestone
(a round TBR below today's, in steps of 100) says how many books are to go.

If the library has a status column (e.g. "TBR", "reading", "paused"), the tooltip also counts
the books being read, paused and *started*, e.g. "In progress: 5 · paused: 4 · started: 6". A
book counts as started if it is not read, its status is neither of the two and its progress
column shows more than 0 % – begun without the status saying so. The line only appears for
non-zero parts and the books are still counted in the TBR.

Below the change against 12 months ago, "Last 6 months: +8.5 per month (typical) · forecast: +4.9"
sets the typical monthly change of the TBR (the median of the last six full months, so one bulk
month hardly moves it) against the slope of the forecast. The forecast rests on 24 months and so
lags behind a change in behaviour; the short-term value shows it sooner. It needs three full
months and belongs to the monthly-goal setting.

## Configuration

The settings you change often are in the toolbar menu, below the report: the
switches *Show forecast line*, *Show the TBR in the status bar* and *Show the
monthly goal in the tooltip*, and the submenu *Goals* (target date, gentle
reduction, target purchase rate), each of which opens a small input. *Settings…*
opens the full page. Menu and page store the same values. The columns, the
status values, the subscription/loan setup and the colors stay on the page.

*Preferences → Advanced → Plugins → Reading Progress → Customize plugin*:

| Setting | Meaning |
|---|---|
| Target date | The day the backlog (TBR) should reach 0. |
| Gentle reduction (factor) | Share of the TBR left on the target date. `0.50` means the TBR is halved by then. |
| Show forecast line | Draws the forecast line with its uncertainty band and note (on by default). |
| Show the TBR in the status bar | Shows the whole library's TBR on the right of calibre's status bar (on by default). |
| Status column (optional) | Column with the status of a book (enumeration or text, default `#status`). Counts the books in progress in the status-bar tooltip; empty turns it off. |
| Values for "in progress" / "paused" | The status values that mean "being read" and "paused", comma separated, case does not matter. Defaults cover German and English. |
| Progress column (optional) | Column with the reading progress in percent (default `#reading_progress`), for the "started" count; empty turns it off. |
| Count which features I use | Off by default. Counts how often each feature is opened (per month, last 12 months) and keeps only these numbers on this computer – see [Privacy](#privacy). "Show usage…" shows, copies and deletes them. |
| Tag column | The field "TBR by tag" groups the books by: `tags` (calibre's own tags, the default) or a custom column of tags, e.g. a genre column. |
| Show the monthly goal and records in its tooltip | Adds the monthly goal, the reduction streak, the next milestone and the books read against the record to the tooltip (on by default). |
| Colors | Color of each series and reference line. Empty means "follow the theme"; *Reset colors to theme defaults* clears all custom colors. |
| Custom column "read" / "last read" | Lookup names of the two columns, if yours are named differently. |
| Target purchase rate | Optional cap on books bought per month. If set, the burn-up chart shows the reading rate that target implies, and the "Purchase rate vs. reading rate" chart draws a target line and your deviation from it (rolling 12 months). |
| Page count column | `pages` (calibre's own page count) by default. Set a custom column (e.g. from the Count Pages plugin) to use its page numbers for the reading speed instead; a custom column can also hold counts you add by hand, e.g. for paper books. |
| Create column "Days in TBR" | Adds a column `#days_in_tbr` that calibre computes itself: days between adding and reading for read books, days since adding for unread ones. Sort by it to find the books you have owned longest without reading. Restart calibre afterwards. |
| Count subscription/loan books as read only | Turns the feature above on. Needs the Yes/No column (*Create column "Subscription/loan"* adds `#abo_leihe`; restart calibre afterwards) and/or a source column (e.g. `#quelle`) with the source values that mean "borrowed" (default `Kindle Unlimited, Skoobe, Onleihe, Bücherei`) and aliases for other spellings, e.g. `KU = Kindle Unlimited`. A book counts as borrowed if the column says Yes or its source matches. |
| Merge series | One series per line, its names in calibre separated by `=`, e.g. `Die Nebelgeborenen = Mistborn`. The first name is displayed. "Started series", "TBR by series", the series checks and the report count them as one series. |

The settings are stored in `plugins/readingprogress.json` in calibre's
configuration folder and persist across restarts.

## Development

```bash
git clone https://github.com/dkuester/calibre-burn-up-chart.git
cd calibre-burn-up-chart
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest      # tests, coverage threshold enforced
.venv/bin/ruff check .          # lint
```

Optionally, `pip install -r requirements-qt.txt` adds PyQt6 so that
`tests/test_qt_smoke.py` also opens and draws every dialog (offscreen, no
calibre needed); without it that file is skipped.

CI runs ruff and pytest (Python 3.10 and 3.12) on every push to `main` and
every pull request.

**Back-testing the forecast.** `tools/backtest_forecast.py` re-checks the forecast
against a library's own history: every month end of the last five years is treated
as "today", the forecast made from the data up to then is compared with the TBR that
really followed (3, 6 and 12 months ahead) for the plugin's method and a few
alternatives, and the forecast band is checked against its 80 % target. It prints
the factor the data suggest for `BAND_CALIBRATION` in `export_reading_status.py`, which
comes from this kind of run, so it is worth repeating once a year. It needs only the
monthly snapshots (counts, no book data) as CSV, which the standalone export writes:

```bash
calibre-debug -e readingprogress/export_reading_status.py       # writes /tmp/readingprogress_log.csv
.venv/bin/python tools/backtest_forecast.py /tmp/readingprogress_log.csv --years 5
```

Neighbouring forecasts overlap, so differences of a few books between methods are
noise. The tool is not part of the release zip.

<details>
<summary><strong>Project structure</strong></summary>

```
readingprogress/
├── __init__.py              # plugin metadata, version
├── main.py                  # GUI integration (toolbar action, menu)
├── config_dialog.py         # settings dialog
├── config_helpers.py        # Qt-free config/locale and migration helpers
├── config_setup.py          # Qt-free config defaults and one-time migrations
├── settings_form.py         # Qt-free validation of the settings dialogs
├── stock.py                 # Qt-free: stock view chosen by the loan settings
├── dialog_logic.py          # Qt-free messages and selections of the settings and quality dialogs
├── status_bar.py            # Qt-free computation of the status-bar TBR
├── chart_common.py          # Qt-free chart math and colors
├── chart_logic.py           # Qt-free chart geometry, hit-testing, zoom/pan arithmetic
├── age_dialog.py            # age-of-the-TBR dialog
├── chart_dialog.py          # burn-up chart dialog (QPainter)
├── goal_dialog.py           # yearly reading goal dialog
├── data_gaps.py             # Qt-free, months that skew the forecast
├── import_days.py           # Qt-free bulk-import day detection
├── quality_dialog.py        # data quality dialog
├── rates_dialog.py          # purchase rate vs. reading rate dialog
├── year_dialog.py           # books-per-year dialog
├── year_review.py           # Qt-free figures of the year in review
├── year_review_dialog.py    # year-in-review dialog
├── reading_goal.py          # Qt-free, read-only Reading Goal data
├── report.py                # Qt-free Markdown/HTML report
├── series.py                # Qt-free series data, merging, series checks, started series, TBR by series
├── tag_dialog.py            # TBR-by-tag dialog
├── quick_settings.py        # small input dialogs for the menu settings
├── loans.py                 # Qt-free: borrowed books left out of the stock
├── tag_stats.py             # Qt-free unread and read books per tag
├── series_backlog_dialog.py # TBR-by-series chart dialog
├── status_summary.py        # Qt-free text and tooltip of the status-bar TBR
├── started_dialog.py        # started-series dialog
├── delay_dialog.py          # reading-delay chart dialog
├── export_reading_status.py # reads the live calibre database
├── localization.py          # gettext setup
├── translation.py           # Qt-free .mo lookup and loading
├── images/icon.png
└── translations/de/LC_MESSAGES/readingprogress.{po,mo}
tests/                       # pytest suite
tools/backtest_forecast.py   # forecast back-test (development only, see below)
make_icon.py                 # draws images/icon.png (needs matplotlib, development only)
```

`export_reading_status.py` runs inside the calibre process and uses the live
database (`self.gui.current_db.new_api`). Charts are drawn with Qt's QPainter.

</details>

<details>
<summary><strong>Releasing</strong></summary>

The plugin follows [Semantic Versioning](https://semver.org/). The version is the
`__version__` tuple in `readingprogress/__init__.py`.

1. Update `__version__` and add an entry to [CHANGELOG.md](CHANGELOG.md) and
   [CHANGELOG.de.md](CHANGELOG.de.md).
2. Merge to `main` via pull request.
3. Tag the merge commit: `git tag -a v1.8.0 -m "…" && git push origin v1.8.0`.
4. CI builds `ReadingProgress-<version>.zip` and publishes the release.

</details>

## Privacy

The plugin sends nothing anywhere: it opens no connection of its own and has no
telemetry. One optional setting, **Count which features I use**, is off by default.
When you turn it on, the plugin counts on your computer how often each of its menu
features is opened, per calendar month for the last 12 months, and keeps only those
numbers in its calibre settings. It keeps no titles, authors, column names, figures
from your library (such as the size of the TBR), paths, devices, times of day or
identifiers. **Show usage…** in the settings shows everything that is kept as plain
text, which you can copy – for example to paste it into a GitHub issue if you want to
tell the maintainer which features you use – and delete. Turning the setting off stops
the counting; the numbers stay until you delete them there. They live in the plugin's
settings file, `plugins/readingprogress.json` in calibre's configuration folder.

The **Forecast in hindsight** dialog needs a record of its own, which is not part of
the optional counting: once a month the plugin stores that month's forecast – the
low, middle and high TBR for 3, 6 and 12 months ahead, nine numbers per month, no
titles or other book data – in the same settings file, on your computer only.

## Support

| | |
|---|---|
| Bug reports and ideas | [Issues](https://github.com/dkuester/calibre-burn-up-chart/issues). Please include your calibre version and operating system. |
| Downloads and changelog | [Releases](https://github.com/dkuester/calibre-burn-up-chart/releases) · [CHANGELOG.md](CHANGELOG.md) |
| Planned features | [ROADMAP.md](ROADMAP.md) |
| Earlier history | Pull requests up to v1.6.0 are in the [archived Codeberg repository](https://codeberg.org/hortizept/calibre-burn-up-chart). |
| Contributing | Pull requests against `main`; CI must pass. |

## Credits

| Project | Role | License |
|---|---|---|
| [calibre](https://calibre-ebook.com) by Kovid Goyal | The host application: library, database, interface and plugin API. | GPL v3 |
| [Qt 6](https://www.qt.io) and [PyQt6](https://www.riverbankcomputing.com/software/pyqt/) | Bundled with calibre; all dialogs and charts (QPainter). | LGPL v3 (Qt), GPL v3 (PyQt) |
| [Reading Goal](https://www.mobileread.com/forums/showthread.php?t=355769) by Thiago Oliveira | calibre plugin whose yearly goal the "Reading goal" chart reads (read-only). | GPL v3 |
| [pytest](https://pytest.org), [pytest-cov](https://github.com/pytest-dev/pytest-cov), [ruff](https://github.com/astral-sh/ruff), [matplotlib](https://matplotlib.org) | Development only: tests, coverage, lint and the icon. | MIT, MIT, MIT, PSF-based |

## AI assistance

This plugin is developed with the help of AI coding assistants. Design
decisions, review and testing in calibre are done by a human.

## License

[GNU General Public License v3.0](LICENSE)
