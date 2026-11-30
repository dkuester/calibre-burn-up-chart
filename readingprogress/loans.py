"""
Borrowed books: Kindle Unlimited, Skoobe, Onleihe, library loans.

A borrowed book is a placeholder in calibre (date added = date read, no
file). It counts as read, but it was never bought and never in the TBR,
so it must leave the stock calculation completely: total, read, books
added, the rates, the forecast, the reading delay and the age of the TBR.
Taking it out of ``total`` only would make the TBR (total − read) too
small. :class:`StockView` therefore hides those books from every
calculation that reads the library through ``all_book_ids()``; the figures
that count every book read (books per year, year in review) use
:func:`full_library` to get the unfiltered library back.

A book counts as borrowed if its yes/no column is Yes **or** its source
column holds one of the configured values (case, surrounding spaces and
aliases do not matter). Nothing here writes to calibre; marking books is
done by the caller with :func:`candidates` and the user's confirmation.

Qt-/Calibre-free, so it is unit-testable (tests import it flat, see
``tests/conftest.py``).
"""

import re
from datetime import timedelta

try:        # inside calibre
    from calibre_plugins.readingprogress import export_reading_status as ers
except ImportError:      # the tests import the modules flat
    import export_reading_status as ers

def parse_values(text):
    """Source values from a text separated by commas, semicolons or
    lines; empty entries are dropped."""
    return [p.strip() for p in re.split(r"[,;\n]", text or "") if p.strip()]


def parse_aliases(text):
    """``{alias: value}`` from lines (or ``;``-separated parts) like
    ``KU = Kindle Unlimited``. Parts without ``=`` or with an empty side
    are ignored."""
    aliases = {}
    for part in re.split(r"[;\n]", text or ""):
        alias, sep, value = part.partition("=")
        if sep and alias.strip() and value.strip():
            aliases[alias.strip()] = value.strip()
    return aliases


def normalize(value):
    """Comparable form of a source: no case, one space between words."""
    return " ".join(str(value).casefold().split())


def source_values(values, aliases):
    """Set of normalized names that mean "borrowed": the values and the
    aliases that point to one of them."""
    wanted = {normalize(v) for v in values}
    wanted |= {normalize(a) for a, v in aliases.items()
               if normalize(v) in wanted}
    return wanted


def _flat(value):
    """The texts of a column value (a text, or a tuple of tags)."""
    if value is None:
        return ()
    if isinstance(value, (tuple, list, set)):
        return tuple(value)
    return (value,)


def loan_ids(db_api, flag_column="", source_column="", values=(),
             aliases=None):
    """Ids of the borrowed books, by the yes/no column or the source.

    A column that is empty (``""``) or that calibre does not return is
    skipped, so a half set-up configuration never breaks the figures.
    """
    ids = db_api.all_book_ids()
    found = set()
    if flag_column:
        flags = db_api.all_field_for(flag_column, ids)
        found |= {b for b in ids if flags.get(b) is True}
    if source_column and values:
        wanted = source_values(values, aliases or {})
        sources = db_api.all_field_for(source_column, ids)
        found |= {b for b in ids
                  if any(normalize(s) in wanted
                         for s in _flat(sources.get(b)))}
    return found


class StockView:
    """The library without the borrowed books.

    Forwards everything to ``db_api`` except ``all_book_ids()``, which
    leaves the borrowed ids out, so that every calculation built on it
    sees only the own stock. ``full`` is the real ``db_api``.
    """

    def __init__(self, db_api, hidden):
        self.full = db_api
        self.hidden = frozenset(hidden)

    def all_book_ids(self):
        return {b for b in self.full.all_book_ids()
                if b not in self.hidden}

    def all_field_for(self, field, ids):
        return self.full.all_field_for(field, ids)

    def __getattr__(self, name):
        return getattr(self.full, name)


def stock_view(db_api, enabled, flag_column="", source_column="",
               values=(), aliases=None):
    """``db_api`` itself when the feature is off or no book is borrowed,
    else a :class:`StockView` without the borrowed books."""
    if not enabled:
        return db_api
    hidden = loan_ids(db_api, flag_column, source_column, values, aliases)
    return StockView(db_api, hidden) if hidden else db_api


def full_library(db_api):
    """The unfiltered library, whatever :func:`stock_view` returned."""
    return getattr(db_api, "full", db_api)


def hidden_ids(db_api):
    """Ids hidden by :func:`stock_view` (empty without a view)."""
    return getattr(db_api, "hidden", frozenset())


def loans_by_year(db_api, read_column=None, last_read_column=None):
    """Borrowed books read per calendar year, by the same dating as
    :func:`export_reading_status.reads_by_year`.

    ``db_api`` is what :func:`stock_view` returned.
    :return: ``{year: [book ids]}``
    """
    hidden = hidden_ids(db_api)
    if not hidden:
        return {}
    years = ers.reads_by_year(full_library(db_api), read_column,
                              last_read_column)
    result = {}
    for year, kinds in years.items():
        ids = [b for b in kinds["known"] + kinds["estimated"]
               if b in hidden]
        if ids:
            result[year] = ids
    return result


def source_counts(db_api, source_column, values=(), aliases=None):
    """``[(value, book ids, counts as borrowed)]`` of a source column, the
    most books first, for the data quality check (spellings that belong
    together can then be seen). Empty values are left out."""
    wanted = source_values(values, aliases or {})
    ids = db_api.all_book_ids()
    sources = db_api.all_field_for(source_column, ids)
    by_value = {}
    for book_id in sorted(ids):
        for source in _flat(sources.get(book_id)):
            if source:
                by_value.setdefault(source, []).append(book_id)
    return sorted(((v, b, normalize(v) in wanted)
                   for v, b in by_value.items()),
                  key=lambda item: (-len(item[1]), item[0]))


def candidates(db_api, read_column=None, last_read_column=None,
               exclude=()):
    """Books that look like a placeholder for a borrowed book: read, added
    on the day they were last read (or one day before), without a file.

    Never marks anything; the user confirms the list.

    :param exclude: ids already counted as borrowed
    :return: ``[book ids]``, the oldest read date first
    """
    if read_column is None:
        read_column = ers.READ_COLUMN
    if last_read_column is None:
        last_read_column = ers.LAST_READ_COLUMN
    ids = db_api.all_book_ids()
    added_map = db_api.all_field_for("timestamp", ids)
    read_map = db_api.all_field_for(read_column, ids)
    last_read_map = db_api.all_field_for(last_read_column, ids)
    formats_map = db_api.all_field_for("formats", ids)
    found = []
    for book_id in ids:
        if book_id in exclude or read_map.get(book_id) is not True:
            continue
        added = ers.to_date(added_map.get(book_id))
        last_read = ers.to_date(last_read_map.get(book_id))
        if added is None or last_read is None:
            continue
        if formats_map.get(book_id):
            continue
        if timedelta(0) <= last_read - added <= timedelta(days=1):
            found.append((last_read, book_id))
    return [book_id for _day, book_id in sorted(found)]
