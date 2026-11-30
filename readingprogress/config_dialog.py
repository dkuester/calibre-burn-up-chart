import traceback

from calibre.gui2 import (
    error_dialog,
    info_dialog,
    question_dialog,
    warning_dialog,
)
from calibre_plugins.readingprogress import config
from calibre_plugins.readingprogress.chart_common import (
    DARK_DEFAULT_COLORS,
    DEFAULT_COLORS,
    is_dark_background,
)
from calibre_plugins.readingprogress.config_helpers import (
    DAYS_IN_TBR_LABEL,
    DEFAULT_GENRE_COLUMN,
    DEFAULT_LOAN_COLUMN,
    DEFAULT_LOAN_VALUES,
    DEFAULT_PAGES_COLUMN,
    DEFAULT_PROGRESS_COLUMN,
    DEFAULT_STATUS_COLUMN,
    LOAN_LABEL,
    column_problems,
    custom_column_types,
    days_in_tbr_template,
    describe_column_problems,
    pages_column_problem,
)
from calibre_plugins.readingprogress.localization import _
from calibre_plugins.readingprogress.series import (
    format_series_groups,
    parse_series_groups,
    series_group_problems,
)
from qt.core import (
    QCheckBox,
    QColor,
    QColorDialog,
    QDate,
    QDateEdit,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QPalette,
    QPlainTextEdit,
    QPushButton,
    QWidget,
)


