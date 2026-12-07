"""Qt-/Calibre-free messages and selections of the settings and the
data-quality dialogs.

The dialogs show what is decided here, so it is unit-testable. This
module must not import ``calibre`` or ``qt`` – tests import it flat.
"""

try:  # pragma: no cover - only inside calibre (plugin namespace)
    from calibre_plugins.readingprogress.config_helpers import (
        column_problems,
        pages_column_problem,
    )
    from calibre_plugins.readingprogress.report import pace_number
    from calibre_plugins.readingprogress.series import (
        DUPLICATE_INDEX,
        NAME_VARIANTS,
        format_index,
    )
except ImportError:  # tests import the modules flat
    from config_helpers import column_problems, pages_column_problem
    from report import pace_number
    from series import DUPLICATE_INDEX, NAME_VARIANTS, format_index


# --- data-quality dialog ----------------------------------------------------

def numbers_text(indices, limit=None):
    """Volume numbers as text, shortened to ``limit`` with an ellipsis."""
    shown = indices if limit is None else indices[:limit]
    text = ", ".join(format_index(i) for i in shown)
    return text + ", …" if len(shown) < len(indices) else text


def signed_text(value, decimal_sep):
    """``value`` with an explicit sign (a real minus), one decimal at most."""
    sign = "+" if round(value, 1) >= 0 else "−"
    return sign + pace_number(abs(value), decimal_sep)


def describe_series_problem(problem, tr, limit=None):
    """One translated line for a series problem of ``series.py``."""
    if problem["kind"] == NAME_VARIANTS:
        return tr("{count} names").format(count=len(problem["series"]))
    numbers = numbers_text(problem["indices"], limit)
    if problem["kind"] == DUPLICATE_INDEX:
        return tr("Volume {numbers} more than once").format(numbers=numbers)
    return tr("Volume {numbers} unread, read up to {last}").format(
        numbers=numbers, last=format_index(problem["max_read"]))


def unmerged_variants(selected, merged):
    """The "Several names" problems among ``selected`` that are not in
    ``merged`` yet, each once (compared by identity)."""
    found = []
    for problem in selected:
        if (problem["kind"] == NAME_VARIANTS
                and all(problem is not q for q in found)
                and all(problem is not q for q in merged)):
            found.append(problem)
    return found


def merge_group(problem):
    """The merge-list entry for a "Several names" problem: the displayed
    name first."""
    return [problem["display"]] + [n for n in problem["series"]
                                   if n != problem["display"]]


# --- settings dialog --------------------------------------------------------

def series_group_warning(problems, tr):
    """Warning text for merge lines without effect (see
    ``series.series_group_problems``), or ``''``."""
    lines = []
    if problems["single"]:
        lines.append(tr("Lines with only one name are ignored: "
                        "{names}").format(names=", ".join(problems["single"])))
    if problems["repeated"]:
        lines.append(tr("Names in more than one line only count for the "
                        "first: {names}").format(
            names=", ".join(problems["repeated"])))
    return "\n".join(lines)


def column_warning_problems(datatypes, read_column, last_read_column,
                            pages_column):
    """Configured columns the plugin cannot use, the pages column last
    (see ``config_helpers.column_problems``)."""
    problems = column_problems(datatypes, read_column, last_read_column)
    pages_problem = pages_column_problem(datatypes, pages_column)
    if pages_problem:
        problems.append(pages_problem)
    return problems


def column_state(has_library, key, existing_keys, pending):
    """State of a column the plugin can create: ``'no_library'``,
    ``'exists'``, ``'pending'`` (created, calibre not restarted yet) or
    ``'free'``."""
    if not has_library:
        return "no_library"
    if key in existing_keys:
        return "exists"
    return "pending" if pending else "free"


def column_state_message(state, key, tr):
    """The status line for a :func:`column_state`."""
    if state == "no_library":
        return tr("Only available while a library is open.")
    if state == "exists":
        return tr("Column {key} exists in this library.").format(key=key)
    if state == "pending":
        return tr("Column {key} created. Restart calibre to see it.").format(
            key=key)
    return ""


def column_pending(execute, label):
    """True if the custom column ``label`` is in the database (``execute``
    runs an SQL query and returns rows) – created, but not loaded yet.
    ``False`` if the query fails."""
    try:
        labels = {row[0] for row in execute(
            "SELECT label FROM custom_columns")}
    except Exception:
        return False
    return label in labels
