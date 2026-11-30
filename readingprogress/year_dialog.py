"""
Dialog for the books read per year.

One bar per calendar year with the books read. The part of a bar whose
read date is only estimated (the book has no last-read date, so the date
added stands in, as in the burn-up chart) is drawn lighter. Clicking a
bar shows that year's books in calibre's book list.
"""

from datetime import date

from calibre_plugins.readingprogress.chart_common import (
    axis_ticks,
    compute_y_axis,
    is_dark_background,
)
from calibre_plugins.readingprogress.chart_dialog import (
    ALIGN_CENTER,
    ALIGN_RIGHT,
    ALIGN_VCENTER,
    LEFT_BUTTON,
    MARGIN_LEFT,
    MARGIN_RIGHT,
    PEN_DOT,
    PEN_NOPEN,
    RENDER_ANTIALIASING,
    RENDER_TEXT_ANTIALIASING,
    _cursor_pos,
    _global_pos,
    add_export_buttons,
    build_series_colors,
    chrome_for,
    show_paint_error,
)
from calibre_plugins.readingprogress.localization import _
from qt.core import (
    QColor,
    QDialog,
    QFont,
    QFontMetrics,
    QHBoxLayout,
    QLabel,
    QPainter,
    QPen,
    QPointF,
    QPushButton,
    QRectF,
    Qt,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

# Room for title and key-figures line above, labels and legend below
MARGIN_TOP = 95
MARGIN_BOTTOM = 80

# Bar width as a share of its slot
BAR_SHARE = 0.7

# Headroom above the highest bar for its count label
Y_HEADROOM = 1.1

# Alpha (0-255) of the part of a bar with an estimated read date
ESTIMATED_ALPHA = 90

CURSOR_HAND = Qt.CursorShape.PointingHandCursor
CURSOR_ARROW = Qt.CursorShape.ArrowCursor


def year_label(year, current_year):
    """X-axis label of a year; the current one is not over yet."""
    return '{}*'.format(year) if year == current_year else str(year)


def _faded(color, alpha):
    faded = QColor(color)
    faded.setAlpha(alpha)
    return faded


class YearChartWidget(QWidget):
    """Draws the books read per year as bars.

    ``years`` is the dict from ``reads_by_year()``, ``summary`` the dict
    from ``yearly_summary()``, ``outliers`` the dict from
    ``read_outliers_by_year()`` and ``today`` the date that decides which
    year is the current one; ``on_bar_clicked(book_ids)`` is called for a
    click on a bar.
    """

    def __init__(self, years, summary, outliers=None, decimal_sep='.',
                 parent=None, colors=None, on_bar_clicked=None, today=None,
                 loans=None):
        super().__init__(parent)
        self.loans = loans or {}
        self.years = years
        self.summary = summary
        self.outliers = outliers or {}
        self.decimal_sep = decimal_sep
        self.on_bar_clicked = on_bar_clicked
        self.today = today or date.today()
        # Every year from the first with a book to the current one
        first = min(years) if years else self.today.year
        self.labels = list(range(first, max(max(years, default=first),
                                            self.today.year) + 1))
        self.total = sum(self._count(y) for y in self.labels)
        self.chrome = chrome_for(self)
        bg = self.chrome['background']
        series = build_series_colors(
            is_dark_background((bg.red(), bg.green(), bg.blue())), colors)
        self.color_bar = series['read']
        self.color_hover = series['read'].lighter(125)
        self._hover = None
        self.setMinimumSize(700, 450)
        self.setMouseTracking(True)

    def _known(self, year):
        return len(self.years.get(year, {}).get('known', []))

    def _estimated(self, year):
        return len(self.years.get(year, {}).get('estimated', []))

    def _count(self, year):
        return self._known(year) + self._estimated(year)

    def _ids(self, year):
        entry = self.years.get(year, {})
        return entry.get('known', []) + entry.get('estimated', [])

    # ------------------------------------------------------------------
    # Geometry
    # ------------------------------------------------------------------
    def _plot_rect(self):
        return QRectF(
            MARGIN_LEFT,
            MARGIN_TOP,
            max(50, self.width() - MARGIN_LEFT - MARGIN_RIGHT),
            max(50, self.height() - MARGIN_TOP - MARGIN_BOTTOM),
        )

    def _y_axis(self):
        largest = max(self._count(y) for y in self.labels)
        return compute_y_axis(Y_HEADROOM * largest, integer=True)

    def _bar_x(self, plot, index):
        """``(left, width)`` of the bar in slot ``index``."""
        slot = plot.width() / len(self.labels)
        width = slot * BAR_SHARE
        return plot.left() + index * slot + (slot - width) / 2, width

    def _bar_at(self, pos):
        """Index of the bar slot under ``pos`` (a non-empty one), or None."""
        plot = self._plot_rect()
        if not plot.contains(pos) or not self.total:
            return None
        index = int((pos.x() - plot.left()) / (plot.width()
                                                / len(self.labels)))
        if 0 <= index < len(self.labels) and self._count(self.labels[index]):
            return index
        return None

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------
    def paintEvent(self, event):
        try:
            self._do_paint()
        except Exception as e:
            show_paint_error(self, e)

    def _do_paint(self):
        painter = QPainter(self)
        painter.setRenderHint(RENDER_ANTIALIASING, True)
        painter.setRenderHint(RENDER_TEXT_ANTIALIASING, True)
        painter.fillRect(self.rect(), self.chrome['background'])

        if not self.total:
            painter.setPen(self.chrome['text'])
            painter.drawText(self.rect(), ALIGN_CENTER, _("No data"))
            painter.end()
            return

        plot = self._plot_rect()
        y_step, y_max = self._y_axis()
        self._draw_header(painter, plot)
        self._draw_axes(painter, plot, y_step, y_max)
        self._draw_bars(painter, plot, y_max)
        self._draw_legend(painter, plot)
        painter.end()

    def _number(self, value):
        return '{:.0f}'.format(value).replace('.', self.decimal_sep)

    def _draw_header(self, painter, plot):
        font = QFont()
        font.setPointSize(14)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(self.chrome['text'])
        painter.drawText(QRectF(plot.left(), 15, plot.width(), 30),
                         ALIGN_CENTER, _("Books per year"))

        s = self.summary
        parts = []
        if s['average'] is not None:
            parts.append(_("Average of the last {years} full years: "
                           "{average}").format(
                years=s['average_years'], average=self._number(s['average'])))
        parts.append(_("best year: {year} ({count})").format(
            year=s['best_year'], count=s['best_count']))
        font = QFont()
        font.setPointSize(11)
        painter.setFont(font)
        painter.setPen(self.chrome['muted'])
        painter.drawText(QRectF(plot.left(), 50, plot.width(), 22),
                         ALIGN_CENTER, ' · '.join(parts))

    def _draw_axes(self, painter, plot, y_step, y_max):
        painter.setPen(QPen(self.chrome['axis'], 1))
        painter.drawLine(QPointF(plot.left(), plot.top()),
                         QPointF(plot.left(), plot.bottom()))
        painter.drawLine(QPointF(plot.left(), plot.bottom()),
                         QPointF(plot.right(), plot.bottom()))

        font = QFont()
        font.setPointSize(10)
        painter.setFont(font)
        fm = QFontMetrics(font)

        for value in axis_ticks(y_max, y_step)[1:]:
            y = plot.bottom() - plot.height() * value / y_max
            pen = QPen(self.chrome['grid'], 1)
            pen.setStyle(PEN_DOT)
            painter.setPen(pen)
            painter.drawLine(QPointF(plot.left(), y),
                             QPointF(plot.right(), y))
            painter.setPen(self.chrome['text'])
            text = str(int(value))
            width = fm.horizontalAdvance(text)
            painter.drawText(QRectF(plot.left() - 10 - width, y - 8,
                                    width, 16),
                             ALIGN_RIGHT | ALIGN_VCENTER, text)

        slot = plot.width() / len(self.labels)
        for index, year in enumerate(self.labels):
            painter.drawText(QRectF(plot.left() + index * slot,
                                    plot.bottom() + 6, slot, 18),
                             ALIGN_CENTER,
                             year_label(year, self.today.year))

        painter.save()
        painter.translate(20, plot.center().y())
        painter.rotate(-90)
        font = QFont()
        font.setPointSize(11)
        painter.setFont(font)
        painter.drawText(QRectF(-plot.height() / 2, -10, plot.height(), 20),
                         ALIGN_CENTER, _("Books read"))
        painter.restore()

    def _draw_bars(self, painter, plot, y_max):
        font = QFont()
        font.setPointSize(10)
        painter.setFont(font)
        for index, year in enumerate(self.labels):
            count = self._count(year)
            if not count:
                continue
            left, width = self._bar_x(plot, index)
            unit = plot.height() / y_max
            known = self._known(year) * unit
            estimated = self._estimated(year) * unit
            base = self.color_hover if index == self._hover \
                else self.color_bar
            painter.setPen(QPen(PEN_NOPEN))
            painter.setBrush(base)
            painter.drawRect(QRectF(left, plot.bottom() - known,
                                    width, known))
            painter.setBrush(_faded(base, ESTIMATED_ALPHA))
            painter.drawRect(QRectF(left, plot.bottom() - known - estimated,
                                    width, estimated))
            painter.setPen(self.chrome['text'])
            painter.drawText(QRectF(left - 10,
                                    plot.bottom() - known - estimated - 20,
                                    width + 20, 18),
                             ALIGN_CENTER, str(count))

    def _draw_legend(self, painter, plot):
        """Key to the two shades and to the asterisk, below the labels."""
        font = QFont()
        font.setPointSize(10)
        painter.setFont(font)
        fm = QFontMetrics(font)
        y = plot.bottom() + 40
        x = plot.left()
        entries = [
            (self.color_bar, _("Read date known")),
            (_faded(self.color_bar, ESTIMATED_ALPHA),
             _("Read date estimated (date added used)")),
            (None, _("* year to date")),
        ]
        for color, text in entries:
            if color is not None:
                painter.setPen(QPen(PEN_NOPEN))
                painter.setBrush(color)
                painter.drawRect(QRectF(x, y + 3, 12, 12))
                x += 18
            painter.setPen(self.chrome['text'])
            width = fm.horizontalAdvance(text)
            painter.drawText(QRectF(x, y, width + 4, 18),
                             ALIGN_VCENTER, text)
            x += width + 28

    # ------------------------------------------------------------------
    # Interaction: hover tooltip, click shows the books
    # ------------------------------------------------------------------
    def _tooltip_text(self, year):
        lines = [str(year) if year != self.today.year
                 else _("{year} (so far)").format(year=year),
                 _("{count} books read").format(count=self._count(year))]
        if self._estimated(year):
            lines.append(_("{count} of them with an estimated date").format(
                count=self._estimated(year)))
        if self.loans.get(year):
            lines.append(_("{count} of them borrowed").format(
                count=len(self.loans[year])))
        for month, count in self.outliers.get(year, []):
            lines.append(_("{count} of them in the outlier month "
                           "{month}").format(
                count=count, month='{:02d}/{}'.format(month, year)))
        lines.append(_("Click to show them in calibre"))
        return '\n'.join(lines)

    def mouseMoveEvent(self, event):
        index = self._bar_at(_cursor_pos(event))
        if index != self._hover:
            self._hover = index
            self.setCursor(CURSOR_HAND if index is not None
                           else CURSOR_ARROW)
            self.update()
        if index is None:
            QToolTip.hideText()
            return
        QToolTip.showText(_global_pos(event),
                          self._tooltip_text(self.labels[index]), self)

    def leaveEvent(self, event):
        if self._hover is not None:
            self._hover = None
            self.update()

    def mousePressEvent(self, event):
        if event.button() != LEFT_BUTTON:
            return
        index = self._bar_at(_cursor_pos(event))
        if index is not None and self.on_bar_clicked is not None:
            self.on_bar_clicked(self._ids(self.labels[index]))


class YearChartDialog(QDialog):
    """Dialog with the yearly chart, export buttons and Close.

    ``on_show(book_ids)`` displays books in calibre's book list; the
    dialog closes before it is called.
    """

    def __init__(self, years, summary, outliers=None, decimal_sep='.',
                 parent=None, colors=None, on_show=None, loans=None):
        super().__init__(parent)
        self.on_show = on_show
        self.setWindowTitle(_("Books per year"))
        self.resize(1200, 750)

        layout = QVBoxLayout(self)
        self.chart = YearChartWidget(years, summary, outliers, decimal_sep,
                                     self, colors=colors,
                                     on_bar_clicked=self._show,
                                     loans=loans)
        layout.addWidget(self.chart, 1)

        row = QHBoxLayout()
        row.addWidget(QLabel(_("Click a bar to show its books in calibre."),
                             self))
        row.addStretch()
        add_export_buttons(row, self.chart, 'books-per-year')
        btn = QPushButton(_("Close"))
        btn.clicked.connect(self.reject)
        row.addWidget(btn)
        layout.addLayout(row)

    def _show(self, book_ids):
        self.accept()
        if self.on_show is not None:
            self.on_show(book_ids)
