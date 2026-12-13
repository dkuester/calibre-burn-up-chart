"""
Dialog for the TBR by tag (genre).

One horizontal bar per tag with the most unread books: the unread books
and, lighter, the read ones. A tag whose share of unread books is above the
library's average is marked, so one can see which genres pile up. Clicking
a bar shows the unread books of that tag in calibre's book list.
"""

from calibre_plugins.readingprogress.chart_common import (
    axis_ticks,
    compute_y_axis,
    is_dark_background,
)
from calibre_plugins.readingprogress.chart_dialog import (
    ALIGN_CENTER,
    ALIGN_LEFT,
    ALIGN_RIGHT,
    ALIGN_VCENTER,
    LEFT_BUTTON,
    MARGIN_RIGHT,
    PEN_DOT,
    PEN_NOPEN,
    RENDER_ANTIALIASING,
    RENDER_TEXT_ANTIALIASING,
    KeyboardChart,
    _cursor_pos,
    _global_pos,
    add_export_buttons,
    add_table_button,
    build_series_colors,
    chrome_for,
    scaled_size,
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
    QPen,
    QPointF,
    QPushButton,
    QRectF,
    Qt,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

# Room for title and key-figures line above, axis and legend below
MARGIN_TOP = 95
MARGIN_BOTTOM = 85

# Tag names on the left: at most this wide (longer ones are elided)
LABEL_MAX_WIDTH = 280
LABEL_GAP = 10

# Room right of the longest bar for its figures
COUNT_WIDTH = 170

# Bar height as a share of its slot
BAR_SHARE = 0.7

# Alpha (0-255) of the part of a bar with the read books
READ_ALPHA = 110

CURSOR_HAND = Qt.CursorShape.PointingHandCursor
CURSOR_ARROW = Qt.CursorShape.ArrowCursor
ELIDE_RIGHT = Qt.TextElideMode.ElideRight

ABOVE = "▲"


def _percent(share, decimal_sep):
    return '{:.0f}'.format(100 * share).replace('.', decimal_sep)


def _faded(color, alpha):
    faded = QColor(color)
    faded.setAlpha(alpha)
    return faded


class TagChartWidget(KeyboardChart, QWidget):
    """Draws the tags with the most unread books as horizontal bars.

    ``data`` is the dict from ``tag_stats.tag_breakdown()``;
    ``on_bar_clicked(book_ids)`` is called for a click on a bar.
    """

    def __init__(self, data, decimal_sep='.', parent=None, colors=None,
                 on_bar_clicked=None):
        super().__init__(parent)
        self.data = data
        self.top = data['tags']
        self.decimal_sep = decimal_sep
        self.on_bar_clicked = on_bar_clicked
        self.chrome = chrome_for(self)
        bg = self.chrome['background']
        series = build_series_colors(
            is_dark_background((bg.red(), bg.green(), bg.blue())), colors)
        self.color_unread = series['backlog']
        self.color_hover = series['backlog'].lighter(125)
        self.color_read = _faded(series['read'], READ_ALPHA)
        self._hover = None
        self.setMinimumSize(*scaled_size(700, 450))
        self.setMouseTracking(True)
        self._kb_setup()
        self.setAccessibleName(_("TBR by tag chart"))
        self.setAccessibleDescription(
            _("Chart. Move through the bars with the arrow keys, press "
              "Enter to show the books. The values are also available "
              "as a table."))

    # ------------------------------------------------------------------
    # Geometry
    # ------------------------------------------------------------------
    def _label_font(self):
        font = QFont()
        font.setPointSize(10)
        return font

    def _label_width(self):
        fm = QFontMetrics(self._label_font())
        widest = max(fm.horizontalAdvance(e['tag']) for e in self.top)
        return min(widest, LABEL_MAX_WIDTH)

    def _plot_rect(self):
        left = 20 + self._label_width() + LABEL_GAP
        return QRectF(
            left,
            MARGIN_TOP,
            max(50, self._lw() - left - MARGIN_RIGHT - COUNT_WIDTH),
            max(50, self._lh() - MARGIN_TOP - MARGIN_BOTTOM),
        )

    def _x_axis(self):
        return compute_y_axis(max(e['total'] for e in self.top),
                              integer=True)

    def _slot(self, plot):
        return plot.height() / len(self.top)

    def _bar_y(self, plot, index):
        slot = self._slot(plot)
        height = slot * BAR_SHARE
        return plot.top() + index * slot + (slot - height) / 2, height

    def _bar_at(self, pos):
        """Index of the bar row under ``pos``, or None."""
        plot = self._plot_rect()
        if not self.top or not (plot.top() <= pos.y() < plot.bottom()):
            return None
        if not (20 <= pos.x() <= plot.right() + COUNT_WIDTH):
            return None
        index = int((pos.y() - plot.top()) / self._slot(plot))
        return index if 0 <= index < len(self.top) else None

    def _above(self, entry):
        return entry['share'] > self.data['average_share']

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------
    def paintEvent(self, event):
        try:
            self._do_paint()
            self._kb_paint()
        except Exception as e:
            show_paint_error(self, e)

    def _do_paint(self):
        painter = self._begin_painting()
        painter.setRenderHint(RENDER_ANTIALIASING, True)
        painter.setRenderHint(RENDER_TEXT_ANTIALIASING, True)
        painter.fillRect(self._lrect(), self.chrome['background'])

        if not self.top:
            painter.setPen(self.chrome['text'])
            painter.drawText(self._lrect(), ALIGN_CENTER, _("No data"))
            painter.end()
            return

        plot = self._plot_rect()
        x_step, x_max = self._x_axis()
        self._draw_header(painter)
        self._draw_axes(painter, plot, x_step, x_max)
        self._draw_bars(painter, plot, x_max)
        self._draw_legend(painter, plot)
        painter.end()

    def _draw_header(self, painter):
        width = self._lw() - 40
        font = QFont()
        font.setPointSize(14)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(self.chrome['text'])
        painter.drawText(QRectF(20, 15, width, 30), ALIGN_CENTER,
                         _("TBR by tag"))

        d = self.data
        text = _("{unread} of {books} books unread ({share} %) · {shown} "
                 "of {tags} tags shown · {untagged} books without tags"
                 ).format(
            unread=d['unread_books'], books=d['books'],
            share=_percent(d['average_share'], self.decimal_sep),
            shown=len(self.top), tags=d['tag_count'],
            untagged=d['untagged_books'])
        font = QFont()
        font.setPointSize(11)
        painter.setFont(font)
        painter.setPen(self.chrome['muted'])
        painter.drawText(QRectF(20, 50, width, 22), ALIGN_CENTER, text)

    def _draw_axes(self, painter, plot, x_step, x_max):
        painter.setPen(QPen(self.chrome['axis'], 1))
        painter.drawLine(QPointF(plot.left(), plot.top()),
                         QPointF(plot.left(), plot.bottom()))
        painter.drawLine(QPointF(plot.left(), plot.bottom()),
                         QPointF(plot.right(), plot.bottom()))

        font = QFont()
        font.setPointSize(10)
        painter.setFont(font)
        for value in axis_ticks(x_max, x_step):
            x = plot.left() + plot.width() * value / x_max
            if value:
                pen = QPen(self.chrome['grid'], 1)
                pen.setStyle(PEN_DOT)
                painter.setPen(pen)
                painter.drawLine(QPointF(x, plot.top()),
                                 QPointF(x, plot.bottom()))
            painter.setPen(self.chrome['text'])
            painter.drawText(QRectF(x - 30, plot.bottom() + 6, 60, 18),
                             ALIGN_CENTER, str(int(value)))

        font = QFont()
        font.setPointSize(11)
        painter.setFont(font)
        painter.drawText(QRectF(plot.left(), plot.bottom() + 28,
                                plot.width(), 20),
                         ALIGN_CENTER, _("Books"))

    def _draw_bars(self, painter, plot, x_max):
        font = self._label_font()
        painter.setFont(font)
        fm = QFontMetrics(font)
        label_width = self._label_width()
        slot = self._slot(plot)
        unit = plot.width() / x_max
        for index, entry in enumerate(self.top):
            y, height = self._bar_y(plot, index)
            unread_width = entry['unread'] * unit
            painter.setPen(QPen(PEN_NOPEN))
            painter.setBrush(self.color_hover if index == self._hover
                             else self.color_unread)
            painter.drawRect(QRectF(plot.left(), y, unread_width, height))
            painter.setBrush(self.color_read)
            painter.drawRect(QRectF(plot.left() + unread_width, y,
                                    entry['read'] * unit, height))

            painter.setPen(self.chrome['text'])
            row_top = plot.top() + index * slot
            name = fm.elidedText(entry['tag'], ELIDE_RIGHT, label_width)
            painter.drawText(QRectF(20, row_top, label_width, slot),
                             ALIGN_RIGHT | ALIGN_VCENTER, name)

            above = self._above(entry)
            bold = QFont(font)
            bold.setBold(above)
            painter.setFont(bold)
            text = '{unread} / {read} · {mark}{share} %'.format(
                unread=entry['unread'], read=entry['read'],
                mark=(ABOVE + ' ') if above else '',
                share=_percent(entry['share'], self.decimal_sep))
            painter.drawText(
                QRectF(plot.left() + entry['total'] * unit + 8, row_top,
                       COUNT_WIDTH, slot), ALIGN_LEFT | ALIGN_VCENTER, text)
            painter.setFont(font)

    def _draw_legend(self, painter, plot):
        """Key to the two shades and to the marker, below the axis."""
        font = QFont()
        font.setPointSize(10)
        painter.setFont(font)
        fm = QFontMetrics(font)
        y = plot.bottom() + 58
        x = plot.left()
        average = _percent(self.data['average_share'], self.decimal_sep)
        entries = [
            (self.color_unread, _("Unread")),
            (self.color_read, _("Read")),
            (None, _("{mark} larger unread share than the library's "
                     "{average} %").format(mark=ABOVE, average=average)),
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
        QToolTip.showText(_global_pos(event), self._bar_text(index), self)

    def _bar_text(self, index):
        entry = self.top[index]
        return _("{tag}\n{unread} unread · {read} read · {share} % unread\n"
                 "Click or press Enter to show the unread books in calibre").format(
            tag=entry['tag'], unread=entry['unread'], read=entry['read'],
            share=_percent(entry['share'], self.decimal_sep))

    # --- keyboard and table ---------------------------------------------
    def _kb_count(self):
        return len(self.top)

    def _kb_text(self, index):
        return self._bar_text(index)

    def _kb_marker(self, index):
        plot = self._plot_rect()
        slot = self._slot(plot)
        return QRectF(20, plot.top() + index * slot,
                      plot.right() + COUNT_WIDTH - 20, slot)

    def _kb_select(self, index):
        self._hover = index

    def _kb_activate(self, index):
        if self.on_bar_clicked is not None:
            self.on_bar_clicked(self.top[index]['book_ids'])

    def table_headers(self):
        return [_("Tag"), _("Unread"), _("Read"), _("Unread share (%)"),
                _("Above average")]

    def table_rows(self):
        return [[e['tag'], e['unread'], e['read'],
                 round(100 * e['share']),
                 _("Yes") if self._above(e) else _("No")]
                for e in self.top]

    def leaveEvent(self, event):
        if self._hover is not None:
            self._hover = None
            self.update()

    def mousePressEvent(self, event):
        if event.button() != LEFT_BUTTON:
            return
        index = self._bar_at(_cursor_pos(event))
        if index is not None and self.on_bar_clicked is not None:
            self.on_bar_clicked(self.top[index]['book_ids'])


class TagChartDialog(QDialog):
    """Dialog with the TBR-by-tag chart, export buttons and Close.

    ``on_show(book_ids)`` displays books in calibre's book list; the
    dialog closes before it is called.
    """

    def __init__(self, data, decimal_sep='.', parent=None, colors=None,
                 on_show=None):
        super().__init__(parent)
        self.on_show = on_show
        self.setWindowTitle(_("TBR by tag"))
        self.resize(*scaled_size(1200, 750))

        layout = QVBoxLayout(self)
        self.chart = TagChartWidget(data, decimal_sep, self, colors=colors,
                                    on_bar_clicked=self._show)
        layout.addWidget(self.chart, 1)

        row = QHBoxLayout()
        hint = QLabel(
            _("Click a bar, or move with the arrow keys and press Enter, "
              "to show the unread books of that tag in calibre. A book has "
              "several tags, so the bars do not add up to the number of "
              "books."), self)
        hint.setWordWrap(True)
        row.addWidget(hint, 1)
        row.addStretch()
        add_table_button(row, self.chart)
        add_export_buttons(row, self.chart, 'tbr-by-tag')
        btn = QPushButton(_("&Close"))
        btn.clicked.connect(self.reject)
        row.addWidget(btn)
        layout.addLayout(row)

    def _show(self, book_ids):
        self.accept()
        if self.on_show is not None:
            self.on_show(book_ids)
