# Roadmap

*[Deutsche Version](ROADMAP.de.md)*

What is planned for the plugin and which ideas are open. At the moment
nothing is planned; what is left are optional ideas that were
deliberately put off. Nothing here has a fixed version. What has shipped
is in the [changelog](CHANGELOG.md).

Priorities follow a simple rule: **maintenance and quality before new
features**. A feature that breaks existing code costs more than it is
worth.

## Low priority (optional)

### What-if calculator *(optional)*

Enter a monthly purchase and reading rate (say buy 1, read 3 to 6) and
see when the forecast turns downward and when the TBR would reach 0. The
required-pace table answers the reverse question; the forecast and
required-pace code exist, what is missing is the input and the
calculation of when the line turns. Effort: medium.

### Capped mean for the forecast *(optional)*

Cap the highest and lowest months of the typical month at their
neighbours instead of dropping them. A back-test
(`tools/backtest_forecast.py`) found about 8 % less error after 12 months
and less bias, but the gain is small and `BAND_CALIBRATION` would have to
be calibrated again. Worth doing only together with other work on the
forecast. Effort: small.
