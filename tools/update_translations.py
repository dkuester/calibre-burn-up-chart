#!/usr/bin/env python3
"""Keeps the German catalog in step with the plugin's source.

A development tool, not part of the plugin (the release zip holds only
``readingprogress/``). It needs GNU gettext (``xgettext``, ``msgfmt``) and
nothing but the standard library otherwise::

    python3 tools/update_translations.py            # report only
    python3 tools/update_translations.py --prune    # drop orphaned entries
    python3 tools/update_translations.py --build    # recompile the .mo

It extracts every string wrapped in ``_()`` or ``tr()`` from
``readingprogress/*.py`` and compares it with the ``.po``: *untranslated*
strings (missing or empty ``msgstr``) are reported, *orphaned* entries (in the
``.po`` but no longer in the code) are reported and, with ``--prune``, removed.
New strings are never added automatically; write the entry by hand, in the
file's one-line style, which this tool never re-wraps. The exit status is 1
while anything is untranslated or orphaned.
"""

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "readingprogress"
PO = SRC / "translations" / "de" / "LC_MESSAGES" / "readingprogress.po"
MO = PO.with_suffix(".mo")

# Strings calibre reads without our ``_()``: ``description`` in
# ``__init__.py`` is a plain class attribute.
EXTRA_IDS = frozenset({"Displays reading progress as a burn-up chart"})

_STRING = re.compile(r'"((?:[^"\\]|\\.)*)"')
_ESCAPES = {"n": "\n", "t": "\t", '"': '"', "\\": "\\"}


def _unescape(s):
    return re.sub(r"\\(.)", lambda m: _ESCAPES.get(m.group(1), m.group(0)), s)


def _entries(lines):
    """Yield ``(start, end, msgid, msgstr)``; ``lines[start:end]`` is the
    entry with the comment lines directly above it, so two entries without a
    blank line between them stay separate."""
    i, n = 0, len(lines)
    while i < n:
        if not lines[i].startswith("msgid "):
            i += 1
            continue
        start = i
        while start > 0 and lines[start - 1].startswith("#"):
            start -= 1
        parts = {"msgid": [], "msgstr": []}
        key = None
        while i < n and (lines[i].startswith(("msgid", "msgstr", '"'))):
            line = lines[i]
            if line.startswith("msgid_plural"):
                key = "plural"
                parts.setdefault(key, [])
            elif line.startswith("msgid "):
                key = "msgid"
            elif line.startswith("msgstr"):
                key = "msgstr"
            m = _STRING.search(line)
            if m and key in parts:
                parts[key].append(_unescape(m.group(1)))
            i += 1
        yield start, i, "".join(parts["msgid"]), "".join(parts["msgstr"])


def parse_po(path):
    """``{msgid: msgstr}`` of a ``.po`` file, header entry included."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return {mid: mstr for _, _, mid, mstr in _entries(lines)}


def extract(src):
    """The set of msgids wrapped in ``_()``/``tr()`` in ``src/*.py``."""
    files = sorted(str(p) for p in Path(src).glob("*.py"))
    out = subprocess.run(
        ["xgettext", "--language=Python", "--keyword=_", "--keyword=tr",
         "--from-code=UTF-8", "--no-location", "--no-wrap", "-o", "-", *files],
        check=True, capture_output=True, text=True, encoding="utf-8",
    ).stdout
    with_header = parse_po_text(out)
    return {mid for mid in with_header if mid}


def parse_po_text(text):
    return {mid: mstr for _, _, mid, mstr in _entries(text.splitlines())}


def check(catalog, ids):
    """``(untranslated, orphaned)`` as sorted lists of msgids."""
    ids = set(ids)
    untranslated = sorted(i for i in ids if not catalog.get(i))
    orphaned = sorted(i for i in catalog if i and i not in ids | EXTRA_IDS)
    return untranslated, orphaned


def prune(po, orphaned):
    """Remove the entries for ``orphaned`` (with their comments) from the
    file, line by line, leaving everything else as it is. Returns the msgids
    removed, in file order."""
    path = Path(po)
    orphaned = set(orphaned)
    lines = path.read_text(encoding="utf-8").splitlines()
    drop, removed = set(), []
    for start, end, mid, _ in list(_entries(lines)):
        if mid in orphaned and mid:
            removed.append(mid)
            span = set(range(start, end))
            # swallow one separating blank line so no gap is left behind
            if end < len(lines) and not lines[end].strip() and (
                start == 0 or not lines[start - 1].strip()
                or (start - 1) in drop
            ):
                span.add(end)
            drop |= span
    if not removed:
        return []
    kept = [ln for i, ln in enumerate(lines) if i not in drop]
    while kept and not kept[-1].strip():
        kept.pop()
    path.write_text("\n".join(kept) + "\n", encoding="utf-8")
    return removed


def build_mo(po, mo):
    """Compile ``po`` to ``mo`` with ``msgfmt -c`` (checks the format)."""
    subprocess.run(["msgfmt", "-c", "-o", str(mo), str(po)], check=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--po", type=Path, default=PO, help="catalog to check")
    ap.add_argument("--src", type=Path, default=SRC, help="plugin source dir")
    ap.add_argument("--prune", action="store_true", help="remove orphans")
    ap.add_argument("--build", action="store_true", help="recompile the .mo")
    args = ap.parse_args(argv)

    if shutil.which("xgettext") is None:
        print("xgettext not found (install GNU gettext)", file=sys.stderr)
        return 2
    untranslated, orphaned = check(parse_po(args.po), extract(args.src))
    if args.prune and orphaned:
        for mid in prune(args.po, orphaned):
            print(f"removed: {mid}")
        orphaned = []
    for mid in orphaned:
        print(f"orphaned: {mid}")
    for mid in untranslated:
        print(f"untranslated: {mid}")
    if args.build:
        build_mo(args.po, args.po.with_suffix(".mo"))
        print(f"built {args.po.with_suffix('.mo')}")
    return 1 if (untranslated or orphaned) else 0


if __name__ == "__main__":
    sys.exit(main())
