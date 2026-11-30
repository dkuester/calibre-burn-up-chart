"""Qt-/Calibre-free config and locale helpers.

Extracted from ``__init__.py``/``main.py`` so the migration and locale
logic is unit-testable outside Calibre. This module must not import
``calibre`` or ``qt`` – tests import it flat (see ``tests/conftest.py``).
"""

# Old German config keys from before the plugin was renamed (English).
LEGACY_KEY_MAP = {
    "target_date": "ziel_datum",
    "reduction_factor": "abbau_faktor",
    "read_column": "spalte_gelesen",
    "last_read_column": "spalte_last_read",
}


def date_format(language):
    """Locale date format for a Calibre UI language code ('de', 'en', …)."""
    return "%d.%m.%Y" if language == "de" else "%Y-%m-%d"


def decimal_separator(language):
    """Decimal separator for a Calibre UI language code."""
    return "," if language == "de" else "."


def migrate_legacy_keys(current, legacy):
    """Resolves each new key from its legacy German key.

    Prefers ``current``'s old key, falling back to ``legacy``. Both are
    dict-likes whose ``__getitem__`` raises ``KeyError`` for a missing
    key (plain ``dict`` and Calibre's ``JSONConfig`` both do).
    """
    result = {}
    for new_key, old_key in LEGACY_KEY_MAP.items():
        try:
            value = current[old_key]
        except KeyError:
            value = legacy[old_key]
        result[new_key] = value
    return result


# Composite column "Days in TBR" created from the settings dialog
DAYS_IN_TBR_LABEL = "days_in_tbr"


def days_in_tbr_template(read_column, last_read_column):
    """Calibre template for the "Days in TBR" composite column.

    Read books: days between adding and ``last_read_column`` (0 if read
    before adding, empty without a read date). Unread books: days since
    adding, up to today. Uses raw field values (``$$``) because the
    displayed dates are localized ("30 Dez 2025") and days_between()
    cannot parse every language.
    """
    return (
        "program:\n"
        "if $${read} == 'true' then\n"
        "  d = days_between($${last_read}, $$timestamp);\n"
        "  if d then cmp(d, 0, '0', '0', format_number(d, '{{0:.0f}}'))"
        " else '' fi\n"
        "else\n"
        "  format_number(days_between(today(), $$timestamp), '{{0:.0f}}')\n"
        "fi"
    ).format(read=read_column, last_read=last_read_column)


# Datatype each configured column must have, and its name in messages
COLUMN_DATATYPES = {
    "read": ("bool", "Yes/No"),
    "last_read": ("datetime", "Date"),
}

# Calibre's built-in page-count field; a custom column may override it.
DEFAULT_PAGES_COLUMN = "pages"
# Custom-column datatypes that can hold a page count
PAGES_DATATYPES = ("int", "float")


# Defaults of the optional reading-status settings: the column holding a
# book's status, the values that mean "reading" and "paused" (comma
# separated, case does not matter) and the column with the reading progress
DEFAULT_STATUS_COLUMN = "#status"
DEFAULT_STATUS_READING = "wird gelesen, currently reading, reading"
DEFAULT_STATUS_PAUSED = "pausiert, paused, on hold"
DEFAULT_PROGRESS_COLUMN = "#reading_progress"
# The field "TBR by tag" groups the books by: calibre's own tags, or a
# custom column of tags (e.g. a genre column)
DEFAULT_GENRE_COLUMN = "tags"


def parse_status_values(text):
    """The set of values in a comma-separated ``text``, lower-cased and
    stripped; empty entries are dropped. Calibre does not allow commas in
    the values of an enumeration column, so a comma never splits one."""
    return {part.strip().lower() for part in (text or "").split(",")
            if part.strip()}


def custom_column_types(db_api):
    """``{lookup name: datatype}`` of the library's custom columns."""
    fm = db_api.field_metadata
    return {key: fm[key]["datatype"] for key in fm.custom_field_keys()}


def column_problems(datatypes, read_column, last_read_column):
    """Configured columns the charts cannot use.

    :param datatypes: from :func:`custom_column_types`
    :return: list of ``(column, expected_type_name, actual_datatype)``;
        ``actual_datatype`` is ``None`` if the column does not exist.
    """
    problems = []
    for role, column in (("read", read_column),
                         ("last_read", last_read_column)):
        expected, type_name = COLUMN_DATATYPES[role]
        actual = datatypes.get(column)
        if actual != expected:
            problems.append((column, type_name, actual))
    return problems


def pages_column_problem(datatypes, pages_column):
    """The configured page-count column the report cannot use, or ``None``.

    ``datatypes`` is from :func:`custom_column_types`. ``pages`` is
    Calibre's own field and always usable; any other name must be an
    existing custom column of type int or float.
    """
    if pages_column == DEFAULT_PAGES_COLUMN:
        return None
    actual = datatypes.get(pages_column)
    if actual in PAGES_DATATYPES:
        return None
    return (pages_column, "Number", actual)


# Yes/No column "Subscription/loan" the plugin can create, and the source
# values that count as borrowed by default
LOAN_LABEL = "abo_leihe"
DEFAULT_LOAN_COLUMN = "#" + LOAN_LABEL
DEFAULT_LOAN_VALUES = "Kindle Unlimited, Skoobe, Onleihe, Bücherei"


def usable_loan_columns(datatypes, flag_column, source_column):
    """``(flag column, source column)`` the borrowed-books feature can
    use; an empty string for a column that is not set, does not exist or
    (the flag) is not a Yes/No column, so a half set-up configuration
    leaves the figures as they are."""
    flag = flag_column if datatypes.get(flag_column) == "bool" else ""
    source = source_column if source_column in datatypes else ""
    return flag, source


def describe_column_problems(problems, tr):
    """One translated line per problem from :func:`column_problems`."""
    # Literal tr() calls, so the type names are found for translation
    type_names = {"Yes/No": tr("Yes/No"), "Date": tr("Date"),
                  "Number": tr("Number")}
    lines = []
    for column, type_name, actual in problems:
        if actual is None:
            lines.append(tr("The column {column} does not exist in this "
                            "library.").format(column=column))
        else:
            lines.append(tr("The column {column} is not of type "
                            "\"{type}\".").format(column=column,
                                                  type=type_names[type_name]))
    return lines
