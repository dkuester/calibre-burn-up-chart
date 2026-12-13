# Roadmap

*[English version](ROADMAP.md)*

Was für das Plugin geplant ist und welche Ideen offen sind. Was schon
erschienen ist, steht im [Changelog](CHANGELOG.de.md).

Die Reihenfolge folgt einer einfachen Regel: **Pflege und Qualität vor
neuen Features.** Ein Feature, das bestehenden Code bricht, kostet mehr,
als es wert ist.

## Barrierefreiheit

Die Diagramme lassen sich mit der Tastatur bedienen (Pfeiltasten,
Pos1/Ende, Bild ↑/↓, Eingabetaste, `+` `-` `0`, Umschalt mit den Pfeilen),
jedes Diagramm hat die Ansicht „Daten als Tabelle“, die Serien
unterscheiden sich außer durch die Farbe auch durch die Form der Marker,
und die Zeichnung wächst mit einer größeren Schrift der Anwendung.

Offen:

- **Test mit Screenreadern.** VoiceOver (macOS) und NVDA (Windows) von Hand
  prüfen: Werden Name und Beschreibung des Diagramms beim Fokus und beim
  Bewegen des Cursors vorgelesen, ist die Tabellenansicht lesbar, gehen
  die Tastenkürzel der Buttons? Befunde hier eintragen.
- **Bekannte Grenze.** Das Plugin kann einzelne Balken oder Punkte nicht
  für Screenreader bereitstellen: PyQt6 hat keine `QAccessible`-Schnittstelle
  zum Implementieren. Zu den einzelnen Werten führt die Tabellenansicht.
- **Farben prüfen.** Eigene Paletten sollten auf dem Diagrammhintergrund
  mindestens 3:1 erreichen; die Standardfarben sind getestet
  (`test_chart_common.py`).
