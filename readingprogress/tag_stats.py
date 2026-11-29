"""
Unread and read books per tag (or genre), for the "TBR by tag" dialog.

Qt-/Calibre-free: the caller passes calibre's ``new_api``, so the module
stays unit-testable (tests import it flat, see ``tests/conftest.py``).

A book has several tags, so a book is counted under each of its tags and
the bars do not add up to the number of books. The books counted are those
of the burn-up chart: with a date added; unread ones are the TBR.
"""

# Tags shown, and the fewest books a tag needs to be listed at all (a tag
# on one or two books says little about what piles up)
TOP_TAGS = 20
MIN_BOOKS = 5


def tag_values(value):
    """The tags of one book as a list of text: ``value`` is what calibre
    returns for the column – a tuple of tags, one text, or nothing."""
    if value is None:
        return []
    if isinstance(value, (tuple, list, set)):
        return [str(v).strip() for v in value
                if v is not None and str(v).strip()]
    text = str(value).strip()
    return [text] if text else []


def tag_breakdown(db_api, read_column, tag_field="tags", top=TOP_TAGS,
                  min_books=MIN_BOOKS):
    """The tags with the most unread books and their share of unread.

    :param tag_field: the field with the tags: calibre's own ``tags`` or a
        custom column of tags (e.g. a genre column)
    :raises KeyError: if ``tag_field`` does not exist in the library
    :return: dict with ``tags`` (the ``top`` tags with at least
        ``min_books`` books, most unread first: ``tag``, ``unread``,
        ``read``, ``total``, ``share`` – the unread share – and
        ``book_ids``, the unread books), ``tag_count`` (all tags),
        ``books`` and ``unread_books`` (counted books), ``untagged_books``,
        ``untagged_unread`` and ``average_share`` (unread books over all
        books, ``0.0`` for none).
    """
    ids = db_api.all_book_ids()
    added_map = db_api.all_field_for("timestamp", ids)
    read_map = db_api.all_field_for(read_column, ids)
    tag_map = db_api.all_field_for(tag_field, ids)

    unread_ids, read_count = {}, {}
    books = unread_books = untagged = untagged_unread = 0
    for book_id in ids:
        if added_map.get(book_id) is None:
            continue
        books += 1
        unread = read_map.get(book_id) is not True
        unread_books += unread
        tags = set(tag_values(tag_map.get(book_id)))
        if not tags:
            untagged += 1
            untagged_unread += unread
        for tag in tags:
            if unread:
                unread_ids.setdefault(tag, []).append(book_id)
            else:
                read_count[tag] = read_count.get(tag, 0) + 1

    entries = []
    for tag in set(unread_ids) | set(read_count):
        unread = len(unread_ids.get(tag, []))
        read = read_count.get(tag, 0)
        if unread + read >= min_books:
            entries.append({"tag": tag, "unread": unread, "read": read,
                            "total": unread + read,
                            "share": unread / (unread + read),
                            "book_ids": unread_ids.get(tag, [])})
    entries.sort(key=lambda e: (-e["unread"], -e["total"], e["tag"].lower()))
    return {"tags": entries[:top],
            "tag_count": len(set(unread_ids) | set(read_count)),
            "books": books, "unread_books": unread_books,
            "untagged_books": untagged, "untagged_unread": untagged_unread,
            "average_share": unread_books / books if books else 0.0}
