"""Qt-/Calibre-free config defaults and one-time migrations.

Extracted from ``main._setup_config`` so they are unit-testable outside
Calibre. This module must not import ``calibre`` or ``qt`` – tests import it
flat (see ``tests/conftest.py``). ``main.py`` runs it at import (plugin
activation), NOT ``__init__.py``: ``calibre-customize -b`` executes
``__init__.py`` in a context where sibling imports resolve to the
*installed* plugin.
"""

try:  # pragma: no cover - only inside calibre (plugin namespace)
    from calibre_plugins.readingprogress.chart_common import (
        DEFAULT_COLORS,
        all_colors_are_light_defaults,
    )
    from calibre_plugins.readingprogress.config_helpers import (
        DEFAULT_GENRE_COLUMN,
        DEFAULT_LOAN_COLUMN,
        DEFAULT_LOAN_VALUES,
        migrate_legacy_keys,
    )
except ImportError:  # tests import the modules flat
    from chart_common import DEFAULT_COLORS, all_colors_are_light_defaults
    from config_helpers import (
        DEFAULT_GENRE_COLUMN,
        DEFAULT_LOAN_COLUMN,
        DEFAULT_LOAN_VALUES,
        migrate_legacy_keys,
    )

# Defaults of the legacy (German) config file, needed to read it
LEGACY_DEFAULTS = {
    "ziel_datum": "2050-09-04",
    "abbau_faktor": 0.5,
    "spalte_gelesen": "#gelesen",
    "spalte_last_read": "#last_read",
}

# Options of removed features (the reading-status settings): stored values
# are deleted once, so the settings file holds no dead keys
REMOVED_KEYS = ("status_column", "status_reading", "status_paused",
                "progress_column")


def config_defaults():
    """A fresh dict with the default of every option."""
    defaults = {
        "target_date": "2050-09-04",
        "reduction_factor": 0.5,
        "read_column": "#gelesen",
        "last_read_column": "#last_read",
        "pages_column": "pages",
        "target_buy_rate": None,
        "show_forecast": True,
        "time_range": "all",
        "show_status_tbr": True,
        "show_month_goal": True,
        "genre_column": DEFAULT_GENRE_COLUMN,
        # Borrowed books (Kindle Unlimited, library): read, but not stock
        "loan_enabled": False,
        "loan_column": DEFAULT_LOAN_COLUMN,
        "loan_source_column": "",
        "loan_values": DEFAULT_LOAN_VALUES,
        "loan_aliases": "",
        # Local counting of opened features: off unless the user turns it
        # on, never sent anywhere (see usage_stats.py)
        "count_usage": False,
        "usage_counts": {},
        # Forecast of each month, for the review (see forecast_review.py)
        "forecast_log": {},
        # Series names counted as one series: list of lists, first displayed
        "series_merge": [],
        "_migrated_keys": False,
        "_migrated_trim": False,
        "_migrated_colors_auto": False,
    }
    for color_key in DEFAULT_COLORS:
        defaults[f"color_{color_key}"] = ""   # "" = follow theme
    return defaults


def apply_defaults(config):
    """Sets every option's default on ``config`` (a JSONConfig)."""
    config.defaults.update(config_defaults())


def run_migrations(config, legacy_factory):
    """The one-time migrations.

    :param legacy_factory: no-argument callable returning the legacy
        German config; only called when that migration is still due.
    """
    if not config["_migrated_keys"]:
        legacy = legacy_factory()
        legacy.defaults.update(LEGACY_DEFAULTS)
        for new_key, value in migrate_legacy_keys(config, legacy).items():
            config[new_key] = value
        config["_migrated_keys"] = True

    # Reset colors to auto if none were ever customized.
    if not config["_migrated_colors_auto"]:
        stored = {k: config[f"color_{k}"] for k in DEFAULT_COLORS}
        if all_colors_are_light_defaults(stored):
            for k in DEFAULT_COLORS:
                config[f"color_{k}"] = ""
        config["_migrated_colors_auto"] = True

    # Delete the stored values of removed options (once).
    if not config["_migrated_trim"]:
        for key in REMOVED_KEYS:
            del config[key]
        config["_migrated_trim"] = True
