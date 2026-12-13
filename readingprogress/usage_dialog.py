"""
Dialog that shows the local usage counts.

Shows exactly the text that "Copy" puts on the clipboard, so a user who
wants to share it (for example in a GitHub issue) sees all of it first.
The counts stay on this computer; "Reset" deletes them. See
``usage_stats.py`` for what is kept.
"""

from datetime import date

from calibre.gui2 import question_dialog
from calibre_plugins.readingprogress import __version_str__, config
from calibre_plugins.readingprogress.chart_common import DEFAULT_COLORS
from calibre_plugins.readingprogress.localization import _
from calibre_plugins.readingprogress.usage_stats import (
    option_flags,
    report_text,
)
from qt.core import (
    QApplication,
    QDialog,
    QFont,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QTimer,
    QVBoxLayout,
)

COPIED_MS = 1500


def usage_text():
    """The usage summary for the stored counts and the current settings."""
    return report_text(config['usage_counts'], date.today(),
                       option_flags(lambda key: config[key],
                                    list(DEFAULT_COLORS)),
                       __version_str__)


class UsageDialog(QDialog):
    """The usage counts as text, with Copy, Reset and Close."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(_("Feature usage"))
        self.resize(720, 520)

        layout = QVBoxLayout(self)
        note = QLabel(_(
            "Counted on this computer only; nothing is sent anywhere. The "
            "text below is exactly what \"Copy\" puts on the clipboard – "
            "paste it into a GitHub issue if you want to share it."), self)
        note.setWordWrap(True)
        layout.addWidget(note)

        self.edit = QPlainTextEdit(self)
        self.edit.setReadOnly(True)
        font = QFont("monospace")
        font.setStyleHint(QFont.StyleHint.Monospace)
        self.edit.setFont(font)
        layout.addWidget(self.edit, 1)
        self._refresh()

        row = QHBoxLayout()
        self.copy_btn = QPushButton(_("Copy"))
        self.copy_btn.clicked.connect(self._copy)
        row.addWidget(self.copy_btn)
        reset_btn = QPushButton(_("Reset counts"))
        reset_btn.clicked.connect(self._reset)
        row.addWidget(reset_btn)
        row.addStretch()
        close_btn = QPushButton(_("&Close"))
        close_btn.clicked.connect(self.accept)
        row.addWidget(close_btn)
        layout.addLayout(row)

    def _refresh(self):
        self.edit.setPlainText(usage_text())

    def _copy(self):
        QApplication.clipboard().setText(self.edit.toPlainText())
        self.copy_btn.setText(_("Copied"))
        QTimer.singleShot(COPIED_MS,
                          lambda: self.copy_btn.setText(_("Copy")))

    def _reset(self):
        if question_dialog(
                self, _("Reset counts"),
                _("Delete all counts of opened features? This cannot be "
                  "undone.")):
            config['usage_counts'] = {}
            self._refresh()
