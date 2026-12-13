## [2.0.0] – 2026-12-13

This release trims the plugin to the TBR. The reading statistics below were
removed because the plugin [Reading Nook](https://www.mobileread.com/forums/showthread.php?t=376498)
implements them much better. Reading Progress keeps reading `#gelesen` and
`#last_read`, so the burn-up chart, the forecast and the data quality check
work as before. Version 1.12.0 still has the removed features.

### Added

- **Report:** The new section "TBR per year" lists books added, books read,
  the change and the TBR at the end of each year.

### Fixed

- **Report:** A year without any event no longer disappears from "TBR per
  year" (the next year would have shown both). An unusable "Page count
  column" no longer stops the report; the pages in the TBR are left out then.

### Removed

- **Reading status:** The status and progress columns are gone, with their
  settings ("Status column", values for "in progress" and "paused",
  "Progress column"), the line for the books in progress in the status-bar
  tooltip and the "Status" tab of the data quality check. The settings are
  deleted from the plugin's settings file once.
- **Started series:** The menu entry and dialog are gone. "TBR by series" and
  the series checks of the data quality dialog stay.
- **Yearly reading goal:** The menu entry, the dialog, the goal section of the
  report and the module that read the data of the plugin "Reading Goal" are
  gone.
- **Books per year and Year in review:** Both menu entries and dialogs are
  gone, with the year-review section of the report. The report has a new
  section "TBR per year" instead: books added, books read, change and TBR at
  the end of each year.
- **Reading speed:** The "Reading speed" section of the report and the line in
  the header of the purchase/reading rate chart are gone, and with them the
  duration in "Pages in the TBR" (years at the reading speed). The pages in
  the TBR stay, as does the setting "Page count column".

## [1.12.0] – 2026-12-01

### Added

- **Settings in the toolbar menu:** The settings you change often are now in
  the menu of the toolbar button, below the report: the switches "Show
  forecast line", "Show the TBR in the status bar" and "Show the monthly goal
  in the tooltip" (checkable, they apply at once) and a submenu "Goals" with
  target date, gentle reduction and target purchase rate, each opening a small
  input. "Settings…" opens the full settings page, which keeps the columns,
  status values, subscription/loan setup and colors. Menu and page store the
  same values.

- **Subscription and library books:** Books from Kindle Unlimited, Skoobe,
  Onleihe or a library, kept as placeholders in calibre, count as read but no
  longer as bought. Off by default (setting "Count subscription/loan books as
  read only"). A Yes/No column marks them (the settings can create it,
  `#abo_leihe`), and optionally a source column such as `#quelle` with the
  values that mean "borrowed" and aliases for other spellings. A borrowed book
  leaves the whole stock calculation: total, read, books added, purchase rate
  and adherence, forecast, reading delay, age of the TBR, the status-bar TBR
  and the series and tag analyses. Taking it out of the total alone would
  make the TBR too small, so it leaves read as well. Books per year (the
  tooltip), the year in review ("n of them borrowed"), pages and reading speed
  still count it. The data quality check has a new tab "Subscription/loan"
  with likely placeholders (read, added on the day it was read or the day
  before, no file) and a button that marks the selected ones after you
  confirm; it is the only place where the plugin writes to book data. A tab
  "Sources" lists the values of the source column, so uneven spellings show.
  Everything is calculated locally.

- **Warning for unusual months:** The data quality check has a new tab
  "Unusual months" for months in the forecast window (the last 24 full months)
  that may skew the rates: months with far more books added than usual (a bulk
  purchase or import, found like the outlier months of the rate chart) and
  months in which many read books have no read date (at least 10 and half of
  the month's read books; they all count in the month they were added). The
  tab names the usual month, how the TBR change per month would look without
  the excess, and any bulk-import day in the month, and shows the books in
  calibre. The burn-up chart adds one line to the forecast legend when at
  least one such month exists; the status-bar tooltip stays as it is. Nothing
  is excluded from the forecast, and months outside the window, strong reading
  months and quiet months are not listed. On the owner's library two months
  (January and September 2026) are listed. Everything is calculated locally.

- **Year in review:** A new dialog (menu entry after "Books per year") with the
  figures of one calendar year: books read and the previous-year comparison
  (a running year against the same months of the year before), pages read,
  best month, thickest book, the change of the TBR with books added and read,
  and the longest series of months in which the TBR fell. The report can be
  saved as HTML or Markdown; a button shows the year's books in calibre. Years
  with estimated read dates or missing page counts say so in a note. Everything
  is calculated locally from the existing figures.

- **Forecast in hindsight:** A new dialog checks the forecast against what
  followed. It shows how often the actual TBR stayed inside the forecast band
  3, 6 and 12 months later (the band is meant to hold it 80 % of the time),
  the mean error per horizon and a table of the single forecasts. The months
  before this version are calculated afterwards from the monthly counts with
  today's method (a look back, marked "calculated"); from now on the plugin
  also records the forecast of each month (nine numbers, no book data, in
  `plugins/readingprogress.json`, never sent anywhere), which replaces the
  calculated one ("recorded"). With at least 20 comparisons the dialog says if
  the band looks too narrow (below 70 %) or very wide (above 95 %). On the
  owner's library the look back gives 78 % (126 of 162 forecasts).

## [1.11.0] – 2026-11-30

### Changed

- **Capped mean for the forecast:** The typical month behind the forecast and
  the required pace (books bought and read per month, last 24 full months) is
  now a capped (winsorized) mean: the 10 % highest and lowest months are set to
  their neighbours' values instead of being dropped (before: a trimmed mean
  without the 20 % highest and lowest). A back-test over five years of the
  owner's library found about 8 % less error 12 months ahead (39.2 instead of
  42.7 books; 3 months: 20.3 instead of 19.7, 6 months: 30.0 instead of 30.7)
  and less bias (−22.6 instead of −32.0 books after 12 months): the trimmed
  mean cut off high purchase months and was too optimistic. The method is
  better in both halves of the period. In the owner's library the forecast
  slope rises from +4.9 to +6.3 books per month, so the forecast is more
  pessimistic. The purchase-target evaluation and the reading speed still use
  the trimmed mean.

