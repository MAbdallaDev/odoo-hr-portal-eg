# Feature Specification: Dark mode of the employee portal

**Feature Branch**: `019-dark-mode`

**Created**: 2026-12-26

**Status**: Planned

**Input**: C-02 of `docs/level-1-changes.md`. It changes D-13 of spec 006 and `docs/design/design-guide.md` §7 ("not in 1.0"). Built on
top of `018-level-1-changes`, which changed the header, the dashboard, the contract page and most styles.

The number 019 only means "the next free number": 007 to 017 belong to levels 2 and 3.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - My pages follow my phone (Priority: P1)

Mona uses her phone in dark mode. Her portal is dark too, without any setting.

**Acceptance Scenarios**:

1. **Given** the device is in dark mode, **When** Mona opens the dashboard, **Then** page, header, menu, cards, tiles and footer are dark.
2. **Given** the same, **When** she opens My Profile, My Contract, My Department, Attendance, Time Off, a request form, a request, `/my` or
   the page of her password, **Then** each is dark and readable, forms, tables, badges, messages and dialogs included.
3. **Given** JavaScript is off, **Then** the pages still follow the device.
4. **Given** the device is in light mode and she never pressed the button, **Then** the pages look as before.

### User Story 2 - I choose myself (Priority: P1)

A button in the header changes between light and dark, whatever the device says.

**Acceptance Scenarios**:

1. **Given** a light page, **When** Mona presses the button, **Then** the page is dark at once, and stays dark on the next pages and after
   she closes the browser.
2. **Given** she chose light on a dark phone, **When** a page loads, **Then** it is never dark for a moment first.
3. **Given** a screen reader, **Then** the button is named "Dark mode" ("الوضع الداكن" on an Arabic page) and says whether it is on.
4. **Given** a keyboard only, **Then** the button is reached with Tab, shows where the focus is and is pressed with Enter or Space.
5. **Given** the browser blocks its storage, **Then** the button still changes the page that is open.

### User Story 3 - Nobody else is affected (Priority: P1)

**Acceptance Scenarios**:

1. **Given** Sara (customer), Omar (employee without access), Karim (internal user) or a visitor who is not logged in, **Then** every page is
   as before and has no button.
2. **Given** Mona downloads her contract as PDF, or prints a page, **Then** it is light.

## Scope: where dark mode applies

| Page | Dark |
|---|---|
| `/my/ess` and every page below it that our templates draw | yes |
| `/my`, `/my/home`, `/my/security` (opened from the menu under the name) | yes |
| Login, sign up, reset password, two factor | no: the person is not known yet |
| Other pages of Odoo (`/my/account`, `/my/addresses`, documents of other apps), error pages | no |
| Backend (`/odoo`), emails, the contract PDF, printing | no |
| Any page that the `website` app draws | no: the theme of the website owns its colours |

"Yes" holds only for a portal user who is an employee with access, the same persons who get our menu under their name. Dark is never
half applied: a page either has the button and both modes, or it is as before.

## Requirements *(mandatory)*

- **FR-001**: Dark mode MUST apply to the pages marked "yes" above, for a portal employee with access, and to them only.
- **FR-002**: Every other page and person MUST get the page as before, with no button.
- **FR-003**: Without a stored choice a page MUST follow `prefers-color-scheme`, with and without JavaScript.
- **FR-004**: The header MUST hold a button: a name for screen readers in English and Arabic, its state (`aria-pressed`), usable by
  keyboard, at least 44 px high and wide. Without JavaScript it is not shown.
- **FR-005**: The choice MUST be remembered in the browser (`localStorage`, key `hpe_theme`, values `light` or `dark`; any other value is
  ignored). Nothing is sent to the server or stored in the database.
- **FR-006**: A stored choice MUST be applied before the content of the page is drawn.
- **FR-007**: Colours MUST come from one set of variables with a light and a dark value. No style or template of the three addons holds a
  colour of its own outside the theme file.
- **FR-008**: In both modes text MUST reach a contrast of 4.5:1, status badges included, and the edges of form fields and every focus ring
  3:1 against what is around them (WCAG 2.1 AA).
- **FR-009**: No information MUST be given by colour alone. Logical properties and classes only, as before.
- **FR-010**: The contract PDF and printed pages MUST stay light.
- **FR-011**: The pages of attendance, with the check-out dialog of spec 018, MUST be readable in dark mode (checked after 018 is merged).

## Success Criteria *(mandatory)*

- **SC-001**: Every colour pair of the contrast table in `research.md` reaches its ratio in light and in dark, calculated by a test.
- **SC-002**: No page outside the scope table changes: no marker, no button, no script of ours.
- **SC-003**: Pictures of the pages in light and dark, English and Arabic, on a desktop and at 360 px show no unreadable part.
- **SC-004**: The button adds no database query.

## Edge cases

- A logo of a company is made for white paper: in dark it sits on a light backing, so a dark logo stays visible.
- The user chose dark, then access is revoked: the next page is light and has no button; the stored choice stays in the browser.
- Two tabs: the other tab takes the choice at its next page.
- A browser without `:has()` (older than 2023): pages stay light.

## Decisions

| # | Decision | Chosen | Not chosen |
|---|---|---|---|
| 1 | Pages outside our scope | stay light (safest) | dark everywhere in the portal |
| 2 | `website` installed | no dark mode on the pages it draws | dark on top of the theme of the website |
| 3 | The button | two states; a press stores the choice for good | a third "as the device" state: clear the browser data to get it back |
| 4 | Where the choice is kept | the browser | a field of the user (a write route and a database change) |
| 5 | Field edges in light mode | darker than Odoo's, on our pages only, to reach 3:1 | Odoo's light grey edge (1.3:1) |
| 6 | Other changes of light mode, on the same pages | a 2 px focus outline on buttons and fields; the language button of the footer takes the text colour, not Odoo's light orange (2.2:1) | leaving them below AA |

## Out of scope

The backend of Odoo, emails, the PDF, pages of other apps, a setting for the company.
