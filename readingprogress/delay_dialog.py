"""
Dialog for the reading-delay analysis.

Shows a scatter plot: x-axis = when it was read, y-axis = how long the
book sat unread on the shelf. Horizontal lines mark the median and mean
of the selected time range. Hovering a point names the book, clicking it
shows the book in calibre; the wheel zooms, dragging pans.
"""

from datetime import timedelta

from calibre_plugins.readingprogress.chart_common import (
    TIME_RANGES,
    delay_colors,
    delay_unit,
    fit_x_range,
    is_dark_background,
    nice_step,
    pan_view,
    zoom_view,
)
from calibre_plugins.readingprogress.chart_dialog import (
    ALIGN_CENTER,
    CAP_ROUND,
    LEFT_BUTTON,
    PEN_DASH,
    PEN_DOT,
    RENDER_ANTIALIASING,
    RENDER_TEXT_ANTIALIASING,
    TOOLTIP_RADIUS,
    ZOOM_IN_FACTOR,
    ZOOM_OUT_FACTOR,
    AxesRenderer,
    KeyboardChart,
    _cursor_pos,
    _global_pos,
    add_export_buttons,
    add_hint,
    add_table_button,
    add_time_range_box,
    build_series_colors,
    chrome_for,
    scaled_size,
    show_paint_error,
)
from calibre_plugins.readingprogress.chart_keys import (
    PAN_LEFT,
    PAN_RIGHT,
    RESET,
    ZOOM_IN,
    ZOOM_OUT,
)
from calibre_plugins.readingprogress.chart_logic import (
    PlotScale,
    cursor_fraction,
    fit_view,
    is_click,
    nearest_by_xy,
    pan_shift_days,
)
from calibre_plugins.readingprogress.export_reading_status import (
    delay_statistics,
)
from calibre_plugins.readingprogress.localization import _
from qt.core import (
    QColor,
    QDialog,
    QFont,
    QFontMetrics,
    QHBoxLayout,
    QPen,
    QPointF,
    QPushButton,
    QRectF,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

# Plot area margins (in pixels)
MARGIN_LEFT   = 95
MARGIN_RIGHT  = 30
MARGIN_TOP    = 95
MARGIN_BOTTOM = 65

# Empty space left and right of the points, as a share of the range
X_MARGIN_SHARE = 0.02

# A press that moves less than this (pixels) is a click, not a drag
CLICK_SLOP = 4.0

POINT_RADIUS = 3.5


class DelayChartWidget(KeyboardChart, QWidget):
    """Scatter plot with median and mean lines.

    ``points`` are ``(read_date, days, book_id)`` tuples; ``books`` maps
    book ids to ``(title, authors)`` for the tooltip; ``on_point_clicked``
    is called with a book id.
    """

    def __init__(self, points, date_format, decimal_sep='.', parent=None,
                 books=None, colors=None, time_range='all',
                 on_point_clicked=None):
        super().__init__(parent)
        self.points = points
        self.date_format = date_format
        self.decimal_sep = decimal_sep
        self._axes = AxesRenderer()
        self.books = books or {}
        self.on_point_clicked = on_point_clicked
        self.chrome = chrome_for(self)
        bg = self.chrome['background']
        rgb = (bg.red(), bg.green(), bg.blue())
        fixed = delay_colors(rgb)
        self.color_points = build_series_colors(
            is_dark_background(rgb), colors)['read']
        self.color_median = QColor(fixed['median'])
        self.color_mean = QColor(fixed['mean'])
        self._view = None          # None = auto-fit; else a View namedtuple
        self._press_pos = None     # pixel position of the mouse press
        self._pan_view = None      # view captured at the press
        self.setMinimumSize(*scaled_size(700, 450))
        self.setMouseTracking(True)
        self._kb_setup()
        self.setAccessibleName(_("Reading delay chart"))
        self.setAccessibleDescription(
            _("Chart. Move through the books with the arrow keys, press "
              "Enter to show the book. Plus and minus zoom, Shift with "
              "the arrow keys moves the view, 0 resets it. The values "
              "are also available as a table."))
        self.set_time_range(time_range)

    def set_time_range(self, time_range):
        """Selects the time range, recomputes its statistics and resets
        zoom/pan."""
        self.time_range = time_range
        self._view = None
        self._kb_reset()
        self.visible = []
        self.statistics = None
        if self.points:
            first, last = self.points[0][0], self.points[-1][0]
            x_min, x_max = fit_x_range(first, last, last, time_range)
            self.visible = [p for p in self.points
                            if x_min <= p[0] <= x_max]
            self.statistics = delay_statistics(self.visible)
        if self.statistics is not None:
            self.y_unit, self.y_factor = delay_unit(self.statistics['max'])
        self._ordered = sorted(self.visible)
        self.update()

    # ------------------------------------------------------------------
    # Scaling
    # ------------------------------------------------------------------
    def _plot_rect(self):
        return QRectF(
            MARGIN_LEFT,
            MARGIN_TOP,
            max(50, self._lw()  - MARGIN_LEFT - MARGIN_RIGHT),
            max(50, self._lh() - MARGIN_TOP  - MARGIN_BOTTOM),
        )

    def _fit_view(self):
        """`View` showing all visible points, with a small margin."""
        return fit_view(self.visible[0][0], self.visible[-1][0],
                        self.statistics['max'], self.y_factor,
                        self._whole_units(), X_MARGIN_SHARE)

    def _whole_units(self):
        """Days and months get whole-number ticks, years may need
        fractions (a TBR of 1.5 years)."""
        return self.y_unit != 'years'

    def _current_view(self):
        return self._view if self._view is not None else self._fit_view()

    def _scale(self, plot):
        x_min, x_max, y_max = self._current_view()
        return PlotScale(plot, x_min, max(1, (x_max - x_min).days), y_max)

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

        if not self.visible:
            painter.setPen(self.chrome['text'])
            painter.drawText(self._lrect(), ALIGN_CENTER,
                             _("No data available for this analysis."))
            painter.end()
            return

        plot = self._plot_rect()
        scale = self._scale(plot)
        y_step = nice_step(scale.y_max, integer=self._whole_units())

        self._draw_header(painter, plot)
        self._draw_axes(painter, scale, y_step)
        painter.save()
        painter.setClipRect(plot)
        self._draw_statistics_lines(painter, scale)
        self._draw_points(painter, scale)
        painter.restore()
        self._draw_line_labels(painter, scale)
        painter.end()

    def _draw_header(self, painter, plot):
        years = dict(TIME_RANGES).get(self.time_range)
        if years is None:
            title = _("Time between purchase and reading")
        else:
            title = _("Time between purchase and reading, last {years} "
                      "years").format(years=years)
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        painter.setFont(title_font)
        painter.setPen(self.chrome['text'])
        painter.drawText(QRectF(plot.left(), 15, plot.width(), 30),
                         ALIGN_CENTER, title)

        s = self.statistics
        text = _(
            "Median: {med} days · Mean: {mean} days · "
            "Range: {min}–{max} days · n = {n}"
        ).format(
            med=int(round(s["median"])),
            mean=int(round(s["mean"])),
            min=s["min"],
            max=s["max"],
            n=s["count"],
        )
        font_stats = QFont()
        font_stats.setPointSize(11)
        painter.setFont(font_stats)
        painter.setPen(self.chrome['muted'])
        painter.drawText(QRectF(plot.left(), 50, plot.width(), 22),
                         ALIGN_CENTER, text)

    def _draw_axes(self, painter, scale, y_step):
        y_title = {
            "days":   _("Days until read"),
            "months": _("Months until read"),
            "years":  _("Years until read"),
        }[self.y_unit]
        self._axes.draw(painter, scale,
                        scale.x_min + timedelta(days=scale.x_days),
                        scale.y_max, y_step, self.chrome, y_title=y_title,
                        x_title=_("Read on"), decimal_sep=self.decimal_sep)

    def _statistic_lines(self, scale):
        """(y, label, color, style) of the median and mean lines."""
        s = self.statistics
        return [
            (scale.value_to_y(s["median"] * self.y_factor), _("Median"),
             self.color_median, PEN_DASH),
            (scale.value_to_y(s["mean"] * self.y_factor), _("Mean"),
             self.color_mean, PEN_DOT),
        ]

    def _draw_statistics_lines(self, painter, scale):
        plot = scale.plot
        for y, _label, color, style in self._statistic_lines(scale):
            pen = QPen(color, 2)
            pen.setStyle(style)
            pen.setCapStyle(CAP_ROUND)
            painter.setPen(pen)
            painter.drawLine(QPointF(plot.left(), y),
                             QPointF(plot.right(), y))

    def _draw_line_labels(self, painter, scale):
        plot = scale.plot
        font = QFont()
        font.setPointSize(10)
        painter.setFont(font)
        fm = QFontMetrics(font)
        for y, label, color, _style in self._statistic_lines(scale):
            if y < plot.top() or y > plot.bottom():
                continue
            tw = fm.horizontalAdvance(label) + 12
            th = fm.height() + 4
            box = QRectF(plot.left() + 8, y - th / 2, tw, th)
            painter.setPen(QPen(color, 1))
            painter.setBrush(QColor(*self.chrome['box_bg'], 235))
            painter.drawRoundedRect(box, 4, 4)
            painter.setPen(color)
            painter.drawText(box, ALIGN_CENTER, label)

    def _point_pos(self, scale, point):
        return QPointF(scale.date_to_x(point[0]),
                       scale.value_to_y(point[1] * self.y_factor))

    def _draw_points(self, painter, scale):
        color = QColor(self.color_points)
        color.setAlpha(150)
        painter.setPen(QPen(color, 1))
        painter.setBrush(color)
        for point in self.visible:
            painter.drawEllipse(self._point_pos(scale, point),
                                POINT_RADIUS, POINT_RADIUS)

    # ------------------------------------------------------------------
    # Interaction: zoom, pan, tooltips, click
    # ------------------------------------------------------------------
    def _point_at(self, pos):
        """Visible point nearest to ``pos`` within TOOLTIP_RADIUS."""
        plot = self._plot_rect()
        if not self.visible or not plot.contains(pos):
            return None
        scale = self._scale(plot)
        def where(point):
            p = self._point_pos(scale, point)
            return p.x(), p.y()

        return nearest_by_xy(self.visible, where, pos.x(), pos.y(),
                             TOOLTIP_RADIUS)

    def wheelEvent(self, event):
        try:
            delta = event.angleDelta().y()
            plot = self._plot_rect()
            if delta == 0 or not self.visible or plot.width() <= 0:
                return
            factor = ZOOM_IN_FACTOR if delta > 0 else ZOOM_OUT_FACTOR
            x_min, x_max, y_max = self._current_view()
            fit = self._fit_view()
            fx = cursor_fraction(_cursor_pos(event).x(), plot.left(),
                                 plot.width())
            self._view = zoom_view(x_min, x_max, y_max, fit.x_min,
                                   fit.x_max, fit.y_max, fx, factor)
            self.update()
        except Exception:
            pass

    def mousePressEvent(self, event):
        if event.button() == LEFT_BUTTON and self.visible:
            self._press_pos = _cursor_pos(event)
            self._pan_view = self._current_view()

    def mouseMoveEvent(self, event):
        pos = _cursor_pos(event)
        if self._press_pos is not None:
            self._pan_to(pos)
            self.update()
            return
        point = self._point_at(pos)
        if point is None:
            QToolTip.hideText()
            return
        QToolTip.showText(_global_pos(event), self._point_text(point), self)

    def _point_text(self, point):
        title, authors = self.books.get(point[2], ('', ''))
        return _("{title}\n{authors}\nRead on {date} · {days} days until "
                 "read\nClick or press Enter to show it in calibre").format(
            title=title, authors=authors,
            date=point[0].strftime(self.date_format), days=point[1])

    # ------------------------------------------------------------------
    # Keyboard and table
    # ------------------------------------------------------------------
    def _kb_count(self):
        return len(self._ordered) if self.statistics is not None else 0

    def _kb_valid(self, index):
        x_min, x_max, _y = self._current_view()
        return x_min <= self._ordered[index][0] <= x_max

    def _kb_text(self, index):
        return self._point_text(self._ordered[index])

    def _kb_marker(self, index):
        plot = self._plot_rect()
        pos = self._point_pos(self._scale(plot), self._ordered[index])
        return QRectF(pos.x() - 7, pos.y() - 7, 14, 14)

    def _kb_activate(self, index):
        if self.on_point_clicked is not None:
            self.on_point_clicked(self._ordered[index][2])

    def _kb_view_command(self, command):
        if self.statistics is None:
            return False
        x_min, x_max, y_max = self._current_view()
        fit = self._fit_view()
        if command == ZOOM_IN or command == ZOOM_OUT:
            plot = self._plot_rect()
            if self._kb_index is None:
                x = plot.center().x()
            else:
                x = self._kb_marker(self._kb_index).center().x()
            self._view = zoom_view(
                x_min, x_max, y_max, fit.x_min, fit.x_max, fit.y_max,
                cursor_fraction(x, plot.left(), plot.width()),
                ZOOM_IN_FACTOR if command == ZOOM_IN else ZOOM_OUT_FACTOR)
        elif command == RESET:
            self._view = None
        elif command == PAN_LEFT or command == PAN_RIGHT:
            step = max(1, (x_max - x_min).days // 10)
            self._view = pan_view(x_min, x_max, y_max, fit.x_min, fit.x_max,
                                  -step if command == PAN_LEFT else step)
        else:
            return False
        return True

    def table_headers(self):
        return [_("Title"), _("Authors"), _("Read on"),
                _("Days until read")]

    def table_rows(self):
        rows = []
        for date_, days, book_id in self._ordered:
            title, authors = self.books.get(book_id, ('', ''))
            rows.append([title, authors,
                         (date_.strftime(self.date_format),
                          date_.toordinal()), days])
        return rows

    def mouseReleaseEvent(self, event):
        if event.button() != LEFT_BUTTON or self._press_pos is None:
            return
        pos = _cursor_pos(event)
        clicked = is_click(self._press_pos, pos, CLICK_SLOP)
        self._press_pos = None
        self._pan_view = None
        if not clicked:
            return
        point = self._point_at(pos)
        if point is not None and self.on_point_clicked is not None:
            self.on_point_clicked(point[2])

    def mouseDoubleClickEvent(self, event):
        self._view = None
        self.update()

    def _pan_to(self, pos):
        x_min, x_max, y_max = self._pan_view
        plot = self._plot_rect()
        shift_days = pan_shift_days(pos.x() - self._press_pos.x(),
                                    (x_max - x_min).days, plot.width())
        if shift_days is None:
            return
        fit = self._fit_view()
        self._view = pan_view(x_min, x_max, y_max, fit.x_min, fit.x_max,
                              shift_days)


class DelayChartDialog(QDialog):
    """Dialog with the delay chart, time range, export buttons and Close.

    ``on_show(book_ids)`` displays books in calibre's book list; the
    dialog closes before it is called.
    """

    def __init__(self, points, date_format, decimal_sep='.', parent=None,
                 books=None, colors=None, time_range='all',
                 on_time_range_changed=None, on_show=None):
        super().__init__(parent)
        self.on_show = on_show
        self.setWindowTitle(_("Time between purchase and reading"))
        self.resize(*scaled_size(1200, 750))

        layout = QVBoxLayout(self)
        self.chart = DelayChartWidget(points, date_format, decimal_sep, self,
                                      books=books, colors=colors,
                                      time_range=time_range,
                                      on_point_clicked=self._show)
        layout.addWidget(self.chart, 1)
        add_hint(layout, _(
            "Click a point, or move with the arrow keys and press Enter, "
            "to show the book in calibre. Plus and minus zoom, Shift with "
            "the arrow keys moves the view, 0 resets the view."))

        row = QHBoxLayout()
        add_time_range_box(self, row, self.chart, time_range,
                           on_time_range_changed)
        add_table_button(row, self.chart)
        add_export_buttons(row, self.chart, 'delay')
        row.addStretch()
        btn = QPushButton(_("&Close"))
        btn.clicked.connect(self.reject)
        row.addWidget(btn)
        layout.addLayout(row)

    def _show(self, book_id):
        self.accept()
        if self.on_show is not None:
            self.on_show([book_id])
