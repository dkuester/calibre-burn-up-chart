"""
Dialog "Forecast in hindsight": did the actual TBR stay inside the band?

Shows the hit rate of the forecast band (it is meant to hold the actual
TBR in 80 % of the cases), the rate and the mean error per horizon and the
single forecasts, newest first. The numbers come from
``forecast_review.py``: recorded forecasts and forecasts calculated
afterwards from the monthly snapshots.
"""

from calibre_plugins.readingprogress.chart_common import format_number
from calibre_plugins.readingprogress.forecast_review import (
    ABOVE,
    BAND_NARROW,
    BAND_WIDE,
    BELOW,
    HORIZONS,
    MIN_COMPARED,
    NARROW_BELOW,
    TARGET_SHARE,
    WIDE_ABOVE,
)
from calibre_plugins.readingprogress.localization import _
from qt.core import (
    QAbstractItemView,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    Qt,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

# Rows of single forecasts that are listed
MAX_ROWS = 60


def _percent(inside, total):
    return "-" if not total else "{} %".format(round(100 * inside / total))


def verdict_text(verdict):
    """Sentence under the key figures, or ``''``."""
    if verdict == BAND_NARROW:
        return _(
            "The band was too narrow: the actual TBR was inside it less "
            "often than {share} % of the time. Treat the band as "
            "optimistic.").format(share=round(100 * NARROW_BELOW))
    if verdict == BAND_WIDE:
        return _(
            "The band was very wide: the actual TBR was inside it more "
            "often than {share} % of the time.").format(
                share=round(100 * WIDE_ABOVE))
    return ""


def where_text(verdict):
    """Where the actual TBR was, compared with the band."""
    return {BELOW: _("below"), ABOVE: _("above")}.get(verdict, _("inside"))


class ForecastReviewDialog(QDialog):
    """Hit rate and single forecasts of the review."""

    def __init__(self, results, summary, verdict, decimal_sep='.',
                 parent=None):
        super().__init__(parent)
        self.setWindowTitle(_("Forecast in hindsight"))
        self.resize(760, 620)
        layout = QVBoxLayout(self)

        if not summary['total']:
            note = QLabel(_(
                "Not enough history yet to compare forecasts with what "
                "followed."), self)
            note.setWordWrap(True)
            layout.addWidget(note)
        else:
            layout.addWidget(self._figures(summary))
            layout.addWidget(self._by_horizon(summary, decimal_sep))
            text = verdict_text(verdict)
            if text:
                label = QLabel(text, self)
                label.setWordWrap(True)
                layout.addWidget(label)
            layout.addWidget(self._table(results[:MAX_ROWS]), 1)
            note = QLabel(_(
                "Forecasts from earlier months are calculated afterwards "
                "from the monthly counts with today's method (a look "
                "back). Since this version the plugin also records the "
                "forecast of each month, which then replaces the "
                "calculated one. {recorded} of {total} comparisons are "
                "from recorded forecasts. Only forecasts for 3, 6 and "
                "12 months ahead are compared; the band should hold the "
                "actual TBR {target} % of the time.").format(
                    recorded=summary['recorded'], total=summary['total'],
                    target=round(100 * TARGET_SHARE)), self)
            note.setWordWrap(True)
            layout.addWidget(note)

        row = QHBoxLayout()
        row.addStretch()
        close_btn = QPushButton(_("&Close"))
        close_btn.clicked.connect(self.accept)
        row.addWidget(close_btn)
        layout.addLayout(row)

    def _figures(self, summary):
        text = _("Hit rate: {rate} ({inside} of {total} forecasts)").format(
            rate=_percent(summary['inside'], summary['total']),
            inside=summary['inside'], total=summary['total'])
        if summary['total'] < MIN_COMPARED:
            text += "\n" + _(
                "Too few forecasts so far to judge the band "
                "(from {n} on).").format(n=MIN_COMPARED)
        label = QLabel(text, self)
        label.setWordWrap(True)
        return label

    def _by_horizon(self, summary, decimal_sep):
        parts = []
        for h in HORIZONS:
            inside, total = summary['by_horizon'][h]
            error = summary['error'][h]
            parts.append(_(
                "{h} months ahead: {rate}, mean error {error} books"
            ).format(h=h, rate=_percent(inside, total),
                     error="-" if error is None else
                     format_number(error, 1, decimal_sep)))
        return QLabel("\n".join(parts), self)

    def _table(self, results):
        headers = [_("Forecast from"), _("For"), _("Band"),
                   _("Actual TBR"), _("Compared with band"), _("Source")]
        table = QTableWidget(len(results), len(headers), self)
        table.setHorizontalHeaderLabels(headers)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        table.verticalHeader().setVisible(False)
        for r, item in enumerate(results):
            cells = [
                item['key'], item['target'].strftime("%Y-%m"),
                "{}–{}".format(round(item['low']), round(item['high'])),
                str(item['actual']), where_text(item['verdict']),
                _("recorded") if item['source'] == "recorded"
                else _("calculated")]
            for c, text in enumerate(cells):
                cell = QTableWidgetItem(text)
                if c in (2, 3):
                    cell.setTextAlignment(
                        Qt.AlignmentFlag.AlignRight
                        | Qt.AlignmentFlag.AlignVCenter)
                table.setItem(r, c, cell)
        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents)
        table.horizontalHeader().setStretchLastSection(True)
        return table
