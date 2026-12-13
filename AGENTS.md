# AGENTS.md

Calibre-Plugin „Reading Progress“: zeigt den Lesefortschritt als Burn-up-Chart.
Details siehe [README.md](README.md).

## Build & Deployment

```bash
# Plugin neu bauen (nach jeder Code-Änderung nötig)
calibre-customize -r "Reading Progress"
calibre-customize -b readingprogress
```

Calibre danach neu starten. Das Plugin wird nicht hot-reloaded.

## Architektur-Constraints

- **Eine Python-Umgebung:** Das gesamte Plugin läuft in Calibres
  eingebettetem Python (kein `pip`, kein `matplotlib`). Das Chart wird
  direkt mit Qt `QPainter` in `chart_dialog.py` gezeichnet – es gibt
  keinen Subprozess und keine externen Abhängigkeiten.
- **Keine neuen Abhängigkeiten** in `main.py`, `chart_dialog.py`,
  `config_dialog.py`, `export_reading_status.py`, `loans.py` oder
  `localization.py` –
  Calibres Python hat keinen Paketmanager.
- **`plugin-import-name-readingprogress.txt` darf nicht gelöscht werden.**
  Sie ist leer, aber essenziell für den Plugin-Import.

## Werkzeuge

- `tools/backtest_forecast.py` prüft die Prognose und `BAND_CALIBRATION` an einer
  CSV der Monatsstände (`calibre-debug -e readingprogress/export_reading_status.py`
  schreibt sie nach `/tmp/readingprogress_log.csv`). Reines Entwicklerwerkzeug,
  nicht im Release-ZIP, nicht im Coverage-Gate, aber getestet
  (`tests/test_backtest_tool.py`).

- `tests/test_dialog_renderer_calls.py` liest die Dialog-Quellen mit `ast` und
  prüft, dass jeder Aufruf auf einen Renderer aus `chart_dialog.py`
  (`self._annotation.draw_…` usw.) eine Methode trifft, die es gibt. Die
  Dialoge sind ohne Qt nicht importierbar; so fällt eine entfernte Methode auf
  (der Jahresziel-Dialog war von 1.8.0 bis 1.9.1 deshalb kaputt; er ist
  inzwischen entfernt, das Beispiel im Test ist erfunden).

- `tests/test_qt_interaction.py`, `test_qt_action.py`, `test_qt_dialog_flows.py`
  und `test_qt_export.py` bauen auf demselben PyQt6-Gerüst auf
  (`qt_support.py`, `qt_dialogs.py`, Fixtures `qt`/`act` in `conftest.py`):
  Mausbedienung der Diagramme (Tooltip, Klick, Zoom, Schwenk), die
  Toolbar-Aktion aus `main.py`, die Dialogabläufe (Qualitäts- und
  Einstellungsdialog) sowie PNG-Export, Zwischenablage und Zeitraum-Auswahl.
  Fehler in Qt-Callbacks sammelt `qt_support.ERRORS`, weil PyQt6 sonst den
  Prozess abbricht.

- `tests/test_qt_keyboard.py` bedient alle sechs Diagramme mit simulierten
  Tasten (Pfeile, Pos1/Ende, Enter, Zoom, Verschieben) und prüft die
  Tabellenansicht. Die
  Tastenregeln selbst stehen Qt-frei in `chart_keys.py` (Tests:
  `test_chart_keys.py`).

- `tests/test_make_icon.py` prüft das ausgelieferte `icon.png` (256×256, RGBA)
  und – nur mit matplotlib – den Generator `make_icon.py`.

- `tests/test_qt_smoke.py` öffnet und zeichnet jeden Dialog mit einem echten
  PyQt6 (offscreen) und Attrappen für calibres GUI-Module
  (`tests/qt_shims.py`). Es prüft nur, dass nichts eine Ausnahme wirft, nicht
  das Aussehen. Ohne PyQt6 wird die Datei übersprungen; installieren mit
  `pip install -r requirements-qt.txt`. Alle `tests/test_qt_*.py` laufen in
  der CI als eigener Job `qt-tests` (offscreen, ohne Coverage). Neue Dialoge
  bekommen in `test_qt_smoke.py` einen Test.

- `tools/update_translations.py` pflegt die deutsche `.po`
  (`readingprogress/translations/de/LC_MESSAGES/`): extrahiert die Strings
  aus `_()`/`tr()` mit `xgettext`, meldet nicht übersetzte und verwaiste
  Einträge (`--prune` entfernt sie, `--build` baut die `.mo` mit
  `msgfmt -c`). Neue Strings trägt man von Hand einzeilig ein; das Werkzeug
  bricht nichts um. `description` in `__init__.py` ist ein normaler String
  und steht in `EXTRA_IDS`. Reines Entwicklerwerkzeug (braucht GNU gettext),
  nicht im Release-ZIP, nicht im Coverage-Gate, aber getestet
  (`tests/test_update_translations.py`, prüft auch die eingecheckte `.po`
  und dass die `.mo` zur `.po` passt).

## Dateien nicht anfassen

- `.DS_Store` – macOS-Systemdatei
- `/tmp/readingprogress_log.csv`, `/tmp/readingprogress_log.csv.tmp` – generiert
  (nur im Standalone-Debug von `export_reading_status.py`)
- `/tmp/readingprogress_paint_error.log` – generiert (Fehlerprotokoll
  aus `chart_dialog.py`)
- `readingprogress_*.mo` im tempdir – generierter Lokalisierungs-Cache
  (`localization.py`)
