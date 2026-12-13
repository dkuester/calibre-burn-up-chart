"""Tests for the Qt-free keyboard rules of the charts."""

import chart_keys as ck
import pytest


@pytest.mark.parametrize("name, shift, expected", [
    ("Left", False, ck.PREV), ("Right", False, ck.NEXT),
    ("Left", True, ck.PAN_LEFT), ("Right", True, ck.PAN_RIGHT),
    ("Up", False, ck.PREV), ("Down", False, ck.NEXT),
    ("Home", False, ck.FIRST), ("End", False, ck.LAST),
    ("PageUp", False, ck.PAGE_PREV), ("PageDown", False, ck.PAGE_NEXT),
    ("Return", False, ck.ACTIVATE), ("Enter", False, ck.ACTIVATE),
    ("Space", False, ck.ACTIVATE),
    ("+", False, ck.ZOOM_IN), ("=", False, ck.ZOOM_IN),
    ("-", False, ck.ZOOM_OUT), ("0", False, ck.RESET),
    ("Escape", False, None), ("Tab", False, None), ("a", False, None),
])
def test_key_command(name, shift, expected):
    assert ck.key_command(name, shift) == expected


def test_moves_are_a_subset_of_the_commands():
    assert ck.ACTIVATE not in ck.MOVES
    assert ck.PREV in ck.MOVES and ck.PAGE_NEXT in ck.MOVES


def test_nothing_selectable_gives_none():
    assert ck.move_index(None, 0, ck.NEXT) is None
    assert ck.move_index(2, 5, ck.NEXT, valid=lambda i: False) is None


def test_start_from_nothing():
    assert ck.move_index(None, 5, ck.NEXT) == 0
    assert ck.move_index(None, 5, ck.PAGE_NEXT) == 0
    assert ck.move_index(None, 5, ck.PREV) == 4
    assert ck.move_index(None, 5, ck.PAGE_PREV) == 4


def test_a_selection_that_is_not_selectable_counts_as_nothing():
    assert ck.move_index(1, 5, ck.NEXT, valid=lambda i: i != 1) == 0


def test_steps_stop_at_the_ends():
    assert ck.move_index(0, 5, ck.PREV) == 0
    assert ck.move_index(4, 5, ck.NEXT) == 4
    assert ck.move_index(2, 5, ck.NEXT) == 3
    assert ck.move_index(2, 5, ck.PREV) == 1


def test_first_and_last():
    assert ck.move_index(2, 5, ck.FIRST) == 0
    assert ck.move_index(2, 5, ck.LAST) == 4


def test_empty_items_are_skipped():
    filled = {0, 3, 4, 8}

    def valid(i):
        return i in filled

    assert ck.move_index(0, 9, ck.NEXT, valid) == 3
    assert ck.move_index(8, 9, ck.PREV, valid) == 4
    assert ck.move_index(None, 9, ck.FIRST, valid) == 0
    assert ck.move_index(0, 9, ck.LAST, valid) == 8


def test_pages_move_by_a_year_and_stop_at_the_ends():
    assert ck.move_index(2, 40, ck.PAGE_NEXT) == 14
    assert ck.move_index(30, 40, ck.PAGE_NEXT) == 39
    assert ck.move_index(20, 40, ck.PAGE_PREV) == 8
    assert ck.move_index(5, 40, ck.PAGE_PREV) == 0
    assert ck.move_index(2, 40, ck.PAGE_NEXT, page=5) == 7
