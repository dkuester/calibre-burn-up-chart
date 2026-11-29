"""
Dialog "Year in review": the figures of one calendar year as a short
report, which can be saved as HTML or Markdown.

The numbers come from ``year_review.py``; the texts from
``report.year_review_sections``.
"""

from calibre.gui2 import choose_save_file, error_dialog
from calibre_plugins.readingprogress.localization import _
from calibre_plugins.readingprogress.report import (
    HTML,
    render_html,
    render_markdown,
    report_format,
    year_review_sections,
)
from qt.core import (
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
)


class YearReviewDialog(QDialog):
    """Year selection, the report and its buttons.

    ``compute(year)`` returns the review of a year (``year_review.review``);
    ``years`` lists the selectable years, newest first. ``on_show(book_ids)``
    displays books in calibre's book list; the dialog closes before it is
    called.
    """

    def __init__(self, years, compute, year, decimal_sep='.', parent=None,
                 on_show=None):
        super().__init__(parent)
        self.compute = compute
        self.decimal_sep = decimal_sep
        self.on_show = on_show
        self.review = None
        self.setWindowTitle(_("Year in review"))
        self.resize(760, 640)
        layout = QVBoxLayout(self)

        top = QHBoxLayout()
        top.addWidget(QLabel(_("Year:"), self))
        self.year_box = QComboBox(self)
        for y in years:
            self.year_box.addItem(str(y), y)
        self.year_box.setCurrentIndex(max(self.year_box.findData(year), 0))
        top.addWidget(self.year_box)
        top.addStretch()
        layout.addLayout(top)

        self.view = QTextBrowser(self)
        layout.addWidget(self.view, 1)

        row = QHBoxLayout()
        self.show_btn = QPushButton(self)
        self.show_btn.clicked.connect(self._show)
        row.addWidget(self.show_btn)
        row.addStretch()
        save_btn = QPushButton(_("Save report…"))
        save_btn.clicked.connect(self._save)
        row.addWidget(save_btn)
        close_btn = QPushButton(_("Close"))
        close_btn.clicked.connect(self.reject)
        row.addWidget(close_btn)
        layout.addLayout(row)

        self.year_box.currentIndexChanged.connect(self._refresh)
        self._refresh()

    def _title(self):
        return _("Year in review {year}").format(year=self.review['year'])

    def _sections(self):
        return year_review_sections(self.review, _, self.decimal_sep)

    def _refresh(self, *_args):
        self.review = self.compute(self.year_box.currentData())
        self.view.setMarkdown(render_markdown(self._title(),
                                              self._sections()))
        count = len(self.review['book_ids'])
        self.show_btn.setText(
            _("Show {n} books in calibre").format(n=count))
        self.show_btn.setEnabled(bool(count) and self.on_show is not None)

    def _show(self):
        self.accept()
        self.on_show(self.review['book_ids'])

    def _save(self):
        path = choose_save_file(
            self, 'readingprogress-year-review', _('Save report'),
            filters=[(_('HTML page'), ['html']), (_('Markdown'), ['md'])],
            all_files=False,
            initial_filename='year-in-review-{}.html'.format(
                self.review['year']))
        if not path:
            return
        fmt = report_format(path)
        if fmt == HTML and not path.lower().endswith(('.html', '.htm')):
            path += '.html'
        render = render_html if fmt == HTML else render_markdown
        try:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(render(self._title(), self._sections()))
        except OSError as e:
            error_dialog(self, _('Export failed'),
                         _('Could not write {path}.').format(path=path),
                         det_msg=str(e), show=True)
