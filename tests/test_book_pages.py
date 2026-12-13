"""Tests for book_pages() and median_pages()."""

from datetime import date

import export_reading_status as ers

TODAY = date(2026, 6, 15)


def test_book_pages_keeps_only_positive_counts(make_db):
    db = make_db({
        1: {'pages': 300},
        2: {'pages': -1},      # calibre's "unknown" sentinel
        3: {'pages': 0},
        4: {'pages': None},
        5: {'pages': '250'},   # a text-typed custom column
        6: {'pages': 'x'},     # unusable value
    })
    assert ers.book_pages(db) == {1: 300, 5: 250}


def test_book_pages_uses_configured_column(make_db):
    db = make_db({1: {'#pagecount': 123}, 2: {'#pagecount': 0}})
    assert ers.book_pages(db, '#pagecount') == {1: 123}


def test_median_pages_odd_even_and_empty():
    assert ers.median_pages({}) is None
    assert ers.median_pages({1: 100}) == 100.0
    assert ers.median_pages({1: 100, 2: 300}) == 200.0
    assert ers.median_pages({1: 100, 2: 200, 3: 300}) == 200.0