- **Forecast band recalibrated:** `BAND_CALIBRATION` is 1.4 (before 1.6): with
  the capped mean the band holds the actual TBR in 79 % / 84 % / 73 % of the
  cases 3 / 6 / 12 months ahead (before 81 % / 82 % / 71 %); the data suggest
  1.41 (first half 1.73, second half 1.17; before 1.62, 1.86 and 1.25).

## [1.10.0] – 2026-11-29

### Fixed

- **Yearly goal dialog:** The "Reading goal" dialog (from the Reading Goal
  plugin's data) showed "AttributeError: 'AnnotationRenderer' object has no
  attribute 'draw_pace'" instead of the chart since 1.8.0, which replaced the
  required-pace sentences of the burn-up chart by a table and removed the
  method the dialog still called. The method is back for the dialog's header.

### Changed

- **More compact status-bar tooltip:** With everything on, the tooltip had
  grown to about thirteen lines. Related lines are now one: this and last
  month's goal ("This month: −3 (goal reached) · last month: +8 (goal
  missed)"), and the books read and bought this month ("Read this month: 9
  (24-month record: 16) · Bought: 6 (target 2: 4 over)"). Two lines fewer
  and nothing dropped; the settings are unchanged.

### Added

- **Reading speed in the purchase-rate chart:** The header of "Purchase
  rate vs. reading rate" now shows the reading speed – pages per month and
  per day, as in the report's "Reading speed" section (a trimmed mean over
  up to 24 full months, from the books with a page count) – so the speed
  sits next to the rates it belongs to. The line is left out without enough
  data or with an unusable page-count column. The chart in the HTML report
  is unchanged; its table has the figures.

