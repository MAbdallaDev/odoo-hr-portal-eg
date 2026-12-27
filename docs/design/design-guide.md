# Design guide: employee portal, level 1

The look is [portal-level-1.html](portal-level-1.html) (open it in a browser). The maintainer approved
all pages of level 1 on 2026-12-17. Its pages "Level 2 dashboard (plan)" and "Level 3 dashboard (plan)", added on
2026-12-27, only preview the plan (tiles of `docs/architecture.md` section 7): not approved, and nothing to build from yet. Copy the CSS from that file, after the comment `Proposed
hpe_portal.scss, compiled`; `o_hpe_` classes missing in the specs are safe to add. The specs decide behaviour, texts and class names; this guide only the look.

## 1. Colours

Use Odoo's Bootstrap variables only, never a hex value. **Odoo 19 has no `bs-` prefix**: write
`var(--border-color)`, not `var(--bs-border-color)`. The one place for colour values is
`hr_portal_eg/static/src/scss/hpe_theme.scss` (dark mode, spec 019): a new colour gets a variable
there with its dark value, and passes `TestThemeContrast`. Inside a `.card` `var(--body-color)` is
empty (Odoo): a component takes its text colour from its parent. Do not use `--secondary` or `.btn-secondary`: in the
Odoo portal it is a light orange.

| Use | Variable |
|---|---|
| Page background / card surface | `--tertiary-bg` / `--body-bg` |
| Text / secondary text | `--body-color` / `.text-muted` |
| Borders and shadow | `--border-color-translucent`, `--box-shadow-sm` |
| Welcome band, main button | `.text-bg-primary`, `.btn-primary` |
| Icons, current navigation item, current week tab, schedule days, chosen option | `--primary` on `--primary-bg-subtle` |
| Success, warning, danger | `--<tone>-bg-subtle` with `--<tone>-text-emphasis` |

## 2. Cards, tiles and status

- **Card tones** (`o_hpe_card_<tone>`): the card stays white; the tone colours a dot before the title and the
  subtitle label. `neutral` has no dot; `danger` also colours the value. The text must be clear without colour.
- **Cards:** two per row on phones; a last odd card takes the full row. One row from 992 px.
- **Tiles:** three per row on every width, inside one white panel without borders between tiles. From level 2, below
  768 px: two per row, the name beside the icon and the number at the end of the row (maintainer, 2026-12-27).
- **Status badges:** the specs' classes (`text-bg-success`, ...); the SCSS gives them soft colours.
- **Alerts:** `alert-success` done, `alert-info` working, `alert-warning` notice, `alert-danger` error.
  A page notice goes under the breadcrumbs; a form error goes above the form.
- **Empty state:** `fa-info-circle`, bold title, one sentence; a button only when the employee can act.

## 3. Sizes and spacing

| Item | Phone | From 992 px |
|---|---|---|
| Employee name in the band / card value | 18 px / 16 px | 24 px / 20 px |
| Card title, smallest text | 12 px | 13 px, 12 px for labels |
| Page title (`h2.h4`), attendance status | 20 px bold | 24 px bold |
| Tile label / icon box | 13 px / 36 px | 14 px / 52 px |

- Section titles (`o_hpe_section`): 16 px bold. Form fields: 16 px text below 768 px, so iPhones do not zoom in.
- Page width: at most 56rem, centred; request form and details 40rem (`o_hpe_narrow`). Corners: 0.75rem on
  cards and panels, 0.5rem inside them. Space: `g-2` between cards, `mb-3` between blocks.
- Two columns from 992 px: `o_hpe_columns` (equal) or `o_hpe_columns_side` (2 to 3); phones keep one.

## 4. Buttons and navigation

- Odoo's header on every portal page of an employee: white with a bottom border; on our pages as wide as the page. Company logo **and**
  name; without a logo, a 32 px box with the initials of the company (first two words). A long name is cut, never wrapped.
