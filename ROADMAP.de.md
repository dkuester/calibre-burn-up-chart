# Roadmap

*[English version](ROADMAP.md)*

Was für das Plugin geplant ist und welche Ideen offen sind. Im Moment
ist nichts geplant; übrig sind optionale Ideen, die bewusst
zurückgestellt wurden. Nichts davon hat eine feste Version. Was schon
erschienen ist, steht im [Changelog](CHANGELOG.de.md).

Die Reihenfolge folgt einer einfachen Regel: **Pflege und Qualität vor
neuen Features.** Ein Feature, das bestehenden Code bricht, kostet mehr,
als es wert ist.

## Niedrige Priorität (optional)

### Was-wäre-wenn-Rechner *(optional)*

Eine monatliche Kauf- und Leserate eingeben (etwa 1 kaufen, 3 bis 6
lesen) und sehen, wann die Prognose nach unten zeigt und wann der SuB 0
erreicht. Die Tabelle zum nötigen Tempo beantwortet die umgekehrte
Frage; Prognose und Tempo-Berechnung gibt es schon, es fehlen die
Eingabe und die Berechnung, wann die Linie kippt. Aufwand: mittel.

### Begrenztes Mittel für die Prognose *(optional)*

Die höchsten und niedrigsten Monate des typischen Monats an ihren
Nachbarn begrenzen, statt sie wegzulassen. Ein Rückblick-Test
(`tools/backtest_forecast.py`) ergab etwa 8 % weniger Fehler nach 12
Monaten und weniger Verzerrung, aber der Gewinn ist klein, und
`BAND_CALIBRATION` müsste neu kalibriert werden. Lohnt sich nur zusammen
mit anderer Arbeit an der Prognose. Aufwand: klein.
