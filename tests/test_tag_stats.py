"""Tests for the unread and read books per tag."""

from datetime import datetime

import pytest
import tag_stats as ts

ADDED = datetime(2020, 1, 1)


def _book(tags, read, added=ADDED):
    return {"timestamp": added, "#gelesen": read, "tags": tags}


def _books():
    return {
        1: _book(("Fantasy", "Epic"), False),
        2: _book(("Fantasy",), False),
        3: _book(("Fantasy", "Horror"), True),
        4: _book(("Horror",), False),
        5: _book((), False),                          # untagged, unread
        6: _book(None, True),                         # untagged, read
        7: _book(("Fantasy",), False, added=None),    # no date: not counted
        8: _book(("Fantasy", "Fantasy"), False),      # a tag twice: once
    }


def test_tag_values():
    assert ts.tag_values(("A", " B ", "", None)) == ["A", "B"]
    assert ts.tag_values("Single") == ["Single"]
    assert ts.tag_values("  ") == []
    assert ts.tag_values(None) == []
    assert ts.tag_values(()) == []


def test_breakdown_counts_unread_and_read_per_tag(make_db):
    result = ts.tag_breakdown(make_db(_books()), "#gelesen", min_books=1)
    by_tag = {e["tag"]: e for e in result["tags"]}
    assert (by_tag["Fantasy"]["unread"], by_tag["Fantasy"]["read"]) == (3, 1)
    assert by_tag["Fantasy"]["total"] == 4
    assert by_tag["Fantasy"]["share"] == 0.75
    assert sorted(by_tag["Fantasy"]["book_ids"]) == [1, 2, 8]
    assert (by_tag["Horror"]["unread"], by_tag["Horror"]["read"]) == (1, 1)
    assert by_tag["Epic"]["share"] == 1.0
    assert result["tag_count"] == 3


def test_breakdown_totals_and_untagged_books(make_db):
    result = ts.tag_breakdown(make_db(_books()), "#gelesen", min_books=1)
    assert result["books"] == 7                       # book 7 has no date
    assert result["unread_books"] == 5
    assert result["untagged_books"] == 2
    assert result["untagged_unread"] == 1
    assert result["average_share"] == pytest.approx(5 / 7)


def test_breakdown_sorts_by_unread_then_total_then_name(make_db):
    books = {1: _book(("B", "A", "C", "D"), False),
             2: _book(("B", "A", "C"), False),
             3: _book(("A",), True), 4: _book(("A",), True),
             5: _book(("B",), True)}
    result = ts.tag_breakdown(make_db(books), "#gelesen", min_books=1)
    # unread: A 2, B 2, C 2, D 1; totals A 4, B 3, C 2 -> A, B, C, D
    assert [e["tag"] for e in result["tags"]] == ["A", "B", "C", "D"]
    tied = {1: _book(("b", "A"), False)}
    result = ts.tag_breakdown(make_db(tied), "#gelesen", min_books=1)
    assert [e["tag"] for e in result["tags"]] == ["A", "b"]


def test_breakdown_top_and_minimum_books(make_db):
    books = {i: _book(("Common", "Tag%d" % i), False) for i in range(1, 8)}
    result = ts.tag_breakdown(make_db(books), "#gelesen", top=3, min_books=2)
    assert [e["tag"] for e in result["tags"]] == ["Common"]  # others: 1 book
    assert result["tag_count"] == 8
    result = ts.tag_breakdown(make_db(books), "#gelesen", top=3, min_books=1)
    assert len(result["tags"]) == 3


def test_breakdown_custom_column_and_single_valued_text(make_db):
    books = {1: {"timestamp": ADDED, "#gelesen": False, "#genre": "Crime"},
             2: {"timestamp": ADDED, "#gelesen": True, "#genre": "Crime"},
             3: {"timestamp": ADDED, "#gelesen": False, "#genre": None}}
    result = ts.tag_breakdown(make_db(books), "#gelesen", "#genre",
                              min_books=1)
    assert [(e["tag"], e["unread"], e["read"]) for e in result["tags"]] == [
        ("Crime", 1, 1)]
    assert result["untagged_books"] == 1


def test_breakdown_empty_library(make_db):
    result = ts.tag_breakdown(make_db({}), "#gelesen")
    assert result["tags"] == [] and result["books"] == 0
    assert result["average_share"] == 0.0
