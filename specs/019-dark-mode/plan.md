# Implementation Plan: dark mode

**Branch**: `019-dark-mode` (from `018-level-1-changes`) | **Spec**: [spec.md](spec.md) | **Research**: [research.md](research.md)

## Summary

One theme file in `hr_portal_eg` holds the dark values of the colour variables and is applied by a media query or by an attribute on
`<html>`, only on pages that carry the marker `.o_hpe_theme`. The layout adds the marker, a button in the header and a small inline script
that applies the stored choice before the content is drawn. An Interaction runs the button. No model field, no route, no new library, no
change of Odoo's core.

## Technical context

Odoo 19 Community, Bootstrap 5.3.3 as compiled by Odoo, SCSS, one Interaction, Python templates tests. No new dependency. No new `sudo()`,
no new security rule.

## Files

| File | Change |
|---|---|
| `hr_portal_eg/static/src/scss/hpe_theme.scss` | new: the only file with colour values |
| `hr_portal_eg/views/portal_theme_templates.xml` | new: marker, inline script, button (inherits `portal.frontend_layout`) |
| `hr_portal_eg/static/src/interactions/theme_toggle.js` | new: the button |
| `hr_portal_eg/__manifest__.py` | the three files above |
| `hr_portal_eg/tests/test_theme.py`, `test_theme_script.py`, `theme_runner.js` | new |
| SCSS of the leave and attendance addons | nothing: they use variables only already |
| `docs/design/design-guide.md` | §1 the theme file, §7 and §8 dark mode is built |

The attendance templates, script and tests are not touched: its pages take the theme from the variables.

## Design

**Selectors.** The dark values are one SCSS mixin, included twice:

```scss
@media screen and (prefers-color-scheme: dark) {
  html:has(.o_hpe_theme):not([data-hpe-theme="light"]) { @include hpe-dark; }
}
@media screen {
  html:has(.o_hpe_theme)[data-hpe-theme="dark"] { @include hpe-dark; }
}
```

`screen` keeps printed pages light; the PDF uses the report bundle, which does not hold this file.

**Variables.** `--body-bg` is the surface of cards and `--tertiary-bg` the page, as in light, so no existing rule changes: dark only gives
them other values. Our own additions: `--o-hpe-control-border`, `--o-hpe-focus` (both modes), `--o-hpe-logo-bg` (dark).

**Both modes, on themed pages only.** Edges of fields take `--o-hpe-control-border` and focus gets a 2 px `--o-hpe-focus` outline: Odoo's own
edge (1.3:1) and focus shadow (25 % of the primary colour) do not reach 3:1.

**Header.** The list of the header does not wrap: on a narrow phone the name of the company is cut further, the button stays beside the
photo.

**Who.** `not website and hpe_header['has_menu'] and (hpe_page_key or path in ('/my', '/my/home', '/my/security'))`, computed in the header of
the layout.

**Script.** Inline: reads `localStorage['hpe_theme']`, accepts `light` or `dark`, sets `data-hpe-theme` on `<html>`; also on `pageshow`
(back button). Interaction `hr_portal_eg.theme_toggle`: shows the button, sets `aria-pressed` from the mode on screen, on press writes the
choice and the attribute, and follows a change of the device while nothing is stored. Storage errors are ignored.

**Label until "After 018".** The catalogs of translation are changed after the merge of 018 (they would conflict). Until then the button
takes its English or Arabic name from the language of the page in the template; T009 makes it a normal translatable text.

## Constitution check

No field, model, route, access rule or `sudo()` is added. Portal users get no new data. Nothing is stored on the server.
