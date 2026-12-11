"""Config defaults and one-time migrations (config_setup.py).

Extracted from ``main._setup_config`` so they run without Calibre.
"""

import pytest
from chart_common import DEFAULT_COLORS
from config_helpers import (
    DEFAULT_GENRE_COLUMN,
    DEFAULT_LOAN_COLUMN,
    DEFAULT_LOAN_VALUES,
)
from config_setup import (
    REMOVED_KEYS,
    apply_defaults,
    config_defaults,
    run_migrations,
)


class FakeConfig:
    """Like calibre's JSONConfig: stored values fall back to defaults."""

    def __init__(self, stored=None):
        self.defaults = {}
        self.stored = dict(stored or {})

    def __getitem__(self, key):
        if key in self.stored:
            return self.stored[key]
        return self.defaults[key]

    def __setitem__(self, key, value):
        self.stored[key] = value

    def __delitem__(self, key):
        # like JSONConfig: a key that is not stored is no error
        self.stored.pop(key, None)


def test_defaults_of_every_option():
    d = config_defaults()
    assert d["target_date"] == "2050-09-04"
    assert d["reduction_factor"] == 0.5
    assert d["read_column"] == "#gelesen"
    assert d["last_read_column"] == "#last_read"
    assert d["pages_column"] == "pages"
    assert d["target_buy_rate"] is None
    assert d["show_forecast"] is True
    assert d["time_range"] == "all"
    assert d["show_status_tbr"] is True
    assert d["show_month_goal"] is True
    for removed in REMOVED_KEYS:
        assert removed not in d
    assert d["genre_column"] == DEFAULT_GENRE_COLUMN
    assert d["loan_enabled"] is False
    assert d["loan_column"] == DEFAULT_LOAN_COLUMN
    assert d["loan_source_column"] == ""
    assert d["loan_values"] == DEFAULT_LOAN_VALUES
    assert d["loan_aliases"] == ""
    assert d["count_usage"] is False
    assert d["usage_counts"] == {}
    assert d["forecast_log"] == {}
    assert d["series_merge"] == []
    assert d["_migrated_keys"] is False
    assert d["_migrated_colors_auto"] is False


def test_every_color_follows_the_theme_by_default():
    d = config_defaults()
    for key in DEFAULT_COLORS:
        assert d[f"color_{key}"] == ""


def test_defaults_are_fresh_copies():
    first = config_defaults()
    first["usage_counts"]["x"] = 1
    first["series_merge"].append(["a"])
    second = config_defaults()
    assert second["usage_counts"] == {}
    assert second["series_merge"] == []


def test_apply_defaults_fills_the_config():
    config = FakeConfig()
    apply_defaults(config)
    assert config.defaults == config_defaults()


def _legacy(values):
    legacy = FakeConfig()
    legacy.defaults.update(values)
    return legacy


LEGACY_DEFAULTS = {
    "ziel_datum": "2050-09-04",
    "abbau_faktor": 0.5,
    "spalte_gelesen": "#gelesen",
    "spalte_last_read": "#last_read",
}


def _prepared(stored=None):
    config = FakeConfig(stored)
    apply_defaults(config)
    return config


def test_legacy_keys_are_migrated_once():
    config = _prepared({"_migrated_colors_auto": True})
    legacy = _legacy(LEGACY_DEFAULTS)
    legacy.stored["ziel_datum"] = "2030-01-01"
    legacy.stored["abbau_faktor"] = 0.8
    calls = []

    def factory():
        calls.append(1)
        return legacy

    run_migrations(config, factory)
    assert config["target_date"] == "2030-01-01"
    assert config["reduction_factor"] == 0.8
    assert config["read_column"] == "#gelesen"
    assert config["last_read_column"] == "#last_read"
    assert config["_migrated_keys"] is True
    assert len(calls) == 1


def test_legacy_migration_is_skipped_when_done():
    config = _prepared({"_migrated_keys": True,
                        "_migrated_colors_auto": True,
                        "target_date": "2040-02-02"})

    def factory():
        raise AssertionError("legacy config must not be opened")

    run_migrations(config, factory)
    assert config["target_date"] == "2040-02-02"


def test_current_old_german_key_wins_over_legacy_file():
    config = _prepared({"_migrated_colors_auto": True,
                        "ziel_datum": "2033-03-03",
                        "abbau_faktor": 0.3,
                        "spalte_gelesen": "#r",
                        "spalte_last_read": "#l"})
    run_migrations(config, lambda: _legacy(LEGACY_DEFAULTS))
    assert config["target_date"] == "2033-03-03"
    assert config["reduction_factor"] == 0.3
    assert config["read_column"] == "#r"
    assert config["last_read_column"] == "#l"


@pytest.mark.parametrize("migrated_keys", [True, False])
def test_untouched_light_colors_are_reset_to_auto(migrated_keys):
    stored = {f"color_{k}": v for k, v in DEFAULT_COLORS.items()}
    stored["_migrated_keys"] = migrated_keys
    config = _prepared(stored)
    run_migrations(config, lambda: _legacy(LEGACY_DEFAULTS))
    for key in DEFAULT_COLORS:
        assert config[f"color_{key}"] == ""
    assert config["_migrated_colors_auto"] is True


def test_customized_colors_are_kept():
    stored = {f"color_{k}": v for k, v in DEFAULT_COLORS.items()}
    stored["color_read"] = "#123456"
    stored["_migrated_keys"] = True
    config = _prepared(stored)
    run_migrations(config, lambda: _legacy(LEGACY_DEFAULTS))
    assert config["color_read"] == "#123456"
    assert config["color_total"] == DEFAULT_COLORS["total"]
    assert config["_migrated_colors_auto"] is True


def test_color_migration_runs_only_once():
    stored = {f"color_{k}": v for k, v in DEFAULT_COLORS.items()}
    stored["_migrated_keys"] = True
    stored["_migrated_colors_auto"] = True
    config = _prepared(stored)
    run_migrations(config, lambda: _legacy(LEGACY_DEFAULTS))
    assert config["color_read"] == DEFAULT_COLORS["read"]


def test_removed_keys_are_the_status_settings():
    assert set(REMOVED_KEYS) == {"status_column", "status_reading",
                                 "status_paused", "progress_column"}


def test_dead_status_settings_are_deleted_once():
    config = _prepared({"_migrated_keys": True,
                        "_migrated_colors_auto": True,
                        "status_column": "#status",
                        "progress_column": "#progress",
                        "target_date": "2040-02-02"})
    run_migrations(config, lambda: _legacy(LEGACY_DEFAULTS))
    assert not set(REMOVED_KEYS) & set(config.stored)
    assert config["_migrated_trim"] is True
    assert config["target_date"] == "2040-02-02"
    # done once: a value stored later is not touched again
    config["status_column"] = "#again"
    run_migrations(config, lambda: _legacy(LEGACY_DEFAULTS))
    assert config.stored["status_column"] == "#again"


def test_migration_without_stored_status_keys_is_harmless():
    config = _prepared({"_migrated_keys": True,
                        "_migrated_colors_auto": True})
    run_migrations(config, lambda: _legacy(LEGACY_DEFAULTS))
    assert config["_migrated_trim"] is True
