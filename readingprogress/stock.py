"""Qt-/Calibre-free choice of the stock view from the plugin's config.

``main._stock`` used to hold this; here it is unit-testable. This module
must not import ``calibre`` or ``qt`` – tests import it flat.
"""

import traceback

try:  # pragma: no cover - only inside calibre (plugin namespace)
    from calibre_plugins.readingprogress.config_helpers import (
        custom_column_types,
        usable_loan_columns,
    )
    from calibre_plugins.readingprogress.loans import (
        parse_aliases,
        parse_values,
        stock_view,
    )
except ImportError:  # tests import the modules flat
    from config_helpers import custom_column_types, usable_loan_columns
    from loans import parse_aliases, parse_values, stock_view


def stock_for_config(db_api, config, on_error=traceback.print_exc):
    """``db_api`` without the borrowed books (see ``loans.py``), or itself
    if the feature is off, not set up or fails: the figures then stay as
    they were.

    :param config: dict-like with the ``loan_*`` options
    :param on_error: called (no arguments, inside the handler) when
        building the view fails
    """
    if not config["loan_enabled"]:
        return db_api
    try:
        flag, source = usable_loan_columns(
            custom_column_types(db_api), config["loan_column"].strip(),
            config["loan_source_column"].strip())
        return stock_view(db_api, True, flag, source,
                          parse_values(config["loan_values"]),
                          parse_aliases(config["loan_aliases"]))
    except Exception:
        on_error()
        return db_api
