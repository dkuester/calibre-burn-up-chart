# Roadmap

*[Deutsche Version](ROADMAP.de.md)*

What is planned for the plugin and which ideas are open. What has shipped
is in the [changelog](CHANGELOG.md).

Priorities follow a simple rule: **maintenance and quality before new
features**. A feature that breaks existing code costs more than it is
worth.

## Accessibility

The charts can be used with the keyboard (arrow keys, Home/End, Page
Up/Down, Enter, `+` `-` `0`, Shift with the arrows), every chart has a
"Data as table" view, the series differ by marker shape as well as color,
and the drawing grows with a larger application font.

Open:

- **Test with screen readers.** Check VoiceOver (macOS) and NVDA (Windows)
  by hand: do the chart's name and description get read on focus and when
  the cursor moves, is the table view readable, do the buttons' keyboard
  shortcuts work? Note what you find here.
- **Known limit.** The plugin cannot expose single bars or points to a
  screen reader: PyQt6 has no `QAccessible` interface to implement. The
  table view is the way to the individual values.
- **System high-contrast mode.** The charts use their own palette and do
  not follow a high-contrast theme of the system. Custom colors that fall
  below 3:1 on the chart background get a warning in the settings; the
  defaults are tested (`test_chart_common.py`).
