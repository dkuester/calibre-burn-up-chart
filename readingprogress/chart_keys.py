"""Keyboard control of the charts (WCAG 2.1.1), without Qt.

Maps key names to chart commands and moves a cursor through a chart's
items (bars, months, points). The Qt side (``KeyboardChart`` in
``chart_dialog.py``) only translates ``QKeyEvent`` to a key name and
applies the result, so the rules here are unit-testable outside Calibre.
"""

PAGE = 12  # items a Page Up / Page Down moves (a year of months)

PREV = 'prev'
NEXT = 'next'
FIRST = 'first'
LAST = 'last'
PAGE_PREV = 'page_prev'
PAGE_NEXT = 'page_next'
ACTIVATE = 'activate'
ZOOM_IN = 'zoom_in'
ZOOM_OUT = 'zoom_out'
RESET = 'reset'
PAN_LEFT = 'pan_left'
PAN_RIGHT = 'pan_right'

MOVES = (PREV, NEXT, FIRST, LAST, PAGE_PREV, PAGE_NEXT)

_KEYS = {
    'Up': PREV, 'Down': NEXT,
    'Home': FIRST, 'End': LAST,
    'PageUp': PAGE_PREV, 'PageDown': PAGE_NEXT,
    'Return': ACTIVATE, 'Enter': ACTIVATE, 'Space': ACTIVATE,
    '+': ZOOM_IN, '=': ZOOM_IN, '-': ZOOM_OUT, '0': RESET,
}


def key_command(name, shift=False):
    """The command for the key called ``name`` (``'Left'``, ``'+'``, …),
    or None if the chart does not use it. Shift with Left/Right pans."""
    if name == 'Left':
        return PAN_LEFT if shift else PREV
    if name == 'Right':
        return PAN_RIGHT if shift else NEXT
    return _KEYS.get(name)


def move_index(current, count, command, valid=None, page=PAGE):
    """The cursor position after a move command.

    ``current`` is the present index (None = nothing selected), ``count``
    the number of items, ``valid(i)`` says whether item ``i`` can be
    selected (empty bars cannot). Returns None if no item can be
    selected, otherwise an index; the cursor stops at the ends.
    """
    indexes = [i for i in range(count) if valid is None or valid(i)]
    if not indexes:
        return None
    forward = command in (NEXT, FIRST, PAGE_NEXT)
    if command == FIRST:
        return indexes[0]
    if command == LAST:
        return indexes[-1]
    if current is None or current not in indexes:
        return indexes[0] if forward else indexes[-1]
    if command == NEXT:
        later = [i for i in indexes if i > current]
        return later[0] if later else current
    if command == PREV:
        earlier = [i for i in indexes if i < current]
        return earlier[-1] if earlier else current
    if command == PAGE_NEXT:
        later = [i for i in indexes if i >= current + page]
        return later[0] if later else indexes[-1]
    earlier = [i for i in indexes if i <= current - page]
    return earlier[-1] if earlier else indexes[0]
