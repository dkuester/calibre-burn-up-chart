"""
Chart dialog for the ReadingProgress plugin.

Draws the burn-up chart directly with QPainter in a QWidget.
No external dependencies besides Qt (bundled with Calibre).
"""

import traceback
from datetime import date

from calibre.gui2 import choose_save_file, error_dialog
from calibre_plugins.readingprogress.chart_common import (
    MARKER_BACKLOG,
    MARKER_READ,
    MARKER_TOTAL,
    TIME_RANGES,
    View,
    axis_ticks,
    chrome_colors,
    compute_y_axis,
    ensure_png_suffix,
    export_filename,
    fit_x_range,
    font_scale,
    format_number,
    is_dark_background,
    legend_on_left,
    marker_indexes,
    nice_step,
    pan_view,
    tick_decimals,
    valid_series_colors,
    visible_y_max,
    year_tick_step,
    zoom_view,
)
from calibre_plugins.readingprogress.chart_keys import (
    ACTIVATE,
    FIRST,
    MOVES,
    PAN_LEFT,
    PAN_RIGHT,
    RESET,
    ZOOM_IN,
    ZOOM_OUT,
    key_command,
    move_index,
)
from calibre_plugins.readingprogress.chart_logic import (
    PlotScale,
    column_widths,
    nearest_by_x,
    pace_table_data,
    table_width,
)
from calibre_plugins.readingprogress.export_reading_status import (
    compute_rates,
    forecast_band,
    forecast_line_end,
    robust_rates,
)
from calibre_plugins.readingprogress.localization import _
from calibre_plugins.readingprogress.report import (
    forecast_label,
    forecast_text,
    pace_help,
    percent,
)
from qt.core import (
    QAbstractItemView,
    QApplication,
    QColor,
    QComboBox,
    QDialog,
    QFont,
    QFontDatabase,
    QFontMetrics,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPainter,
    QPalette,
    QPen,
    QPoint,
    QPointF,
    QPolygonF,
    QPushButton,
    QRectF,
    Qt,
    QTableWidget,
    QTableWidgetItem,
    QTimer,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

# Error log for paintEvent (for debugging)
LOG_ERROR = '/tmp/readingprogress_paint_error.log'


# Qt enums (calibre 8+ ships Qt 6, which only has the scoped names)
ALIGN_CENTER  = Qt.AlignmentFlag.AlignCenter
ALIGN_LEFT    = Qt.AlignmentFlag.AlignLeft
ALIGN_RIGHT   = Qt.AlignmentFlag.AlignRight
ALIGN_VCENTER = Qt.AlignmentFlag.AlignVCenter

PEN_SOLID   = Qt.PenStyle.SolidLine
PEN_DASH    = Qt.PenStyle.DashLine
PEN_DOT     = Qt.PenStyle.DotLine
PEN_DASHDOT = Qt.PenStyle.DashDotLine
PEN_NOPEN   = Qt.PenStyle.NoPen

CAP_ROUND  = Qt.PenCapStyle.RoundCap
JOIN_ROUND = Qt.PenJoinStyle.RoundJoin

LEFT_BUTTON = Qt.MouseButton.LeftButton

FOCUS_POLICY = Qt.FocusPolicy.StrongFocus
FOCUS_BY_KEY = (Qt.FocusReason.TabFocusReason,
                Qt.FocusReason.BacktabFocusReason)
SHIFT = Qt.KeyboardModifier.ShiftModifier

# Qt key -> the key names of ``chart_keys``
KEY_NAMES = {
    Qt.Key.Key_Left: 'Left', Qt.Key.Key_Right: 'Right',
    Qt.Key.Key_Up: 'Up', Qt.Key.Key_Down: 'Down',
    Qt.Key.Key_Home: 'Home', Qt.Key.Key_End: 'End',
    Qt.Key.Key_PageUp: 'PageUp', Qt.Key.Key_PageDown: 'PageDown',
    Qt.Key.Key_Return: 'Return', Qt.Key.Key_Enter: 'Enter',
    Qt.Key.Key_Space: 'Space',
    Qt.Key.Key_Plus: '+', Qt.Key.Key_Equal: '=',
    Qt.Key.Key_Minus: '-', Qt.Key.Key_0: '0',
}

RENDER_ANTIALIASING      = QPainter.RenderHint.Antialiasing
RENDER_TEXT_ANTIALIASING = QPainter.RenderHint.TextAntialiasing


# Plot area margins (in pixels)
MARGIN_LEFT    = 85
MARGIN_RIGHT   = 30
MARGIN_TOP     = 60
MARGIN_BOTTOM  = 60

# Required-pace lines below the burn-up title
PACE_LINE_TOP    = 46
PACE_LINE_HEIGHT = 20
# Horizontal gap between the pace table's columns
TABLE_GAP        = 18

# Opacity (0–255) of the forecast's uncertainty band
BAND_ALPHA = 50

# Interaction parameters
ZOOM_IN_FACTOR  = 1.25
ZOOM_OUT_FACTOR = 0.8
TOOLTIP_RADIUS  = 14.0


class KeyboardChart:
    """Mixin for chart widgets: keyboard cursor through the chart's items.

    The key rules are in ``chart_keys``. A chart provides ``_kb_count``,
    ``_kb_text(i)`` (what the tooltip shows) and ``_kb_marker(i)`` (the
    item's rectangle), and may override ``_kb_valid``, ``_kb_select``,
    ``_kb_activate`` and ``_kb_view_command`` (zoom/pan). Call
    ``_kb_setup()`` in ``__init__`` and ``_kb_paint()`` after drawing.
    """

    # --- drawing at the user's text size -----------------------------------
    # The charts are drawn in their own coordinates (fonts in points,
    # margins in pixels) on a canvas zoomed by ``ui_scale()``; with a
    # larger application font everything grows together.
    def _ui_scale(self):
        return ui_scale()

    def _lw(self):
        """Width in the chart's coordinates."""
        return self.width() / self._ui_scale()

    def _lh(self):
        """Height in the chart's coordinates."""
        return self.height() / self._ui_scale()

    def _lrect(self):
        return QRectF(0, 0, self._lw(), self._lh())

    def _begin_painting(self):
        """A painter on this widget with the zoom applied."""
        painter = QPainter(self)
        scale = self._ui_scale()
        painter.scale(scale, scale)
        return painter

    def _kb_setup(self):
        self.setFocusPolicy(FOCUS_POLICY)
        self._kb_index = None
        self._kb_ring = False      # show the focus ring (not after a click)

    # --- hooks -------------------------------------------------------
    def _kb_count(self):
        raise NotImplementedError

    def _kb_valid(self, index):
        return True

    def _kb_text(self, index):
        raise NotImplementedError

    def _kb_marker(self, index):
        raise NotImplementedError

    def _kb_select(self, index):
        """The cursor moved to ``index`` (None = it left the chart)."""

    def _kb_activate(self, index):
        """Enter/Space on ``index`` (what a click does)."""

    def _kb_view_command(self, command):
        """Zoom/pan/reset; True if the chart handled ``command``."""
        return False

    # --- behaviour -----------------------------------------------------
    def _kb_goto(self, index):
        self._kb_index = index
        self._kb_select(index)
        text = self._kb_text(index)
        self.setAccessibleDescription(text)
        anchor = (self._kb_marker(index).center() * self._ui_scale()).toPoint()
        QToolTip.showText(self.mapToGlobal(anchor), text, self)
        self.update()

    def _kb_handle(self, event):
        name = KEY_NAMES.get(event.key())
        command = key_command(name, bool(event.modifiers() & SHIFT))
        if command is None:
            return False
        self._kb_ring = True
        if command in MOVES:
            index = move_index(self._kb_index, self._kb_count(), command,
                               self._kb_valid)
            if index is None:
                return False
            self._kb_goto(index)
            return True
        if command == ACTIVATE:
            # Also without a selection: Enter must not reach the dialog,
            # where it would press its default button.
            if self._kb_index is not None:
                self._kb_activate(self._kb_index)
            return True
        handled = self._kb_view_command(command)
        if handled:
            self._kb_revalidate()
        self.update()
        return handled

    def _kb_reset(self):
        """Forget the cursor (the items changed, e.g. a new time range)."""
        self._kb_index = None
        self._kb_select(None)
        QToolTip.hideText()

    def _kb_revalidate(self):
        """After zoom/pan: keep the cursor on a visible item (the nearest
        one), or drop it if none is left."""
        index = self._kb_index
        if index is None:
            return
        count = self._kb_count()
        valid = [i for i in range(count) if self._kb_valid(i)]
        if not valid:
            self._kb_reset()
            return
        nearest = min(valid, key=lambda i: abs(i - index))
        self._kb_goto(nearest)

    def keyPressEvent(self, event):
        if self._kb_handle(event):
            event.accept()
        else:
            super().keyPressEvent(event)

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self._kb_ring = event.reason() in FOCUS_BY_KEY
        if self._kb_ring and self._kb_count():
            index = move_index(None, self._kb_count(), FIRST, self._kb_valid)
            if index is not None:
                self._kb_goto(index)
        self.update()

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        QToolTip.hideText()
        self._kb_index = None
        self._kb_select(None)
        self.update()

    def _kb_paint(self):
        """Focus ring around the chart and a frame on the current item."""
        if not (self._kb_ring and self.hasFocus()):
            return
        painter = self._begin_painting()
        pen = QPen(self.palette().color(QPalette.ColorRole.Highlight), 3)
        painter.setPen(pen)
        painter.drawRect(self._lrect().adjusted(1.5, 1.5, -1.5, -1.5))
        if self._kb_index is not None:
            painter.setPen(QPen(self.chrome['text'], 2, PEN_DASH))
            painter.drawRect(self._kb_marker(self._kb_index)
                             .adjusted(-2, -2, 2, 2))
        painter.end()


class _TableCell(QTableWidgetItem):
    """Table cell that sorts by ``key`` instead of its display text."""

    def __init__(self, text, key):
        super().__init__(text)
        self.key = key

    def __lt__(self, other):
        return self.key < getattr(other, 'key', self.key)


class ChartTableDialog(QDialog):
    """The data of a chart as a table (an alternative to the drawing, for
    keyboard and screen reader users).

    ``rows`` is a list of rows; a cell is a text or a ``(text, sort key)``
    pair.
    """

    def __init__(self, title, headers, rows, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(760, 520)
        layout = QVBoxLayout(self)
        self.table = QTableWidget(len(rows), len(headers), self)
        self.table.setHorizontalHeaderLabels(headers)
        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.verticalHeader().setVisible(False)
        self.table.setAccessibleName(title)
        for r, cells in enumerate(rows):
            for c, cell in enumerate(cells):
                text, key = cell if isinstance(cell, tuple) else (cell, cell)
                self.table.setItem(r, c, _TableCell(str(text), key))
        self.table.resizeColumnsToContents()
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setSortingEnabled(True)
        layout.addWidget(self.table, 1)
        row = QHBoxLayout()
        row.addStretch()
        btn = QPushButton(_("&Close"))
        btn.clicked.connect(self.reject)
        row.addWidget(btn)
        layout.addLayout(row)


def add_table_button(row, widget):
    """Adds 'Data as table' to ``row``; ``widget`` provides
    ``table_headers()`` and ``table_rows()``."""
    btn = QPushButton(_("&Data as table"))

    def show():
        ChartTableDialog(widget.accessibleName(), widget.table_headers(),
                         widget.table_rows(), widget.window()).exec()

    btn.clicked.connect(show)
    row.addWidget(btn)


def ui_scale():
    """Zoom of the chart drawing: the application font relative to the
    system's default font (see ``font_scale``)."""
    system = QFontDatabase.systemFont(QFontDatabase.SystemFont.GeneralFont)
    return font_scale(QApplication.font().pointSizeF(),
                      system.pointSizeF())


def scaled_size(width, height):
    """A window size in the chart's coordinates as pixels, grown with the
    text size (``ui_scale``) but not beyond the screen."""
    scale = ui_scale()
    size = (round(width * scale), round(height * scale))
    screen = QApplication.primaryScreen()
    if screen is not None:
        available = screen.availableGeometry()
        size = (min(size[0], int(available.width() * 0.95)),
                min(size[1], int(available.height() * 0.95)))
    return size


def _cursor_pos(event):
    """Cursor position of a mouse/wheel event as QPointF, in the chart's
    own (zoomed, see ``ui_scale``) coordinates."""
    return event.position() / ui_scale()


def _global_pos(event):
    """Global cursor position of a mouse event as QPoint."""
    return event.globalPosition().toPoint()


def chrome_for(widget):
    """Chrome QColor dict for ``widget``'s current palette (light/dark)."""
    bg = widget.palette().color(QPalette.ColorRole.Window)
    pal = chrome_colors((bg.red(), bg.green(), bg.blue()))
    return {
        'background': bg,
        'axis': QColor(pal['axis']),
        'grid': QColor(pal['grid']),
        'text': QColor(pal['text']),
        'border': QColor(pal['border']),
        'muted': QColor(pal['muted']),
        'error': QColor(pal['error']),
        'box_bg': pal['box_bg'],
    }


def show_paint_error(widget, error):
    """Logs the error to LOG_ERROR and draws a fallback message.

    Shared by all chart widgets so a drawing failure never crashes Calibre.
    """
    trace_text = traceback.format_exc()
    try:
        with open(LOG_ERROR, 'w', encoding='utf-8') as f:
            f.write(trace_text)
    except Exception:
        pass
    try:
        painter = QPainter(widget)
        chrome = chrome_for(widget)
        painter.fillRect(widget.rect(), chrome['background'])
        painter.setPen(QPen(chrome['error'], 1))
        message = _("Error drawing:\n{type}: {error}\n\nDetails: {log}").format(
            type=type(error).__name__, error=error, log=LOG_ERROR)
        painter.drawText(widget.rect(), ALIGN_CENTER, message)
        painter.end()
    except Exception:
        pass


def with_alpha(color, alpha):
    faded = QColor(color)
    faded.setAlpha(alpha)
    return faded


def build_series_colors(dark, overrides):
    """QColor per series key: user overrides, else the theme default."""
    return {key: QColor(hex_val) for key, hex_val in valid_series_colors(
        dark, overrides, lambda text: QColor(text).isValid()).items()}


def save_chart_png(widget, kind):
    """Asks for a file name and saves ``widget`` as currently shown."""
    path = choose_save_file(
        widget, 'readingprogress-export-png', _("Save chart as PNG"),
        filters=[(_("PNG images"), ['png'])], all_files=False,
        initial_filename=export_filename(kind))
    if not path:
        return
    path = ensure_png_suffix(path)
    if not widget.grab().save(path, 'PNG'):
        error_dialog(widget, _("Export failed"),
                     _("Could not write {path}.").format(path=path),
                     show=True)


COPIED_MS = 2000


def copy_chart_to_clipboard(widget, button):
    """Copies ``widget`` as currently shown to the clipboard as an image.

    The confirmation is also the button's text for a moment, not only a
    tooltip, so a screen reader that stays on the button reads it
    (WCAG 4.1.3).
    """
    QApplication.clipboard().setPixmap(widget.grab())
    QToolTip.showText(button.mapToGlobal(QPoint(0, button.height())),
                      _("Chart copied to clipboard"), button)
    label = button.text()
    button.setText(_("Copied"))
    QTimer.singleShot(COPIED_MS, lambda: button.setText(label))


def add_hint(layout, text):
    """A line of help text (how to use the chart) above the buttons."""
    hint = QLabel(text)
    hint.setWordWrap(True)
    layout.addWidget(hint)


def add_export_buttons(row, widget, kind):
    """Adds 'Save as PNG…' and 'Copy to clipboard' buttons to ``row``.

    ``kind`` names the chart in the suggested file name.
    """
    save_btn = QPushButton(_("Save as &PNG…"))
    save_btn.clicked.connect(lambda: save_chart_png(widget, kind))
    row.addWidget(save_btn)

    copy_btn = QPushButton(_("Copy to c&lipboard"))
    copy_btn.clicked.connect(
        lambda: copy_chart_to_clipboard(widget, copy_btn))
    row.addWidget(copy_btn)


def add_time_range_box(parent, row, chart, time_range, on_changed):
    """Adds the 'Time range' selector to ``row``.

    Switching calls ``chart.set_time_range(key)`` and ``on_changed(key)``
    (which persists the choice; may be ``None``).
    """
    labels = {
        'all': _("All time"),
        '5y': _("Last 5 years"),
        '2y': _("Last 2 years"),
    }
    box = QComboBox(parent)
    for key, _years in TIME_RANGES:
        box.addItem(labels[key], key)
    index = box.findData(time_range)
    box.setCurrentIndex(index if index >= 0 else 0)

    def changed(index):
        key = box.itemData(index)
        chart.set_time_range(key)
        if on_changed is not None:
            on_changed(key)

    box.currentIndexChanged.connect(changed)
    label = QLabel(_("Time &range:"), parent)
    label.setBuddy(box)
    row.addWidget(label)
    row.addWidget(box)


class AxesRenderer:
    """Draws axes, grid, tick labels and axis titles."""

    def draw(self, painter, scale, x_max, y_max, y_step, chrome,
             y_title=None, x_title=None, decimal_sep='.'):
        """``y_title``/``x_title`` default to "Number of books"/"Year".
        Tick labels get as many decimals as ``y_step`` needs."""
        plot = scale.plot
        painter.setPen(QPen(chrome['axis'], 1))
        painter.drawLine(QPointF(plot.left(),  plot.top()),
                         QPointF(plot.left(),  plot.bottom()))
        painter.drawLine(QPointF(plot.left(),  plot.bottom()),
                         QPointF(plot.right(), plot.bottom()))

        font = QFont()
        font.setPointSize(10)
        painter.setFont(font)
        fm = QFontMetrics(font)

        # Y axis
        decimals = tick_decimals(y_step)
        for y_value in axis_ticks(y_max, y_step):
            y_pix = scale.value_to_y(y_value)
            pen = QPen(chrome['grid'], 1)
            pen.setStyle(PEN_DOT)
            painter.setPen(pen)
            painter.drawLine(QPointF(plot.left(),  y_pix),
                             QPointF(plot.right(), y_pix))
            painter.setPen(chrome['text'])
            text = format_number(y_value, decimals, decimal_sep)
            width = fm.horizontalAdvance(text)
            painter.drawText(
                QRectF(plot.left() - 10 - width, y_pix - 8, width, 16),
                ALIGN_RIGHT | ALIGN_VCENTER, text,
            )

        # X axis: year markers
        year_span = (x_max - scale.x_min).days / 365.25
        step = year_tick_step(year_span)

        for year in range(scale.x_min.year + 1, x_max.year + 1):
            if year % step != 0:
                continue
            x_pix = scale.date_to_x(date(year, 1, 1))
            if x_pix < plot.left() or x_pix > plot.right():
                continue
            painter.setPen(QPen(chrome['axis'], 1))
            painter.drawLine(QPointF(x_pix, plot.bottom()),
                             QPointF(x_pix, plot.bottom() + 5))
            painter.setPen(chrome['text'])
            text = str(year)
            width = fm.horizontalAdvance(text)
            painter.drawText(
                QRectF(x_pix - width / 2, plot.bottom() + 8, width, 18),
                ALIGN_CENTER, text,
            )

        # Axis titles
        title_font = QFont()
        title_font.setPointSize(11)
        painter.setFont(title_font)
        painter.setPen(chrome['text'])
        painter.drawText(
            QRectF(plot.left(), plot.bottom() + 28, plot.width(), 20),
            ALIGN_CENTER, x_title or _("Year"),
        )

        painter.save()
        painter.translate(20, plot.center().y())
        painter.rotate(-90)
        painter.drawText(
            QRectF(-plot.height() / 2, -10, plot.height(), 20),
            ALIGN_CENTER, y_title or _("Number of books"),
        )
        painter.restore()


def draw_marker(painter, center, shape, color, fill=None, size=5.5):
    """A small mark of ``shape`` ('circle', 'square', 'diamond') at
    ``center``, filled with ``fill`` and outlined in ``color``."""
    painter.save()
    painter.setPen(QPen(color, 2))
    painter.setBrush(fill if fill is not None else color)
    if shape == 'circle':
        painter.drawEllipse(center, size, size)
    elif shape == 'square':
        painter.drawRect(QRectF(center.x() - size, center.y() - size,
                                2 * size, 2 * size))
    else:
        painter.drawPolygon(QPolygonF([
            QPointF(center.x(), center.y() - size * 1.35),
            QPointF(center.x() + size * 1.35, center.y()),
            QPointF(center.x(), center.y() + size * 1.35),
            QPointF(center.x() - size * 1.35, center.y())]))
    painter.restore()


class SeriesRenderer:
    """Draws data series and target/reference lines."""

    def draw_series(self, painter, scale, rows, index, color, width,
                    marker=None, marker_fill=None):
        """A line through the monthly values; with ``marker`` (a shape
        name) also a few marks on it, so the series differs by more than
        its color. ``marker_fill`` is the chart background."""
        pen = QPen(color, width)
        pen.setCapStyle(CAP_ROUND)
        pen.setJoinStyle(JOIN_ROUND)
        painter.setPen(pen)

        points = []
        for row in rows:
            x = scale.date_to_x(row[0])
            y = scale.value_to_y(row[index])
            points.append(QPointF(x, y))

        for i in range(len(points) - 1):
            painter.drawLine(points[i], points[i + 1])

        if marker is not None:
            plot = scale.plot
            for i in marker_indexes([p.x() for p in points], plot.left(),
                                    plot.right()):
                draw_marker(painter, points[i], marker, color, marker_fill)

    def draw_reference_line(self, painter, scale, start, end, color, style,
                            width):
        pen = QPen(color, width)
        pen.setStyle(style)
        pen.setCapStyle(CAP_ROUND)
        painter.setPen(pen)

        x1 = scale.date_to_x(start[0])
        y1 = scale.value_to_y(start[1])
        x2 = scale.date_to_x(end[0])
        y2 = scale.value_to_y(end[1])

        painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))


