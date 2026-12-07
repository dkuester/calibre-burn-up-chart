"""Qt-/Calibre-free geometry and hit-testing of the chart dialogs.

The dialogs draw with QPainter; what they compute around it (scales, the
point under the mouse, zoom and pan arithmetic, click detection) lives
here so it is unit-testable. This module must not import ``calibre`` or
``qt`` – tests import it flat (see ``tests/conftest.py``).
"""

import math
from datetime import timedelta

try:  # pragma: no cover - only inside calibre (plugin namespace)
    from calibre_plugins.readingprogress import export_reading_status as ers
    from calibre_plugins.readingprogress.chart_common import (
        View,
        compute_y_axis,
    )
    from calibre_plugins.readingprogress.report import pace_table
except ImportError:  # tests import the modules flat
    import export_reading_status as ers
    from chart_common import View, compute_y_axis
    from report import pace_table


class PlotScale:
    """Maps data coordinates to pixel coordinates.

    ``plot`` is a rectangle with ``left()``, ``width()``, ``height()`` and
    ``bottom()`` (a ``QRectF``).
    """

    def __init__(self, plot, x_min, x_days, y_max):
        self.plot = plot
        self.x_min = x_min
        self.x_days = x_days
        self.y_max = y_max

    def date_to_x(self, date):
        days = (date - self.x_min).days
        return self.plot.left() + self.plot.width() * days / self.x_days

    def value_to_y(self, value):
        return self.plot.bottom() - self.plot.height() * value / self.y_max


def nearest_by_x(items, x_of, x, radius):
    """The item whose ``x_of(item)`` is nearest to ``x`` and closer than
    ``radius``, or ``None``. The first of equally near items wins."""
    best, best_dist = None, radius
    for item in items:
        dist = abs(x_of(item) - x)
        if dist < best_dist:
            best, best_dist = item, dist
    return best


def nearest_by_xy(items, pos_of, x, y, radius):
    """The item whose ``pos_of(item)`` (an ``(x, y)`` pair) is nearest to
    ``(x, y)`` and closer than ``radius``, or ``None``."""
    best, best_dist = None, radius
    for item in items:
        px, py = pos_of(item)
        dist = math.hypot(px - x, py - y)
        if dist < best_dist:
            best, best_dist = item, dist
    return best


def fit_view(x_first, x_last, max_value, y_factor, integer, margin_share):
    """The :class:`View` showing everything from ``x_first`` to
    ``x_last`` with a margin of ``margin_share`` (at least a day) on both
    sides and a nice y axis for ``max_value * y_factor`` (at least 1)."""
    margin = timedelta(days=max(1, int((x_last - x_first).days
                                       * margin_share)))
    _step, y_max = compute_y_axis(max(max_value, 1) * y_factor,
                                  integer=integer)
    return View(x_first - margin, x_last + margin, y_max)


def cursor_fraction(x, left, width):
    """Where ``x`` lies between ``left`` and ``left + width`` as 0..1."""
    return min(max((x - left) / width, 0.0), 1.0)


def pan_shift_days(dx, x_days, plot_width):
    """Days the view moves for a mouse drag of ``dx`` pixels (dragging
    right shows earlier days), or ``None`` without a usable axis."""
    if plot_width <= 0 or x_days <= 0:
        return None
    return -dx * x_days / plot_width


def is_click(press, release, slop):
    """True if the mouse moved less than ``slop`` pixels (x and y
    together) between ``press`` and ``release`` (objects with ``x()`` and
    ``y()``)."""
    moved = abs(release.x() - press.x()) + abs(release.y() - press.y())
    return moved < slop


def slot_index(offset, slot_size, count):
    """Index of the slot ``offset`` pixels into a row of ``count`` slots,
    or ``None`` outside it."""
    if count <= 0 or slot_size <= 0 or offset < 0:
        return None
    index = int(offset / slot_size)
    return index if index < count else None


def span_at(x, spans):
    """The key of the ``(key, x0, x1)`` span with ``x0 <= x < x1``."""
    for key, x0, x1 in spans:
        if x0 <= x < x1:
            return key
    return None


def percent_text(part, whole, decimal_sep):
    """``part`` of ``whole`` in whole percent, or an en dash without a
    ``whole``."""
    if not whole:
        return "–"
    return "{:.0f}".format(100 * part / whole).replace(".", decimal_sep)


def column_widths(width_of, columns, rows):
    """Pixel width of each pace-table column: the widest header or cell.
    ``width_of(text)`` measures a text; ``rows`` are ``(label, cells)``."""
    return [max([width_of(columns[j])] + [width_of(row[1][j])
                                          for row in rows])
            for j in range(len(columns))]


def table_width(width_of, columns, rows, gap):
    """Total pixel width of the pace table with ``gap`` between the label
    and the columns."""
    label_w = max(width_of(row[0]) for row in rows)
    col_w = column_widths(width_of, columns, rows)
    return label_w + gap + sum(col_w) + gap * (len(columns) - 1)


def pace_table_data(tr, rows, rates, target_date, reduction_factor,
                    target_buy_rate, decimal_sep):
    """``(columns, table_rows)`` for the burn-up header (see
    ``report.pace_table``), or ``(None, None)`` without usable data. Each
    goal is named once; the target date is only in the chart title."""
    goals = ers.pace_goals(rows, rates, target_date, reduction_factor,
                           target_buy_rate)
    if not goals:
        return None, None
    return pace_table(tr, goals, target_buy_rate, decimal_sep)
