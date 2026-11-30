"""Small dialogs for the settings in the toolbar menu.

Each asks for one value, shows the current one and returns the new one,
or ``None`` if the user cancelled. They change nothing themselves; the
caller stores the value in the plugin's config (the same keys as the
settings page, so there is one place per value).
"""

from calibre_plugins.readingprogress.localization import _
from qt.core import (
    QCheckBox,
    QDate,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QVBoxLayout,
)


def _ask(parent, title, widgets, read, hint=None):
    """Shows ``widgets`` as ``(label, widget)`` rows with OK/Cancel and
    returns ``read()`` if the user accepted, else ``None``. ``read`` runs
    while the dialog still exists (its widgets die with it)."""
    dialog = QDialog(parent)
    dialog.setWindowTitle(title)
    outer = QVBoxLayout(dialog)
    if hint:
        label = QLabel(hint, dialog)
        label.setWordWrap(True)
        outer.addWidget(label)
    form = QFormLayout()
    for text, widget in widgets:
        if text:
            form.addRow(text, widget)
        else:
            form.addRow(widget)
    outer.addLayout(form)
    buttons = QDialogButtonBox(
        QDialogButtonBox.StandardButton.Ok
        | QDialogButtonBox.StandardButton.Cancel, dialog)
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    outer.addWidget(buttons)
    if dialog.exec() != QDialog.DialogCode.Accepted:
        return None
    return read()


def ask_target_date(parent, iso_date):
    """New target date as ``YYYY-MM-DD`` for the stored ``iso_date``."""
    try:
        year, month, day = (int(x) for x in iso_date.split('-'))
    except (ValueError, AttributeError):
        year, month, day = 2050, 9, 4
    edit = QDateEdit()
    edit.setCalendarPopup(True)
    edit.setDisplayFormat('yyyy-MM-dd')
    stored = QDate(year, month, day)
    # a stored date in the past stays selectable, as on the settings page
    edit.setMinimumDate(min(stored, QDate.currentDate()))
    edit.setDate(stored)
    def read():
        chosen = edit.date()
        return f'{chosen.year():04d}-{chosen.month():02d}-{chosen.day():02d}'

    return _ask(parent, _('Target date'), [(_('Target date:'), edit)], read,
                _('The day the backlog (TBR) should reach 0.'))


def ask_factor(parent, factor):
    """New factor of the gentle reduction (0 to 1)."""
    spin = QDoubleSpinBox()
    spin.setRange(0.0, 1.0)
    spin.setSingleStep(0.05)
    spin.setDecimals(2)
    spin.setValue(float(factor))
    return _ask(parent, _('Gentle reduction'),
                [(_('Gentle reduction (factor):'), spin)],
                lambda: float(spin.value()),
                _('Share of the TBR left on the target date: 0.50 means '
                  'the TBR is halved by then.'))


def ask_purchase_target(parent, rate):
    """``(on, books per month)`` for the stored ``rate`` (``None`` = off),
    or ``None`` if the user cancelled."""
    check = QCheckBox(_('Track a target purchase rate'))
    check.setChecked(rate is not None)
    spin = QDoubleSpinBox()
    spin.setRange(0.0, 100.0)
    spin.setSingleStep(0.5)
    spin.setDecimals(1)
    spin.setValue(float(rate) if rate is not None else 0.0)
    spin.setSuffix(_(' books/month'))
    spin.setEnabled(check.isChecked())
    check.toggled.connect(spin.setEnabled)
    return _ask(parent, _('Target purchase rate'),
                [(None, check), (_('Target purchase rate:'), spin)],
                lambda: (check.isChecked(), float(spin.value())))