class AnnotationRenderer:
    """Draws the title and the 'Today' annotation."""

    def draw_title(self, painter, plot, rows, target_date, reduction_factor,
                   date_format, chrome, years=None):
        """``years`` = length of a limited time range; such a view ends
        today, so the title names the range instead of the goal."""
        font = QFont()
        font.setPointSize(14)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(chrome['text'])

        if years is not None:
            title = _("Reading progress over the last {years} years").format(
                years=years)
        else:
            current_backlog = rows[-1][3]
            target_soft_i = round(current_backlog * reduction_factor)
            date_str = target_date.strftime(date_format)
            title = _("Reading progress for TBR = {tbr} on {date}").format(
                tbr=target_soft_i, date=date_str)
        painter.drawText(
            QRectF(plot.left(), 15, plot.width(), 30),
            ALIGN_CENTER, title,
        )

    def draw_table(self, painter, plot, columns, rows, chrome):
        """Compact pace table under the title: a header row of column
        labels and one row per goal (label left-aligned, numbers
        right-aligned). Shrinks down to 9 pt to fit the plot width."""
        if not columns or not rows:
            return
        font = QFont()
        fm = QFontMetrics(font)
        for size in range(11, 8, -1):
            font.setPointSize(size)
            fm = QFontMetrics(font)
            if table_width(fm.horizontalAdvance, columns, rows,
                           TABLE_GAP) <= plot.width():
                break
        label_w = max(fm.horizontalAdvance(r[0]) for r in rows)
        col_w = column_widths(fm.horizontalAdvance, columns, rows)
        total = label_w + TABLE_GAP + sum(col_w) + TABLE_GAP * (len(columns) - 1)
        x0 = plot.left() + max(0.0, (plot.width() - total) / 2)
        painter.setFont(font)

        y = PACE_LINE_TOP
        painter.setPen(chrome['muted'])
        x = x0 + label_w + TABLE_GAP
        for j, title in enumerate(columns):
            painter.drawText(QRectF(x, y, col_w[j], PACE_LINE_HEIGHT),
                             ALIGN_RIGHT | ALIGN_VCENTER, title)
            x += col_w[j] + TABLE_GAP
        y += PACE_LINE_HEIGHT

        painter.setPen(chrome['text'])
        for label, cells in rows:
            painter.drawText(QRectF(x0, y, label_w, PACE_LINE_HEIGHT),
                             ALIGN_LEFT | ALIGN_VCENTER, label)
            x = x0 + label_w + TABLE_GAP
            for j, cell in enumerate(cells):
                painter.drawText(QRectF(x, y, col_w[j], PACE_LINE_HEIGHT),
                                 ALIGN_RIGHT | ALIGN_VCENTER, cell)
                x += col_w[j] + TABLE_GAP
            y += PACE_LINE_HEIGHT

    def draw_today(self, painter, scale, today, current_backlog, total,
                   backlog_color, chrome):
        x = scale.date_to_x(today)
        y = scale.value_to_y(current_backlog)

        painter.setPen(QPen(backlog_color, 1))
        painter.setBrush(backlog_color)
        painter.drawEllipse(QPointF(x, y), 5, 5)

        text = _("Today: {count} unread ({share})").format(
            count=current_backlog, share=percent(current_backlog, total))
        font = QFont()
        font.setPointSize(10)
        painter.setFont(font)
        fm = QFontMetrics(font)
        tw = fm.horizontalAdvance(text) + 16
        th = fm.height() + 10

        plot = scale.plot
        if x + tw + 20 < plot.right():
            bx = x + 15
        else:
            bx = x - tw - 15
        by = y - th - 15
        if by < plot.top() + 5:
            by = y + 15

        box = QRectF(bx, by, tw, th)
        painter.setBrush(QColor(*chrome['box_bg'], 235))
        painter.setPen(QPen(chrome['border'], 1))
        painter.drawRoundedRect(box, 5, 5)

        painter.setPen(chrome['text'])
        painter.drawText(box, ALIGN_CENTER, text)

        painter.setPen(QPen(chrome['axis'], 1))
        start = QPointF(box.left() + 5 if bx > x else box.right() - 5,
                        box.center().y())
        painter.drawLine(start, QPointF(x, y))

    def draw_forecast_note(self, painter, scale, text, x_end, y_end,
                           chrome, beside=False):
        """Small label above the point ``(x_end, y_end)``, or below and
        right of it if ``beside`` (next to today's point, whose own label
        sits above it)."""
        plot = scale.plot
        font = QFont()
        font.setPointSize(10)
        painter.setFont(font)
        fm = QFontMetrics(font)
        tw = fm.horizontalAdvance(text) + 16
        th = fm.height() + 10

        bx = x_end - tw / 2
        by = y_end - th - 15
        if beside:
            bx = x_end + 15
            by = y_end + 15
        if by + th > plot.bottom() - 4:
            by = plot.bottom() - th - 4
        if bx < plot.left():
            bx = plot.left() + 4
        if bx + tw > plot.right():
            bx = plot.right() - tw - 4
        if by < plot.top() + 4:
            by = y_end + 15

        box = QRectF(bx, by, tw, th)
        painter.setBrush(QColor(*chrome['box_bg'], 235))
        painter.setPen(QPen(chrome['border'], 1))
        painter.drawRoundedRect(box, 5, 5)
        painter.setPen(chrome['text'])
        painter.drawText(box, ALIGN_CENTER, text)


