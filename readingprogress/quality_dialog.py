"""
Dialog for the data-quality check.

Tabs: read books whose read date the charts cannot use as is (no
read date, or read before being added), days that look like a bulk
import (their date added is probably not the purchase date), months
that may skew the forecast, series problems (one series under several
names, duplicate volume numbers, gaps), status problems and books that
look like placeholders of borrowed ones. Shows the affected books in
calibre's book list on request and adds series names to the merge list in
the settings. It changes book data only in the last tab: after the user's
confirmation the selected books get a tick in the Yes/No column
"subscription/loan".
"""

import csv

from calibre.gui2 import choose_save_file, error_dialog, question_dialog
from calibre_plugins.readingprogress.data_gaps import (
    GAP_ADDED,
    GAP_NO_READ_DATE,
    gap_csv_rows,
)
from calibre_plugins.readingprogress.export_reading_status import (
    MISSING_LAST_READ,
    READ_BEFORE_ADDED,
    STATUS_KINDS,
    STATUS_NO_PROGRESS,
    STATUS_READ_BUT_ACTIVE,
    STATUS_STARTED,
    problem_csv_rows,
    status_csv_rows,
)
from calibre_plugins.readingprogress.import_days import (
    MIN_BOOKS,
    MIN_GROUPS,
    import_day_csv_rows,
    problems_on_import_days,
)
from calibre_plugins.readingprogress.localization import _
from calibre_plugins.readingprogress.report import month_format, pace_number
from calibre_plugins.readingprogress.series import (
    DUPLICATE_INDEX,
    GAP,
    NAME_VARIANTS,
    format_index,
    series_csv_rows,
)
from qt.core import (
    QAbstractItemView,
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    Qt,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

# Volume numbers shown in the table before "…" (the CSV has all of them)
_MAX_NUMBERS = 8


class _SortItem(QTableWidgetItem):
    """Table cell that sorts by ``key`` instead of its display text."""

    def __init__(self, text, key, book_ids):
        super().__init__(text)
        self.key = key
        self.book_ids = book_ids
        self.problem = None

    def __lt__(self, other):
        return self.key < getattr(other, 'key', self.key)


def _numbers(indices, limit=None):
    shown = indices if limit is None else indices[:limit]
    text = ', '.join(format_index(i) for i in shown)
    return text + ', …' if len(shown) < len(indices) else text


def _new_table(parent, headers, rows):
    table = QTableWidget(len(rows), len(headers), parent)
    table.setHorizontalHeaderLabels(headers)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(
        QAbstractItemView.SelectionBehavior.SelectRows)
    table.verticalHeader().setVisible(False)
    for r, (cells, book_ids) in enumerate(rows):
        for c, (text, key) in enumerate(cells):
            table.setItem(r, c, _SortItem(text, key, book_ids))
    return table


def _size_columns(table, limits):
    # Size columns after sorting, so the sort arrow is accounted for;
    # the padding leaves room for it on the other columns too.
    table.resizeColumnsToContents()
    for column in range(table.columnCount()):
        table.setColumnWidth(column, table.columnWidth(column) + 20)
    for column, limit in limits.items():
        table.setColumnWidth(column, min(table.columnWidth(column), limit))
    table.horizontalHeader().setStretchLastSection(True)


class QualityDialog(QDialog):
    """Tables of books with questionable read dates and series problems.

    ``on_show(book_ids)`` displays those books in calibre's book list;
    the dialog closes before it is called. ``on_merge(names)`` adds
    series names (the displayed one first) to the merge list. A tab
    without problems is left out.
    """

    def __init__(self, problems, read_total, date_format, parent=None,
                 on_show=None, series_problems=(), import_days=(),
                 on_merge=None, status_problems=(), gap_months=(),
                 forecast_effect=None, decimal_sep='.',
                 loan_candidates=(), on_mark_loans=None, loan_sources=()):
        super().__init__(parent)
        self.loan_sources = list(loan_sources)
        self.loan_candidates = list(loan_candidates)
        self.on_mark_loans = on_mark_loans
        self.loan_table = None
        self.gap_months = list(gap_months)
        self.forecast_effect = forecast_effect
        self.decimal_sep = decimal_sep
        self.on_merge = on_merge
        self.status_problems = list(status_problems)
        self.series_table = None
        self.merged = []
        self.problems = problems
        self.series_problems = list(series_problems)
        self.import_days = list(import_days)
        self.date_format = date_format
        self.on_show = on_show
        self.labels = {
            MISSING_LAST_READ: _("No read date"),
            READ_BEFORE_ADDED: _("Read before added"),
        }
        self.series_labels = {
            NAME_VARIANTS: _("Several names"),
            DUPLICATE_INDEX: _("Duplicate volume number"),
            GAP: _("Gap"),
        }
        self.gap_labels = {
            GAP_ADDED: _("Many books added"),
            GAP_NO_READ_DATE: _("Many read books without a read date"),
        }
        self.status_labels = {
            STATUS_READ_BUT_ACTIVE: _("Read, but status says reading"),
            STATUS_STARTED: _("Begun, status does not say so"),
            STATUS_NO_PROGRESS: _("Reading, but no progress"),
        }
        self.setWindowTitle(_("Data quality"))
        self.resize(1150, 650)

        layout = QVBoxLayout(self)
        self.tabs = QTabWidget(self)
        # one entry per tab: (table, all book ids, save_csv)
        self.pages = []
        if problems:
            self._add_date_tab(read_total)
        if self.import_days:
            self._add_import_tab()
        if self.gap_months:
            self._add_gap_tab()
        if self.series_problems:
            self._add_series_tab()
        if self.status_problems:
            self._add_status_tab()
        if self.loan_candidates:
            self._add_loan_tab()
        if self.loan_sources:
            self._add_source_tab()
        layout.addWidget(self.tabs, 1)

        row = QHBoxLayout()
        self.show_selected_btn = QPushButton(_("Show selected in calibre"))
        self.show_selected_btn.setEnabled(False)
        self.show_selected_btn.clicked.connect(
            lambda: self._show(self._selected_ids()))
        row.addWidget(self.show_selected_btn)
        show_all_btn = QPushButton(_("Show all in calibre"))
        show_all_btn.clicked.connect(
            lambda: self._show(self._page()[1]))
        row.addWidget(show_all_btn)
        csv_btn = QPushButton(_("Save as CSV…"))
        csv_btn.clicked.connect(lambda: self._page()[2]())
        row.addWidget(csv_btn)
        self.merge_btn = QPushButton(_("Merge names"))
        self.merge_btn.setToolTip(_(
            "Counts the selected series names as one series in \"Started "
            "series\", \"TBR by series\" and this check. The names in "
            "calibre stay unchanged; the list is in the settings."))
        self.merge_btn.clicked.connect(self._merge_selected)
        row.addWidget(self.merge_btn)
        self.mark_btn = QPushButton(_("Mark as subscription/loan"))
        self.mark_btn.setToolTip(_(
            "Sets the Yes/No column for the selected books, after you "
            "confirm. They then leave the TBR, the purchase rate and the "
            "forecast and count only as read. Remove the tick in calibre "
            "to undo it."))
        self.mark_btn.clicked.connect(self._mark_selected)
        row.addWidget(self.mark_btn)
        row.addStretch()
        close_btn = QPushButton(_("Close"))
        close_btn.clicked.connect(self.reject)
        row.addWidget(close_btn)
        layout.addLayout(row)

        self.tabs.currentChanged.connect(lambda _index: self._update_buttons())
        self._update_buttons()

    # ------------------------------------------------------------------
    # Tabs
    # ------------------------------------------------------------------
    def _add_page(self, title, labels, table, book_ids, save_csv):
        page = QWidget(self)
        page_layout = QVBoxLayout(page)
        for text in labels:
            label = QLabel(text)
            label.setWordWrap(True)
            page_layout.addWidget(label)
        page_layout.addWidget(table, 1)
        table.itemSelectionChanged.connect(self._update_buttons)
        table.itemDoubleClicked.connect(
            lambda item: self._show(item.book_ids))
        self.pages.append((table, book_ids, save_csv))
        self.tabs.addTab(page, title)

    def _add_date_tab(self, read_total):
        problems = self.problems
        missing = sum(1 for p in problems if p['problem'] == MISSING_LAST_READ)
        summary = _(
            "<b>{count} of {read} read books have a questionable read "
            "date:</b> {missing} without a read date, {early} read before "
            "being added. The charts count all of them as read on the day "
            "they were added.").format(
                count=len(problems), read=read_total, missing=missing,
                early=len(problems) - missing)
        on_import_days = problems_on_import_days(problems, self.import_days)
        if on_import_days:
            hint = _(
                "{count} of them were added on a day that looks like a bulk "
                "import (see the tab \"Bulk imports\"). For them the date "
                "added is probably wrong, not the read date.").format(
                    count=on_import_days)
        else:
            hint = _(
                "Tip: if many of them were added on the same day, the date "
                "added is probably wrong (a bulk import), not the read date. "
                "Sort by \"Added\" to spot such days.")

        headers = [_("Problem"), _("Title"), _("Author(s)"), _("Added"),
                   _("Last read"), _("Days before")]
        rows = []
        for p in problems:
            authors = ' & '.join(p['authors'])
            last_read = p['last_read']
            days = p['days_before']
            rows.append(([
                (self.labels[p['problem']], p['problem']),
                (p['title'], p['title'].lower()),
                (authors, authors.lower()),
                (p['added'].strftime(self.date_format),
                 (p['added'].toordinal(), p['title'].lower())),
                (last_read.strftime(self.date_format) if last_read else '',
                 last_read.toordinal() if last_read else -1),
                ('' if days is None else str(days),
                 -1 if days is None else days),
            ], [p['book_id']]))
        table = _new_table(self, headers, rows)
        # Start sorted by date added, so bulk-import days stand out.
        table.setSortingEnabled(True)
        table.sortItems(3, Qt.SortOrder.AscendingOrder)
        _size_columns(table, {1: 360, 2: 220})
        self._add_page(_("Read dates"), [summary, hint], table,
                       [p['book_id'] for p in problems], self._save_date_csv)

    def _add_loan_tab(self):
        rows = self.loan_candidates
        summary = _(
            "<b>{count} books look like a placeholder for a borrowed "
            "book</b>: read, added on the day they were read (or the day "
            "before) and without a file.").format(count=len(rows))
        hint = _(
            "Select the books that were borrowed (Kindle Unlimited, "
            "library, …) and mark them. Nothing is marked without your "
            "confirmation; a book you bought and read at once does not "
            "belong here.")
        headers = [_("Title"), _("Author(s)"), _("Added"), _("Read")]
        table_rows = []
        for r in rows:
            def day(value):
                return (value.strftime(self.date_format)
                        if value is not None else '')
            cells = [(r['title'], r['title'].lower()),
                     (r['authors'], r['authors'].lower()),
                     (day(r['added']), str(r['added'])),
                     (day(r['read']), str(r['read']))]
            table_rows.append((cells, [r['id']]))
        table = _new_table(self, headers, table_rows)
        table.setSortingEnabled(True)
        table.sortItems(3, Qt.SortOrder.AscendingOrder)
        _size_columns(table, {0: 360, 1: 240})
        self.loan_table = table
        self._add_page(_("Subscription/loan"), [summary, hint], table,
                       [r['id'] for r in rows], self._save_loan_csv)

    def _add_source_tab(self):
        summary = _(
            "<b>The source column has {count} different values.</b> A "
            "value that is set as \"borrowed\" in the settings counts "
            "its books as borrowed.").format(count=len(self.loan_sources))
        hint = _(
            "Spellings that belong together (e.g. \"KU\" and \"Kindle "
            "Unlimited\") can be added as aliases in the settings, or "
            "unified in calibre. Double-click a value to show its books.")
        headers = [_("Value"), _("Books"), _("Counts as borrowed")]
        rows = []
        for value, ids, borrowed in self.loan_sources:
            cells = [(value, value.lower()), (str(len(ids)), len(ids)),
                     (_("yes") if borrowed else "", int(borrowed))]
            rows.append((cells, ids))
        table = _new_table(self, headers, rows)
        table.setSortingEnabled(True)
        table.sortItems(1, Qt.SortOrder.DescendingOrder)
        _size_columns(table, {0: 300})
        self._add_page(_("Sources"), [summary, hint], table,
                       [i for _v, ids, _b in self.loan_sources
                        for i in ids], self._save_source_csv)

    def _save_source_csv(self):
        header = [_("Value"), _("Books"), _("Counts as borrowed")]
        rows = [[v, len(ids), _("yes") if b else ""]
                for v, ids, b in self.loan_sources]
        self._save_csv('reading-progress-sources.csv', header, rows)

    def _add_import_tab(self):
        days = self.import_days
        summary = _(
            "<b>{count} days look like a bulk import</b> (moving or "
            "rebuilding the library): at least {books} books added on the "
            "same day, from at least {groups} different series or authors. "
            "Bundles (many books by one author or of one series) do not "
            "count.").format(count=len(days), books=MIN_BOOKS,
                             groups=MIN_GROUPS)
        hint = _(
            "The date added of these books is probably the import date, "
            "not the purchase date. This skews the burn-up chart, the "
            "buying rate, the backlog age and the cases \"read before "
            "added\". Double-click a day to show its books in calibre.")

        # The number of authors is only in the CSV, to keep the table
        # narrow; the series/authors count is what tells imports apart.
        headers = [_("Added"), _("Books"), _("Series/authors"),
                   _("Largest group"), _("Read"), _("Before added"),
                   _("No read date"), _("Without file")]
        rows = []
        for d in days:
            largest = '{name} ({count})'.format(name=d['largest_group'],
                                                count=d['largest_count'])
            cells = [(d['added'].strftime(self.date_format),
                      d['added'].toordinal()),
                     (str(d['books']), d['books']),
                     (str(d['groups']), d['groups']),
                     (largest, d['largest_group'].lower())]
            cells += [(str(d[key]), d[key])
                      for key in ('read', 'read_before_added',
                                  'missing_last_read', 'without_file')]
            rows.append((cells, d['book_ids']))
        table = _new_table(self, headers, rows)
        table.setSortingEnabled(True)
        table.sortItems(0, Qt.SortOrder.AscendingOrder)
        _size_columns(table, {3: 240})
        book_ids = [i for d in days for i in d['book_ids']]
        self._add_page(_("Bulk imports"), [summary, hint], table, book_ids,
                       self._save_import_csv)

    def _signed(self, value):
        sign = '+' if round(value, 1) >= 0 else '\u2212'
        return sign + pace_number(abs(value), self.decimal_sep)

    def _add_gap_tab(self):
        gaps = self.gap_months
        added = sum(1 for g in gaps if g['kind'] == GAP_ADDED)
        summary = _(
            "<b>{count} entries in the forecast window to check:</b> "
            "{added} months with far more books added than usual, "
            "{nodate} months with many read books without a read date."
        ).format(count=len(gaps), added=added, nodate=len(gaps) - added)
        hint = _(
            "The forecast uses the typical month of the last 24 full "
            "months. A month with a bulk purchase or import raises the "
            "buying rate; read books without a read date all count in the "
            "month they were added. Please check these months – a bundle "
            "you really bought is no error. Nothing is left out of the "
            "forecast. Double-click a month to show its books in calibre.")
        labels = [summary]
        effect = self.forecast_effect
        if effect:
            labels.append(_(
                "Without the excess of the months with many added books "
                "the TBR would change by {without} instead of {current} "
                "books per month.").format(
                    without=self._signed(effect['slope_without']),
                    current=self._signed(effect['slope'])))
        labels.append(hint)

        headers = [_("Month"), _("Problem"), _("Added"), _("Usual"),
                   _("Read"), _("No read date"), _("Bulk-import days")]
        order = list(self.gap_labels)
        fmt = month_format(self.date_format)
        rows = []
        for g in gaps:
            rows.append(([
                (g['month'].strftime(fmt),
                 (g['month'].toordinal(), order.index(g['kind']))),
                (self.gap_labels[g['kind']], order.index(g['kind'])),
                (str(g['added']), g['added']),
                (str(round(g['usual'])), g['usual']),
                (str(g['read']), g['read']),
                ('' if g['missing'] is None else str(g['missing']),
                 -1 if g['missing'] is None else g['missing']),
                (str(g['import_days']), g['import_days']),
            ], g['book_ids']))
        table = _new_table(self, headers, rows)
        table.setSortingEnabled(True)
        table.sortItems(0, Qt.SortOrder.AscendingOrder)
        _size_columns(table, {1: 300})
        book_ids = []
        for g in gaps:
            book_ids += [i for i in g['book_ids'] if i not in book_ids]
        self._add_page(_("Unusual months"), labels, table, book_ids,
                       self._save_gap_csv)

    def _add_series_tab(self):
        problems = self.series_problems
        counts = {kind: sum(1 for p in problems if p['kind'] == kind)
                  for kind in self.series_labels}
        summary = _(
            "<b>{count} series problems:</b> {names} series under several "
            "names, {duplicates} with duplicate volume numbers, {gaps} with "
            "gaps.").format(
                count=len(problems), names=counts[NAME_VARIANTS],
                duplicates=counts[DUPLICATE_INDEX], gaps=counts[GAP])
        hint = _(
            "Several names: the names differ only in case, punctuation, a "
            "leading article or a word like \"Series\". A volume number "
            "used twice is often 1, which calibre sets when a book has no "
            "number. Gap: an earlier volume is unread although a later one "
            "is read. Series under several names – also in different "
            "languages – can be counted as one series: select them and "
            "click \"Merge names\", or list them in the settings.")

        headers = [_("Problem"), _("Series"), _("Details"), _("Books")]
        order = list(self.series_labels)
        rows = []
        for p in problems:
            names = ' | '.join(p['series'])
            rows.append(([
                (self.series_labels[p['kind']],
                 (order.index(p['kind']), names.lower())),
                (names, names.lower()),
                (self._describe(p, _MAX_NUMBERS), self._describe(p)),
                (str(len(p['book_ids'])), len(p['book_ids'])),
            ], p['book_ids']))
        table = _new_table(self, headers, rows)
        for r, p in enumerate(problems):
            for c in range(table.columnCount()):
                table.item(r, c).problem = p
        table.setSortingEnabled(True)
        table.sortItems(0, Qt.SortOrder.AscendingOrder)
        _size_columns(table, {1: 420, 2: 360})
        self.series_table = table
        book_ids = []
        for p in problems:
            book_ids += [i for i in p['book_ids'] if i not in book_ids]
        self._add_page(_("Series"), [summary, hint], table, book_ids,
                       self._save_series_csv)

    def _add_status_tab(self):
        problems = self.status_problems
        counts = {kind: sum(1 for p in problems if p['kind'] == kind)
                  for kind in STATUS_KINDS}
        summary = _(
            "<b>{count} books whose status does not fit:</b> {read} marked "
            "as read but with the status \"in progress\" or \"paused\", "
            "{started} begun without a matching status, {noprogress} "
            "\"in progress\" without any progress.").format(
                count=len(problems), read=counts[STATUS_READ_BUT_ACTIVE],
                started=counts[STATUS_STARTED],
                noprogress=counts[STATUS_NO_PROGRESS])
        hint = _(
            "Begun without a matching status: not read and a progress "
            "above 0 %, but the status is neither \"in progress\" nor "
            "\"paused\" – the books the status-bar tooltip counts as "
            "\"started\". \"In progress\" without progress is harmless if "
            "the progress has simply not been synced yet; a paused book "
            "without progress is not listed. Double-click a book to show "
            "it in calibre.")

        headers = [_("Problem"), _("Title"), _("Status"), _("Progress")]
        rows = []
        for p in problems:
            progress = ('' if p['progress'] is None
                        else '{:g} %'.format(p['progress']))
            rows.append(([
                (self.status_labels[p['kind']],
                 (STATUS_KINDS.index(p['kind']), p['title'].lower())),
                (p['title'], p['title'].lower()),
                (p['status'], p['status'].lower()),
                (progress, -1 if p['progress'] is None else p['progress']),
            ], [p['book_id']]))
        table = _new_table(self, headers, rows)
        table.setSortingEnabled(True)
        table.sortItems(0, Qt.SortOrder.AscendingOrder)
        _size_columns(table, {1: 520, 2: 220})
        self._add_page(_("Status"), [summary, hint], table,
                       [p['book_id'] for p in problems],
                       self._save_status_csv)

    def _describe(self, problem, limit=None):
        if problem['kind'] == NAME_VARIANTS:
            return _("{count} names").format(count=len(problem['series']))
        numbers = _numbers(problem['indices'], limit)
        if problem['kind'] == DUPLICATE_INDEX:
            return _("Volume {numbers} more than once").format(
                numbers=numbers)
        return _("Volume {numbers} unread, read up to {last}").format(
            numbers=numbers, last=format_index(problem['max_read']))

    # ------------------------------------------------------------------
    # Buttons
    # ------------------------------------------------------------------
    def _page(self):
        return self.pages[self.tabs.currentIndex()]

    def _update_buttons(self):
        self.show_selected_btn.setEnabled(bool(self._selected_ids()))
        on_series = (self.series_table is not None
                     and self._page()[0] is self.series_table)
        self.merge_btn.setVisible(on_series and self.on_merge is not None)
        self.merge_btn.setEnabled(on_series
                                  and bool(self._selected_variants()))
        on_loans = (self.loan_table is not None
                    and self._page()[0] is self.loan_table)
        self.mark_btn.setVisible(on_loans and self.on_mark_loans is not None)
        self.mark_btn.setEnabled(on_loans and bool(self._selected_ids()))

    def _selected_variants(self):
        """Selected "Several names" problems not merged yet."""
        found = []
        for item in self.series_table.selectedItems():
            p = item.problem
            if (p['kind'] == NAME_VARIANTS and all(p is not q for q in found)
                    and all(p is not q for q in self.merged)):
                found.append(p)
        return found

    def _merge_selected(self):
        table = self.series_table
        for p in self._selected_variants():
            self.on_merge([p['display']]
                          + [n for n in p['series'] if n != p['display']])
            self.merged.append(p)
            for r in range(table.rowCount()):
                if table.item(r, 0).problem is p:
                    item = table.item(r, 2)
                    item.setText(_("Merged as \"{name}\"").format(
                        name=p['display']))
                    item.setToolTip(_("Counted as one series the next time "
                                      "the check runs."))
        self._update_buttons()

    def _mark_selected(self):
        ids = self._selected_ids()
        if not ids:
            return
        if not question_dialog(
                self, _("Mark as subscription/loan?"),
                _("{count} books get a tick in the Yes/No column. They then "
                  "leave the TBR, the purchase rate and the forecast and "
                  "count only as read.").format(count=len(ids))):
            return
        if not self.on_mark_loans(ids):
            return
        # The marked rows are done: grey them out and make them unselectable
        marked = set(ids)
        table = self.loan_table
        for r in range(table.rowCount()):
            if marked & set(table.item(r, 0).book_ids):
                for c in range(table.columnCount()):
                    item = table.item(r, c)
                    item.setFlags(Qt.ItemFlag.NoItemFlags)
                    item.setToolTip(_("Marked as subscription/loan."))
        table.clearSelection()
        self._update_buttons()

    def _save_loan_csv(self):
        header = ['ID', _("Title"), _("Author(s)"), _("Added"), _("Read")]
        rows = [[r['id'], r['title'], r['authors'],
                 r['added'].strftime(self.date_format) if r['added'] else '',
                 r['read'].strftime(self.date_format) if r['read'] else '']
                for r in self.loan_candidates]
        self._save_csv('reading-progress-loan-candidates.csv', header, rows)

    def _selected_ids(self):
        ids = []
        for item in self._page()[0].selectedItems():
            ids += [i for i in item.book_ids if i not in ids]
        return ids

    def _show(self, book_ids):
        if not book_ids:
            return
        self.accept()
        if self.on_show is not None:
            self.on_show(book_ids)

    def _save_date_csv(self):
        header = ['ID', _("Problem"), _("Title"), _("Author(s)"),
                  _("Added"), _("Last read"), _("Days before")]
        self._save_csv('reading-progress-data-quality.csv', header,
                       problem_csv_rows(self.problems, self.date_format,
                                        self.labels))

    def _save_import_csv(self):
        header = [_("Added"), _("Books"), _("Authors"), _("Series/authors"),
                  _("Largest group"), _("Read"), _("Before added"),
                  _("No read date"), _("Without file"), _("Book IDs")]
        self._save_csv('reading-progress-bulk-imports.csv', header,
                       import_day_csv_rows(self.import_days,
                                           self.date_format))

    def _save_gap_csv(self):
        header = [_("Month"), _("Problem"), _("Added"), _("Read"),
                  _("Usual"), _("No read date"), _("Bulk-import days"),
                  _("Book IDs")]
        self._save_csv('reading-progress-unusual-months.csv', header,
                       gap_csv_rows(self.gap_months, month_format(
                           self.date_format), self.gap_labels))

    def _save_series_csv(self):
        header = [_("Problem"), _("Series"), _("Details"), _("Books"),
                  _("Book IDs")]
        self._save_csv('reading-progress-series-quality.csv', header,
                       series_csv_rows(self.series_problems,
                                       self.series_labels, self._describe))

    def _save_status_csv(self):
        header = [_("Problem"), _("Title"), _("Status"), _("Progress"),
                  _("Book ID")]
        self._save_csv('reading-progress-status.csv', header,
                       status_csv_rows(self.status_problems,
                                       self.status_labels))

    def _save_csv(self, filename, header, rows):
        path = choose_save_file(
            self, 'readingprogress-export-csv', _("Save list as CSV"),
            filters=[(_("CSV files"), ['csv'])], all_files=False,
            initial_filename=filename)
        if not path:
            return
        if not path.lower().endswith('.csv'):
            path += '.csv'
        try:
            # utf-8-sig and ';' so spreadsheet apps open it correctly
            with open(path, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f, delimiter=';')
                writer.writerow(header)
                writer.writerows(rows)
        except OSError as e:
            error_dialog(self, _("Export failed"),
                         _("Could not write {path}.").format(path=path),
                         det_msg=str(e), show=True)
