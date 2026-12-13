"""
Shared chart helpers with no Qt or Calibre dependency.

Kept free of Qt imports on purpose, so the pure math (axis scaling,
view/zoom windows) is unit-testable outside Calibre. Imported flatly by
the test suite (see ``tests/conftest.py``) and as a package module by the
plugin code.
"""

import math
from collections import namedtuple
from datetime import date, timedelta

# Configurable series colors, light-theme defaults (hex strings).
DEFAULT_COLORS = {
    "total":    "#757575",
    "read":     "#0f5f54",
    "backlog":  "#e4572e",
    "goal":     "#264653",
    "stable":   "#c2620a",
    "soft":     "#3a86a8",
    "forecast": "#8338ec",
}

# Series colors tuned for a dark theme (higher luminance for contrast).
DARK_DEFAULT_COLORS = {
    "total":    "#b8b8b8",
    "read":     "#1a9a82",
    "backlog":  "#ffb0a0",
    "goal":     "#8fc3d9",
    "stable":   "#ffb066",
    "soft":     "#a5d8f0",
    "forecast": "#b18cf0",
}

# Non-configurable "chrome" (axis/grid/text/boxes) per theme. Values are
# hex strings except ``box_bg`` (an RGB tuple; alpha is applied at the
# QColor call site).
CHROME = {
    False: {
        "axis":   "#333333",
        "grid":   "#e0e0e0",
        "text":   "#222222",
        "border": "#cccccc",
        "muted":  "#555555",
        "error":  "#cc0000",
        "box_bg": (255, 255, 255),
    },
    True: {
        "axis":   "#b5b5b5",
        "grid":   "#404040",
        "text":   "#dddddd",
        "border": "#555555",
        "muted":  "#a0a0a0",
        "error":  "#ff6b6b",
        "box_bg": (58, 58, 58),
    },
}

# Fixed series colors for the reading-delay scatter chart (not user
# configurable), per theme.
DELAY_COLORS = {
    False: {
        "points": "#0f5f54",
        "median": "#264653",
        "mean":   "#c2620a",
    },
    True: {
        "points": "#1a9a82",
        "median": "#8fc3d9",
        "mean":   "#ffb066",
    },
}


# WCAG 1.4.11: lines and other graphics need this contrast to the background.
MIN_GRAPHIC_CONTRAST = 3.0


def low_contrast_keys(colors, background, minimum=MIN_GRAPHIC_CONTRAST):
    """Keys of ``colors`` (key -> ``#rrggbb``) whose contrast to
    ``background`` is below ``minimum``, in the order of ``colors``.
    Values that are not a valid color are skipped."""
    low = []
    for key, color in colors.items():
        try:
            ratio = contrast_ratio(color, background)
        except ValueError:
            continue
        if ratio < minimum:
            low.append(key)
    return low