- **Pages in the TBR:** The report's "Library" section now lists the
  pages in the TBR and how long they last at the reading speed, e.g. "≈
  492,000 (page count known for 876 of 1615 books, the rest estimated at
  256 pages)" and "≈ 24.7 years (1,661 pages/month)", and the header of
  "Age of the TBR" has one line with both ("≈ 492,000 pages in the TBR · ≈
  25 years at the reading speed"). The pages come from the page-count
  column of the settings; unread books without a page count are estimated
  with the median page count of the library, as the reading speed does for
  read books. The estimate is rounded to hundreds (below 10,000 pages) or
  thousands so that it does not look more exact than it is. Without page
  counts, or without a reading speed, the parts that do not apply are left
  out.

- **Status check in the data quality dialog:** With a status column set,
  "Check data quality" gets a "Status" tab for books whose status does not
  fit: marked as read but with the status "in progress" or "paused"; begun
  (progress above 0 %) without a matching status – the books the tooltip counts
  as "started"; and "in progress" without any progress (a paused book without
  progress is not listed, pausing before starting is plausible). It uses the
  status column, the status values and the progress column of the settings;
  without a progress column only the first check runs. Sortable, double-click
  shows the book in calibre, "Show all in calibre" and "Save as CSV…" work as on
  the other tabs. The message for a clean library now mentions status problems.

- **TBR by tag:** A new dialog ("TBR by tag" in the plugin menu) shows which
  genres pile up: the 20 tags with the most unread books as horizontal bars,
  unread and – lighter – read, with the unread share. A tag whose share is
  above the library's average is marked (▲). Tags with fewer than five books
  are left out; the header says how many of the tags are shown and how many
  books have none. A book has several tags, so the bars do not add up to the
  number of books. A click on a bar shows that tag's unread books in calibre.
  The tag field is calibre's `tags` or a custom column of tags (new setting
  "Tag column"). The books counted are those of the burn-up chart, those with
  a date added.

- **Local usage counts (off by default):** A new setting, "Count which
  features I use (stays on this computer)". When on, the plugin counts how
  often each menu feature is opened – burn-up chart (and how often via the
  status-bar button), reading goal, time between purchase and reading, purchase
  rate vs. reading rate, books per year, age of the TBR, started series, TBR by
  series, data quality check and report – per calendar month for the last 12
  months, and keeps only those numbers on this computer. Nothing is sent
  anywhere and the plugin has no telemetry; no titles, authors, column
  names, figures from the library, paths, devices, times of day or identifiers
  are kept. "Show usage…" shows everything that is kept as plain text, with
  "Copy" (to paste into a GitHub issue if you want to share it) and "Reset
  counts". Turning the setting off stops the counting; the numbers stay until
  they are reset. The README has a new "Privacy" section.

- **Books per year:** A new dialog ("Books per year" in the plugin menu)
  with one bar per calendar year for the books read. The part of a bar whose
  read date is only estimated – the book has no last-read date, so the
  date added stands in, as in the burn-up chart – is drawn lighter and has
  its own legend entry; in the owner's library that is every year before
  2018. The header gives the average of the last five full years and the
  best year, the current year is marked as year to date. The tooltip names
  the books with an estimated date and any outlier month (see the
  purchase-rate chart), and a click on a bar shows that year's books in
  calibre's book list. Books without a date added are left out.

- **Outlier months in the purchase-rate chart:** Months with far more
  books added or read than the months around them are marked with a grey
  strip, listed in the legend as "Outlier month (far above the usual)",
  and the hover tooltip says so. A month counts if it exceeds the median
  of the 12 months on each side by three robust standard deviations and by
  at least 20 books, so a bulk purchase or import stands out but a few
  books above a quiet median or a strong reading month do not. The
  median is local because the purchase level changes over the years.
  This explains a jump in the 12-month averages; it does not change the
  forecast, which trims the months by rank.

- **Short-term trend next to the forecast:** Below the change against 12
  months ago, the status-bar tooltip shows "Last 6 months: +8.5 per month
  (typical) · forecast: +4.9". The first value is the median of the net
  monthly changes of the TBR over the last six full months, so a single
  bulk month hardly moves it; the second is the slope of the forecast
  (typical purchases minus typical reads per month). The forecast rests on
  24 months and so lags behind a change in behaviour – the short-term value
  shows it sooner. It needs three full months, drops the forecast part if
  there is no forecast, and the setting for the monthly goal hides it too.

- **Books in progress:** With a status column set, the status-bar
  tooltip counts the books being read, paused and started below the share
  of the TBR, e.g. "In progress: 5 · paused: 4 · started: 6". Four new
  optional settings: the status column (default `#status`; empty turns the
  line off), the status values that mean "in progress" and "paused" (comma
  separated, case-insensitive; defaults cover German and English) and a
  progress column in percent (default `#reading_progress`). A book is
  "started" if it is not read, its status is neither of the two and its
  progress is above 0 % – begun without the status saying so. Enumeration,
  text and multi-valued columns work; a missing column or one of another
  type simply leaves the line out. The books still count in the TBR.

