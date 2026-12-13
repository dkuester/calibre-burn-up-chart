## [2.0.0] – 2026-12-13

Diese Version beschränkt das Plugin auf den SuB. Die unten genannten
Lesestatistiken entfallen, weil das Plugin
[Reading Nook](https://www.mobileread.com/forums/showthread.php?t=376498)
sie viel besser umsetzt. Reading Progress liest weiter `#gelesen` und
`#last_read`, Burn-up-Chart, Prognose und Datenqualität arbeiten wie bisher.
Version 1.12.0 enthält die entfernten Funktionen noch.

### Hinzugefügt

- **Bericht:** Der neue Abschnitt „SuB pro Jahr“ nennt Zugänge, gelesene
  Bücher, Veränderung und SuB am Ende jedes Jahres.

### Behoben

- **Bericht:** Ein Jahr ohne jedes Ereignis fehlt in „SuB pro Jahr“ nicht mehr
  (das Folgejahr hätte beide gezeigt). Eine unbrauchbare „Seitenzahl-Spalte“
  stoppt den Bericht nicht mehr; die Seiten im SuB entfallen dann.

### Entfernt

- **Lesestatus:** Statusspalte und Fortschrittsspalte entfallen samt ihren
  Einstellungen („Statusspalte“, Werte für „in progress“ und „paused“,
  „Fortschrittsspalte“), der Zeile zu den Büchern in Arbeit im Tooltip der
  Statusleiste und dem Reiter „Status“ der Datenqualitätsprüfung. Die
  Einstellungen werden einmalig aus der Einstellungsdatei des Plugins
  gelöscht.
- **Angefangene Reihen:** Menüeintrag und Dialog entfallen. „SuB nach Reihe“
  und die Reihenprüfungen der Datenqualität bleiben.
- **Jahresziel:** Menüeintrag, Dialog, der Abschnitt zum Jahresziel im Bericht
  und das Modul, das die Daten des Plugins „Reading Goal“ las, entfallen.
- **Bücher pro Jahr und Jahresrückblick:** Beide Menüeinträge und Dialoge
  entfallen, ebenso der Abschnitt zum Jahresrückblick im Bericht. Stattdessen
  gibt es im Bericht den neuen Abschnitt „SuB pro Jahr“: Zugänge, gelesene
  Bücher, Veränderung und SuB am Ende jedes Jahres.
- **Lesegeschwindigkeit:** Der Abschnitt „Reading speed“ im Bericht und die
  Zeile in der Kopfzeile des Diagramms Kauf- gegen Leserate entfallen, ebenso
  die Dauer bei den Seiten im SuB („Jahre bei der Lesegeschwindigkeit“). Die
  Seiten im SuB und die Einstellung „Seitenzahl-Spalte“ bleiben.

## [1.12.0] – 2026-12-01

### Hinzugefügt

- **Einstellungen im Symbolleisten-Menü:** Die Einstellungen, die du oft
  änderst, stehen jetzt im Menü des Symbolleisten-Knopfs, unter dem Report: die
  Schalter „Prognoselinie zeigen“, „SuB in der Statusleiste zeigen“ und
  „Monatsziel im Tooltip zeigen“ (anhakbar, sie wirken sofort) und ein
  Untermenü „Ziele“ mit Zieldatum, sanfter Reduktion und Ziel-Kaufrate, die
  jeweils ein kleines Eingabefeld öffnen. „Einstellungen …“ öffnet die ganze
  Einstellungsseite, die Spalten, Statuswerte, Abo/Leihe-Einrichtung und Farben
  behält. Menü und Seite speichern dieselben Werte.

- **Abo- und Leihbücher:** Bücher aus Kindle Unlimited, Skoobe, Onleihe oder
  einer Bücherei, die in calibre als Platzhalter stehen, zählen als gelesen,
  aber nicht mehr als gekauft. Standardmäßig aus (Einstellung „Abo-/Leihbücher
  nur als gelesen zählen“). Eine Ja/Nein-Spalte markiert sie (die
  Einstellungen können sie anlegen, `#abo_leihe`), optional auch eine
  Quellenspalte wie `#quelle` mit den Werten für „geliehen“ und Aliasen für
  andere Schreibweisen. Ein geliehenes Buch verlässt die ganze
  Bestandsrechnung: Gesamtbestand, gelesen, aufgenommene Bücher, Kaufrate und
  Adhärenz, Prognose, Lesedauer, Alter des SuB, den SuB der Statusleiste sowie
  die Serien- und Schlagwort-Auswertungen. Nur aus dem Gesamtbestand genommen,
  wäre der SuB zu klein, deshalb fällt es auch aus „gelesen“ heraus. Bücher
  pro Jahr (der Tooltip), der Jahresrückblick („n davon geliehen“), Seiten und
  Lesegeschwindigkeit zählen es weiter. Die Datenqualität hat einen neuen
  Reiter „Abo/Leihe“ mit wahrscheinlichen Platzhaltern (gelesen, am Lesetag
  oder am Tag davor aufgenommen, keine Datei) und einem Knopf, der die
  ausgewählten nach deiner Bestätigung markiert; es ist die einzige Stelle, an
  der das Plugin in Buchdaten schreibt. Ein Reiter „Quellen“ listet die Werte
  der Quellenspalte, damit uneinheitliche Schreibweisen auffallen. Alles wird
  lokal berechnet.

- **Warnung bei auffälligen Monaten:** Die Datenqualität hat einen neuen
  Reiter „Auffällige Monate“ für Monate im Prognosefenster (die letzten 24
  vollen Monate), die die Raten verzerren können: Monate mit weit mehr
  aufgenommenen Büchern als üblich (ein Sammelkauf oder -import, erkannt wie
  die Ausreißermonate im Kaufraten-Chart) und Monate, in denen viele gelesene
  Bücher kein Lesedatum haben (mindestens 10 und die Hälfte der gelesenen
  Bücher des Monats; sie zählen alle in dem Monat, in dem sie aufgenommen
  wurden). Der Reiter nennt den üblichen Monat, wie die SuB-Änderung pro Monat
  ohne den Überhang aussähe, und einen etwaigen Sammel-Import-Tag im Monat und
  zeigt die Bücher in calibre. Das Burn-up-Chart ergänzt die Legende der
  Prognose um eine Zeile, sobald es mindestens einen solchen Monat gibt; der
  Tooltip der Statusleiste bleibt, wie er ist. Aus der Prognose wird nichts
  herausgenommen, und Monate außerhalb des Fensters, starke Lesemonate und
  ruhige Monate stehen nicht in der Liste. In der Bibliothek des Autors sind
  es zwei Monate (Januar und September 2026). Alles wird lokal berechnet.

- **Jahresrückblick:** Ein neuer Dialog (Menüeintrag nach „Bücher pro Jahr“)
  mit den Zahlen eines Kalenderjahrs: gelesene Bücher und Vorjahresvergleich
  (ein laufendes Jahr gegen dieselben Monate des Vorjahrs), gelesene Seiten,
  Rekordmonat, dickstes Buch, die Änderung des SuB mit Zugängen und gelesenen
  Büchern und die längste Serie von Monaten, in denen der SuB gesunken ist. Den
  Bericht kannst du als HTML oder Markdown speichern; ein Knopf zeigt die
  Bücher des Jahres in calibre. Jahre mit geschätzten Lesedaten oder fehlenden
  Seitenzahlen sagen das in einer Notiz. Alles wird lokal aus den vorhandenen
  Zahlen berechnet.

- **Prognose im Rückblick:** Ein neuer Dialog prüft die Prognose gegen das,
  was danach kam. Er zeigt, wie oft der tatsächliche SuB 3, 6 und 12 Monate
  später im Prognoseband lag (das Band soll ihn zu 80 % halten), den mittleren
  Fehler je Horizont und eine Tabelle der einzelnen Prognosen. Die Monate vor
  dieser Version werden nachträglich aus den Monatsständen mit dem heutigen
  Verfahren berechnet (ein Rückblick, als „berechnet“ gekennzeichnet); ab
  jetzt zeichnet das Plugin außerdem die Prognose jedes Monats auf (neun
  Zahlen, keine Buchdaten, in `plugins/readingprogress.json`, nie gesendet),
  die dann die berechnete ersetzt („aufgezeichnet“). Ab 20 Vergleichen sagt
  der Dialog, ob das Band zu schmal (unter 70 %) oder sehr breit (über 95 %)
  wirkt. In der Bibliothek des Maintainers ergibt der Rückblick 78 % (126 von
  162 Prognosen).

## [1.11.0] – 2026-11-30

### Geändert

- **Begrenztes Mittel für die Prognose:** Der typische Monat hinter Prognose und
  nötigem Tempo (gekaufte und gelesene Bücher pro Monat, letzte 24 volle Monate)
  ist jetzt ein begrenztes (winsorisiertes) Mittel: Die 10 % höchsten und
  niedrigsten Monate werden auf die Werte ihrer Nachbarn gesetzt, statt
  weggelassen zu werden (vorher: getrimmtes Mittel ohne die 20 % höchsten und
  niedrigsten). Ein Rückblick-Test über fünf Jahre an der Bibliothek des Besitzers
  ergab etwa 8 % weniger Fehler nach 12 Monaten (39,2 statt 42,7 Bücher; nach
  3 Monaten 20,3 statt 19,7, nach 6 Monaten 30,0 statt 30,7) und weniger
  Verzerrung (−22,6 statt −32,0 Bücher nach 12 Monaten): Das getrimmte Mittel
  schnitt hohe Kaufmonate ab und war zu optimistisch. Die Methode ist in beiden
  Hälften des Zeitraums besser. In der Bibliothek des Besitzers steigt die
  Steigung der Prognose von +4,9 auf +6,3 Bücher pro Monat, die Prognose ist
  also pessimistischer. Kaufziel-Auswertung und Lesetempo nutzen weiter das
  getrimmte Mittel.

- **Prognoseband neu kalibriert:** `BAND_CALIBRATION` ist 1,4 (vorher 1,6): Mit
  dem begrenzten Mittel hält das Band den tatsächlichen SuB in 79 % / 84 % /
  73 % der Fälle nach 3 / 6 / 12 Monaten (vorher 81 % / 82 % / 71 %); die Daten
  legen 1,41 nahe (erste Hälfte 1,73, zweite 1,17; vorher 1,62, 1,86 und 1,25).

## [1.10.0] – 2026-11-29

### Behoben

- **Jahresziel-Dialog:** Der Dialog „Jahresziel“ (aus den Daten des Plugins
  „Reading Goal“) zeigte seit 1.8.0 statt des Charts „AttributeError:
  'AnnotationRenderer' object has no attribute 'draw_pace'“, weil 1.8.0 die
  Tempo-Sätze des Burn-up-Charts durch eine Tempo-Tabelle ersetzt und die Methode
  entfernt hat, die der Dialog noch aufrief. Die Methode ist für die Kopfzeile
  des Dialogs wieder da.

### Geändert

- **Kompakterer Statusleisten-Tooltip:** Mit allem eingeschaltet war der
  Tooltip auf etwa dreizehn Zeilen gewachsen. Zusammengehörige Zeilen sind
  jetzt eine: das Ziel dieses und des letzten Monats („Dieser Monat: −3
  (Ziel erreicht) · Vormonat: +8 (Ziel verfehlt)“) und die in diesem Monat
  gelesenen und gekauften Bücher („Diesen Monat gelesen: 9
  (24-Monats-Rekord: 16) · Gekauft: 6 (Ziel 2: 4 darüber)“). Zwei Zeilen
  weniger, nichts weggelassen; die Einstellungen bleiben.

### Hinzugefügt

- **Lesetempo im Kaufraten-Chart:** Die Kopfzeile von „Kaufrate vs.
  Leserate“ zeigt jetzt das Lesetempo – Seiten pro Monat und pro Tag, wie im
  Abschnitt „Lesetempo“ des Berichts (ein getrimmtes Mittel über bis zu 24
  volle Monate, aus den Büchern mit Seitenzahl) –, damit das Tempo neben den
  Raten steht, zu denen es gehört. Ohne genug Daten oder bei einer
  unbrauchbaren Seitenzahl-Spalte entfällt die Zeile. Das Chart im
  HTML-Bericht bleibt unverändert; seine Tabelle hat die Zahlen.

- **Seiten im SuB:** Der Abschnitt „Bibliothek“ des Berichts nennt jetzt die
  Seiten im SuB und wie lange sie beim Lesetempo reichen, z. B. „≈ 492.000
  (Seitenzahl bekannt für 876 von 1615 Büchern, der Rest geschätzt mit 256
  Seiten)“ und „≈ 24,7 Jahre (1.661 Seiten/Monat)“, und die Kopfzeile von
  „Alter des SuB“ hat eine Zeile mit beidem („≈ 492.000 Seiten im SuB · ≈ 25
  Jahre beim Lesetempo“). Die Seiten stammen aus der Seitenzahl-Spalte der
  Einstellungen; ungelesene Bücher ohne Seitenzahl werden mit dem Median der
  Bibliothek geschätzt, wie das Lesetempo es bei gelesenen Büchern tut. Die
  Schätzung ist auf Hunderter (unter 10.000 Seiten) oder Tausender gerundet,
  damit sie nicht genauer aussieht, als sie ist. Ohne Seitenzahlen oder ohne
  Lesetempo entfallen die Teile, die nicht zutreffen.

- **Statusprüfung im Dialog „Datenqualität“:** Mit einer Statusspalte bekommt
  „Datenqualität prüfen“ einen Reiter „Status“ für Bücher, deren Status nicht
  passt: als gelesen markiert, aber mit dem Status „in Arbeit“ oder
  „pausiert“; angelesen (Fortschritt über 0 %) ohne passenden Status – die
  Bücher, die der Tooltip als „angelesen“ zählt; und „in Arbeit“ ohne jeden
  Fortschritt (ein pausiertes Buch ohne Fortschritt wird nicht aufgeführt, ein
  Pausieren vor dem Beginn ist plausibel). Sie nutzt Statusspalte,
  Statuswerte und Fortschrittsspalte aus den Einstellungen; ohne
  Fortschrittsspalte läuft nur die erste Prüfung. Sortierbar, Doppelklick zeigt
  das Buch in calibre, „Alle in calibre zeigen“ und „Als CSV speichern…“
  funktionieren wie auf den anderen Reitern. Die Meldung für eine saubere
  Bibliothek nennt jetzt auch Probleme beim Status.

- **SuB nach Schlagwort:** Ein neuer Dialog („SuB nach Schlagwort“ im
  Plugin-Menü) zeigt, welche Genres sich stapeln: die 20 Schlagwörter mit den
  meisten ungelesenen Büchern als waagerechte Balken, ungelesen und – heller –
  gelesen, mit dem Anteil ungelesen. Ein Schlagwort, dessen Anteil über dem
  Durchschnitt der Bibliothek liegt, ist markiert (▲). Schlagwörter mit
  weniger als fünf Büchern bleiben außen vor; die Kopfzeile nennt, wie viele
  der Schlagwörter gezeigt werden und wie viele Bücher keins haben. Ein Buch
  hat mehrere Schlagwörter, die Balken ergeben also nicht die Zahl der
  Bücher. Ein Klick auf einen Balken zeigt die ungelesenen Bücher des
  Schlagworts in calibre. Das Feld ist calibres `tags` oder eine
  benutzerdefinierte Spalte mit Schlagwörtern (neue Einstellung
  „Schlagwort-Spalte“). Gezählt werden die Bücher des Burn-up-Charts, also
  die mit Datum des Hinzufügens.

- **Lokale Nutzungszähler (standardmäßig aus):** Eine neue Einstellung,
  „Zählen, welche Funktionen ich nutze (bleibt auf diesem Computer)“.
  Eingeschaltet zählt das Plugin, wie oft jede Menü-Funktion geöffnet wird –
  Burn-up-Chart (und wie oft über die Schaltfläche der Statusleiste),
  Leseziel, Zeit zwischen Kauf und Lesen, Kaufrate vs. Leserate, Bücher
  pro Jahr, Alter des SuB, Angefangene Reihen, SuB nach Reihen,
  Datenqualität und Bericht –, pro Kalendermonat für die letzten 12 Monate,
  und behält nur diese Zahlen auf diesem Computer. Nichts wird irgendwohin
  gesendet, das Plugin hat keine Telemetrie; es werden keine Titel, Autoren,
  Spaltennamen, Zahlen aus der Bibliothek, Pfade, Geräte, Uhrzeiten oder
  Kennungen gespeichert. „Nutzung anzeigen…“ zeigt alles Gespeicherte als
  reinen Text, mit „Kopieren“ (zum Einfügen in ein GitHub-Issue, wenn du es
  teilen möchtest) und „Zähler zurücksetzen“. Ausschalten beendet das Zählen;
  die Zahlen bleiben, bis sie zurückgesetzt werden. Das README hat einen
  neuen Abschnitt „Datenschutz“.

- **Bücher pro Jahr:** Ein neuer Dialog („Bücher pro Jahr“ im
  Plugin-Menü) mit einem Balken pro Kalenderjahr für die gelesenen Bücher.
  Der Teil eines Balkens, dessen Lesedatum nur geschätzt ist – das Buch hat
  kein Datum „zuletzt gelesen“, also gilt das Datum des Hinzufügens wie im
  Burn-up-Chart –, ist heller gezeichnet und hat einen eigenen
  Legendeneintrag; in der Bibliothek des Besitzers sind das alle Jahre vor
  2018. Die Kopfzeile nennt das Mittel der letzten fünf vollen Jahre und
  das beste Jahr, das laufende Jahr ist als „bis heute“ markiert. Der
  Tooltip nennt die Bücher mit geschätztem Datum und einen etwaigen
  Ausreißermonat (siehe Kaufraten-Chart), und ein Klick auf einen Balken
  zeigt die Bücher des Jahres in calibres Bücherliste. Bücher ohne Datum
  des Hinzufügens bleiben außen vor.

- **Ausreißermonate im Chart „Kaufrate vs. Leserate“:** Monate mit weit
  mehr gekauften oder gelesenen Büchern als in den Monaten ringsum sind mit
  einem grauen Streifen markiert, stehen in der Legende als „Ausreißermonat
  (weit über dem üblichen)“, und der Hover-Tooltip sagt es ebenfalls. Ein
  Monat zählt, wenn er den Median der 12 Monate auf jeder Seite um drei
  robuste Standardabweichungen und um mindestens 20 Bücher übertrifft –
  ein Sammelkauf oder -import fällt auf, ein paar Bücher über einem ruhigen
  Median oder ein starker Lesemonat nicht. Der Median ist lokal, weil sich
  das Kaufniveau über die Jahre ändert. Das erklärt einen Sprung in den
  12-Monats-Mitteln; die Prognose ändert sich nicht, sie schneidet die
  Monate nach Rang ab.

- **Kurzfristiger Trend neben der Prognose:** Unter der Veränderung
  gegenüber vor 12 Monaten zeigt der Statusleisten-Tooltip „Letzte 6 Monate:
  +8,5 pro Monat (typisch) · Prognose: +4,9“. Der erste Wert ist der Median
  der monatlichen Netto-Änderungen des SuB über die letzten sechs vollen
  Monate, ein einzelner Sammelmonat verschiebt ihn kaum; der zweite ist die
  Steigung der Prognose (typische Käufe minus typisch Gelesenes pro
  Monat). Die Prognose beruht auf 24 Monaten und hinkt einer
  Verhaltensänderung hinterher – der kurzfristige Wert zeigt sie früher. Er
  braucht drei volle Monate, lässt den Prognoseteil weg, wenn es keine
  Prognose gibt, und die Einstellung für das Monatsziel blendet ihn ebenfalls
  aus.

- **Bücher in Arbeit:** Mit einer Statusspalte zählt der
  Statusleisten-Tooltip unter dem Anteil des SuB die Bücher, die gelesen
  werden, pausiert oder angelesen sind, z. B. „In Arbeit: 5 · pausiert: 4 ·
  angelesen: 6“. Vier neue, optionale Einstellungen: die Statusspalte
  (Standard `#status`; leer schaltet die Zeile ab), die Statuswerte für „in
  Arbeit“ und „pausiert“ (durch Kommas getrennt, Groß-/Kleinschreibung egal;
  die Vorbelegung deckt Deutsch und Englisch ab) und eine Fortschrittsspalte
  in Prozent (Standard `#reading_progress`). Angelesen heißt: nicht gelesen,
  der Status ist keiner der beiden, aber der Fortschritt liegt über 0 % –
  begonnen, ohne dass der Status es sagt. Aufzählungs-, Text- und
  Spalten mit mehreren Werten funktionieren; eine fehlende oder anders
  getypte Spalte lässt die Zeile einfach weg. Die Bücher zählen weiter zum
  SuB.

- **Kaufbremse:** Ist ein Kaufziel gesetzt, vergleicht der
  Statusleisten-Tooltip die in diesem Monat gekauften Bücher damit, neben
  den gelesenen: „Gekauft: 6 in diesem Monat · Ziel: 2 pro Monat (4
  darüber)“ – oder „(noch 2 frei)“, solange noch Platz ist, „(im Soll)“ auf
  dem Ziel. Sie nutzt das vorhandene Kaufziel aus den Einstellungen, keine
  neue Option; ohne Ziel entfällt die Zeile. Die Zeilen zum Monatsziel
  stehen jetzt in der Reihenfolge Netto dieses Monats, Vormonat,
  gelesene Bücher, gekaufte Bücher, Abbau-Serie und nächster Meilenstein.

- **Meilenstein und Rekord:** Zwei weitere Zeilen im Statusleisten-Tooltip.
  „Nächster Meilenstein: SuB 1600 (noch 15)“ nennt den nächsten runden SuB
  unter dem heutigen (100er-Schritte ab einem SuB von 500, 50er ab 100,
  darunter 10er; der letzte ist 0) und wie viele Bücher bis dahin fehlen.
  „Gelesen: 9 in diesem Monat · Rekord (24 Mon.): 16“ vergleicht die in
  diesem Monat gelesenen Bücher mit dem besten Monat der letzten 24 Monate –
  ein Fenster, damit ein Sammelimport von Lesedaten vor Jahren nicht zum
  unerreichbaren Rekord wird. Die Einstellung für das Monatsziel heißt
  jetzt „Monatsziel und Rekorde im Tooltip anzeigen“ und blendet diese
  Zeilen ebenfalls aus.

- **Abbau-Serie:** Unter dem Monatsziel zeigt der Statusleisten-Tooltip,
  wie viele Monate in Folge der SuB gesunken ist, und deinen Rekord, z. B.
  „Abbau-Serie: 1 Monat · Rekord: 2“. Ein Monat zählt, wenn der SuB am
  Monatsende unter dem des Vormonats liegt; ein Monat, in dem er nur gleich
  blieb – oder in dem nichts passierte –, beendet die Serie. Der laufende
  Monat zählt, sobald er unter 0 liegt, und beendet keine Serie, solange
  er es nicht tut. Die Zeile erscheint, sobald es eine Serie oder einen
  Rekord gibt; die Einstellung für das Monatsziel blendet sie ebenfalls aus.

- **Monatsziel in der Statusleiste:** Der Tooltip des SuB in der
  Statusleiste zeigt jetzt, wie dieser und der letzte Monat gelaufen
  sind: die Netto-Änderung des SuB (SuB heute minus SuB am Ende des
  Vormonats), z. B. „Dieser Monat: −3 · Monatsziel erreicht“ und
  „Vormonat: +8 · Monatsziel verfehlt“. Höchstens 0 – mindestens so
  viele Bücher lesen, wie dazukommen – erreicht das Ziel; solange es
  nicht erreicht ist, steht dabei, wie viele noch fehlen. Nur der Tooltip
  ändert sich; eine neue Einstellung („Monatsziel im Tooltip anzeigen“,
  standardmäßig an) schaltet die Zeilen ab.

## [1.9.1] – 2026-11-29

### Geändert

- **Prognoseband:** Das schattierte Unsicherheitsband ist jetzt 1,6-mal
  so breit und enthält den tatsächlichen SuB damit wirklich in etwa
  80 % der Fälle. Ein Rückblick über fünf Jahre (monatliche Prognosen
  einer Bibliothek, 3, 6 und 12 Monate voraus) zeigte, dass das alte
  Band ihn nur in etwa 65 % der Fälle enthielt: Die Prognosefehler
  wachsen schneller, als das Band annahm, weil sich Kauf- und Leserate
  selbst ändern. Prognoselinie und typischer Monat bleiben gleich; frühestes
  und spätestes Datum für SuB = 0 rücken weiter auseinander. Der Faktor
  heißt `BAND_CALIBRATION`; für verschiedene Zeiträume ergab der
  Rückblick 1,25 bis 1,86.

## [1.9.0] – 2026-11-29

### Hinzugefügt

- **Anteile von Gelesen und SuB:** Neben den Zahlen zeigt das Plugin
  jetzt, welcher Anteil aller Bücher gelesen ist und welcher noch im SuB
  liegt: im Hover-Tooltip des Burn-up-Charts („Gelesen: 412 (63 %)“,
  „SuB: 240 (37 %)“), im „Heute“-Label, im Tooltip der Statusleiste
  (neue Zeile „SuB: 240 (37 % der Bibliothek)“) und im Bericht unter
  „Bibliothek“, wo „Ungelesen (SuB)“ jetzt wie „Gelesen“ einen Anteil
  hat. Beide Anteile werden einzeln gerundet und ergeben zusammen
  deshalb manchmal 99 oder 101 %.

## [1.8.1] – 2026-11-06

### Behoben

- **Statusleiste:** Der SuB-Tooltip importierte den alten Helfer für das
  nötige Tempo und stürzte bei jeder Aktualisierung der Statusleiste ab
  („cannot import name 'pace_lines'") – ab 1.8.0. Er baut seine
  Tempo-Zeilen jetzt aus dem gemeinsamen
  `pace_goals()`/`pace_tooltip_lines()`. Ein Test parst das Plugin-Paket
  und schlägt fehl, wenn ein modulübergreifender Import einen nicht
  existierenden Namen nennt.

## [1.8.0] – 2026-11-05

### Hinzugefügt

- **Nötiges Tempo bis zum Ziel:** Unter dem Titel des Burn-up-Charts
  steht eine kompakte Tabelle: eine Zeile pro Ziel (SuB = 0 und sanfter
  Abbau), eine Spalte pro Weg – „nur mehr lesen“ (Kaufen wie bisher),
  „nur weniger kaufen“ (Lesen wie bisher) und der gemischte Weg (Kauf
  halbieren und den Rest lesen), z. B. „SuB = 0   26,4   0,3   10,3 →
  16,1“. Die nötige Leserate setzt die typische Kaufrate voraus, die
  Kaufgrenze die typische Leserate (dieselben robusten Raten wie die
  Prognose, siehe unten). Reicht selbst ein Kaufstopp nicht, nennt die
  gemischte Zelle, wie viel man dann lesen muss. Mit gesetzter
  Ziel-Kaufrate gibt es eine einzige Spalte (die Leserate bei diesem
  Ziel). Der Info-Knopf erklärt die Berechnung; die Tabelle bleibt auch
  in der 5- und 2-Jahres-Ansicht stehen. Der Bericht zeigt dieselben
  Zahlen unter „Ziel und Prognose“.

- **Lesegeschwindigkeit:** Der Bericht bekommt einen Abschnitt
  „Lesegeschwindigkeit“: gelesene Seiten pro Monat und pro Tag, aus den
  Büchern mit bekannter Seitenzahl (nur volle Monate, als getrimmtes
  Mittel, damit ein Monat mit ein paar dicken Büchern nicht verzerrt;
  Monate ohne Lesen zählen als 0). Er nennt, bei wie vielen der gelesenen
  Bücher eine Seitenzahl vorlag; Bücher ohne werden mit der mittleren
  Seitenzahl geschätzt. Die Quelle ist einstellbar:
  standardmäßig calibres eigenes Feld `pages` oder eine benutzerdefinierte
  Spalte (z. B. aus dem Plugin „Count Pages“), die auch von Hand ergänzte
  Zahlen für Papierbücher aufnehmen kann.

- **Kaufziel:** Optionale Obergrenze für gekaufte Bücher pro Monat
  (Einstellungen). Ist sie gesetzt, ersetzt der Burn-up-Chart die zwei
  berechneten Wege durch die Leserate, die diese Vorgabe impliziert, und
  der Chart „Kaufrate vs. Leserate“ zeichnet eine gestrichelte Ziellinie
  und nennt die Abweichung über rollierende 12 Monate (getrimmtes Mittel
  und Bücher über Plan) im Kopf und im Bericht.

- **Jahresziel (mit dem Plugin „Reading Goal“):** Hat das separat
  installierte Plugin „Reading Goal“ Daten für die aktuelle Bibliothek,
  bekommt das Menü den Eintrag „Jahresziel“. Das Ziel ist dort eine
  Jahresliste von Büchern; das Chart zeigt die gelesenen Listenbücher
  über das Jahr gegen ein Soll, das gleichmäßig bis zum Ziel am
  31. Dezember steigt, dazu die Hochrechnung beim bisherigen Tempo, alle
  gelesenen Bücher laut eigenen Daten (grau) und darunter die Bücher pro
  Monat. Der Kopf nennt das Soll für heute, den Vorsprung oder Rückstand,
  die nötigen Bücher pro Monat und die Seiten. Dazu kommen eine
  Jahresauswahl, ein Vorjahresvergleich, Tooltips mit den Büchern (Klick
  zeigt sie in calibre) und PNG-/Zwischenablage-Export. Der Bericht
  bekommt dieselben Zahlen, dazu die Monate, weitere Challenges, alle
  Zieljahre und wie viele Listenbücher aus dem SuB kamen. Die Dateien
  von „Reading Goal“ werden nur gelesen, nie geschrieben.

- **Reihen-Prüfung in der Datenqualität:** „Datenqualität prüfen“
  bekommt neben dem Lesedatum einen Tab „Reihen“. Er listet Reihen unter
  mehreren Namen („Expanse“, „The Expanse“, „The Expanse-Serie“; Namen,
  die sich nur in Groß-/Kleinschreibung, Satzzeichen, einem Artikel am
  Anfang oder einem Wort wie „Serie“ unterscheiden), Bandnummern, die in
  einer Reihe mehrfach vorkommen, und Lücken (ein früherer Band
  ungelesen, obwohl ein späterer gelesen ist). Ein Doppelklick zeigt die
  Bücher in calibre, der Tab lässt sich als CSV speichern. Der Bericht
  zählt die drei Arten im Abschnitt „Datenqualität“. Es wird nichts
  geändert.

- **Sammel-Import-Tage in der Datenqualität:** Ein Tab „Sammel-Importe“
  listet Tage, an denen mindestens 20 Bücher aus mindestens 15
  verschiedenen Reihen oder von verschiedenen Autoren (Reihe, ohne
  Reihe der erste Autor) aufgenommen wurden, typisch bei Umzug oder
  Neuaufbau der Bibliothek. Ihr Aufnahmedatum ist vermutlich das
  Importdatum, nicht das Kaufdatum. Bundles (viele Bücher eines Autors
  oder einer Reihe) zählen nicht. Pro Tag stehen Bücher, Reihen/Autoren,
  die größte Gruppe und wie viele gelesen, vor der Aufnahme gelesen,
  ohne Lesedatum und ohne Datei sind (die CSV hat zusätzlich die Zahl
  der Autoren und die Buch-IDs). Ein Doppelklick
  zeigt die Bücher des Tages in calibre, der Tab lässt sich als CSV
  speichern. Der Tab zum Lesedatum sagt, wie viele seiner Fälle an
  einem solchen Tag aufgenommen wurden. Es wird nichts geändert.

- **Angefangene Reihen:** Ein neuer Menüeintrag listet die angefangenen,
  aber nicht beendeten Reihen (mindestens zwei Bücher, teils gelesen,
  teils ungelesen): Fortschritt („60/76“), den nächsten ungelesenen Band
  mit Nummer und Titel und wann zuletzt etwas aus der Reihe gelesen
  wurde. Die am längsten liegengebliebenen Reihen stehen oben. Bei einer
  Lücke zeigt eine zweite Spalte den ersten Band nach dem höchsten
  gelesenen. Ein Doppelklick zeigt den nächsten Band in calibre; Knöpfe
  zeigen den nächsten Band oder die ganze Reihe, und die Liste lässt
  sich als CSV speichern.

- **SuB nach Reihen:** Ein neues Chart zeigt die 20 Reihen mit den
  meisten ungelesenen Büchern als liegende Balken. Der Kopf sagt, wie
  viele ungelesene Bücher überhaupt zu einer Reihe gehören und welchen
  Anteil am SuB die 20 größten ausmachen. Der Tooltip ergänzt
  gelesen/gesamt und den Anteil am SuB; ein Klick auf einen Balken zeigt
  die ungelesenen Bücher der Reihe in calibre. PNG-/Zwischenablage-Export
  wie in den anderen Charts.

- **SuB in der Statusleiste:** Rechts in der Statusleiste von calibre
  steht dauerhaft der aktuelle SuB mit der Veränderung gegenüber vor
  12 Monaten, z. B. „SuB: 1652 ▲172“. Der Tooltip nennt gelesen/gesamt,
  den SuB vor 12 Monaten und das nötige Tempo; ein Klick öffnet das
  Burn-up-Chart. Die Zahl folgt der ganzen Bibliothek (wie die Charts)
  und aktualisiert sich etwa eine Sekunde nach neuen, gelöschten oder
  als gelesen markierten Büchern sowie beim Bibliothekswechsel. Sind die
  Spalten nicht nutzbar, steht dort „SuB: –“ mit dem Grund im Tooltip.
  Abschaltbar in den Einstellungen.

- **Reihen zusammenfassen:** Wer eine Reihe mal auf Deutsch, mal auf
  Englisch liest, hat sie unter zwei Namen. In den Einstellungen fasst
  das Feld „Reihen zusammenfassen“ solche Namen zusammen, eine Reihe pro
  Zeile, z. B. `Die Nebelgeborenen = Mistborn`; angezeigt wird der erste
  Name. „Angefangene Reihen“, „SuB nach Reihen“, die Reihen-Prüfung und
  der Bericht zählen sie als eine Reihe. Ist ein Band in einer Sprache
  gelesen, gilt er auch in der anderen als gelesen: Er ist weder „nächster
  Band“ noch eine Lücke, und dieselbe Nummer unter zwei Namen ist keine
  doppelte Bandnummer. Im SuB zählt das ungelesene Buch weiter mit, wie
  im SuB-Diagramm. Im Tab „Reihen“ der Datenqualität übernimmt der Knopf
  „Namen zusammenfassen“ markierte Gruppen aus „Mehrere Namen“ in die
  Liste. Die Seriennamen in calibre bleiben unverändert.

### Geändert

- **Setzt calibre 9.3.1 oder neuer voraus**, die erste Version mit einer
  fehlerbereinigten eingebauten Spalte „Pages“, die eine geplante
  Seitenzahl-Auswertung nutzen wird.

- **Robuste Prognose mit Unsicherheitsband:** Die Prognose fittet keine
  Regression über die letzten 12 Monate mehr, die Sammel-Importe und
  große Käufe stark kippten. Sie schreibt jetzt den heutigen SuB mit dem
  *typischen* Monat fort: Kauf- und Leserate als Mittel der letzten
  24 vollen Monate ohne die 20 % höchsten und niedrigsten Monate. Im
  Rückwärtstest mit einer echten Bibliothek sagt das den SuB etwa
  zehnmal genauer voraus. Ein schattiertes Band zeigt, wo der SuB in
  80 % der Fälle liegen wird; es wird mit der Zeit und bei kurzer
  Historie breiter. Statt eines exakten Tages nennen Chart und Bericht
  eine Monatsspanne („Realistisch: SuB = 0 zwischen 03.2031 und
  11.2034“), „frühestens …“ oder wie schnell der SuB wächst. Mit
  weniger als 3 vollen Monaten (der erste Monat mit dem
  Anfangsbestand und der laufende Monat zählen nicht) gibt es keine
  Prognose, sondern einen Hinweis; unter 12 Monaten ist sie als
  vorläufig gekennzeichnet. „Prognoselinie anzeigen“ schaltet Linie,
  Band und Hinweis.

- **Legende des Burn-up-Charts aus dem Weg:** Die Legende steht jetzt
  links oben, wo die kumulierten Linien meist niedrig beginnen, und
  verdeckt so keine steigende Prognose mehr. Würde sie dort mehr
  Linien verdecken als rechts oben, rückt sie nach rechts.

### Behoben

- **Tage in Ortszeit:** Aufnahme- und Lesedaten fallen jetzt auf
  denselben Tag wie in der Bücherliste von calibre. calibre speichert
  sie in UTC, daher zählte ein abends (deutscher Zeit) aufgenommenes
  oder gelesenes Buch bisher zum Vortag, am Monatsende sogar zum
  Vormonat. Das betrifft alle Charts, den Bericht, die Datenqualität
  (Sammel-Importe, gelesen vor Aufnahme) und die angefangenen Reihen.

## [1.7.0] – 2026-10-26

### Hinzugefügt

- **PNG-Export und Zwischenablage:** Knöpfe „Als PNG speichern…“ und
  „In Zwischenablage kopieren“ in allen Chart-Dialogen. Sie erfassen
  das Chart so, wie es gerade zu sehen ist, also mit Zoom, Verschiebung
  und aktivem Theme.

- **Bericht:** „Bericht speichern…“ im Menü der Werkzeugleiste schreibt
  die Kennzahlen (Bibliothek, letzte 12 Monate, Ziel und Prognose,
  Leseverzögerung, Altersverteilung des SuB, Datenqualität) als
  Markdown oder als einzelne HTML-Seite, die zusätzlich das Burn-up-
  und das Kaufraten-Chart enthält.

- **Altersverteilung des SuB:** Ein neues Chart zeigt die ungelesenen
  Bücher nach ganzen Jahren seit der Aufnahme (ab 10 Jahren in einem
  gemeinsamen Balken), mit Anzahl, Anteil und Median-Alter. Ein Klick
  auf einen Balken zeigt dessen Bücher in der Bücherliste von calibre.
  PNG-/Zwischenablage-Export wie bei den anderen Charts.

- **Datenqualität prüfen:** Ein neuer Menüeintrag listet gelesene
  Bücher, deren Lesedatum die Charts nicht nutzen können (kein
  Lesedatum oder gelesen vor der Aufnahme), sortierbar nach
  Aufnahmedatum, um Sammel-Importe zu erkennen. Ausgewählte oder alle
  lassen sich in der Bücherliste von calibre anzeigen oder als CSV
  speichern. In der Bibliothek wird nichts verändert.

- **Spalte „Tage im SuB“:** Ein Knopf in den Plugin-Einstellungen legt
  eine calibre-Spalte `#days_in_tbr` an, die calibre selbst aus
  Aufnahmedatum und den Lese-Spalten berechnet: bei gelesenen Büchern
  die Tage zwischen Aufnahme und Lesen, bei ungelesenen die Tage seit
  der Aufnahme. Sie ist immer aktuell, sortiert numerisch und verändert
  keine Buchdaten.

- **Kaufrate vs. Leserate:** Ein drittes Chart, aufrufbar über das
  Menü am Werkzeugleisten-Knopf. Es zeigt Zugänge und gelesene Bücher
  pro Monat als Mittel über 12 Monate und färbt die Fläche dazwischen
  danach, ob der SuB schrumpft oder wächst. Eine Kennzahlenzeile fasst
  die letzten 12 Monate zusammen, der Tooltip zeigt die Werte jedes
  Monats. Zeitraum-Auswahl und PNG-/Zwischenablage-Export wie beim
  Burn-up-Chart.

- **Zeitraum (Burn-up-Chart):** Eine Auswahl „Zeitraum“ im
  Chart-Dialog: „Alles", „Letzte 5 Jahre", „Letzte 2 Jahre". Die
  begrenzten Zeiträume enden heute, damit der jüngere Verlauf das Chart
  füllt; der Titel nennt dann den Zeitraum, und die Legende zeigt nur
  die Datenreihen. Zoom und Verschieben bleiben im Zeitraum, und die
  Wahl wird gespeichert.

### Geändert

- **Verzögerungs-Chart** funktioniert jetzt wie die anderen Charts:
  Tooltips nennen das Buch, ein Klick auf einen Punkt zeigt es in
  calibre, Mausrad zoomt und Ziehen verschiebt, eine Zeitraum-Auswahl
  berechnet Median und Mittelwert für diesen Zeitraum neu, die Punkte
  nutzen die einstellbare Farbe von „Gelesen“, und das Chart lässt sich
  als PNG speichern oder in die Zwischenablage kopieren.

- **Setzt calibre 8.0 oder neuer voraus.** Das Plugin nutzt nur noch
  Qt 6; der Kompatibilitätscode für Qt 5 ist entfallen.

- **Klarere Fehlermeldungen:** Fehlt die Spalte „gelesen“ oder
  „zuletzt gelesen“ oder hat sie den falschen Typ, nennen die Charts
  die Spalte und wo man sie ändert, statt einer kurzen Meldung in der
  Statuszeile. Die Einstellungen warnen schon beim Speichern. Andere
  Lesefehler öffnen einen Dialog mit Details.
- Projekt von Codeberg zu GitHub umgezogen; CI und Releases laufen
  jetzt über GitHub Actions.
- Testsuite auf 110 Tests erweitert, mit Pflicht-Coverage von 100 % auf
  den Qt-freien Modulen; die CI läuft unter Python 3.10 und 3.12.
- Konfigurations-Standards und Migrationen von `__init__.py` nach
  `main.py` verschoben, damit der Build mit `calibre-customize -b` nicht
  mehr bricht, wenn ein neuer Helfer hinzukommt.

### Behoben

- Beim Hineinzoomen ins Burn-up-Chart ragen Linien nicht mehr in die
  Achsenränder.
- Die Beschriftung der Y-Achse stimmt wieder: Schritte wie 2,5 wurden zu
  „0, 2, 5, 7, 10, 12“ abgeschnitten, kleine Achsen zeigten „0, 0, 1,
  1“. Buchzahlen haben jetzt ganzzahlige Schritte.
- Die Achse des Verzögerungs-Charts in Jahren nutzt das
  Dezimaltrennzeichen der calibre-Sprache („1,5“ statt „1.5“).
- Eine leere Bibliothek oder eine ohne Aufnahmedaten zeigt jetzt „Keine
  Daten für diese Auswertung verfügbar.“ statt eines unübersetzten
  Fehlers.
- Ein Zieldatum in der Vergangenheit bleibt in den Einstellungen
  erhalten, statt beim Speichern auf heute zu springen.

## [1.6.0] – 2026-10-16

### Hinzugefügt

- **Dunkelmodus:** Beide Charts folgen jetzt dem aktuellen Calibre-Theme.
  Bei dunkler Farbpalette wechselt die Chart-Optik (Hintergrund, Achsen,
  Raster, Text, Legenden-/Hinweis-Boxen) auf helle Farben auf dunklem
  Grund, und die konfigurierbaren Serienfarben fallen auf kontrastreichere
  Dunkeltheme-Standards zurück – außer der Nutzer hat eine Farbe explizit
  gewählt. Auch die festen Farben des Verzögerungs-Charts bekommen
  dunkle Varianten.

### Geändert

- Serienfarben folgen jetzt standardmäßig dem Theme (leerer Wert) statt
  festen Hex-Werten; nur explizit gewählte Farben werden gespeichert.
  Ein neuer Button „Farben auf Theme-Standard zurücksetzen" setzt
  eigene Farben zurück.
- Einmal-Migration der Farben: Wer nie eine Farbe angepasst hat (noch
  auf den alten Light-Standards), wird auf „auto" umgestellt, damit der
  Dunkelmodus greift.

## [1.5.0] – 2026-10-16

### Hinzugefügt

- **Prognoselinie:** Lineare Regression über die letzten 12 Monate des
  Backlogs (SuB), als gestrichelte Linie gezeichnet, mit Angabe des
  realistischen Datums, an dem der SuB 0 erreicht – neben dem
  Wunsch-Zieldatum. Abschaltbar über „Prognoselinie anzeigen"
  (standardmäßig an).

- **Interaktive Tooltips:** Beim Überfahren eines Datenpunkts erscheinen
  Datum und Gesamt/Gelesen/SuB.

- **Zoom und Pan:** Mausrad zoomt um den Cursor, Ziehen verschiebt,
  Doppelklick setzt die Ansicht zurück.

- **Konfigurierbare Farben:** Jede Datenreihe und Referenzlinie lässt
  sich in den Plugin-Einstellungen umfärben.
- Unit-Test-Suite (`pytest`, 34 Tests) für die
  Datenverarbeitungs-Funktionen.
- Forgejo-Actions-CI-Workflow (`ruff` + `pytest` bei jedem Push und
  Pull Request).

### Geändert

- Plugin umbenannt zu **„Reading Progress"** (vorher „Lesefortschritt").
  Die Konfiguration wird automatisch vom alten Plugin übernommen.
- Oberfläche vollständig internationalisiert: englische Bezeichner,
  Docstrings und Kommentare; deutsche und englische UI-Texte.
- `ChartWidget`-Zeichnung in Renderer-Klassen aufgeteilt
  (`AxesRenderer`, `SeriesRenderer`, `LegendRenderer`,
  `AnnotationRenderer`).
- Version auf 1.5.0 angehoben.

## [1.4.0] – 2026-10-02

### Hinzugefügt

- Zweite Auswertungsoption: „Zeit zwischen Kauf und Lesen". Für jedes
  als gelesen markierte Buch berechnet das Plugin die Zeitspanne
  zwischen dem Hinzufügen zu Calibre und dem letzten Lesedatum. Das
  Ergebnis erscheint als Streudiagramm mit Median- und Mittelwertlinie
  sowie einer Kopfzeile mit Kennzahlen (Median, Mittel, Spanne,
  Anzahl).
- Dropdown-Menü am Toolbar-Button zur Wahl zwischen Burn-up-Chart und
  Lese-Verzögerungs-Analyse.
- Neue Hilfsfunktion `berechne_lesezeit()` in `export_lesestatus.py`.
- Neues Modul `delay_dialog.py` mit Widget und Dialog für das
  Verzögerungs-Chart.

### Geändert

- Version auf 1.4.0 angehoben.

## [1.3.0] – 2026-09-25

### Geändert

- Das Chart wird jetzt direkt in Calibre über QPainter gezeichnet.
  Der gesamte matplotlib-Subprozess ist entfallen, ebenso die
  Zwischen-CSV und die PNG-Ausgabe. Das Plugin benötigt keine externe
  Python-Installation mehr.
- `main.py` wurde deutlich vereinfacht: Es holt nur noch die Daten aus
  der Live-Bibliothek und öffnet den Chart-Dialog.

### Entfernt

- `zeichne_chart.py` (ersetzt durch eine QPainter-Implementierung im
  Calibre-Prozess).
- Die Zwischen-CSV (`/tmp/burndown_log.csv`).
- Die gerenderte PNG-Datei (`/tmp/lesefortschritt.png`).
- Der Cache für `zeichne_chart.py` im Temp-Verzeichnis.
- Alle `subprocess`-Aufrufe und die Python-Interpreter-Suche.
- Die Parameter `--log-pfad` und `--ausgabe-pfad`.