def relative_luminance(hex_color):
    """WCAG relative luminance (0..1) of a ``#rrggbb`` color."""
    value = hex_color.lstrip("#")
    channels = []
    for i in (0, 2, 4):
        c = int(value[i:i + 2], 16) / 255.0
        channels.append(c / 12.92 if c <= 0.03928
                        else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def contrast_ratio(color_a, color_b):
    """WCAG contrast ratio (1..21) between two ``#rrggbb`` colors."""
    high, low = sorted((relative_luminance(color_a),
                        relative_luminance(color_b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def is_dark_background(rgb):
    """True if the (r, g, b) background is dark (needs light chrome)."""
    r, g, b = rgb
    luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    return luminance < 0.5


def chrome_colors(rgb):
    """Chrome palette (axis/grid/text/boxes) for a background color."""
    return CHROME[is_dark_background(rgb)]


def delay_colors(rgb):
    """Fixed series colors for the delay chart, for a background color."""
    return DELAY_COLORS[is_dark_background(rgb)]


def resolve_series_colors(dark, overrides):
    """Series colors as hex, from theme defaults plus explicit overrides.

    ``overrides`` maps key -> hex, or '' (empty = follow theme).
    """
    defaults = DARK_DEFAULT_COLORS if dark else DEFAULT_COLORS
    resolved = {}
    for key, default_hex in defaults.items():
        hex_val = (overrides or {}).get(key) or default_hex
        resolved[key] = hex_val
    return resolved


def valid_series_colors(dark, overrides, is_valid):
    """Like :func:`resolve_series_colors`, but an override that
    ``is_valid(hex)`` rejects is replaced by the theme default."""
    defaults = DARK_DEFAULT_COLORS if dark else DEFAULT_COLORS
    resolved = resolve_series_colors(dark, overrides)
    return {key: hex_val if is_valid(hex_val) else defaults[key]
            for key, hex_val in resolved.items()}


def all_colors_are_light_defaults(stored):
    """True if every stored series color equals the light-theme default.

    ``stored`` maps color key -> resolved value (after config defaults),
    so ``''`` means "follow theme, not yet set". True only when the user
    never customized a color (all values still the old light defaults).
    """
    return all(stored.get(k) == DEFAULT_COLORS[k] for k in DEFAULT_COLORS)


MAX_FONT_SCALE = 2.0


def font_scale(app_point_size, system_point_size):
    """How much larger than the system default the application text is
    (a larger font set in calibre or the system), 1.0 to ``MAX_FONT_SCALE``.
    The charts zoom with it (WCAG 1.4.4); never below 1, so the default
    look stays as it is."""
    if app_point_size <= 0 or system_point_size <= 0:
        return 1.0
    return round(min(max(app_point_size / system_point_size, 1.0),
                     MAX_FONT_SCALE), 2)


# Marker shapes that tell the main series apart without color (WCAG 1.4.1).
MARKER_TOTAL = 'square'
MARKER_READ = 'circle'
MARKER_BACKLOG = 'diamond'

# About this many markers along a line (fewer if it has fewer points).
MARKER_COUNT = 10


def marker_indexes(xs, left, right, count=MARKER_COUNT):
    """Indexes of the points to put a marker on: the ones with
    ``left <= x <= right``, evenly spread to at most ``count``, always
    including the last visible one."""
    visible = [i for i, x in enumerate(xs) if left <= x <= right]
    if len(visible) <= count:
        return visible
    step = (len(visible) - 1) / (count - 1)
    picked = sorted({visible[round(k * step)] for k in range(count)})
    return picked


def nice_step(max_value, integer=False):
    """A "nice" tick step (1/2/2.5/5 x 10^n) for a value axis.

    ``integer=True`` is for axes that count books: only whole steps of
    1/2/5 x 10^n, so every tick label is a whole number.
    """
    if max_value <= 0:
        return 1
    raw = max_value / 5.0
    magnitude = 10 ** math.floor(math.log10(raw))
    factors = (1, 2, 5, 10) if integer else (1, 2, 2.5, 5, 10)
    for factor in factors:
        step = factor * magnitude
        if step >= raw:
            return max(step, 1) if integer else step
    return 10 * magnitude  # pragma: no cover  (factor=10 always returns)


def compute_y_axis(max_value, integer=False):
    """(tick step, rounded-up axis maximum) for a value axis."""
    if max_value <= 0:
        return 1, 1
    step = nice_step(max_value, integer)
    y_max = math.ceil(max_value / step) * step
    return step, y_max


def axis_ticks(y_max, step):
    """Tick values 0, step, 2*step, … up to ``y_max`` (computed by index,
    so no floating-point error accumulates)."""
    count = int(y_max / step + 1e-9)
    return [i * step for i in range(count + 1)]


def tick_decimals(step):
    """Decimals needed to label ticks ``step`` apart (0 for whole steps,
    2 for 0.25, …)."""
    for decimals in range(4):
        scaled = step * 10 ** decimals
        if abs(scaled - round(scaled)) < 1e-9:
            return decimals
    return 3


def format_number(value, decimals, decimal_sep='.'):
    """``value`` with ``decimals`` decimals and the locale's separator."""
    return '{:.{}f}'.format(value, decimals).replace('.', decimal_sep)


def year_tick_step(year_span):
    """Year-marker interval for an x-axis spanning ``year_span`` years."""
    if year_span <= 5:
        return 1
    if year_span <= 15:
        return 2
    if year_span <= 40:
        return 5
    return 10


# A zoom/pan window: [x_min, x_max] date range plus the y-axis maximum.
View = namedtuple('View', ['x_min', 'x_max', 'y_max'])


def zoom_view(x_min, x_max, y_max, fit_x_min, fit_x_max, fit_y_max, fx,
              factor, min_window_days=30):
    """New (x_min, x_max, y_max) after zooming by ``factor`` around ``fx``.

    ``factor`` > 1 zooms in (narrower range); < 1 zooms out. ``fx`` is the
    cursor position as a fraction of the plot width (0 = left, 1 = right).
    The window is clamped to the fit range and never zooms out beyond it.
    """
    full_x_days = (fit_x_max - fit_x_min).days
    if full_x_days <= 0:
        return View(x_min, x_max, y_max)

    fx = min(max(fx, 0.0), 1.0)
    x_days = (x_max - x_min).days
    new_x_days = x_days / factor
    min_x_days = min(min_window_days, full_x_days)
    new_x_days = max(min(new_x_days, full_x_days), min_x_days)

    if new_x_days >= full_x_days:
        new_x_min, new_x_max = fit_x_min, fit_x_max
    else:
        anchor_ord = x_min.toordinal() + fx * x_days
        new_x_min_ord = round(anchor_ord - fx * new_x_days)
        new_x_min = date.fromordinal(new_x_min_ord)
        new_x_max = date.fromordinal(new_x_min_ord + round(new_x_days))
        if new_x_min < fit_x_min:
            new_x_min = fit_x_min
            new_x_max = date.fromordinal(new_x_min.toordinal()
                                         + round(new_x_days))
        if new_x_max > fit_x_max:
            new_x_max = fit_x_max
            new_x_min = date.fromordinal(new_x_max.toordinal()
                                         - round(new_x_days))

    new_y_max = max(y_max / factor, 1.0)
    if new_y_max > fit_y_max:
        new_y_max = fit_y_max

    return View(new_x_min, new_x_max, new_y_max)


def pan_view(x_min, x_max, y_max, fit_x_min, fit_x_max, shift_days):
    """(x_min, x_max, y_max) shifted horizontally by ``shift_days``,
    clamped to the fit range. The window width and y_max are unchanged."""
    new_x_min = x_min + timedelta(days=shift_days)
    new_x_max = x_max + timedelta(days=shift_days)

    if new_x_min < fit_x_min:
        drift = (fit_x_min - new_x_min).days
        new_x_min = fit_x_min
        new_x_max = new_x_max + timedelta(days=drift)
    if new_x_max > fit_x_max:
        drift = (new_x_max - fit_x_max).days
        new_x_max = fit_x_max
        new_x_min = new_x_min - timedelta(days=drift)

    return View(new_x_min, new_x_max, y_max)


def export_filename(kind, today=None):
    """Suggested file name for a PNG export, e.g.
    ``reading-progress-burn-up-2026-10-26.png``."""
    if today is None:
        today = date.today()
    return 'reading-progress-{}-{}.png'.format(kind, today.isoformat())


def ensure_png_suffix(path):
    """``path`` with a ``.png`` suffix (kept if already present, any case)."""
    if path.lower().endswith('.png'):
        return path
    return path + '.png'


# Selectable time ranges of the burn-up chart: (config key, years).
# None = everything from the first snapshot up to the target date.
TIME_RANGES = (('all', None), ('5y', 5), ('2y', 2))


def years_before(day, years):
    """``day`` shifted back by ``years``; Feb 29 becomes Feb 28."""
    try:
        return day.replace(year=day.year - years)
    except ValueError:
        return day.replace(year=day.year - years, day=28)


def fit_x_range(first, today, target, range_key):
    """(x_min, x_max) of the unzoomed burn-up chart for ``range_key``.

    'all' (and any unknown key) spans ``first`` … ``target``. A limited
    range covers the last N years up to ``today``, but never starts
    before ``first``.
    """
    years = dict(TIME_RANGES).get(range_key)
    if years is None:
        return first, target
    return max(first, years_before(today, years)), today


def visible_y_max(rows, x_min, x_max):
    """Largest total/read/backlog value of the rows within
    [x_min, x_max]; all rows count if none fall inside."""
    visible = [r for r in rows if x_min <= r[0] <= x_max] or rows
    return max(max(r[1], r[2], r[3]) for r in visible)


def delay_unit(max_days):
    """Y unit of the delay chart for the largest delay in days.

    :return: ``(unit, factor)`` – 'days', 'months' or 'years' and the
        factor converting days into that unit.
    """
    if max_days <= 90:
        return 'days', 1.0
    if max_days <= 730:
        return 'months', 1.0 / 30.44
    return 'years', 1.0 / 365.25


def covered_points(rect, polylines, step=5.0):
    """How many points of ``polylines`` (lists of ``(x, y)`` pixels),
    sampled every ``step`` pixels along each segment, lie in ``rect``
    ``(left, top, right, bottom)``."""
    left, top, right, bottom = rect
    count = 0
    for line in polylines:
        for (x1, y1), (x2, y2) in zip(line, line[1:]):
            steps = max(1, int(math.hypot(x2 - x1, y2 - y1) / step))
            for i in range(steps + 1):
                x = x1 + (x2 - x1) * i / steps
                y = y1 + (y2 - y1) * i / steps
                if left <= x <= right and top <= y <= bottom:
                    count += 1
    return count


def legend_on_left(left_rect, right_rect, polylines):
    """Whether a legend box goes to the top left corner (``left_rect``)
    rather than the top right one: unless it hides more of
    ``polylines`` there (see :func:`covered_points`)."""
    return (covered_points(left_rect, polylines)
            <= covered_points(right_rect, polylines))
