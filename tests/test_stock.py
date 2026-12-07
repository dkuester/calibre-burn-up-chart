"""stock_for_config: the stock view chosen by the plugin's config."""

import loans as ln
from stock import stock_for_config

CONFIG_ON = {
    "loan_enabled": True,
    "loan_column": " #abo ",
    "loan_source_column": " #quelle ",
    "loan_values": "Kindle Unlimited",
    "loan_aliases": "KU = Kindle Unlimited",
}


class _Meta:
    def __init__(self, types):
        self.types = types

    def custom_field_keys(self):
        return list(self.types)

    def __getitem__(self, key):
        return {"datatype": self.types[key]}


def _db(make_db, types=None):
    db = make_db({
        1: {"#abo": True, "#quelle": None},
        2: {"#abo": False, "#quelle": "KU"},
        3: {"#abo": False, "#quelle": "Kauf"},
    })
    db.field_metadata = _Meta(
        {"#abo": "bool", "#quelle": "text"} if types is None else types)
    return db


def test_feature_off_returns_the_library_itself(make_db):
    db = _db(make_db)
    assert stock_for_config(db, {**CONFIG_ON, "loan_enabled": False}) is db


def test_borrowed_books_are_left_out(make_db):
    db = _db(make_db)
    stock = stock_for_config(db, CONFIG_ON)
    assert isinstance(stock, ln.StockView)
    assert stock.all_book_ids() == {3}
    assert ln.full_library(stock) is db


def test_only_the_flag_column(make_db):
    db = _db(make_db)
    stock = stock_for_config(
        db, {**CONFIG_ON, "loan_source_column": ""})
    assert stock.all_book_ids() == {2, 3}


def test_unknown_columns_leave_the_figures_alone(make_db):
    db = _db(make_db, types={})
    assert stock_for_config(db, CONFIG_ON) is db


def test_flag_column_of_wrong_type_is_ignored(make_db):
    db = _db(make_db, types={"#abo": "text", "#quelle": "text"})
    stock = stock_for_config(db, CONFIG_ON)
    assert stock.all_book_ids() == {1, 3}


def test_failure_returns_the_library_and_reports(make_db):
    db = _db(make_db)
    del db.field_metadata  # calibre call fails
    errors = []
    result = stock_for_config(db, CONFIG_ON, on_error=lambda: errors.append(1))
    assert result is db
    assert errors == [1]


def test_failure_prints_the_traceback_by_default(make_db, capsys):
    db = _db(make_db)
    del db.field_metadata
    assert stock_for_config(db, CONFIG_ON) is db
    assert "AttributeError" in capsys.readouterr().err
