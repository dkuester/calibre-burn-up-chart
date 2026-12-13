"""The dialogs only call methods that the chart renderers really have.

The dialogs cannot be imported outside calibre (they need Qt), so nothing
else would notice a call to a method that is gone: in 1.8.0 the burn-up
chart's required-pace sentences became a table and ``draw_pace`` was removed
from ``AnnotationRenderer``, but the yearly goal dialog still called it and
showed "AttributeError: ... has no attribute 'draw_pace'" instead of its
chart, for several releases. (That dialog and ``draw_pace`` are gone since
2.0.0; the sources in this test are invented to keep that case covered.)

This reads the sources with ``ast``: every ``self.x = SomeRenderer()`` in a
dialog (``SomeRenderer`` a class of ``chart_dialog.py``) says what ``x`` is,
and every ``self.x.method(...)`` call must name a method of that class.
"""

import ast
from pathlib import Path

import pytest

PLUGIN_DIR = Path(__file__).resolve().parent.parent / "readingprogress"
RENDERER_MODULE = PLUGIN_DIR / "chart_dialog.py"
DIALOGS = sorted(PLUGIN_DIR.glob("*_dialog.py"))


def class_methods(source):
    """``{class name: set of its method names}`` for the classes in
    ``source``."""
    return {
        node.name: {n.name for n in node.body
                    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.ClassDef)}


def _is_self_attribute(node):
    return (isinstance(node, ast.Attribute)
            and isinstance(node.value, ast.Name) and node.value.id == "self")


def renderer_attributes(source, classes):
    """``{attribute: class name}`` for the ``self.attribute = Class()``
    assignments in ``source`` where ``Class`` is one of ``classes``."""
    found = {}
    for node in ast.walk(ast.parse(source)):
        if (isinstance(node, ast.Assign) and isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Name)
                and node.value.func.id in classes):
            for target in node.targets:
                if _is_self_attribute(target):
                    found[target.attr] = node.value.func.id
    return found


def missing_calls(source, classes):
    """``[(line, "attribute.method"), …]`` for the calls in ``source`` to a
    method that the class of the attribute does not have; ``classes`` is
    from :func:`class_methods`."""
    attributes = renderer_attributes(source, classes)
    missing = []
    for node in ast.walk(ast.parse(source)):
        if not (isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and _is_self_attribute(node.func.value)):
            continue
        attribute = node.func.value.attr
        if (attribute in attributes
                and node.func.attr not in classes[attributes[attribute]]):
            missing.append((node.lineno,
                            "{}.{}".format(attribute, node.func.attr)))
    return sorted(missing)


RENDERERS = '''
class AnnotationRenderer:
    def draw_table(self, painter):
        pass

    def draw_pace(self, painter):
        pass


class LegendRenderer:
    def draw_entries(self, painter):
        pass
'''

DIALOG = '''
class Widget:
    def __init__(self):
        self._annotation = AnnotationRenderer()
        self._legend = LegendRenderer()
        self._other = Something()

    def paint(self, painter):
        self._annotation.draw_table(painter)
        self._annotation.draw_pace(painter)
        self._legend.draw_entries(painter)
        self._other.whatever(painter)
        self.not_a_renderer(painter)
'''


def test_class_methods():
    classes = class_methods(RENDERERS)
    assert classes == {
        "AnnotationRenderer": {"draw_table", "draw_pace"},
        "LegendRenderer": {"draw_entries"}}


def test_renderer_attributes_only_for_known_renderer_classes():
    attributes = renderer_attributes(DIALOG, class_methods(RENDERERS))
    assert attributes == {"_annotation": "AnnotationRenderer",
                          "_legend": "LegendRenderer"}


def test_a_call_to_an_existing_method_is_fine():
    assert missing_calls(DIALOG, class_methods(RENDERERS)) == []


def test_a_call_to_a_removed_method_is_found():
    # what happened in 1.8.0: draw_pace was removed, the dialog kept calling
    removed = RENDERERS.replace("    def draw_pace(self, painter):\n"
                                "        pass\n", "")
    assert "draw_pace" not in removed
    assert missing_calls(DIALOG, class_methods(removed)) == [
        (10, "_annotation.draw_pace")]


def test_a_misspelled_method_is_found():
    typo = DIALOG.replace("draw_entries", "draw_entires")
    assert missing_calls(typo, class_methods(RENDERERS)) == [
        (11, "_legend.draw_entires")]


def test_the_dialogs_and_the_renderers_are_where_the_test_looks():
    assert RENDERER_MODULE.is_file()
    assert len(DIALOGS) >= 10
    classes = class_methods(RENDERER_MODULE.read_text(encoding="utf-8"))
    for name in ("AnnotationRenderer", "AxesRenderer", "LegendRenderer",
                 "SeriesRenderer"):
        assert name in classes
    # the dialogs really do create renderers, so the check below has work
    used = sum(len(renderer_attributes(p.read_text(encoding="utf-8"),
                                       classes)) for p in DIALOGS)
    assert used >= 8


@pytest.mark.parametrize("dialog", DIALOGS, ids=lambda p: p.name)
def test_dialog_calls_only_existing_renderer_methods(dialog):
    classes = class_methods(RENDERER_MODULE.read_text(encoding="utf-8"))
    source = dialog.read_text(encoding="utf-8")
    assert missing_calls(source, classes) == []