- User photo (Odoo's `_avatar` option) on our pages, a user icon on the others (G-L1-137); logo, photo and icon are 32 px. For a portal
  user it sits in one round 44 px button named "My account", with no name and no caret (spec 019, design A). Internal users keep Odoo's
  button.
- The menu under it, rows at least 44 px high. Employee: name and job title; My Profile, Password; Language; Appearance; Log out. Others:
  Odoo's menu with Addresses and Connection & Security, plus Language. Rows are plain (icon and text, no box); only Language and Appearance
  are segmented (`o_hpe_segments`), the chosen part with a check mark and bold text.
- Footer of a portal user: one centred line, "© company · Powered by Odoo". Visitors and internal users keep Odoo's footer.
- One `btn-primary` per screen; a second action, such as Request authorization, is `btn-outline-primary`.
  `btn-outline-danger` opens a confirmation, `btn-danger` confirms it, `btn-link` is for Back.
- `o_hpe_choice`: two radio buttons in boxes, for full or half day and for morning or afternoon.
- Every button, field and navigation link is at least 44 px high. Send and confirm buttons are full width on phones.
- Focus: a 2 px `--primary` outline on links; buttons and fields keep Odoo's ring. Hover only on what is clickable.
- Inner pages (`o_hpe_nav`): icons on phones, with the name shown only for the current page and hidden names for
  screen readers; icons and names from 768 px. Breadcrumbs with four levels hide "Home" on phones.

## 5. Icons

Font Awesome 4 from Odoo: `fa-file-text-o` contract, `fa-sitemap` department, `fa-user` profile, `fa-clock-o`
attendance, `fa-calendar` time off, `fa-map-marker` check in/out. Decorative icons have `aria-hidden="true"`.

## 6. Arabic and right-to-left

- Logical classes and properties only (`ms-*`, `me-*`, `margin-inline-*`). No sideways scroll at 360 px.
  The mockup's Arabic is a draft (spec 006).
- Put names and other data in `<bdi>`, and dates, times, phone numbers and distances in `<bdi dir="ltr">`.
  Without it, a name that ends with a bracket, such as "Cairo HQ (Main)", shows it on the wrong side.

## 7. What each spec must follow

| Spec | Follow |
|---|---|
| 002 | Band, cards, tiles, navigation, notice, empty state; creates the shared SCSS of sections 1 to 4 |
| 003 | Blocks in white `.card`s; label above value on phones, beside it from 576 px. Profile: photo beside name and job title, their labels only for screen readers. Contract from 992 px: Job beside Contract; working schedule below as five day boxes (`o_hpe_week`), rows on phones. Department beside colleagues. |
| 004 | Order: forgotten day (a warning), status, button or the reason why a check-in is not possible, result, information lines, totals (today, month), today, the month; a question (`<dialog>`, focus on "Cancel") before the check-out; the weeks of the month are tabs (`o_hpe_weeks`, Bootstrap tabs) with dates and total, in a second column from 992 px |
| 005 | List as cards below 768 px, table above; balances fill the row. Form: type with read-only balance, full or half day, dates (or date and half), duration, reason, document |
| 006 | Card order of section 8 (decision 2); Arabic and 360 px check of every page. Its "no dark mode in 1.0" was changed by spec 019 |
| 019 | Dark mode: follows the device, Appearance in the account menu changes it; text 4.5:1, field edges and focus 3:1 in both modes |

## 8. Decisions on the conflicts with the specs

The maintainer accepted all rows on 2026-12-17. The specs follow them, and so does the spec 001 code for
rows 1 to 9. The decisions on hours, balance and names are in the [brief](spec-changes-brief.md).

| # | Conflict | Decision |
|---|---|---|
| 1 | Tone named `good` in spec 002, `success` in spec 006 | `success` |
| 2 | Attendance card was second | Leave balance 10, pending requests 20, attendance 30: attendance takes the full row on phones |
| 3 | Level 2 adds a fourth card, so attendance loses the full row | No card for assets: their number is the badge of the "My Assets" tile (2026-12-27, G-GEN-018) |
| 4 | The shell of spec 001 repeated the employee's name on every page | No shell header; the welcome band (002) and the page titles replace it |
| 5 | Every notice was yellow | Each notice code has a tone: `success` for submitted, withdrawn and cancelled, `warning` for the others |
| 6 | Tile icon was `fs-2` in spec 002 | The sizes of section 3 |
| 7 | The SCSS used `--bs-border-color`, which Odoo does not define | Removed with the shell header |
| 8 | Demo names differed between the brief and the demo data | The names of brief §13 |
| 9 | Spec 006 T008 described cards with a coloured side border | The white cards of section 2 |
| 10 | Spec 003: avatar above one `<dl>` | Two `<dl>`, name and job title beside the avatar |
| 11 | Spec 003: the wage row's `<div>` breaks the label column | Keep the id, with `display: contents` from 576 px. Since spec 018 (C-16) the wage is a part of its own in the contract sheet |
| 12 | Spec 003: schedule name; one schedule only | No name; a day may show a second time after "or" (new field) |
| 13 | Spec 005 FR-006: no full or half day choice | Choice for half-day types; half day = one date, morning or afternoon |
| 14 | Spec 005: balance in the type's label; document only when required | Read-only balance field; document field always shown |
| 15 | Spec 005: hour types in the time off form | Separate "Authorization" (إذن) form, from 1 to 3 hours |
| 16 | Spec 004: one list of the last 30 days | Four calendar weeks in tabs, this week first. Since spec 018 (C-26) the weeks of the month, and the month before |
