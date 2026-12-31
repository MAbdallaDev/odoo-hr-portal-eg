# Research: dark mode

Read on 2026-12-26 in `odoo-src/odoo/addons` (19.0) and in the compiled `web.assets_frontend` of a database with the three addons.

## R1. What Odoo 19 gives a portal page

- Bootstrap 5.3.3 (`web/static/lib/bootstrap/js/dist/base-component.js:24`).
- The dark mode of Odoo is for the backend only: the bundle `web.assets_web_dark` (`web/__manifest__.py`, "COLOR SCHEME BUNDLES") and the cookie
  `color_scheme` (`web/models/ir_http.py:77`), loaded by `web.webclient_bootstrap` (`web/views/webclient_templates.xml:301`). No frontend
  template reads it.
- `web/static/src/scss/bootstrap_overridden.scss:60` sets `$enable-dark-mode: false` for the backend. The compiled **frontend** stylesheet
  still holds Bootstrap's `[data-bs-theme="dark"]` block. It needs the attribute, so it cannot follow the device without JavaScript, and it
  leaves the colours that Odoo compiled as fixed values untouched (R3). We do not use it: our block sets the variables itself.
- Frontend variables have no `--bs-` prefix (`--body-bg`, not `--bs-body-bg`).
- `portal.frontend_layout` (`portal/views/portal_templates.xml:3`) draws the header `nav.navbar.bg-light`; `web.frontend_layout`
  (`web/views/webclient_templates.xml:38`) the footer `.o_footer.bg-light` with `web.brand_promotion`.
- `$color-mode-type` stays `data` (`web/static/lib/bootstrap/scss/_variables.scss:388`).

## R2. Where the variables must sit

`body:has(.o_hpe_page, .o_hpe_brand_name)` declares `--o-hpe-*` (`hpe_portal.scss`): the dark values of these three must be declared on
`body` too, because a declaration on an ancestor does not win over one on the element itself. Every other variable is declared on `:root`.
`var(--primary)` is used by none of Odoo's compiled rules, only by ours, so dark may lighten it; `.btn-primary` and `.text-bg-primary` take
their colour from elsewhere (`--btn-bg`, `--primary-rgb`).

## R3. Colours that Odoo compiled as fixed values

These do not follow the variables of `:root`; the theme overrides each inside its dark block:

`.card --card-bg`, `.modal --modal-bg`, `.modal-content` (text, its fields), `.dropdown-menu --dropdown-bg` and its active item,
`.list-group --list-group-bg`, `.list-group-item` text (`#000000`), `.form-control` and `.form-select` (text, background, disabled, the
arrow of the select), `.form-check-input`, `.input-group-text`, `.table --table-border-color`, `.btn-primary`, `.btn-outline-primary`,
`.btn-outline-danger`, `.btn-close`, `.text-primary`, `.text-danger`, `.text-muted` inside a dialog or a menu, `.bg-light` (from `--light-rgb`),
`.o_portal_navbar_content`, `.o_portal_security_body section`, the grey Odoo logo of the footer.

Found by the pictures, not by reading (T004): **every `.card .card-body` is painted white with black text**
(`:where(.card:not([data-vxml])) .card-body`, specificity 0,4,0), `.bg-100` (the cards of `/my`), `.btn-light` and `.alert-secondary` (the
password page). The language button of the footer is `btn-outline-secondary`, light orange: 2.2:1 on white, in light too.

`.card` also sets `--body-color: var(--card-color)` with an empty `--card-color`: inside a card `var(--body-color)` is not valid and the
text takes the colour of its parent.

## R4. Contrast table

Checked by `TestThemeContrast` in both modes on the compiled stylesheet. Text 4.5, edges and focus 3.

