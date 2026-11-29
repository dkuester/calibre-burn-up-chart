"""Tests for the pages in the TBR."""

from datetime import datetime

import export_reading_status as ers


def _book(read, pages, added=datetime(2020, 1, 1)):
    return {"timestamp": added, "#gelesen": read, "pages": pages}


def test_tbr_pages_counts_known_pages_and_estimates_the_rest(make_db):
    books = {
        1: _book(False, 300), 2: _book(False, 100),
        3: _book(False, None),                      # unknown: the median
        4: _book(True, 200),                        # read: not in the TBR
        5: _book(True, 400),
    }
    result = ers.tbr_pages(make_db(books), "#gelesen")
    # known pages 200, 300, 100, 400 (all books) -> median 250
    assert result == {"books": 3, "known_books": 2, "known_pages": 400,
                      "median_pages": 250.0, "estimated_pages": 650.0}


def test_tbr_pages_leaves_out_books_without_a_date_added(make_db):
    books = {1: _book(False, 300), 2: _book(False, 500, added=None)}
    result = ers.tbr_pages(make_db(books), "#gelesen")
    assert result["books"] == 1 and result["known_pages"] == 300


def test_tbr_pages_custom_page_column_and_default_read_column(make_db):
    books = {1: {"timestamp": datetime(2020, 1, 1), "#gelesen": False,
                 "#pagecount": 220}}
    result = ers.tbr_pages(make_db(books), pages_column="#pagecount")
    assert result["known_pages"] == 220


def test_tbr_pages_is_none_without_page_counts_or_an_empty_tbr(make_db):
    no_pages = {1: _book(False, None), 2: _book(True, None)}
    assert ers.tbr_pages(make_db(no_pages), "#gelesen") is None
    all_read = {1: _book(True, 300)}
    assert ers.tbr_pages(make_db(all_read), "#gelesen") is None