class LegendRenderer:
    """Draws the legend."""

    def draw(self, painter, plot, target_date, date_format, target_soft,
             forecast_name=None, colors=None, chrome=None,
             show_reference=True, avoid=None, forecast_hint=None):
        """``forecast_name`` labels the forecast line and its band
        (``None``: no forecast); ``forecast_hint`` adds a line of text
        without a mark below them (``None``: none). ``show_reference=False`` lists only the
        data series, for a view that ends today and so shows no
        goal/forecast lines. ``avoid``: drawn lines as pixel polylines
        (see :meth:`draw_entries`)."""
        date_str = target_date.strftime(date_format)
        year_str = target_date.strftime('%Y')
        target_soft_i = round(target_soft)

        entries = [
            (_("Total library"), colors['total'], PEN_SOLID, MARKER_TOTAL),
            (_("Read (cumulative)"), colors['read'], PEN_SOLID, MARKER_READ),
            (_("Backlog (TBR)"), colors['backlog'], PEN_SOLID,
             MARKER_BACKLOG),
        ]
        reference_entries = [
            (_("Goal: TBR = 0 on {date}").format(date=date_str),
             colors['goal'], PEN_DASH),
            (_("Constant library (buy rate = read rate)"),
             colors['stable'], PEN_DOT),
            (_("Gentle reduction to TBR = {tbr} by {year}").format(
                tbr=target_soft_i, year=year_str),
             colors['soft'], PEN_DASHDOT),
        ]
        if forecast_name:
            reference_entries += [
                (forecast_name, colors['forecast'], PEN_DASH),
                (_("Uncertainty (80 % of cases)"),
                 with_alpha(colors['forecast'], BAND_ALPHA * 2), None),
            ]
            if forecast_hint:
                reference_entries.append(
                    (forecast_hint, colors['forecast'], PEN_NOPEN))
        if show_reference:
            entries += reference_entries
        self.draw_entries(painter, plot, entries, chrome, avoid=avoid)

    def draw_entries(self, painter, plot, entries, chrome, left=False,
                     avoid=None):
        """Draws a legend box in the top right (``left``: top left)
        corner of ``plot``. With ``avoid`` (pixel polylines of the drawn
        lines) the box goes top left unless it hides more of them there
        than top right; ``left`` is then ignored.

        ``entries`` are ``(text, color, pen_style)`` or, for a line with
        markers, ``(text, color, pen_style, marker_shape)``; a
        ``pen_style`` of ``None`` draws a filled swatch instead of a
        line, ``PEN_NOPEN`` no mark at all.
        """
        font = QFont()
        font.setPointSize(10)
        painter.setFont(font)
        fm = QFontMetrics(font)

        line_width = 30
        padding = 10
        row_height = fm.height() + 6
        max_text_width = max(fm.horizontalAdvance(e[0]) for e in entries)
        box_width = padding * 2 + line_width + 8 + max_text_width
        box_height = padding * 2 + row_height * len(entries)

        box_y = plot.top() + 10
        left_x = plot.left() + 10
        right_x = plot.right() - box_width - 10
        if avoid is not None:
            left = legend_on_left(
                (left_x, box_y, left_x + box_width, box_y + box_height),
                (right_x, box_y, right_x + box_width, box_y + box_height),
                avoid)
        box_x = left_x if left else right_x

        painter.setPen(QPen(chrome['border'], 1))
        painter.setBrush(QColor(*chrome['box_bg'], 230))
        painter.drawRoundedRect(
            QRectF(box_x, box_y, box_width, box_height), 5, 5)

        for i, (text, color, style, *marker) in enumerate(entries):
            row_y = box_y + padding + i * row_height + row_height / 2
            if style is None:
                painter.setPen(QPen(PEN_NOPEN))
                painter.setBrush(color)
                painter.drawRect(QRectF(box_x + padding, row_y - 5,
                                        line_width, 10))
            elif style != PEN_NOPEN:
                pen = QPen(color, 2.5)
                pen.setStyle(style)
                painter.setPen(pen)
                painter.drawLine(
                    QPointF(box_x + padding, row_y),
                    QPointF(box_x + padding + line_width, row_y),
                )
                if marker:
                    draw_marker(painter, QPointF(
                        box_x + padding + line_width / 2, row_y),
                        marker[0], color, QColor(*chrome['box_bg']))
            painter.setPen(chrome['text'])
            painter.drawText(
                QRectF(box_x + padding + line_width + 8,
                       row_y - row_height / 2,
                       max_text_width, row_height),
                ALIGN_LEFT | ALIGN_VCENTER, text,
            )