| Foreground | Background | Ratio |
|---|---|---|
| `--body-color` | `--body-bg`, `--tertiary-bg`, `--secondary-bg` | 4.5 |
| `--secondary-color` | `--body-bg`, `--tertiary-bg` | 4.5 |
| `--link-color`, `--link-hover-color` | `--body-bg`, `--tertiary-bg` | 4.5 |
| `--<tone>-text-emphasis` (success, info, warning, danger, primary) | `--<tone>-bg-subtle` | 4.5 |
| `--danger-text-emphasis` | `--body-bg` | 4.5 |
| `--primary` (sheet headings) | `--body-bg` | 4.5 |
| `--o-hpe-icon` | `--o-hpe-icon-bg`, `--o-hpe-surface` | 3 |
| `--o-hpe-control-border` (edges of fields) | `--body-bg`, `--tertiary-bg` | 3 |
| `--o-hpe-focus` | `--body-bg`, `--tertiary-bg` | 3 |
| white | `rgb(--primary-rgb)` (welcome band) | 4.5 |
| text of `.btn-primary`, `.btn-danger` | its background, and on hover | 4.5 |
| background of `.btn-primary`, `.btn-danger` | `--body-bg` | 3 |
| text of `.btn-outline-primary`, `.btn-outline-danger` | `--body-bg`, `--tertiary-bg` | 4.5 |
| text of `.bg-100`, `.btn-light` (dark) | its background, and on hover | 4.5 |
| language button of the footer | `--body-bg`, `--tertiary-bg` | 4.5 |

The test calculates the pairs of the stylesheet. What a page really draws (which rule wins) is measured in a browser by T004 and T007.

## R7. What the measurement in a browser saw (2026-12-27)

Headless Chrome on the demo data, user Mona, English and Arabic, 1280 and 360 px, light and dark: 94 views, 3414 texts, field edges and
icons. No pair below AA, lowest text contrast 4.53 in both modes, no view wider than the screen, no light surface left in dark. The login
page had no marker.

## R5. No flash

The stylesheets are in `<head>`, so nothing is painted before them; the device preference is a media query in them. A stored choice needs a
script: a small inline one, the first thing inside `#wrapwrap`, so it runs before any content below it is parsed. An asset bundle would be
too late (`web.assets_frontend_lazy` is loaded after the page). No CSP header is set on these pages by Odoo.

## R6. Who the page is for

`hr.employee._hpe_account_header_values()['has_menu']` is true exactly for a portal user who is an employee with access; the header of
`portal_hpe_header_brand` already holds it in `hpe_header`, so the theme adds no query. With `website` installed the rendering context of a
page holds `website`.

## R8. Design A: the header menu and the footer (2026-12-27)

- The header is `portal.frontend_layout` and `portal.user_dropdown`; spec 018 already extends both. The button is Odoo's own dropdown link:
  no name, no caret, `data-bs-auto-close="outside"` so that a choice does not close the menu. Bootstrap keeps `aria-expanded`.
- Languages: `frontend_languages` and `url_localized`, as `portal.language_selector` uses them. Without `website` Odoo switches by the plain
  link; `js_change_lang` is kept for `website`.
- Footer: `web.frontend_layout`; the line reuses `web.brand_promotion`, so "Powered by" comes translated by Odoo. The login page of
  Odoo 19 has no footer at all (`no_footer`), so nothing changes there; reset password and error pages keep the language.
- Job title: `_hpe_account_header_values` returns it for an employee with access only. One more query; the header stays at 3 added.

### Tests of spec 018 that changed, and why

| Test (`test_header.py`) | Change |
|---|---|
| `EMPTY_HEADER`, `TestHeaderValues.test_keys_and_plain_values` and the tests that compare the whole dictionary | new key `job_title` |
| `TestHeaderValues.test_query_count` | 3 queries instead of 2 for an employee with access (job title) |
| `TestHeaderMenu.assertNativeMenu` | a portal user has no name on the button; internal users as before |
| `TestHeaderMenu.test_three_items_in_order`, `test_name_escaped` | the name is read in the menu, not on the button |

New: `test_job_title_of_the_menu`. `TestHeaderBrand` and `TestHeaderDesign` did not change. In `test_theme.py`, `TestThemeButton` (spec 019,
T003) became `TestThemeChoice`; its checks of size and of the header row moved to `TestAccountButton.test_size`.