- **Purchase brake:** With a target purchase rate set, the status-bar
  tooltip compares the books bought this month with it, next to the books
  read: "Bought: 6 this month · target: 2 per month (4 over)" – or "(2
  left)" while there is room, "(on target)" at the target. It uses the
  existing target purchase rate from the settings, no new option; without
  a target the line is left out. The lines for the monthly goal now read
  this month's net, last month, books read, books bought, the reduction
  streak and the next milestone, in that order.

- **Milestone and record:** Two more lines in the status-bar tooltip.
  "Next milestone: TBR 1600 (15 to go)" names the next round TBR below
  today's (steps of 100 from a TBR of 500, of 50 from 100, of 10 below;
  the last one is 0) and how many books are needed to reach it. "Read: 9
  this month · record (24 months): 16" compares the books read this month
  with the best month of the last 24 months – a window, so a bulk import
  of read dates years ago does not become an unreachable record. The
  setting for the monthly goal is now "Show the monthly goal and records
  in its tooltip" and hides these lines too.

- **Reduction streak:** Below the monthly goal, the status-bar tooltip
  shows how many months in a row the TBR fell, and your record, e.g.
  "Reduction streak: 1 month · record: 2". A month counts if its TBR at
  the month end is below the month before; a month in which it only
  stayed level – or in which nothing happened – ends the run. The
  current month counts once it is below 0 and does not end a run while
  it is not. The line appears once there is a streak or a record; the
  setting for the monthly goal turns it off too.

- **Monthly goal in the status bar:** The tooltip of the TBR in the
  status bar now shows how this month and last month went: the net change
  of the TBR (TBR today minus TBR at the end of the month before), e.g.
  "This month: −3 · monthly goal reached" and "Last month: +8 · monthly
  goal missed". At most 0 – reading at least as many books as you add –
  reaches the goal; while it is not reached, the line says how many
  books are to go. Only the tooltip changes; a new setting ("Show the
  monthly goal in its tooltip", on by default) turns the lines off.

## [1.9.1] – 2026-11-29

### Changed

- **Forecast band:** The shaded uncertainty band is now 1.6 times as
  wide, so it really holds the actual TBR in about 80 % of the cases. A
  backtest over five years (monthly forecasts of one library, 3, 6 and
  12 months ahead) showed that the old band held it in only about 65 %
  of the cases: the forecast errors grow faster than the band assumed,
  because the purchase and reading rates themselves change. The forecast
  line and the typical month are unchanged; the earliest and latest date
  for TBR = 0 move further apart. The factor is `BAND_CALIBRATION`; for
  different periods the backtest gave 1.25 to 1.86.

## [1.9.0] – 2026-11-29

### Added

- **Shares of read books and TBR:** Next to the counts, the library now
  shows what share of all books is read and what share is still in the
  TBR: in the burn-up chart's hover tooltip ("Read: 412 (63 %)",
  "Backlog: 240 (37 %)"), in its "Today" label, in the status-bar
  tooltip (a new line "TBR: 240 (37 % of the library)") and in the
  report's "Library" section, where "Unread (TBR)" now has a share like
  "Read". Both shares are rounded on their own, so they can add up to
  99 or 101 %.

## [1.8.1] – 2026-11-06

### Fixed