class ChartWidget(KeyboardChart, QWidget):
    """Draws the burn-up chart; holds only the orchestration."""

    def __init__(self, rows, target_date, reduction_factor, date_format,
                 parent=None, show_forecast=True, forecast=None, colors=None,
                 time_range='all', decimal_sep='.', target_buy_rate=None,
                 forecast_hint=None):
        super().__init__(parent)
        self.forecast_hint = forecast_hint
        self.rows = rows
        self.target_date = target_date
        self.reduction_factor = reduction_factor
        self.date_format = date_format
        self.show_forecast = show_forecast
        self.forecast = forecast
        self.target_buy_rate = target_buy_rate
        self.chrome = chrome_for(self)
        bg = self.chrome['background']
        self._dark = is_dark_background((bg.red(), bg.green(), bg.blue()))
        self.colors = self._build_colors(colors)
        self.time_range = time_range
        self.decimal_sep = decimal_sep
        self.rates = (robust_rates(compute_rates(rows)) if len(rows) >= 2
                      else robust_rates([]))
        self.pace_columns, self.pace_rows = pace_table_data(
            _, rows, self.rates, target_date, reduction_factor,
            target_buy_rate, decimal_sep)
        self._view = None          # None = auto-fit; else a View namedtuple
        self._pan_start = None     # pixel position while panning
        self._pan_view = None      # view captured at drag start
        self._axes = AxesRenderer()
        self._series = SeriesRenderer()
        self._legend = LegendRenderer()
        self._annotation = AnnotationRenderer()
        self.setMinimumSize(*scaled_size(700, 450))
        self.setMouseTracking(True)
        self._kb_setup()
        self.setAccessibleName(_("Burn-up chart"))
        self.setAccessibleDescription(self._summary_text())

    # ------------------------------------------------------------------
    # Drawing (with error handling, so an error does not kill Calibre)
    # ------------------------------------------------------------------
    def _summary_text(self):
        """Current figures as text, for screen readers."""
        if not self.rows:
            return _("No data")
        last = self.rows[-1]
        return _("{date}: total {total}, read {read}, backlog {backlog}. "
                 "Move through the months with the arrow keys; plus and "
                 "minus zoom, Shift with the arrow keys moves the view, 0 "
                 "resets it. The values are also available as a "
                 "table.").format(
            date=last[0].strftime(self.date_format),
            total=last[1], read=last[2], backlog=last[3])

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

        if not self.rows or len(self.rows) < 2:
            painter.setPen(self.chrome['text'])
            painter.drawText(self._lrect(), ALIGN_CENTER, _("No data"))
            painter.end()
            return

        plot = self._plot_rect()

        if self._view is None:
            x_min, x_max = self._fit_x_range()
            y_step, y_max = compute_y_axis(self._data_y_max(), integer=True)
        else:
            x_min = self._view.x_min
            x_max = self._view.x_max
            y_max = self._view.y_max
            y_step = nice_step(y_max, integer=True)
        x_days = (x_max - x_min).days
        if x_days <= 0:
            painter.end()
            return

        scale = PlotScale(plot, x_min, x_days, y_max)

        self._axes.draw(painter, scale, x_max, y_max, y_step, self.chrome)
        self._annotation.draw_title(painter, plot, self.rows,
                                    self.target_date, self.reduction_factor,
                                    self.date_format, self.chrome,
                                    years=dict(TIME_RANGES).get(
                                        self.time_range))
        self._annotation.draw_table(painter, plot, self.pace_columns,
                                    self.pace_rows, self.chrome)

        current_backlog = self.rows[-1][3]
        today = self.rows[-1][0]
        target_soft = current_backlog * self.reduction_factor

        # Lines outside the visible window (zoom, time range) must not
        # spill into the margins.
        painter.save()
        painter.setClipRect(plot)
        self._draw_forecast(painter, scale)
        self._series.draw_reference_line(
            painter, scale, start=(today, current_backlog),
            end=(self.target_date, 0),
            color=self.colors['goal'], style=PEN_DASH, width=2,
        )
        self._series.draw_reference_line(
            painter, scale, start=(today, current_backlog),
            end=(self.target_date, target_soft),
            color=self.colors['soft'], style=PEN_DASHDOT, width=2,
        )
        self._series.draw_reference_line(
            painter, scale, start=(today, current_backlog),
            end=(self.target_date, current_backlog),
            color=self.colors['stable'], style=PEN_DOT, width=2,
        )

        background = self.chrome['background']
        self._series.draw_series(painter, scale, self.rows,
                                 index=1, color=self.colors['total'], width=2,
                                 marker=MARKER_TOTAL, marker_fill=background)
        self._series.draw_series(painter, scale, self.rows,
                                 index=2, color=self.colors['read'], width=2.5,
                                 marker=MARKER_READ, marker_fill=background)
        self._series.draw_series(painter, scale, self.rows,
                                 index=3, color=self.colors['backlog'],
                                 width=3, marker=MARKER_BACKLOG,
                                 marker_fill=background)

        painter.restore()

        if x_max > today:
            self._draw_forecast_note(painter, scale)

        self._annotation.draw_today(painter, scale, today, current_backlog,
                                    self.rows[-1][1], self.colors['backlog'],
                                    self.chrome)
        self._legend.draw(painter, plot, self.target_date, self.date_format,
                           target_soft, self._forecast_name(), self.colors,
                           self.chrome, show_reference=x_max > today,
                           forecast_hint=self.forecast_hint,
                           avoid=self._drawn_lines(scale, target_soft))

        painter.end()

    def _drawn_lines(self, scale, target_soft):
        """Pixel polylines of everything drawn in the plot, for placing
        the legend where it hides the least."""
        def pixels(points):
            return [(scale.date_to_x(d), scale.value_to_y(v))
                    for d, v in points]

        lines = [pixels([(r[0], r[i]) for r in self.rows])
                 for i in (1, 2, 3)]
        today, backlog = self.rows[-1][0], self.rows[-1][3]
        for end in (0, target_soft, backlog):
            lines.append(pixels([(today, backlog), (self.target_date, end)]))
        if self._has_forecast():
            fc = self.forecast
            band = forecast_band(fc, self.target_date)
            lines.append(pixels([(d, high) for d, _low, high in band]))
            lines.append(pixels([(d, low) for d, low, _high in band]))
            lines.append(pixels([(fc['anchor'], fc['start']),
                                 forecast_line_end(fc, self.target_date)]))
        return lines

    def _has_forecast(self):
        return bool(self.show_forecast and self.forecast
                    and self.forecast['ok'])

    def _forecast_name(self):
        """Legend label of the forecast, or None if none is drawn."""
        if not self._has_forecast():
            return None
        return forecast_label(self.forecast, _)

    def _draw_forecast(self, painter, scale):
        """Draws the uncertainty band and the forecast line."""
        if not self._has_forecast():
            return
        fc = self.forecast
        band = forecast_band(fc, self.target_date)
        outline = [QPointF(scale.date_to_x(d), scale.value_to_y(high))
                   for d, _low, high in band]
        outline += [QPointF(scale.date_to_x(d), scale.value_to_y(low))
                    for d, low, _high in reversed(band)]
        painter.setPen(QPen(PEN_NOPEN))
        painter.setBrush(with_alpha(self.colors['forecast'], BAND_ALPHA))
        painter.drawPolygon(QPolygonF(outline))
        self._series.draw_reference_line(
            painter, scale, start=(fc['anchor'], fc['start']),
            end=forecast_line_end(fc, self.target_date),
            color=self.colors['forecast'], style=PEN_DASH, width=2)

    def _draw_forecast_note(self, painter, scale):
        """Draws the 'realistic' outcome of the forecast: at the end of
        the line where it reaches 0 by the target date, otherwise (it
        grows, there is not enough data, …) below and right of today –
        each only if that point lies inside the visible window. Not
        called for a view that ends today."""
        fc = self.forecast
        if not self.show_forecast or not fc:
            return
        text = forecast_text(fc, _, self.date_format, self.decimal_sep)
        if fc['ok']:
            text = _("Realistic: {forecast}").format(forecast=text)
        end_date, end_y = fc['anchor'], fc['start']
        beside = True
        if fc['zero_date'] is not None and fc['zero_date'] <= self.target_date:
            end_date, end_y = fc['zero_date'], 0.0
            beside = False
        x_end = scale.date_to_x(end_date)
        plot = scale.plot
        if x_end < plot.left() or x_end > plot.right():
            return
        self._annotation.draw_forecast_note(
            painter, scale, text, x_end, scale.value_to_y(end_y),
            self.chrome, beside=beside)

    # ------------------------------------------------------------------
    # Scaling / view helpers
    # ------------------------------------------------------------------
    def _build_colors(self, overrides):
        return build_series_colors(self._dark, overrides)

    def _plot_rect(self):
        lines = (1 + len(self.pace_rows)) if self.pace_rows else 0
        top = (PACE_LINE_TOP + lines * PACE_LINE_HEIGHT + 6 if lines
               else MARGIN_TOP)
        return QRectF(
            MARGIN_LEFT,
            top,
            max(50, self._lw()  - MARGIN_LEFT - MARGIN_RIGHT),
            max(50, self._lh() - top - MARGIN_BOTTOM),
        )

    def _fit_x_range(self):
        """(x_min, x_max) of the unzoomed view for the time range."""
        return fit_x_range(self.rows[0][0], self.rows[-1][0],
                           self.target_date, self.time_range)

    def _data_y_max(self):
        """Largest value within the time range (ignoring zoom)."""
        return visible_y_max(self.rows, *self._fit_x_range())

    def _current_view(self):
        """`View` of the current, possibly zoomed view."""
        if self._view is not None:
            return self._view
        _step, y_max = compute_y_axis(self._data_y_max(), integer=True)
        return View(*self._fit_x_range(), y_max)

    def set_time_range(self, time_range):
        """Switches the time range and resets zoom/pan."""
        self.time_range = time_range
        self._view = None
        self._kb_reset()
        self.update()

    def _scale_for(self, plot):
        x_min, x_max, y_max = self._current_view()
        x_days = (x_max - x_min).days
        if x_days <= 0:
            x_days = 1
        return PlotScale(plot, x_min, x_days, y_max)

    # ------------------------------------------------------------------
    # Interaction: zoom, pan, tooltips
    # ------------------------------------------------------------------
    def wheelEvent(self, event):
        try:
            delta = event.angleDelta().y()
            if delta == 0:
                return
            self._zoom_at(_cursor_pos(event), ZOOM_IN_FACTOR if delta > 0 else ZOOM_OUT_FACTOR)
            self.update()
        except Exception:
            pass

    def mousePressEvent(self, event):
        if event.button() == LEFT_BUTTON:
            self._pan_start = _cursor_pos(event)
            self._pan_view = self._current_view()

    def mouseMoveEvent(self, event):
        if self._pan_start is not None:
            self._pan_to(_cursor_pos(event))
            self.update()
        else:
            self._show_tooltip(event)

    def mouseReleaseEvent(self, event):
        if event.button() == LEFT_BUTTON:
            self._pan_start = None
            self._pan_view = None

    def mouseDoubleClickEvent(self, event):
        self._view = None
        self.update()

    def _zoom_at(self, pos, factor):
        """factor > 1 zooms in (narrower range), < 1 zooms out."""
        plot = self._plot_rect()
        if plot.width() <= 0 or plot.height() <= 0:
            return
        x_min, x_max, y_max = self._current_view()
        fit_x_min, fit_x_max = self._fit_x_range()
        _step, fit_y_max = compute_y_axis(self._data_y_max(), integer=True)

        fx = min(max((pos.x() - plot.left()) / plot.width(), 0.0), 1.0)

        self._view = zoom_view(
            x_min, x_max, y_max, fit_x_min, fit_x_max, fit_y_max, fx, factor)

    def _pan_to(self, pos):
        if self._pan_start is None or self._pan_view is None:
            return
        x_min, x_max, y_max = self._pan_view
        plot = self._plot_rect()
        if plot.width() <= 0:
            return
        x_days = (x_max - x_min).days
        if x_days <= 0:
            return
        days_per_pixel = x_days / plot.width()
        shift_days = -(pos.x() - self._pan_start.x()) * days_per_pixel

        self._view = pan_view(
            x_min, x_max, y_max, *self._fit_x_range(), shift_days)

    def _show_tooltip(self, event):
        pos = _cursor_pos(event)
        plot = self._plot_rect()
        if not plot.contains(pos):
            QToolTip.hideText()
            return
        scale = self._scale_for(plot)

        best = nearest_by_x(self.rows, lambda row: scale.date_to_x(row[0]),
                            pos.x(), TOOLTIP_RADIUS)
        if best is None:
            QToolTip.hideText()
            return

        QToolTip.showText(_global_pos(event), self._row_text(best), self)

    def _row_text(self, row):
        return _("{date}\nTotal: {total}\nRead: {read} ({read_share})\n"
                 "Backlog: {backlog} ({backlog_share})").format(
            date=row[0].strftime(self.date_format),
            total=row[1], read=row[2], backlog=row[3],
            read_share=percent(row[2], row[1], self.decimal_sep),
            backlog_share=percent(row[3], row[1], self.decimal_sep))

    # ------------------------------------------------------------------
    # Keyboard and table
    # ------------------------------------------------------------------
    def _kb_count(self):
        return len(self.rows) if len(self.rows) >= 2 else 0

    def _kb_valid(self, index):
        x_min, x_max, _y = self._current_view()
        return x_min <= self.rows[index][0] <= x_max

    def _kb_text(self, index):
        return self._row_text(self.rows[index])

    def _kb_marker(self, index):
        plot = self._plot_rect()
        x = self._scale_for(plot).date_to_x(self.rows[index][0])
        return QRectF(x - 6, plot.top(), 12, plot.height())

    def _kb_view_command(self, command):
        if command == ZOOM_IN or command == ZOOM_OUT:
            plot = self._plot_rect()
            if self._kb_index is None:
                x = plot.center().x()
            else:
                x = self._kb_marker(self._kb_index).center().x()
            self._zoom_at(QPointF(x, plot.center().y()),
                          ZOOM_IN_FACTOR if command == ZOOM_IN
                          else ZOOM_OUT_FACTOR)
        elif command == RESET:
            self._view = None
        elif command == PAN_LEFT or command == PAN_RIGHT:
            x_min, x_max, y_max = self._current_view()
            step = max(1, (x_max - x_min).days // 10)
            self._view = pan_view(
                x_min, x_max, y_max, *self._fit_x_range(),
                -step if command == PAN_LEFT else step)
        else:
            return False
        return True

    def table_headers(self):
        return [_("Date"), _("Total"), _("Read"), _("Backlog"),
                _("Read share (%)"), _("Backlog share (%)")]

    def table_rows(self):
        return [[(row[0].strftime(self.date_format), row[0].toordinal()),
                 row[1], row[2], row[3],
                 round(100 * row[2] / row[1]) if row[1] else 0,
                 round(100 * row[3] / row[1]) if row[1] else 0]
                for row in self.rows]


class ChartDialog(QDialog):
    """Dialog that holds the chart widget, export buttons and Close."""

    def __init__(self, rows, target_date, reduction_factor, date_format,
                 parent=None, show_forecast=True, forecast=None, colors=None,
                 time_range='all', on_time_range_changed=None,
                 decimal_sep='.', target_buy_rate=None, forecast_hint=None):
        super().__init__(parent)
        self.setWindowTitle(_("Reading progress"))
        self.resize(*scaled_size(1200, 750))

        layout = QVBoxLayout(self)
        self.chart = ChartWidget(rows, target_date, reduction_factor,
                                 date_format, self,
                                 show_forecast=show_forecast,
                                 forecast=forecast, colors=colors,
                                 time_range=time_range,
                                 decimal_sep=decimal_sep,
                                 target_buy_rate=target_buy_rate,
                                 forecast_hint=forecast_hint)
        layout.addWidget(self.chart, 1)
        add_hint(layout, _(
            "Keyboard: Tab to the chart, ←/→ move through the "
            "months, Page Up/Down jump a year, Home/End go to the first "
            "and last month, plus and minus zoom, Shift with ←/→ "
            "moves the view, 0 resets the view."))

        row = QHBoxLayout()
        add_time_range_box(self, row, self.chart, time_range,
                           on_time_range_changed)
        info_btn = QPushButton(_("How is this c&alculated?"))
        info_btn.clicked.connect(self._show_help)
        row.addWidget(info_btn)
        add_table_button(row, self.chart)
        add_export_buttons(row, self.chart, 'burn-up')
        row.addStretch()
        btn = QPushButton(_("&Close"))
        btn.clicked.connect(self.reject)
        row.addWidget(btn)
        layout.addLayout(row)

    def _show_help(self):
        """Explains how the pace lines and the forecast are calculated."""
        QMessageBox.information(
            self, _("How is this calculated?"),
            pace_help(self.chart.rates, _, self.chart.decimal_sep))
