"""
Dialog for the purchase-rate vs. reading-rate chart.

Shows how many books were added and read per month as 12-month
averages, with the area between them shaded by whether the backlog
shrinks or grows. The raw monthly counts appear in the tooltip.
"""

from datetime import timedelta

from calibre_plugins.readingprogress.chart_common import (
    MARKER_BACKLOG,
    MARKER_READ,
    TIME_RANGES,
    compute_y_axis,
    fit_x_range,
    format_number,
    is_dark_background,
)
from calibre_plugins.readingprogress.chart_dialog import (
    ALIGN_CENTER,
    MARGIN_BOTTOM,
    MARGIN_LEFT,
    MARGIN_RIGHT,
    PEN_DASH,
    PEN_NOPEN,
    PEN_SOLID,
    RENDER_ANTIALIASING,
    RENDER_TEXT_ANTIALIASING,
    TOOLTIP_RADIUS,
    AxesRenderer,
    KeyboardChart,
    LegendRenderer,
    SeriesRenderer,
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
    with_alpha,
)
from calibre_plugins.readingprogress.chart_logic import (
    PlotScale,
    nearest_by_x,
)
from calibre_plugins.readingprogress.export_reading_status import (
    outlier_months,
)
from calibre_plugins.readingprogress.localization import _
from calibre_plugins.readingprogress.report import adherence_text
from qt.core import (
    QDialog,
    QFont,
    QHBoxLayout,
    QPen,
    QPointF,
    QPolygonF,
    QPushButton,
    QRectF,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

# Room for title and key-figures line above the plot
MARGIN_TOP = 95

# Alpha of the shaded area between the averages
FILL_ALPHA = 55

# Alpha of the strip behind an outlier month, and its half width in days
OUTLIER_ALPHA = 45
OUTLIER_HALF_DAYS = 15

# Months summed up in the key-figures line
SUMMARY_MONTHS = 12

# Headroom above the highest average, so the legend in the top right
# corner does not hide a peak
Y_HEADROOM = 1.25


class RatesChartWidget(KeyboardChart, QWidget):
    """Draws books added vs. books read per month.

    ``rates`` is the list from ``compute_rates()``:
    ``(date, added, read, added_avg, read_avg)`` per month.
    """

    def __init__(self, rates, decimal_sep='.', parent=None, colors=None,
                 time_range='all', target=None, adherence=None):
        super().__init__(parent)
        self.rates = rates
        self.decimal_sep = decimal_sep
        self.time_range = time_range
        self.target = target
        self.adherence = adherence
        self.chrome = chrome_for(self)
        bg = self.chrome['background']
        series = build_series_colors(
            is_dark_background((bg.red(), bg.green(), bg.blue())), colors)
        self.color_added = series['backlog']
        self.color_read = series['read']
        self.color_target = series['goal']
        self.color_outlier = with_alpha(self.chrome['text'], OUTLIER_ALPHA)
        # Months with far more books added or read than the ones around
        outliers = outlier_months(rates)
        self.outlier_days = outliers['added'] | outliers['read']
        self._axes = AxesRenderer()
        self._series = SeriesRenderer()
        self._legend = LegendRenderer()
        self.setMinimumSize(*scaled_size(700, 450))
        self.setMouseTracking(True)
        self._kb_setup()
        self.setAccessibleName(_("Purchase rate and reading rate chart"))
        self.setAccessibleDescription(
            _("Chart. Move through the months with the arrow keys. The "
              "values are also available as a table."))

    def set_time_range(self, time_range):
        self.time_range = time_range
        self._kb_reset()
        self.update()

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------
    def paintEvent(self, event):
        try:
            self._do_paint()
            self._kb_paint()
        except Exception as e:
            show_paint_error(self, e)

    def _has_adherence(self):
        return self.adherence is not None and self.adherence['status'] != 'none'

    def _plot_rect(self):
        top = MARGIN_TOP + (24 if self._has_adherence() else 0)
        return QRectF(
            MARGIN_LEFT,
            top,
            max(50, self._lw()  - MARGIN_LEFT - MARGIN_RIGHT),
            max(50, self._lh() - top - MARGIN_BOTTOM),
        )

    def _x_range(self):
        first, last = self.rates[0][0], self.rates[-1][0]
        return fit_x_range(first, last, last, self.time_range)

    def _scale(self, plot):
        """``(PlotScale, x_max, y_step)`` for the current time range, or
        None if the range is degenerate."""
        x_min, x_max = self._x_range()
        x_days = (x_max - x_min).days
        if x_days <= 0:
            return None
        visible = [r for r in self.rates if x_min <= r[0] <= x_max] \
            or self.rates
        y_step, y_max = compute_y_axis(
            Y_HEADROOM * max(max(r[3], r[4]) for r in visible), integer=True)
        return PlotScale(plot, x_min, x_days, y_max), x_max, y_step

    def _do_paint(self):
        painter = self._begin_painting()
        painter.setRenderHint(RENDER_ANTIALIASING, True)
        painter.setRenderHint(RENDER_TEXT_ANTIALIASING, True)
        painter.fillRect(self._lrect(), self.chrome['background'])

        if len(self.rates) < 2:
            painter.setPen(self.chrome['text'])
            painter.drawText(self._lrect(), ALIGN_CENTER, _("No data"))
            painter.end()
            return

        plot = self._plot_rect()
        fit = self._scale(plot)
        if fit is None:
            painter.end()
            return
        scale, x_max, y_step = fit

        self._draw_header(painter, plot)
        self._axes.draw(painter, scale, x_max, scale.y_max, y_step,
                        self.chrome, y_title=_("Books per month"))

        painter.save()
        painter.setClipRect(plot)
        self._draw_outliers(painter, scale)
        if self.target is not None:
            self._draw_target(painter, scale)
        self._draw_balance(painter, scale)
        background = self.chrome['background']
        self._series.draw_series(painter, scale, self.rates, index=3,
                                 color=self.color_added, width=2.5,
                                 marker=MARKER_BACKLOG,
                                 marker_fill=background)
        self._series.draw_series(painter, scale, self.rates, index=4,
                                 color=self.color_read, width=2.5,
                                 marker=MARKER_READ, marker_fill=background)
        painter.restore()

        entries = [
            (_("Added (12-month average)"), self.color_added, PEN_SOLID,
             MARKER_BACKLOG),
            (_("Read (12-month average)"), self.color_read, PEN_SOLID,
             MARKER_READ),
            (_("TBR shrinking (more read than added)"),
             with_alpha(self.color_read, FILL_ALPHA), None),
            (_("TBR growing (more added than read)"),
             with_alpha(self.color_added, FILL_ALPHA), None),
        ]
        if self.outlier_days:
            entries.append((_("Outlier month (far above the usual)"),
                            self.color_outlier, None))
        if self.target is not None:
            entries.append((_("Target purchase rate (≤ {target})").format(
                target=self._number(self.target)),
                self.color_target, PEN_DASH))
        self._legend.draw_entries(painter, plot, entries, self.chrome)

        painter.end()

    def _draw_outliers(self, painter, scale):
        """A strip behind every outlier month, one month wide."""
        plot = scale.plot
        half = timedelta(days=OUTLIER_HALF_DAYS)
        painter.setPen(QPen(PEN_NOPEN))
        painter.setBrush(self.color_outlier)
        for day in self.outlier_days:
            left = scale.date_to_x(day - half)
            right = scale.date_to_x(day + half)
            painter.drawRect(QRectF(left, plot.top(), right - left,
                                    plot.height()))

    def _draw_target(self, painter, scale):
        """Dashed horizontal line at the target purchase rate."""
        y = scale.value_to_y(self.target)
        pen = QPen(self.color_target, 2)
        pen.setStyle(PEN_DASH)
        painter.setPen(pen)
        plot = scale.plot
        painter.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))

    def _draw_header(self, painter, plot):
        years = dict(TIME_RANGES).get(self.time_range)
        if years is None:
            title = _("Books added vs. read per month")
        else:
            title = _("Books added vs. read per month, last {years} "
                      "years").format(years=years)
        font = QFont()
        font.setPointSize(14)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(self.chrome['text'])
        painter.drawText(QRectF(plot.left(), 15, plot.width(), 30),
                         ALIGN_CENTER, title)

        recent = self.rates[-SUMMARY_MONTHS:]
        added = sum(r[1] for r in recent)
        read = sum(r[2] for r in recent)
        text = _("Last 12 months: {added} added · {read} read · "
                 "TBR {change}").format(added=added, read=read,
                                        change='{:+d}'.format(added - read))
        font = QFont()
        font.setPointSize(11)
        painter.setFont(font)
        painter.setPen(self.chrome['muted'])
        painter.drawText(QRectF(plot.left(), 50, plot.width(), 22),
                         ALIGN_CENTER, text)

        y = 72
        painter.setPen(self.chrome['text'])
        if self._has_adherence():
            painter.drawText(QRectF(plot.left(), y, plot.width(), 22),
                             ALIGN_CENTER,
                             adherence_text(self.adherence, _,
                                            self.decimal_sep))
            y += 22

    def _draw_balance(self, painter, scale):
        """Shades the area between the two averages: read color where
        more is read than added, added color where it is the other way
        round. Segments that cross are split at the crossing."""
        shrink = with_alpha(self.color_read, FILL_ALPHA)
        grow = with_alpha(self.color_added, FILL_ALPHA)
        painter.setPen(QPen(PEN_NOPEN))

        def point(row, index):
            return QPointF(scale.date_to_x(row[0]),
                           scale.value_to_y(row[index]))

        for a, b in zip(self.rates, self.rates[1:]):
            d_a = a[4] - a[3]
            d_b = b[4] - b[3]
            pa_add, pa_read = point(a, 3), point(a, 4)
            pb_add, pb_read = point(b, 3), point(b, 4)
            if d_a * d_b >= 0:
                painter.setBrush(shrink if d_a + d_b > 0 else grow)
                painter.drawPolygon(QPolygonF(
                    [pa_add, pb_add, pb_read, pa_read]))
                continue
            t = d_a / (d_a - d_b)
            cross = QPointF(pa_add.x() + t * (pb_add.x() - pa_add.x()),
                            pa_add.y() + t * (pb_add.y() - pa_add.y()))
            painter.setBrush(shrink if d_a > 0 else grow)
            painter.drawPolygon(QPolygonF([pa_add, cross, pa_read]))
            painter.setBrush(shrink if d_b > 0 else grow)
            painter.drawPolygon(QPolygonF([cross, pb_add, pb_read]))

    # ------------------------------------------------------------------
    # Tooltips
    # ------------------------------------------------------------------
    def _number(self, value):
        return format_number(value, 1, self.decimal_sep)

    def mouseMoveEvent(self, event):
        if len(self.rates) < 2:
            return
        pos = _cursor_pos(event)
        plot = self._plot_rect()
        fit = self._scale(plot)
        if fit is None or not plot.contains(pos):
            QToolTip.hideText()
            return
        scale = fit[0]

        best = nearest_by_x(self.rates, lambda row: scale.date_to_x(row[0]),
                            pos.x(), TOOLTIP_RADIUS)
        if best is None:
            QToolTip.hideText()
            return

        QToolTip.showText(_global_pos(event), self._month_text(best), self)

    def _month_text(self, row):
        text = _("{month}\nAdded: {added} (average {added_avg})\n"
                 "Read: {read} (average {read_avg})").format(
            month=row[0].strftime('%m/%Y'),
            added=row[1], added_avg=self._number(row[3]),
            read=row[2], read_avg=self._number(row[4]))
        if row[0] in self.outlier_days:
            text += "\n" + _("Outlier: far above the usual month")
        return text

    # ------------------------------------------------------------------
    # Keyboard and table
    # ------------------------------------------------------------------
    def _kb_count(self):
        if len(self.rates) < 2 or self._scale(self._plot_rect()) is None:
            return 0
        return len(self.rates)

    def _kb_valid(self, index):
        x_min, x_max = self._x_range()
        return x_min <= self.rates[index][0] <= x_max

    def _kb_text(self, index):
        return self._month_text(self.rates[index])

    def _kb_marker(self, index):
        plot = self._plot_rect()
        scale = self._scale(plot)[0]
        x = scale.date_to_x(self.rates[index][0])
        return QRectF(x - 6, plot.top(), 12, plot.height())

    def table_headers(self):
        return [_("Month"), _("Added"), _("Read"),
                _("Added (12-month average)"), _("Read (12-month average)"),
                _("Outlier")]

    def table_rows(self):
        return [[(row[0].strftime('%m/%Y'), row[0].toordinal()),
                 row[1], row[2],
                 (self._number(row[3]), row[3]),
                 (self._number(row[4]), row[4]),
                 _("Yes") if row[0] in self.outlier_days else _("No")]
                for row in self.rates]


class RatesChartDialog(QDialog):
    """Dialog with the rates chart, time range, export buttons and Close."""

    def __init__(self, rates, decimal_sep='.', parent=None, colors=None,
                 time_range='all', on_time_range_changed=None, target=None,
                 adherence=None):
        super().__init__(parent)
        self.setWindowTitle(_("Purchase rate vs. reading rate"))
        self.resize(*scaled_size(1200, 750))

        layout = QVBoxLayout(self)
        self.chart = RatesChartWidget(rates, decimal_sep, self,
                                      colors=colors, time_range=time_range,
                                      target=target, adherence=adherence)
        layout.addWidget(self.chart, 1)
        add_hint(layout, _(
            "Keyboard: Tab to the chart, ←/→ move through the months, "
            "Page Up/Down jump a year, Home/End go to the first and last "
            "month."))

        row = QHBoxLayout()
        add_time_range_box(self, row, self.chart, time_range,
                           on_time_range_changed)
        add_table_button(row, self.chart)
        add_export_buttons(row, self.chart, 'rates')
        row.addStretch()
        btn = QPushButton(_("&Close"))
        btn.clicked.connect(self.reject)
        row.addWidget(btn)
        layout.addLayout(row)