- **Status bar:** The TBR tooltip imported the old required-pace helper
  and crashed on every status-bar refresh ("cannot import name
  'pace_lines'") from 1.8.0 on. It now builds its pace lines from the
  shared `pace_goals()`/`pace_tooltip_lines()`. A test parses the plugin
  package and fails when a cross-module import names something that does
  not exist.

## [1.8.0] – 2026-11-05

### Added

- **Required pace to reach the goal:** Below the burn-up chart's title,
  a compact table says what it takes to reach the goal by the target
  date: one row per goal (TBR = 0 and the gentle reduction), one column
  per way – "only read more" (buying as before), "only buy less" (reading
  as before) and the mixed way (halve the buying and read the rest),
  e.g. "TBR = 0   26.4   0.3   10.3 → 16.1". The reading rate needed
  assumes the typical purchase rate, the purchase limit the typical
  reading rate (the same robust rates as the forecast, see below). If
  even buying nothing is not enough, the mixed cell says how much to read
  then. With a purchase target set there is a single column (the reading
  rate at that target). The info button explains the calculation; the
  table stays in the 5- and 2-year views. The report shows the same
  figures in "Goal and forecast".

- **Reading speed:** The report gains a "Reading speed" section: pages
  read per month and per day, from the books with a known page count
  (only full months, as a trimmed mean, so one month with a few long
  books does not skew it; months without reading count as 0). It says on
  how many of the read books a page count was available; books without
  one are estimated with the median page count. The page source
  is configurable: calibre's own `pages` field by default, or a custom
  column (e.g. from the Count Pages plugin), which can also hold counts
  you add by hand for paper books.

- **Purchase target:** An optional cap on books bought per month
  (settings). If set, the burn-up chart replaces the two computed ways
  with the reading rate that target implies, and the "Purchase rate vs.
  reading rate" chart draws a dashed target line and shows the deviation
  over a rolling 12 months (a trimmed average and the books over plan) in
  its header and in the report.

- **Yearly reading goal (with the Reading Goal plugin):** If the
  separately installed "Reading Goal" plugin has data for the current
  library, the menu gets "Reading goal". Its goal is a yearly list of
  books; the chart shows the list books read over the year against a
  target that grows evenly to the goal on 31 December, the projection at
  the pace so far, all books read according to your own data (grey) and
  books per month in a strip below. The header has the target for today,
  how far ahead or behind you are, the books per month still needed and
  the pages. A year selector, a previous-year comparison, tooltips with
  the books (a click shows them in calibre) and PNG/clipboard export
  complete it. The report gets the same figures plus the months, other
  challenges, all goal years and how many list books came from the TBR.
  Reading Goal's files are only read, never written.

- **Series checks in the data quality dialog:** "Check data quality"
  gets a "Series" tab next to the read dates. It lists series under
  several names ("Expanse", "The Expanse", "The Expanse-Serie"; names
  that differ only in case, punctuation, a leading article or a word
  like "Series"), volume numbers used by more than one book of a series
  and gaps (an earlier volume unread although a later one is read).
  Double-clicking a row shows its books in calibre; the tab can be saved
  as CSV. The report's "Data quality" section counts the three kinds.
  Nothing is changed.

- **Bulk-import days in the data quality dialog:** a "Bulk imports" tab
  lists days on which at least 20 books from at least 15 different
  series or authors (series, or first author without one) were added,
  typically when moving or rebuilding the library. Their date added is
  probably the import date, not the purchase date. Bundles (many books
  by one author or of one series) do not count. Per day it shows the
  books, series/authors, the largest group, how many are read, read
  before being added, without a read date and without a file (the CSV
  also has the number of authors and the book IDs).
  Double-clicking a day shows its books in calibre; the tab can be saved
  as CSV. The read-dates tab says how many of its cases were added on
  such a day. Nothing is changed.

- **Started series:** A new menu entry lists the series begun but not
  finished (at least two books, some read, some unread): progress
  ("60/76"), the next unread volume with number and title and when
  something of the series was last read. The series read longest ago
  come first, so stalled ones stand out. With a gap, a second column
  shows the first volume after the highest read one. Double-clicking a
  row shows the next volume in calibre; buttons show the next volume or
  the whole series, and the list can be saved as CSV.

- **TBR by series:** A new chart shows the 20 series with the most
  unread books as horizontal bars. The header says how many unread books
  belong to a series at all and which share of the TBR the 20 largest
  make up. The tooltip adds read/total and the share of the TBR;
  clicking a bar shows the series' unread books in calibre. PNG/clipboard
  export as in the other charts.

- **TBR in the status bar:** calibre's status bar permanently shows the
  current TBR on the right with its change against 12 months ago, e.g.
  "TBR: 1652 ▲172". The tooltip gives read/total, the TBR 12 months ago
  and the required pace; clicking opens the burn-up chart. The number
  covers the whole library (like the charts) and updates about a second
  after books are added, deleted or marked as read, and when switching
  libraries. If the columns are unusable it shows "TBR: –" with the
  reason in the tooltip. Can be turned off in the settings.

- **Merge series names:** Reading a series partly in German and partly
  in English leaves it under two names. The setting "Merge series"
  joins such names, one series per line, e.g.
  `Die Nebelgeborenen = Mistborn`; the first name is displayed.
  "Started series", "TBR by series", the series checks and the report
  count them as one series. A volume read in one language counts as read
  in the other too: it is neither the "next volume" nor a gap, and the
  same number under two names is no duplicate volume number. In the TBR
  the unread book still counts, as in the TBR chart. In the "Series" tab
  of the data quality dialog the button "Merge names" adds selected
  groups from "Several names" to the list. The series names in calibre
  stay unchanged.

### Changed

- **Requires calibre 9.3.1 or newer**, the first version with a fixed
  built-in "Pages" column, which a planned page-count analysis will use.

- **Robust forecast with an uncertainty band:** The forecast no longer
  fits a regression over the last 12 months, which bulk imports and big
  purchases tilted badly. It now continues today's TBR with the
  *typical* month: purchase and reading rate as the mean of the last
  24 full months without the 20 % highest and lowest months. Tested
  backwards on a real library, this predicts the TBR about ten times
  better. A shaded band shows where the TBR will be in 80 % of cases;
  it widens with time and with little history. Instead of an exact day,
  the chart and the report give a month range ("Realistic: TBR = 0
  between 03.2031 and 11.2034"), "at the earliest …", or how fast the
  TBR grows. With fewer than 3 full months (the first month, which
  holds the initial library, and the current month do not count) there
  is no forecast but a note; below 12 months it is marked as
  preliminary. "Show forecast line" switches line, band and note.

- **Burn-up legend out of the way:** The legend now sits in the top
  left corner, where the cumulative lines usually start low, so it no
  longer hides a rising forecast. If it would hide more lines there
  than in the top right corner, it moves there.

### Fixed

- **Days in local time:** Dates added and read dates now fall on the
  same day as in the calibre book list. calibre stores them in UTC, so
  a book added or read in the evening (German time) used to count on
  the previous day, and at the end of a month in the previous month.
  This affects all charts, the report, the data quality dialog (bulk
  imports, read before added) and started series.

## [1.7.0] – 2026-10-26

### Added

- **PNG export and clipboard:** "Save as PNG…" and "Copy to clipboard"
  buttons in all chart dialogs. They capture the chart as currently
  shown, including zoom, pan and the active theme.

- **Report:** "Save report…" in the toolbar menu writes the key figures
  (library, last 12 months, goal and forecast, reading delay, age of the
  TBR, data quality) as Markdown, or as a single HTML page that also
  embeds the burn-up and purchase-rate charts.

- **Age of the TBR:** A new chart shows the unread books by whole years
  since they were added (books of 10 years and more share one bar),
  with counts, shares and the median age. Clicking a bar shows its
  books in calibre's book list. PNG/clipboard export as in the other
  charts.

- **Data quality check:** A new menu entry lists read books whose read
  date the charts cannot use (no read date, or read before being added),
  sortable by date added to spot bulk imports. Selected or all of them
  can be shown in calibre's book list, or saved as CSV. Nothing in the
  library is changed.

- **"Days in TBR" column:** A button in the plugin settings creates a
  calibre column `#days_in_tbr` that calibre computes itself from the
  date added and the read columns: days between adding and reading for
  read books, days since adding for unread ones. It is always up to
  date, sorts numerically and changes no book data.

- **Purchase rate vs. reading rate:** A third chart, opened from the
  toolbar menu. It shows books added and books read per month as
  12-month averages and shades the area between them by whether the
  backlog shrinks or grows. A key-figures line sums up the last 12
  months, and the tooltip shows each month's counts. Time range
  selector and PNG/clipboard export as in the burn-up chart.

- **Time range (burn-up chart):** A "Time range" selector in the chart
  dialog: "All time", "Last 5 years", "Last 2 years". The limited
  ranges end today, so recent history fills the chart; the title then
  names the range and the legend lists only the data series. Zoom and
  pan stay within the range, and the choice is remembered.

### Changed

- **Reading-delay chart** now works like the other charts: tooltips
  name the book, clicking a point shows it in calibre, the wheel zooms
  and dragging pans, a time range selector recomputes median and mean
  for that range, points use the configurable read color, and the
  chart can be saved as PNG or copied to the clipboard.

- **Requires calibre 8.0 or newer.** The plugin now uses Qt 6 only; the
  Qt 5 compatibility code is gone.

- **Clearer errors:** if the "read" or "last read" column does not
  exist or has the wrong type, the charts say which column and where to
  change it, instead of a short status-bar message. The settings warn
  about it when saved. Other read errors open a dialog with details.
- Project moved from Codeberg to GitHub; CI and releases now run on
  GitHub Actions.
- Test suite extended to 110 tests with a 100% coverage gate on the
  Qt-free modules; CI runs on Python 3.10 and 3.12.
- Config defaults and migrations moved from `__init__.py` to
  `main.py`, so building with `calibre-customize -b` no longer breaks
  when a new helper is added.

### Fixed

- Lines no longer spill into the axis margins when the burn-up chart is
  zoomed in.
- Y-axis labels are correct again: steps such as 2.5 were cut to
  "0, 2, 5, 7, 10, 12", small axes showed "0, 0, 1, 1". Book counts now
  use whole-number steps.
- The reading-delay axis in years uses the decimal separator of the
  calibre language ("1,5" in German).
- An empty library, or one without dates added, now shows "No data
  available for this analysis." instead of an untranslated error.
- A target date in the past is kept in the settings instead of being
  moved to today when they are saved.

## [1.6.0] – 2026-10-16

### Added

- **Dark mode:** Both charts now follow Calibre's current theme. On a
  dark palette the chart chrome (background, axes, grid, text,
  legend/annotation boxes) switches to light-on-dark colors, and the
  configurable series colors fall back to higher-contrast dark-theme
  defaults unless the user explicitly picked a color. The reading-delay
  chart's fixed colors get dark variants too.

### Changed

- Series colors now default to "follow theme" (empty value) instead of
  fixed hex values; only explicitly picked colors are persisted. A new
  "Reset colors to theme defaults" button clears custom colors.
- One-time color migration: users who never customized a color (still on
  the old light defaults) are switched to "auto" so dark mode applies.

## [1.5.0] – 2026-10-16

### Added

- **Forecast line:** Linear regression over the last 12 months of the
  backlog (TBR), drawn as a dashed line and annotating the realistic
  date the TBR reaches 0, next to the desired target date. Toggleable
  via "Show forecast line" (on by default).

- **Interactive tooltips:** Hovering over a data point shows its date
  and the total/read/backlog values.

- **Zoom and pan:** Mouse wheel zooms around the cursor, dragging pans,
  and a double-click resets the view.

- **Configurable colors:** Every data series and reference line can be
  recolored in the plugin settings.
- Unit test suite (`pytest`, 34 tests) for the data-processing functions.
- Forgejo Actions CI workflow (`ruff` + `pytest` on every push and pull
  request).

### Changed

- Plugin renamed to **"Reading Progress"** (previously "Lesefortschritt").
  The configuration is migrated automatically from the legacy plugin.
- Interface fully internationalized: English identifiers, docstrings and
  comments; German and English UI labels.
- `ChartWidget` drawing split into renderer classes (`AxesRenderer`,
  `SeriesRenderer`, `LegendRenderer`, `AnnotationRenderer`).
- Version bumped to 1.5.0.

## [1.4.0] – 2026-10-02

### Added

- Second analysis option: "Time between purchase and reading". For each
  book marked as read, the plugin computes the delay between the date
  the book was added to Calibre and the date it was last read. The
  result is shown as a scatter plot with a median line, a mean line,
  and a header with summary statistics (median, mean, range, count).
- Dropdown menu on the toolbar button to choose between the burn-up
  chart and the reading-delay analysis.
- New helper `berechne_lesezeit()` in `export_lesestatus.py`.
- New module `delay_dialog.py` with the delay chart widget and dialog.

### Changed

- Version bumped to 1.4.0.

## [1.3.0] – 2026-09-25

### Changed

- The chart is now drawn directly in Calibre using Qt's QPainter API.
  The entire matplotlib subprocess has been removed, along with the
  intermediate CSV file and the PNG output. The plugin no longer
  requires an external Python installation.
- `main.py` has been substantially simplified: it only retrieves the
  data from the live library and opens the chart dialog.

### Removed

- `zeichne_chart.py` (replaced by an in-process QPainter implementation).
- The intermediate CSV file (`/tmp/burndown_log.csv`).
- The rendered PNG file (`/tmp/lesefortschritt.png`).
- The cached `zeichne_chart.py` copy in the temp directory.
- All `subprocess` calls and the Python interpreter search logic.
- The `--log-pfad` and `--ausgabe-pfad` parameters.