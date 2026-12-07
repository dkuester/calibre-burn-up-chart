<div align="center">

# Reading Progress für calibre

**Sieh direkt in calibre, wie deine Bibliothek, deine gelesenen Bücher und dein Stapel ungelesener Bücher wachsen.**

[![Release](https://img.shields.io/github/v/release/dkuester/calibre-burn-up-chart?label=release)](https://github.com/dkuester/calibre-burn-up-chart/releases/latest)
[![CI](https://github.com/dkuester/calibre-burn-up-chart/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/dkuester/calibre-burn-up-chart/actions/workflows/ci.yml)
[![calibre](https://img.shields.io/badge/calibre-9.3.1%2B-informational)](#voraussetzungen)
[![Lizenz](https://img.shields.io/github/license/dkuester/calibre-burn-up-chart)](LICENSE)

[Installation](#installation) · [Funktionen](#funktionen) · [Einstellungen](#einstellungen) · [Entwicklung](#entwicklung) · [Änderungen](CHANGELOG.de.md) · [Roadmap](ROADMAP.de.md) · [English](README.md)

</div>

Reading Progress ist ein calibre-Plugin, das deinen Lesefortschritt als
Burn-up-Chart zeigt. Es rekonstruiert den Verlauf aus den Metadaten deiner
Bibliothek (Datum der Aufnahme und zwei benutzerdefinierte Spalten) und zeigt
Monat für Monat, wie sich Gesamtbestand, gelesene Bücher und Stapel
ungelesener Bücher (SuB/TBR) entwickelt haben, zurück bis zum ältesten Buch
der Bibliothek. Alles läuft innerhalb von calibre; eine eigene
Python-Installation ist nicht nötig.

---

## Funktionen

| Funktion | Beschreibung |
|---|---|
| **Burn-up-Chart** | Gesamtbestand, kumuliert gelesene Bücher und SuB im Zeitverlauf, als monatliche Stände. |
| **Zieldatum** | Eine Ziellinie „SuB = 0 am …“ mit frei wählbarem Datum. |
| **Sanfter Abbau** | Eine zweite, realistischere Referenzlinie, z. B. SuB bis zum Zieldatum halbiert (Faktor einstellbar). |
| **Nötiges Tempo** | Unter dem Titel, als kompakte Tabelle (eine Zeile pro Ziel, eine Spalte pro Weg): wie viele Bücher pro Monat man lesen oder höchstens kaufen darf, um das Ziel (SuB = 0 und sanfter Abbau) bis zum Zieldatum zu erreichen. Die Wege sind „nur mehr lesen“, „nur weniger kaufen“ und ein gemischter (Kauf halbieren und den Rest lesen); mit gesetzter Ziel-Kaufrate eine Spalte. Der Info-Knopf erklärt die Berechnung samt der typischen Kauf- und Leseraten, auf denen sie beruht. |
| **Prognose** | Schreibt den heutigen SuB mit dem typischen Monat fort (Mittel der letzten 24 vollen Monate, die 10 % höchsten und niedrigsten Monate an ihre Nachbarn begrenzt, damit Sammel-Importe kaum zählen), gestrichelt, mit einem schattierten Band für 80 % der Fälle und der realistischen Monatsspanne für SuB = 0 – oder wie schnell er wächst. Braucht 3 volle Monate; unter 12 als vorläufig gekennzeichnet. |
| **Jahresziel** | Mit dem separat installierten Plugin [„Reading Goal“](https://www.mobileread.com/forums/showthread.php?t=355769): gelesene Listenbücher gegen das Soll über das Jahr, Hochrechnung, nötiges Tempo, Seiten, Monatswerte, Vorjahresvergleich und alle gelesenen Bücher aus den eigenen Daten. Die Daten von „Reading Goal“ werden nur gelesen. |
| **Kaufrate vs. Leserate** | Zugänge und gelesene Bücher pro Monat als Mittel über 12 Monate, mit dem Lesetempo (Seiten pro Monat und pro Tag) in der Kopfzeile; die Fläche dazwischen zeigt, ob der SuB schrumpft oder wächst. Monate mit weit mehr gekauften oder gelesenen Büchern als in den Monaten ringsum (um mindestens 20 Bücher, z. B. ein Sammelkauf oder -import) sind mit einem grauen Streifen markiert und im Hover-Tooltip vermerkt, damit ein Sprung im Mittel leicht zu erklären ist. |
| **Jahresrückblick** | Ein kurzer Bericht über ein Kalenderjahr (das laufende, im Januar das gerade beendete): gelesene Bücher mit Vorjahresvergleich (ein laufendes Jahr wird mit denselben Monaten des Vorjahrs verglichen), gelesene Seiten, Rekordmonat, dickstes Buch, die Änderung des SuB mit Zugängen und gelesenen Büchern und die längste Serie von Monaten, in denen der SuB gesunken ist. Eine Notiz nennt, wie viele Lesedaten nur geschätzt sind und bei wie vielen Büchern die Seitenzahl fehlt. „… Bücher in calibre zeigen“ listet die Bücher des Jahres; den Bericht kannst du als HTML oder Markdown speichern. Alles wird aus den Zahlen berechnet, die auch die anderen Dialoge nutzen. |
| **Prognose im Rückblick** | Prüft die Prognose gegen das, was danach kam: Anteil der Prognosen, deren Band den tatsächlichen SuB gehalten hat, je Horizont (3, 6, 12 Monate), mittlerer Fehler in Büchern und eine Tabelle der einzelnen Prognosen. Die ersten Monate werden nachträglich aus deinen Monatsständen mit dem heutigen Verfahren berechnet (ein Rückblick, als „berechnet“ gekennzeichnet); ab dieser Version zeichnet das Plugin außerdem die Prognose jedes Monats auf, die dann die berechnete ersetzt („aufgezeichnet“). Ab 20 Vergleichen sagt der Dialog, ob das Band zu schmal oder zu breit wirkt. |
| **Bücher pro Jahr** | Gelesene Bücher pro Kalenderjahr als Balken; der Teil, dessen Lesedatum nur geschätzt ist (kein Datum „zuletzt gelesen“, also gilt das Datum des Hinzufügens), ist heller gezeichnet. Die Kopfzeile nennt das Mittel der letzten fünf vollen Jahre und das beste Jahr; das laufende Jahr ist als „bis heute“ markiert. Der Tooltip nennt die Bücher mit geschätztem Datum und einen etwaigen Ausreißermonat; ein Klick auf einen Balken zeigt die Bücher des Jahres in calibre. |
| **Kaufziel** | Optionale Obergrenze für gekaufte Bücher pro Monat. Der Burn-up-Chart zeigt dann die Leserate, die diese Vorgabe impliziert (statt der zwei berechneten Wege), und der Kaufraten-Chart ergänzt eine gestrichelte Ziellinie samt Abweichung (getrimmtes Mittel über rollierende 12 Monate und wie viele Bücher über Plan). |
| **Lesegeschwindigkeit** | Gelesene Seiten pro Monat und pro Tag im Bericht, aus den Büchern mit bekannter Seitenzahl (nur volle Monate, damit ein Monat mit ein paar dicken Büchern nicht verzerrt). Er nennt, bei wie vielen gelesenen Büchern eine Seitenzahl vorlag; Bücher ohne werden mit der mittleren Seitenzahl geschätzt. |
| **Abo- und Leihbücher** | Bücher aus Kindle Unlimited, Skoobe, Onleihe oder einer Bücherei zählen als gelesen, aber nicht als aufgenommen: Sie verlassen Gesamtbestand, SuB, Kaufrate, Prognose, Lesedauer und das Alter des SuB (nur aus dem Gesamtbestand genommen, wäre der SuB zu klein). Bücher pro Jahr, der Jahresrückblick und die Lesegeschwindigkeit zählen sie weiter mit und nennen, wie viele geliehen waren. Eine Ja/Nein-Spalte markiert sie (das Plugin kann sie anlegen), optional auch eine Quellenspalte mit Werten und Aliasen. Die Datenqualitätsprüfung listet wahrscheinliche Platzhalter (am Lesetag aufgenommen, keine Datei) und markiert die ausgewählten nach deiner Bestätigung; ihr Reiter „Quellen“ zeigt die Werte der Quellenspalte. Standardmäßig aus. |
| **Spalte „Tage im SuB“** | Ein Klick in den Einstellungen legt eine calibre-Spalte mit den Tagen jedes Buchs im SuB an, immer aktuell und sortierbar. |
| **Altersverteilung des SuB** | Ungelesene Bücher nach ganzen Jahren seit der Aufnahme; ein Klick auf einen Balken zeigt diese Bücher in calibre. Die Kopfzeile nennt außerdem die Seiten im SuB (Seitenzahlen seiner Bücher, der Rest mit dem Median geschätzt) und wie lange sie beim Lesetempo reichen. Der Abschnitt „Bibliothek“ des Berichts hat dieselben zwei Zahlen. |
| **Angefangene Reihen** | Angefangene, aber nicht beendete Reihen mit Fortschritt, dem nächsten ungelesenen Band und wann zuletzt aus der Reihe gelesen wurde, liegengebliebene zuerst; zeigt den nächsten Band in calibre. |
| **SuB nach Schlagwort** | Die 20 Schlagwörter (oder Genres) mit den meisten ungelesenen Büchern als waagerechte Balken, ungelesen und – heller – gelesen, mit dem Anteil ungelesen; ein Schlagwort, dessen Anteil über dem Durchschnitt der Bibliothek liegt, ist markiert (▲), so siehst du, welche Genres sich stapeln. Schlagwörter mit weniger als fünf Büchern bleiben außen vor. Ein Buch hat mehrere Schlagwörter, die Balken ergeben also nicht die Zahl der Bücher; die Kopfzeile nennt, wie viele Bücher keins haben. Ein Klick auf einen Balken zeigt die ungelesenen Bücher des Schlagworts in calibre. Das Feld ist calibres `tags` oder eine benutzerdefinierte Spalte mit Schlagwörtern (Einstellung „Schlagwort-Spalte“). |
| **SuB nach Reihen** | Die 20 Reihen mit den meisten ungelesenen Büchern als Balken, mit ihrem Anteil am SuB; ein Klick auf einen Balken zeigt die ungelesenen Bücher der Reihe in calibre. |
| **SuB in der Statusleiste** | Dauerhaft „SuB: 1652 ▲172“ mit der Veränderung gegenüber vor 12 Monaten; Tooltip mit gelesen/gesamt, Büchern in Arbeit, Monatsziel, Meilenstein, Rekorden, kurzfristigem Trend und nötigem Tempo, Klick öffnet das Burn-up-Chart. Abschaltbar. |
| **Reihen zusammenfassen** | Eine Reihe unter mehreren Namen, z. B. mal auf Deutsch, mal auf Englisch gelesen (`Die Nebelgeborenen = Mistborn`), zählt in den Reihen-Auswertungen als eine; ein in einer Sprache gelesener Band gilt als gelesen. Gruppen aus der Datenqualität lassen sich mit einem Klick übernehmen. Die Seriennamen in calibre bleiben unverändert. |
| **Bericht** | Speichert die Kennzahlen als Markdown oder als einzelne HTML-Seite mit Burn-up- und Raten-Chart, mit „Reading Goal“ auch mit Jahresziel. |
| **Datenqualität** | Listet gelesene Bücher ohne Lesedatum oder mit Lesedatum vor der Aufnahme sowie Auffälligkeiten bei Reihen: eine Reihe unter mehreren Namen, doppelte Bandnummern und Lücken (ein früherer Band ungelesen, obwohl ein späterer gelesen ist), dazu Tage, die nach einem Sammel-Import aussehen (viele Bücher aus vielen Reihen und von vielen Autoren) und deren Aufnahmedatum vermutlich falsch ist, und ein Reiter „Auffällige Monate“ für Monate im Prognosefenster mit weit mehr aufgenommenen Büchern als üblich oder vielen gelesenen Büchern ohne Lesedatum, die die Prognose verzerren können (das Burn-up-Chart ergänzt dann eine Zeile in der Legende der Prognose; aus der Prognose wird nichts herausgenommen). Mit einer Statusspalte listet ein Reiter „Status“ Bücher, deren Status nicht passt: als gelesen markiert, aber „in Arbeit“ oder „pausiert“, angelesen (Fortschritt über 0 %) ohne passenden Status und „in Arbeit“ ohne jeden Fortschritt. Zeigt die Bücher zum Korrigieren in der Bücherliste von calibre an. |
| **Leseverzögerung** | Für jedes gelesene Buch die Zeit zwischen Aufnahme in calibre und Lesen, als Streudiagramm mit Median und Mittelwert; Tooltip nennt das Buch, Klick zeigt es in calibre. |
| **Zeitraum** | Alles zeigen oder nur die letzten 5 bzw. 2 Jahre bis heute. |
| **Interaktiv** | Tooltips in jedem Chart. Im Burn-up- und im Verzögerungs-Chart Zoom per Mausrad, Verschieben per Ziehen, Doppelklick setzt zurück. |
| **Export** | Jedes Chart als PNG speichern oder in die Zwischenablage kopieren, genau wie angezeigt (Zoom, Verschiebung, Theme). |
| **Eigene Farben, passendes Theme** | Jede Datenreihe und Referenzlinie lässt sich umfärben. Die Charts folgen dem hellen oder dunklen Theme von calibre. |
| **Zweisprachig** | Deutsche und englische Oberfläche, je nach Sprache von calibre. Weitere Sprachen lassen sich unter `translations/<lang>/` ergänzen. |

## Voraussetzungen

- calibre 9.3.1 oder neuer
- Zwei benutzerdefinierte Spalten in der Bibliothek (Namen in den Einstellungen änderbar):

| Spalte | Typ | Zweck |
|---|---|---|
| `#gelesen` | Ja/Nein | Markiert ein Buch als gelesen |
| `#last_read` | Datum | Datum, an dem das Buch zuletzt gelesen wurde |

## Installation

1. `ReadingProgress-<version>.zip` aus dem [neuesten Release](https://github.com/dkuester/calibre-burn-up-chart/releases/latest) herunterladen.
2. In calibre: *Einstellungen → Erweitert → Erweiterungen → Erweiterung aus Datei laden*, die ZIP auswählen.
3. calibre neu starten.
4. Den Knopf zur Werkzeugleiste hinzufügen: *Einstellungen → Benutzeroberfläche →
   Werkzeugleisten & Menüs → Die Hauptwerkzeugleiste*, dort **Burn-up-Chart**
   aus den verfügbaren Aktionen hinzufügen.

> [!TIP]
> Die Installation aus einem Klon geht auch:
> `calibre-customize -b <pfad-zum-klon>/readingprogress`.

## Benutzung

Der Knopf in der Werkzeugleiste öffnet ein Menü mit fünf Charts (sechs mit „Reading Goal“), den angefangenen Reihen, einer Datenprüfung und einem Bericht:

- **Burn-up-Chart**: Bestand, gelesene Bücher und SuB im Zeitverlauf.
- **Jahresziel**: Fortschritt der Jahresliste des Plugins „Reading Goal“ gegenüber dem Soll. Erscheint nur, wenn das Plugin Daten für die aktuelle Bibliothek hat.
- **Zeit zwischen Kauf und Lesen**: die Leseverzögerung pro Buch.
- **Kaufrate vs. Leserate**: Zugänge und gelesene Bücher pro Monat.
- **Bücher pro Jahr**: gelesene Bücher pro Kalenderjahr; ein Klick auf einen Balken zeigt die Bücher des Jahres in calibre.
- **Jahresrückblick**: die wichtigsten Zahlen eines Jahres, als Bericht speicherbar.
- **Prognose im Rückblick**: wie oft der tatsächliche SuB 3, 6 und 12 Monate später im Prognoseband lag (es sollten 80 % sein), mit dem mittleren Fehler und jedem einzelnen Vergleich.
- **Altersverteilung des SuB**: ungelesene Bücher nach Jahren seit der Aufnahme, mit den Seiten im SuB in der Kopfzeile.
- **Angefangene Reihen**: angefangene, aber nicht beendete Reihen mit dem nächsten Band.
- **SuB nach Reihen**: die Reihen mit den meisten ungelesenen Büchern.
- **Datenqualität prüfen**: gelesene Bücher ohne brauchbares Lesedatum, Auffälligkeiten bei Reihen (mehrere Namen, doppelte Bandnummern, Lücken), Sammel-Import-Tage und Bücher, deren Status nicht passt, um sie in calibre zu korrigieren; Reihen unter mehreren Namen lassen sich dort zusammenfassen.
- **SuB nach Schlagwort**: die Schlagwörter (Genres) mit den meisten ungelesenen Büchern und ihr Anteil ungelesen; ein Klick zeigt die Bücher.
- **Datenqualität prüfen**: gelesene Bücher ohne brauchbares Lesedatum und Auffälligkeiten bei Reihen (mehrere Namen, doppelte Bandnummern, Lücken) sowie Sammel-Import-Tage, um sie in calibre zu korrigieren; Reihen unter mehreren Namen lassen sich dort zusammenfassen.
- **Bericht speichern…**: die Kennzahlen als Markdown oder als HTML-Seite mit Charts.

Rechts in der Statusleiste steht dauerhaft der SuB, z. B. „SuB: 1652 ▲172“
(Pfeil: Veränderung gegenüber vor 12 Monaten). Der Tooltip nennt
gelesen/gesamt und das nötige Tempo, ein Klick öffnet das Burn-up-Chart.
Dazu kommt das Monatsziel in einer Zeile, z. B. „Dieser Monat: −3 (Ziel erreicht) ·
Vormonat: +8 (Ziel verfehlt)“: die Netto-Änderung des SuB (SuB heute minus SuB am
Ende des Vormonats). Höchstens 0, also mindestens so viele Bücher lesen, wie
dazukommen, erreicht das Ziel. Eine zweite Zeile vergleicht die in diesem Monat
gelesenen Bücher mit dem besten Monat der letzten 24 und, wenn ein Kaufziel gesetzt
ist, die gekauften Bücher damit, z. B. „Diesen Monat gelesen: 9 (24-Monats-Rekord:
16) · Gekauft: 6 (Ziel 2: 4 darüber)“. Darunter zählt die Abbau-Serie die Monate in
Folge, in denen der SuB gesunken ist (der laufende Monat zählt, sobald er unter 0
liegt), mit deinem Rekord, und der nächste Meilenstein (ein runder SuB unter dem
heutigen, in 100er-Schritten) nennt die Zahl der noch fehlenden Bücher.

Hat die Bibliothek eine Statusspalte (z. B. „SuB“, „wird gelesen“, „pausiert“), zählt der Tooltip
auch die Bücher in Arbeit, pausierte und *angelesene*, z. B. „In Arbeit: 5 · pausiert: 4 ·
angelesen: 6“. Angelesen heißt: nicht gelesen, der Status ist keiner der beiden, aber die
Fortschrittsspalte zeigt mehr als 0 % – begonnen, ohne dass der Status es sagt. Die Zeile zeigt
nur Teile über 0, und die Bücher zählen weiter zum SuB.

Unter der Veränderung gegenüber vor 12 Monaten stellt „Letzte 6 Monate: +8,5 pro Monat (typisch) ·
Prognose: +4,9“ die typische monatliche Änderung des SuB (der Median der letzten sechs vollen
Monate, ein einzelner Sammelmonat verschiebt ihn kaum) der Steigung der Prognose gegenüber. Die
Prognose beruht auf 24 Monaten und hinkt einer Verhaltensänderung hinterher; der kurzfristige
Wert zeigt sie früher. Er braucht drei volle Monate und gehört zur Einstellung für das Monatsziel.

## Einstellungen

Was du oft änderst, steht im Menü des Symbolleisten-Knopfs unter dem Report:
die Schalter *Prognoselinie zeigen*, *SuB in der Statusleiste zeigen* und
*Monatsziel im Tooltip zeigen* sowie das Untermenü *Ziele* (Zieldatum, sanfte
Reduktion, Ziel-Kaufrate), das jeweils ein kleines Eingabefeld öffnet.
*Einstellungen …* öffnet die ganze Seite. Menü und Seite speichern dieselben
Werte. Die Spalten, die Statuswerte, die Abo/Leihe-Einrichtung und die Farben
bleiben auf der Seite.

*Einstellungen → Erweitert → Erweiterungen → Reading Progress → Erweiterung anpassen*:

| Einstellung | Bedeutung |
|---|---|
| Zieldatum | Der Tag, an dem der SuB 0 erreichen soll. |
| Sanfter Abbau (Faktor) | Anteil des SuB, der am Zieldatum übrig ist. `0.50` heißt: bis dahin halbiert. |
| Prognoselinie anzeigen | Zeichnet die Prognoselinie mit Unsicherheitsband und Hinweis (standardmäßig an). |
| SuB in der Statusleiste anzeigen | Zeigt den SuB der ganzen Bibliothek rechts in der Statusleiste von calibre (standardmäßig an). |
| Statusspalte (optional) | Spalte mit dem Status eines Buchs (Aufzählung oder Text, Standard `#status`). Zählt die Bücher in Arbeit im Tooltip der Statusleiste; leer schaltet es ab. |
| Werte für „in Arbeit“ / „pausiert“ | Die Statuswerte für „wird gelesen“ und „pausiert“, durch Kommas getrennt, Groß-/Kleinschreibung egal. Die Vorbelegung deckt Deutsch und Englisch ab. |
| Fortschrittsspalte (optional) | Spalte mit dem Lesefortschritt in Prozent (Standard `#reading_progress`), für die Zahl „angelesen“; leer schaltet es ab. |
| Zählen, welche Funktionen ich nutze | Standardmäßig aus. Zählt, wie oft jede Funktion geöffnet wird (pro Monat, letzte 12 Monate), und behält nur diese Zahlen auf diesem Computer – siehe [Datenschutz](#datenschutz). „Nutzung anzeigen…“ zeigt, kopiert und löscht sie. |
| Schlagwort-Spalte | Das Feld, nach dem „SuB nach Schlagwort“ die Bücher gruppiert: `tags` (calibres eigene Schlagwörter, Standard) oder eine benutzerdefinierte Spalte mit Schlagwörtern, z. B. eine Genre-Spalte. |
| Monatsziel und Rekorde im Tooltip anzeigen | Ergänzt den Tooltip um das Monatsziel, die Abbau-Serie, den nächsten Meilenstein und die gelesenen Bücher im Vergleich zum Rekord (standardmäßig an). |
| Farben | Farbe jeder Datenreihe und Referenzlinie. Leer heißt „dem Theme folgen“; *Farben auf Theme-Standard zurücksetzen* entfernt alle eigenen Farben. |
| Benutzerdefinierte Spalte „gelesen“ / „zuletzt gelesen“ | Suchnamen der beiden Spalten, falls deine anders heißen. |
| Ziel-Kaufrate | Optionale Obergrenze für gekaufte Bücher pro Monat. Ist sie gesetzt, zeigt der Burn-up-Chart die Leserate, die diese Vorgabe impliziert, und der Chart „Kaufrate vs. Leserate“ eine Ziellinie samt Abweichung (rollierende 12 Monate). |
| Spalte Seitenzahl | Standard ist `pages` (calibres eigene Seitenzahl). Gib eine benutzerdefinierte Spalte an (z. B. aus dem Plugin „Count Pages“), um stattdessen deren Seitenzahlen für die Lesegeschwindigkeit zu nutzen; eine eigene Spalte kann auch von Hand ergänzte Zahlen aufnehmen, etwa für Papierbücher. |
| Spalte „Tage im SuB“ anlegen | Legt eine Spalte `#days_in_tbr` an, die calibre selbst berechnet: bei gelesenen Büchern die Tage zwischen Aufnahme und Lesen, bei ungelesenen die Tage seit der Aufnahme. Danach sortiert findest du die Bücher, die du am längsten besitzt, ohne sie gelesen zu haben. Danach calibre neu starten. |
| Abo-/Leihbücher nur als gelesen zählen | Schaltet die Funktion oben ein. Braucht die Ja/Nein-Spalte (*Spalte „Abo/Leihe“ anlegen* legt `#abo_leihe` an; danach calibre neu starten) und/oder eine Quellenspalte (z. B. `#quelle`) mit den Quellwerten für „geliehen“ (Standard `Kindle Unlimited, Skoobe, Onleihe, Bücherei`) und Aliasen für andere Schreibweisen, z. B. `KU = Kindle Unlimited`. Ein Buch gilt als geliehen, wenn die Spalte Ja sagt oder seine Quelle passt. |
| Reihen zusammenfassen | Eine Reihe pro Zeile, ihre Namen in calibre mit `=` getrennt, z. B. `Die Nebelgeborenen = Mistborn`. Angezeigt wird der erste Name. „Angefangene Reihen“, „SuB nach Reihen“, die Reihen-Prüfung und der Bericht zählen sie als eine Reihe. |

Die Einstellungen liegen in `plugins/readingprogress.json` im
Konfigurationsordner von calibre und bleiben über Neustarts erhalten.

## Entwicklung

```bash
git clone https://github.com/dkuester/calibre-burn-up-chart.git
cd calibre-burn-up-chart
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest      # Tests, Mindest-Coverage wird geprüft
.venv/bin/ruff check .          # Lint
```

Optional: `pip install -r requirements-qt.txt` installiert PyQt6, sodass
`tests/test_qt_smoke.py` auch jeden Dialog öffnet und zeichnet (offscreen,
ohne calibre); ohne PyQt6 wird diese Datei übersprungen.

Die CI führt ruff und pytest (Python 3.10 und 3.12) bei jedem Push auf `main`
und jedem Pull-Request aus.

**Rückblick-Test der Prognose.** `tools/backtest_forecast.py` prüft die Prognose an
der eigenen Geschichte einer Bibliothek: Jedes Monatsende der letzten fünf Jahre gilt
als „heute“, die Prognose aus den Daten bis dahin wird mit dem tatsächlichen SuB 3, 6
und 12 Monate später verglichen, für die Methode des Plugins und ein paar
Alternativen, und das Prognoseband wird an seinem 80-%-Ziel gemessen. Das Skript nennt
den Faktor, den die Daten für `BAND_CALIBRATION` in `export_reading_status.py`
nahelegen. Der aktuelle Wert stammt aus einem solchen Lauf, es lohnt sich also, ihn
einmal im Jahr zu wiederholen. Es braucht nur die Monatsstände (Zahlen, keine
Buchdaten) als CSV, die der Standalone-Export schreibt:

```bash
calibre-debug -e readingprogress/export_reading_status.py       # schreibt /tmp/readingprogress_log.csv
.venv/bin/python tools/backtest_forecast.py /tmp/readingprogress_log.csv --years 5
```

Benachbarte Prognosen überlappen sich, Unterschiede von wenigen Büchern zwischen den
Methoden sind also Rauschen. Das Werkzeug gehört nicht zum Release-ZIP.

<details>
<summary><strong>Projektstruktur</strong></summary>

```
readingprogress/
├── __init__.py              # Plugin-Metadaten, Version
├── main.py                  # GUI-Einbindung (Aktion, Menü)
├── config_dialog.py         # Einstellungsdialog
├── config_helpers.py        # Qt-freie Konfigurations-, Locale- und Migrationshilfen
├── config_setup.py          # Qt-freie Konfigurations-Defaults und einmalige Migrationen
├── settings_form.py         # Qt-freie Validierung der Einstellungsdialoge
├── stock.py                 # Qt-frei: Bestandsansicht nach den Leih-Einstellungen
├── dialog_logic.py          # Qt-freie Meldungen und Auswahl der Einstellungs- und Qualitätsdialoge
├── status_bar.py            # Qt-freie Berechnung der TBR-Anzeige in der Statusleiste
├── chart_common.py          # Qt-freie Chart-Berechnung und Farben
├── chart_logic.py           # Qt-freie Diagramm-Geometrie, Treffererkennung, Zoom/Pan-Rechnung
├── age_dialog.py            # Dialog für die Altersverteilung des SuB
├── chart_dialog.py          # Burn-up-Chart-Dialog (QPainter)
├── goal_dialog.py           # Dialog für das Jahresziel
├── data_gaps.py             # Qt-frei, Monate, die die Prognose verzerren
├── import_days.py           # Qt-frei, erkennt Sammel-Import-Tage
├── quality_dialog.py        # Dialog für die Datenqualität
├── rates_dialog.py          # Dialog für Kaufrate vs. Leserate
├── year_dialog.py           # Dialog für Bücher pro Jahr
├── year_review.py           # Qt-freie Zahlen des Jahresrückblicks
├── year_review_dialog.py    # Dialog des Jahresrückblicks
├── reading_goal.py          # Qt-frei, liest die Daten von „Reading Goal“ (nur lesend)
├── report.py                # Qt-freier Markdown-/HTML-Bericht
├── series.py                # Qt-frei, Reihen-Daten, Reihen zusammenfassen, Reihen-Prüfung, angefangene Reihen, SuB nach Reihen
├── tag_dialog.py            # Dialog für SuB nach Schlagwort
├── quick_settings.py        # kleine Eingabedialoge für die Menü-Einstellungen
├── loans.py                 # Qt-frei: geliehene Bücher aus dem Bestand genommen
├── tag_stats.py             # Qt-frei, ungelesene und gelesene Bücher je Schlagwort
├── series_backlog_dialog.py # Dialog für SuB nach Reihen
├── status_summary.py        # Qt-frei, Text und Tooltip des SuB in der Statusleiste
├── started_dialog.py        # Dialog für die angefangenen Reihen
├── delay_dialog.py          # Dialog für die Leseverzögerung
├── export_reading_status.py # liest die laufende calibre-Datenbank
├── localization.py          # gettext-Setup
├── translation.py           # Qt-freie Suche und Laden der .mo-Übersetzung
├── images/icon.png
└── translations/de/LC_MESSAGES/readingprogress.{po,mo}
tests/                       # pytest-Suite
tools/backtest_forecast.py   # Rückblick-Test der Prognose (nur Entwicklung, siehe unten)
make_icon.py                 # zeichnet images/icon.png (braucht matplotlib, nur Entwicklung)
```

`export_reading_status.py` läuft im calibre-Prozess und nutzt die laufende
Datenbank (`self.gui.current_db.new_api`). Die Charts zeichnet Qts QPainter.

</details>

<details>
<summary><strong>Release erstellen</strong></summary>

Das Plugin folgt [Semantic Versioning](https://semver.org/). Die Version ist das
Tupel `__version__` in `readingprogress/__init__.py`.

1. `__version__` anheben und einen Eintrag in [CHANGELOG.md](CHANGELOG.md) und
   [CHANGELOG.de.md](CHANGELOG.de.md) ergänzen.
2. Per Pull-Request nach `main` mergen.
3. Den Merge-Commit taggen: `git tag -a v1.8.0 -m "…" && git push origin v1.8.0`.
4. Die CI baut `ReadingProgress-<version>.zip` und veröffentlicht das Release.

</details>

## Datenschutz

Das Plugin sendet nichts irgendwohin: Es baut keine eigene Verbindung auf und hat
keine Telemetrie. Eine optionale Einstellung, **Zählen, welche Funktionen ich nutze**,
ist standardmäßig aus. Wenn du sie einschaltest, zählt das Plugin auf deinem Computer,
wie oft jede seiner Menü-Funktionen geöffnet wird, pro Kalendermonat für die letzten
12 Monate, und behält nur diese Zahlen in seinen calibre-Einstellungen. Es speichert
keine Titel, Autoren, Spaltennamen, Zahlen aus deiner Bibliothek (wie die Größe des
SuB), Pfade, Geräte, Uhrzeiten oder Kennungen. **Nutzung anzeigen…** in den
Einstellungen zeigt alles, was gespeichert ist, als reinen Text, den du kopieren
kannst – zum Beispiel um ihn in ein GitHub-Issue einzufügen, wenn du dem
Maintainer sagen möchtest, welche Funktionen du nutzt – und löschen. Ausschalten
beendet das Zählen; die Zahlen bleiben, bis du sie dort löschst. Sie liegen in der
Einstellungsdatei des Plugins, `plugins/readingprogress.json` im Konfigurationsordner
von calibre.

Der Dialog **Prognose im Rückblick** braucht eine eigene Aufzeichnung, die nicht zum
optionalen Zählen gehört: Einmal im Monat speichert das Plugin die Prognose dieses
Monats – niedriger, mittlerer und hoher SuB für 3, 6 und 12 Monate, neun Zahlen pro
Monat, keine Titel oder andere Buchdaten – in derselben Einstellungsdatei, nur auf
deinem Computer.

## Support

| | |
|---|---|
| Fehler und Ideen | [Issues](https://github.com/dkuester/calibre-burn-up-chart/issues). Bitte calibre-Version und Betriebssystem angeben. |
| Downloads und Änderungen | [Releases](https://github.com/dkuester/calibre-burn-up-chart/releases) · [CHANGELOG.de.md](CHANGELOG.de.md) |
| Geplante Funktionen | [ROADMAP.de.md](ROADMAP.de.md) |
| Frühere Historie | Pull-Requests bis v1.6.0 liegen im [archivierten Codeberg-Repo](https://codeberg.org/hortizept/calibre-burn-up-chart). |
| Mitwirken | Pull-Requests gegen `main`; die CI muss grün sein. |

## Danksagung

| Projekt | Rolle | Lizenz |
|---|---|---|
| [calibre](https://calibre-ebook.com) von Kovid Goyal | Die Host-Anwendung: Bibliothek, Datenbank, Oberfläche und Plugin-API. | GPL v3 |
| [Qt 6](https://www.qt.io) und [PyQt6](https://www.riverbankcomputing.com/software/pyqt/) | In calibre enthalten; alle Dialoge und Charts (QPainter). | LGPL v3 (Qt), GPL v3 (PyQt) |
| [Reading Goal](https://www.mobileread.com/forums/showthread.php?t=355769) von Thiago Oliveira | calibre-Plugin, dessen Jahresziel das Chart „Jahresziel“ liest (nur lesend). | GPL v3 |
| [pytest](https://pytest.org), [pytest-cov](https://github.com/pytest-dev/pytest-cov), [ruff](https://github.com/astral-sh/ruff), [matplotlib](https://matplotlib.org) | Nur Entwicklung: Tests, Coverage, Lint und das Icon. | MIT, MIT, MIT, PSF-basiert |

## KI-Unterstützung

Dieses Plugin wird mit Hilfe von KI-Programmierassistenten entwickelt.
Entwurfsentscheidungen, Review und Tests in calibre liegen bei einem Menschen.

## Lizenz

[GNU General Public License v3.0](LICENSE)