class ConfigWidget(QWidget):

    def __init__(self):
        super().__init__()
        layout = QFormLayout(self)

        # --- Target date ---
        target_str = config['target_date']
        try:
            year, month, day = (int(x) for x in target_str.split('-'))
        except (ValueError, AttributeError):
            year, month, day = 2050, 9, 4

        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat('yyyy-MM-dd')
        stored = QDate(year, month, day)
        # A stored date in the past stays selectable instead of being
        # silently moved to today.
        self.date_edit.setMinimumDate(min(stored, QDate.currentDate()))
        self.date_edit.setDate(stored)
        layout.addRow(_('Target date:'), self.date_edit)

        # --- Reduction factor ---
        self.factor_edit = QDoubleSpinBox()
        self.factor_edit.setRange(0.0, 1.0)
        self.factor_edit.setSingleStep(0.05)
        self.factor_edit.setDecimals(2)
        self.factor_edit.setValue(float(config['reduction_factor']))
        layout.addRow(_('Gentle reduction (factor):'), self.factor_edit)

        # --- Forecast line ---
        self.forecast_check = QCheckBox(_('Show forecast line'))
        self.forecast_check.setChecked(bool(config['show_forecast']))
        layout.addRow(self.forecast_check)

        # --- TBR in the status bar ---
        self.status_tbr_check = QCheckBox(_('Show the TBR in the status bar'))
        self.status_tbr_check.setChecked(bool(config['show_status_tbr']))
        layout.addRow(self.status_tbr_check)

        # --- Monthly goal in the status-bar tooltip ---
        self.month_goal_check = QCheckBox(
            _('Show the monthly goal and records in its tooltip'))
        self.month_goal_check.setChecked(bool(config['show_month_goal']))
        layout.addRow(self.month_goal_check)

        # --- Local usage counts: off by default, never sent anywhere ---
        self.count_usage_check = QCheckBox(_(
            'Count which features I use (stays on this computer)'))
        self.count_usage_check.setChecked(bool(config['count_usage']))
        self.count_usage_check.setToolTip(_(
            'Off by default. When on, the plugin counts how often each of '
            'its features is opened, per month for the last 12 months, and '
            'keeps only those numbers on this computer: no titles, no '
            'library data, nothing is sent anywhere. "Show usage…" shows '
            'all of it and can copy or delete it. Turning this off stops '
            'the counting; the numbers stay until you delete them there.'))
        layout.addRow(self.count_usage_check)
        self.usage_btn = QPushButton(_('Show usage…'))
        self.usage_btn.clicked.connect(self._show_usage)
        layout.addRow(self.usage_btn)

        # --- Colors (keys come from chart_common.DEFAULT_COLORS) ---
        self._color_buttons = {}
        self._color_modified = {key: False for key in DEFAULT_COLORS}
        color_labels = {
            'total': _('Total library color:'),
            'read': _('Read (cumulative) color:'),
            'backlog': _('Backlog (TBR) color:'),
            'goal': _('Goal line color:'),
            'stable': _('Constant library line color:'),
            'soft': _('Gentle reduction line color:'),
            'forecast': _('Forecast line color:'),
        }
        for key in DEFAULT_COLORS:
            btn = QPushButton()
            btn.setFixedWidth(90)
            self._update_color_button(
                btn, config[f'color_{key}'] or self._theme_default(key))
            btn.clicked.connect(
                lambda checked=False, k=key: self._pick_color(k))
            layout.addRow(color_labels[key], btn)
            self._color_buttons[key] = btn

        reset_btn = QPushButton(_('Reset colors to theme defaults'))
        reset_btn.clicked.connect(self._reset_colors)
        layout.addRow(reset_btn)

        # --- Custom columns ---
        self.read_column_edit = QLineEdit()
        self.read_column_edit.setText(config['read_column'])
        self.read_column_edit.setPlaceholderText('#gelesen')
        layout.addRow(_('Custom column "read":'), self.read_column_edit)

        self.last_read_column_edit = QLineEdit()
        self.last_read_column_edit.setText(config['last_read_column'])
        self.last_read_column_edit.setPlaceholderText('#last_read')
        layout.addRow(_('Custom column "last read":'),
                      self.last_read_column_edit)

        self.pages_column_edit = QLineEdit()
        self.pages_column_edit.setText(config['pages_column'])
        self.pages_column_edit.setPlaceholderText(DEFAULT_PAGES_COLUMN)
        layout.addRow(_('Page count column:'), self.pages_column_edit)

        # --- Target purchase rate ---
        target = config['target_buy_rate']
        self.target_buy_check = QCheckBox(
            _('Track a target purchase rate'))
        self.target_buy_check.setChecked(target is not None)
        layout.addRow(self.target_buy_check)

        self.target_buy_spin = QDoubleSpinBox()
        self.target_buy_spin.setRange(0.0, 100.0)
        self.target_buy_spin.setSingleStep(0.5)
        self.target_buy_spin.setDecimals(1)
        self.target_buy_spin.setValue(float(target) if target is not None
                                      else 0.0)
        self.target_buy_spin.setSuffix(_(' books/month'))
        self.target_buy_spin.setEnabled(self.target_buy_check.isChecked())
        self.target_buy_check.toggled.connect(self.target_buy_spin.setEnabled)
        layout.addRow(_('Target purchase rate:'), self.target_buy_spin)

        # --- Reading status (optional) ---
        self.status_column_edit = QLineEdit()
        self.status_column_edit.setText(config['status_column'])
        self.status_column_edit.setPlaceholderText(DEFAULT_STATUS_COLUMN)
        self.status_column_edit.setToolTip(_(
            'Column with the status of a book (an enumeration or text '
            'column, e.g. "TBR", "reading", "paused"). The tooltip of the '
            'status bar then counts the books in progress. Leave it empty '
            'to turn this off.'))
        layout.addRow(_('Status column (optional):'), self.status_column_edit)

        self.status_reading_edit = QLineEdit()
        self.status_reading_edit.setText(config['status_reading'])
        self.status_reading_edit.setToolTip(_(
            'Status values that mean "being read", separated by commas. '
            'Upper and lower case do not matter.'))
        layout.addRow(_('Values for "in progress":'),
                      self.status_reading_edit)

        self.status_paused_edit = QLineEdit()
        self.status_paused_edit.setText(config['status_paused'])
        self.status_paused_edit.setToolTip(_(
            'Status values that mean "paused", separated by commas. '
            'Upper and lower case do not matter.'))
        layout.addRow(_('Values for "paused":'), self.status_paused_edit)

        self.progress_column_edit = QLineEdit()
        self.progress_column_edit.setText(config['progress_column'])
        self.progress_column_edit.setPlaceholderText(DEFAULT_PROGRESS_COLUMN)
        self.progress_column_edit.setToolTip(_(
            'Column with the reading progress in percent. Books with a '
            'progress above 0 whose status is neither "in progress" nor '
            '"paused" are counted as "started". Leave it empty to turn '
            'this off.'))
        layout.addRow(_('Progress column (optional):'),
                      self.progress_column_edit)

        # --- Tags for "TBR by tag" ---
        self.genre_column_edit = QLineEdit()
        self.genre_column_edit.setText(config['genre_column'])
        self.genre_column_edit.setPlaceholderText(DEFAULT_GENRE_COLUMN)
        self.genre_column_edit.setToolTip(_(
            'The field "TBR by tag" groups the books by: "tags" is '
            'calibre\'s own tags; a custom column of tags (with leading #, '
            'e.g. a genre column) can be used instead.'))
        layout.addRow(_('Tag column:'), self.genre_column_edit)

        # --- "Days in TBR" composite column ---
        self.tbr_column_btn = QPushButton(_('Create column "Days in TBR"'))
        self.tbr_column_btn.clicked.connect(self._create_days_in_tbr_column)
        self.tbr_column_status = QLabel()
        self.tbr_column_status.setWordWrap(True)
        layout.addRow(self.tbr_column_btn)
        layout.addRow(self.tbr_column_status)
        self._refresh_tbr_column_state()

        # --- Borrowed books (subscription, library) ---
        self.loan_check = QCheckBox(
            _('Count subscription/loan books as read only'))
        self.loan_check.setChecked(bool(config['loan_enabled']))
        self.loan_check.setToolTip(_(
            'Books from Kindle Unlimited, Skoobe, Onleihe or a library '
            'count as read, but not as added, in the TBR, the rates, the '
            'forecast, the reading delay or the age of the TBR. Books per '
            'year, the year in review and the reading speed still count '
            'them. Off by default.'))
        layout.addRow(self.loan_check)
        self.loan_column_edit = QLineEdit()
        self.loan_column_edit.setText(config['loan_column'])
        self.loan_column_edit.setPlaceholderText(DEFAULT_LOAN_COLUMN)
        self.loan_column_edit.setToolTip(_(
            'A Yes/No column; a book with Yes counts as borrowed. The '
            'data quality check can mark likely placeholders for you.'))
        layout.addRow(_('Subscription/loan column (Yes/No):'),
                      self.loan_column_edit)
        self.loan_column_btn = QPushButton(
            _('Create column "Subscription/loan"'))
        self.loan_column_btn.clicked.connect(self._create_loan_column)
        self.loan_column_status = QLabel()
        self.loan_column_status.setWordWrap(True)
        layout.addRow(self.loan_column_btn)
        layout.addRow(self.loan_column_status)
        self._refresh_loan_column_state()
        self.loan_source_edit = QLineEdit()
        self.loan_source_edit.setText(config['loan_source_column'])
        self.loan_source_edit.setPlaceholderText('#quelle')
        self.loan_source_edit.setToolTip(_(
            'Optional: a column that says where a book came from (e.g. '
            '#quelle). Books whose value is one of the values below count '
            'as borrowed too. Leave it empty if you do not keep one.'))
        layout.addRow(_('Source column (optional):'), self.loan_source_edit)
        self.loan_values_edit = QLineEdit()
        self.loan_values_edit.setText(config['loan_values'])
        self.loan_values_edit.setPlaceholderText(DEFAULT_LOAN_VALUES)
        self.loan_values_edit.setToolTip(_(
            'Source values that mean "borrowed", separated by commas. '
            'Upper/lower case and spaces at the edges do not matter.'))
        layout.addRow(_('Borrowed source values:'), self.loan_values_edit)
        self.loan_aliases_edit = QLineEdit()
        self.loan_aliases_edit.setText(config['loan_aliases'])
        self.loan_aliases_edit.setPlaceholderText(
            'KU = Kindle Unlimited; Kindle Unl. = Kindle Unlimited')
        self.loan_aliases_edit.setToolTip(_(
            'Other spellings of a value above, as "spelling = value", '
            'separated by semicolons.'))
        layout.addRow(_('Source aliases:'), self.loan_aliases_edit)

        # --- Merged series names ---
        self.series_merge_edit = QPlainTextEdit()
        self.series_merge_edit.setPlainText(
            format_series_groups(config['series_merge']))
        self.series_merge_edit.setPlaceholderText(
            'Die Nebelgeborenen = Mistborn')
        # One group per line, so lines do not wrap
        self.series_merge_edit.setLineWrapMode(
            QPlainTextEdit.LineWrapMode.NoWrap)
        self.series_merge_edit.setFixedHeight(
            self.series_merge_edit.fontMetrics().lineSpacing() * 7)
        layout.addRow(QLabel(_('Merge series:')))
        layout.addRow(self.series_merge_edit)

        # --- Explanation ---
        hint = QLabel(_(
            '<b>Target date:</b> Date by which the backlog (TBR) should '
            'reach 0.<br><br>'
            '<b>Gentle reduction:</b> Fraction of the TBR that remains at '
            'the target date. 0.50 means: TBR halved by the target date.'
            '<br><br>'
            '<b>Custom columns:</b> Names of your Calibre columns (with '
            'leading #) used to mark books as read and to store the last '
            'read date.<br><br>'
            '<b>Page count column:</b> "pages" is Calibre\'s own page '
            'count; enter a custom column (with leading #), for example '
            'from the "Count Pages" plugin, to use its page numbers '
            'instead. A custom column can also hold counts you add by '
            'hand, e.g. for paper books the plugins cannot calculate.'
            '<br><br>'
            '<b>Target purchase rate:</b> If set, the burn-up chart shows '
            'the reading rate that target implies (instead of the two '
            'computed ways), and the "Purchase rate vs. reading rate" '
            'dialog shows whether you stay within it.<br><br>'
            '<b>Days in TBR:</b> A column calibre computes itself: for '
            'read books the days between adding and reading, for unread '
            'books the days since adding. Sort by it to find the books '
            'you have owned longest without reading them.<br><br>'
            '<b>Merge series:</b> One series per line, its names in '
            'calibre separated by "=", for example a series you read '
            'partly in German and partly in English. The first name is '
            'displayed. "Started series", "TBR by series" and the data '
            'quality check count them as one series; a volume read in '
            'one language counts as read. The series names in calibre '
            'stay unchanged.'
        ))
        hint.setWordWrap(True)
        layout.addRow(hint)

    def save_settings(self):
        qdate = self.date_edit.date()
        config['target_date'] = (
            f'{qdate.year():04d}-{qdate.month():02d}-{qdate.day():02d}'
        )
        config['reduction_factor'] = float(self.factor_edit.value())
        config['show_forecast'] = bool(self.forecast_check.isChecked())
        config['show_status_tbr'] = bool(self.status_tbr_check.isChecked())
        config['show_month_goal'] = bool(self.month_goal_check.isChecked())
        config['count_usage'] = bool(self.count_usage_check.isChecked())
        for key, btn in self._color_buttons.items():
            config[f'color_{key}'] = (
                btn.text() if self._color_modified[key] else ''
            )
        config['read_column'] = (
            self.read_column_edit.text().strip() or '#gelesen'
        )
        config['last_read_column'] = (
            self.last_read_column_edit.text().strip() or '#last_read'
        )
        config['pages_column'] = (
            self.pages_column_edit.text().strip() or DEFAULT_PAGES_COLUMN
        )
        config['target_buy_rate'] = (
            float(self.target_buy_spin.value())
            if self.target_buy_check.isChecked() else None
        )
        config['status_column'] = self.status_column_edit.text().strip()
        config['status_reading'] = self.status_reading_edit.text().strip()
        config['status_paused'] = self.status_paused_edit.text().strip()
        config['progress_column'] = self.progress_column_edit.text().strip()
        config['genre_column'] = (
            self.genre_column_edit.text().strip() or DEFAULT_GENRE_COLUMN)
        groups = parse_series_groups(self.series_merge_edit.toPlainText())
        config['series_merge'] = groups
        config['loan_enabled'] = bool(self.loan_check.isChecked())
        config['loan_column'] = (
            self.loan_column_edit.text().strip() or DEFAULT_LOAN_COLUMN)
        config['loan_source_column'] = self.loan_source_edit.text().strip()
        config['loan_values'] = (
            self.loan_values_edit.text().strip() or DEFAULT_LOAN_VALUES)
        config['loan_aliases'] = self.loan_aliases_edit.text().strip()
        self._warn_about_columns()
        self._refresh_status_tbr()
        self._warn_about_series_groups(groups)

    def _show_usage(self):
        from calibre_plugins.readingprogress.usage_dialog import UsageDialog
        UsageDialog(self).exec()

    @staticmethod
    def _refresh_status_tbr():
        """Applies the new settings to the TBR in the status bar."""
        from calibre.gui2.ui import get_gui
        gui = get_gui()
        action = gui.iactions.get('Reading Progress') if gui else None
        if action is not None:
            action.refresh_status_tbr()

    def _warn_about_series_groups(self, groups):
        """Warns (after saving) about merge lines without effect."""
        problems = series_group_problems(groups)
        lines = []
        if problems['single']:
            lines.append(_('Lines with only one name are ignored: '
                           '{names}').format(
                names=', '.join(problems['single'])))
        if problems['repeated']:
            lines.append(_('Names in more than one line only count for '
                           'the first: {names}').format(
                names=', '.join(problems['repeated'])))
        if lines:
            warning_dialog(self, _('Merge series'), '\n'.join(lines),
                           show=True)

    def _warn_about_columns(self):
        """Warns (after saving) if the charts cannot use the columns."""
        db = self._library()
        if db is None:
            return
        try:
            datatypes = custom_column_types(db)
            problems = column_problems(datatypes, config['read_column'],
                                       config['last_read_column'])
            pages_problem = pages_column_problem(datatypes,
                                                 config['pages_column'])
        except Exception:
            return
        if pages_problem:
            problems.append(pages_problem)
        if problems:
            warning_dialog(
                self, _('Column not usable'),
                '\n'.join(describe_column_problems(problems, _)),
                show=True)

    def _update_color_button(self, btn, hex_value):
        color = QColor(hex_value)
        if not color.isValid():
            color = QColor('#888888')
        btn.setStyleSheet(
            f'background-color: {color.name()};'
            ' border: 1px solid #999999;'
        )
        btn.setText(color.name())

    def _theme_default(self, key):
        bg = self.palette().color(QPalette.ColorRole.Window)
        dark = is_dark_background((bg.red(), bg.green(), bg.blue()))
        return DARK_DEFAULT_COLORS[key] if dark else DEFAULT_COLORS[key]

    def _pick_color(self, key):
        current = QColor(self._color_buttons[key].text())
        color = QColorDialog.getColor(current, self)
        if color.isValid():
            self._update_color_button(self._color_buttons[key], color.name())
            self._color_modified[key] = True

    def _reset_colors(self):
        for key, btn in self._color_buttons.items():
            self._update_color_button(btn, self._theme_default(key))
            self._color_modified[key] = False

    # ------------------------------------------------------------------
    # "Days in TBR" column
    # ------------------------------------------------------------------
    @staticmethod
    def _library():
        """new_api of the open library, or None outside the GUI."""
        from calibre.gui2.ui import get_gui
        gui = get_gui()
        return gui.current_db.new_api if gui is not None else None

    def _refresh_tbr_column_state(self):
        db = self._library()
        key = '#' + DAYS_IN_TBR_LABEL
        if db is None:
            self.tbr_column_btn.setEnabled(False)
            self.tbr_column_status.setText(
                _('Only available while a library is open.'))
        elif key in db.field_metadata.custom_field_keys():
            self.tbr_column_btn.setEnabled(False)
            self.tbr_column_status.setText(
                _('Column {key} exists in this library.').format(key=key))
        elif self._column_pending(db):
            self.tbr_column_btn.setEnabled(False)
            self.tbr_column_status.setText(
                _('Column {key} created. Restart calibre to see it.').format(
                    key=key))
        else:
            self.tbr_column_status.setText('')

    @staticmethod
    def _column_pending(db, label=DAYS_IN_TBR_LABEL):
        """True if the column was created but calibre not restarted yet
        (it is in the database, but not loaded)."""
        try:
            labels = {row[0] for row in db.backend.execute(
                'SELECT label FROM custom_columns')}
        except Exception:
            return False
        return label in labels

    def _refresh_loan_column_state(self):
        db = self._library()
        key = '#' + LOAN_LABEL
        if db is None:
            self.loan_column_btn.setEnabled(False)
            self.loan_column_status.setText(
                _('Only available while a library is open.'))
        elif key in db.field_metadata.custom_field_keys():
            self.loan_column_btn.setEnabled(False)
            self.loan_column_status.setText(
                _('Column {key} exists in this library.').format(key=key))
        elif self._column_pending(db, LOAN_LABEL):
            self.loan_column_btn.setEnabled(False)
            self.loan_column_status.setText(
                _('Column {key} created. Restart calibre to see it.').format(
                    key=key))
        else:
            self.loan_column_status.setText('')

    def _create_loan_column(self):
        db = self._library()
        if db is None:
            return
        key = '#' + LOAN_LABEL
        if not question_dialog(
                self, _('Create column?'),
                _('This adds the Yes/No column {key} '
                  '("Subscription/loan") to the current library. No book '
                  'data is changed. calibre has to be restarted '
                  'afterwards.').format(key=key)):
            return
        try:
            db.create_custom_column(
                LOAN_LABEL, _('Subscription/loan'), 'bool', False)
        except Exception as e:
            error_dialog(
                self, _('Could not create the column'), str(e),
                det_msg=traceback.format_exc(), show=True)
            return
        self.loan_column_btn.setEnabled(False)
        self.loan_column_status.setText(
            _('Column {key} created. Restart calibre to see it.').format(
                key=key))
        info_dialog(
            self, _('Column created'),
            _('Restart calibre to see the column "Subscription/loan".'),
            show=True)

    def _create_days_in_tbr_column(self):
        db = self._library()
        if db is None:
            return
        read_column = self.read_column_edit.text().strip() or '#gelesen'
        last_read_column = (
            self.last_read_column_edit.text().strip() or '#last_read'
        )
        problems = column_problems(custom_column_types(db), read_column,
                                   last_read_column)
        if problems:
            error_dialog(
                self, _('Column not usable'),
                '\n'.join(describe_column_problems(problems, _)), show=True)
            return

        key = '#' + DAYS_IN_TBR_LABEL
        if not question_dialog(
                self, _('Create column?'),
                _('This adds the column {key} ("Days in TBR") to the '
                  'current library. calibre computes its values from '
                  '{read} and {last_read}; no book data is changed. '
                  'calibre has to be restarted afterwards.').format(
                    key=key, read=read_column,
                    last_read=last_read_column)):
            return
        try:
            db.create_custom_column(
                DAYS_IN_TBR_LABEL, _('Days in TBR'), 'composite', False,
                display={
                    'composite_template': days_in_tbr_template(
                        read_column, last_read_column),
                    'composite_sort': 'number',
                    'make_category': False,
                    'contains_html': False,
                    'use_decorations': False,
                })
        except Exception as e:
            error_dialog(
                self, _('Could not create the column'), str(e),
                det_msg=traceback.format_exc(), show=True)
            return

        self.tbr_column_btn.setEnabled(False)
        self.tbr_column_status.setText(
            _('Column {key} created. Restart calibre to see it.').format(
                key=key))
        info_dialog(
            self, _('Column created'),
            _('Restart calibre to see the column "Days in TBR".'),
            show=True)
