# Feature Specification: Dashboard, translations, demo data and release 1.0

**Feature Branch**: `006-dashboard-release-1-0`

**Created**: 2026-12-09

**Status**: Built; released on 2027-01-01 (tag `v1.0.0`)

**Input**: User description: "Release 1.0 of odoo-hr-portal-eg, last spec: summary cards on
the Employee Self-Service dashboard (attendance today, annual leave balance, pending time off),
service tiles from installed addons only, empty states; Arabic translations for the three release 1.0
addons with a glossary; complete demo data for every persona; README with screenshots and a
check-in GIF, Apps Store description pages; release checklist (version, CHANGELOG, tag v1.0.0,
Apps Store only with the author's approval); upgrade-safe."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See my day at a glance (Priority: P1)

Mona opens the Employee Self-Service dashboard on her phone. Above the service tiles she sees up to
three summary cards: her attendance status today ("Checked in since 08:57" or "Not checked in"),
her remaining annual leave in days, and the number of her time off requests still waiting for a
decision. Each card opens the matching page. Under the cards she sees one tile per service that is
installed (My Contract, My Department, My Profile, Attendance, Time Off), never a tile for a service
that is not installed.

**Why this priority**: the dashboard is the first page every employee sees; without the cards the
portal is a menu, not a self-service home. It is the visible result of release 1.0.

**Independent Test**: on a database with the three release 1.0 addons and test employees, log in as an
employee with an annual leave allocation, one pending request and an open attendance, open
`/my/ess`, and check the three card values, their links and the tiles.

**Acceptance Scenarios**:

1. **Given** Mona is checked in since 08:57 (her timezone) and has 21 allocated annual days with
   2 taken, **When** she opens `/my/ess`, **Then** she sees "Annual leave balance: 19 days",
   "Attendance: Checked in since 08:57" (green tone) and "Pending requests: N" where N is the
   number of her requests waiting for approval.
2. **Given** Mona is not checked in, **When** she opens the dashboard, **Then** the attendance card
   says "Not checked in" with the neutral tone.
3. **Given** Mona has no pending request, **When** she opens the dashboard, **Then** the pending
   card shows 0 with the neutral tone; with one or more it shows the count with the warning tone.
4. **Given** the company has no annual leave type configured, **When** Mona opens the dashboard,
   **Then** the annual leave card is not shown and the other cards are unchanged.
5. **Given** only `hr_portal_eg` is installed, **When** Mona opens the dashboard, **Then** she sees
   no summary card section and exactly the tiles My Contract, My Department and My Profile.
6. **Given** any card or tile, **When** Mona taps it, **Then** the page it points to opens with
   HTTP 200 (no tile or card points to a page that does not exist).
7. **Given** Mona's company shows wages on the contract page, **When** she opens the dashboard,
   **Then** no card contains her wage or any amount of money.

---

### User Story 2 - Use the portal in Arabic (Priority: P2)

Mona switches the portal language to Arabic. Every text of the release 1.0 pages (dashboard, profile,
contract, department, attendance, time off, messages, buttons, notices and the browser messages of
the check-in button) is in Arabic, the layout flows right to left, and nothing overlaps on a
360-pixel-wide phone screen. Hala sees the backend additions (portal access buttons, wizard,
settings, work location geofence fields, menus) in Arabic too.

**Why this priority**: most employees in the target companies prefer Arabic; an English-only portal
blocks the release but not the testing of the features.

**Independent Test**: load Arabic on a database with the three addons, log in as an employee with
Arabic as language, open every release 1.0 page at 360 px width, and confirm there is no English text
from these addons and no layout break; run the translation completeness test.

**Acceptance Scenarios**:

1. **Given** Arabic is loaded and Mona's language is Arabic, **When** she opens any release 1.0 page,
   **Then** every string coming from the three addons is shown in Arabic.
2. **Given** the attendance page in Arabic, **When** location permission is denied, **Then** the
   message shown by the browser script is the Arabic text.
3. **Given** a 360 px wide screen in Arabic, **When** Mona opens the dashboard, **Then** cards are two
   per row, tiles three per row, and the layout is mirrored (icons and spacing on the correct side).
4. **Given** a translator opens the glossary, **When** they translate a new term, **Then** the
   glossary gives one approved Arabic word for each release 1.0 business term.

---

### User Story 3 - Try the product with ready demo data (Priority: P2)

A reviewer (the author or an Apps Store visitor) runs `make demo` and logs in as each
persona of brief §13. Every persona works end to end without manual setup: Mona and Youssef can check
in at their office and request time off, Karim approves time off in the backend, Hala grants and
revokes portal access, Ahmed sees only Nile Heights KSA data, Sara Customer sees no Employee
Self-Service entry.

**Why this priority**: demo data is how the product is reviewed and how screenshots are made; it
is not needed by a real company.

**Independent Test**: `make demo` finishes with a clean log; follow `quickstart.md` persona by
persona.

**Acceptance Scenarios**:

1. **Given** a fresh demo database, **When** Mona logs in, **Then** her dashboard shows a leave
   balance, a pending request and her attendance history of the last days.
2. **Given** the demo database, **When** Sara Customer logs in, **Then** `/my` has no Employee
   Self-Service entry and `/my/ess` redirects her to `/my`.
3. **Given** the demo database, **When** Ahmed logs in, **Then** he sees only Riyadh Office as his
   work location and only his own data.

---

### User Story 4 - Ship release 1.0 (Priority: P3)

The author publishes release 1.0: the three addons have README files with screenshots, an Apps
Store description page each, a CHANGELOG entry, a git tag `v1.0.0`, green CI, coverage of at least
90 % per addon, and an install / uninstall / reinstall check. Publishing on the Odoo Apps Store
happens only after the author approves it.

**Why this priority**: needed to hand the release over, but only after the features are done.

**Independent Test**: run the release checklist in `quickstart.md`: `make lint`, `make test`,
`make coverage` per addon, `make demo`, install/uninstall/reinstall, then check README, index.html,
CHANGELOG and the tag.

**Acceptance Scenarios**:

1. **Given** all specs 001-006 are done, **When** the release checklist is run, **Then** every item
   is ticked with evidence (command output or file).
2. **Given** a database with the three addons installed, **When** they are uninstalled and
   installed again, **Then** both steps finish without error or warning in the log.
3. **Given** the release is tagged, **When** the author has not approved the Apps Store, **Then**
   `make release-apps` is not run.

---

### Edge Cases

- Employee with no annual leave allocation: the balance card shows 0 days (warning tone), not an
  error.
- Annual leave type configured but archived, or belonging to another company: the card is omitted.
- Annual leave type counted in hours: the card shows the balance in hours with the word "hours"; a type
  counted in days shows days (gap G-L1-082).
- Negative remaining balance (allocation reduced after leaves were taken): shown as a negative
  number with the danger tone.
- Employee checked in yesterday and never checked out (open attendance from a previous day): the
  card still says "Checked in since" with the date and time, not only the time.
- Employee whose calendar has no timezone: times use the employee timezone fallback chain
  (`employee._get_tz()`), ending in UTC.
- Employee without any tile (impossible with the core installed, but tested): the dashboard shows
  an empty state, never an empty grid.
- A release 2.0 or 3.0 addon is not installed: its tile and card never appear; nothing checks whether it
  is installed.
- Arabic not loaded on the database: pages fall back to English without error.
- An Interaction string missing from `ar.po`: the English text is shown (no crash, test flags it).
- Release on a database where the addons were never installed: install from scratch must work with
  and without demo data.

## Requirements *(mandatory)*

### Functional Requirements

**Dashboard cards**

- **FR-001**: The dashboard MUST show the summary cards returned by the dashboard cards hook of the
  installed addons, sorted by sequence then key, two per row on phones.
- **FR-002**: When no card is returned, the dashboard MUST NOT render an empty card section.
- **FR-003**: The leave addon MUST contribute an "Annual leave balance" card with the remaining days
  of the company's configured annual leave type, and MUST omit it when no annual leave type is
  configured, the type is archived or not available to the employee's company.
- **FR-004**: The balance card tone MUST be neutral when the balance is above 0, warning when it is
  exactly 0 and danger when it is below 0.
- **FR-005**: The attendance addon MUST contribute an "Attendance" card: "Checked in since <time>"
  (success tone) when the employee has an open attendance, "Not checked in" (neutral tone)
  otherwise; the time is in the employee's timezone and includes the date when the check-in is not
  today.
- **FR-006**: The leave addon MUST contribute a "Pending requests" card with the count of the
  employee's own requests waiting for approval (neutral tone at 0, warning tone above 0).
- **FR-007**: Every card MUST link to an existing ESS page of the same addon.
- **FR-008**: No card MUST ever contain a wage, a salary, an amount of money or data of another
  employee.
- **FR-009**: Card code MUST NOT raise for any normal data state (no allocation, no attendance, no
  annual type, archived type, no timezone); such states produce a valid card or no card.

**Tiles and empty states**

- **FR-010**: The dashboard MUST show one tile per entry returned by the service tiles hook, sorted by
  sequence then key, three per row on every screen width.
- **FR-011**: A tile or card MUST appear only because its addon is installed and contributes it;
  no code may test whether another addon is installed.
- **FR-012**: When no tile is returned, the dashboard MUST show the shared empty state with a fixed
  message.

**Translations and right-to-left**

- **FR-013**: Each of the three addons MUST ship a translation template and a complete Arabic
  translation covering Python messages, templates, views, data, and browser script messages.
- **FR-014**: Browser script messages of the attendance and time off pages MUST be delivered to the
  browser in the user's language.
- **FR-015**: Arabic terms MUST follow a project glossary with one approved word per business term.
- **FR-016**: All release 1.0 pages MUST render without overlap or horizontal scroll at 360 px width in
  English and in Arabic, and mirror correctly in Arabic.

**Demo data**

- **FR-017**: Demo data MUST make every persona of brief §13 usable without manual setup, and MUST be
  loaded only when demo data is enabled.
- **FR-018**: Demo records MUST have explicit, stable identifiers so later releases can extend them.

**Release**

- **FR-019**: Each addon MUST have a README, an Apps Store description page, an icon and at least
  two screenshots; the page of the attendance addon and of the app `hr_portal_eg_suite` MUST include a check-in GIF.
- **FR-020**: Documentation MUST state that browser location can be faked and that check-in needs
  HTTPS or localhost.
- **FR-021**: The release MUST have a CHANGELOG entry for 1.0.0 and a git tag `v1.0.0` on the
  release commit; manifests stay at `19.0.1.0.0`.
- **FR-022**: Coverage MUST be at least 90 % per addon, CI MUST be green, and install, uninstall and
  reinstall of the three addons MUST produce a clean log.
- **FR-023**: Publishing on the Odoo Apps Store MUST NOT happen without the author's explicit
  approval.

**Security**

- **FR-024**: The cards and tiles hooks MUST NOT be callable through JSON-RPC, and the dashboard MUST
  stay closed to anonymous users, to portal users without the employee group and to employees of
  another company.

### Key Entities

- **Dashboard card**: a plain value describing one summary (key, sequence, title, value, subtitle,
  link, tone). Contributed by an addon; never a database record.
- **Service tile**: a plain value describing one service entry (key, sequence, title, link, icon,
  badge). Contributed by an addon.
- **Annual leave type (company setting)**: the time off type whose balance the dashboard shows,
  set per company in the Employee Portal settings (owned by spec 005).
- **Translation catalog**: per addon, a template of all terms and the Arabic translations.
- **Glossary**: the approved English-Arabic term list of the project.
- **Release**: version, changelog entry, tag, documentation, screenshots.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An employee reads their attendance status, leave balance and pending count within 3
  seconds of opening the portal, without any further tap.
- **SC-002**: The dashboard opens in under 2 seconds on the demo database, and its number of database
  queries does not grow with the number of attendances or time off requests of the employee.
- **SC-003**: 100 % of the Arabic translation entries of the three addons are translated (no empty
  entry).
- **SC-004**: 0 pages of release 1.0 show horizontal scrolling at 360 px width in English and Arabic.
- **SC-005**: Every persona of brief §13 completes their quickstart steps on a fresh demo database
  with 0 manual setup steps.
- **SC-006**: Every addon reaches at least 90 % line coverage; 0 tests fail; CI is green on the
  release commit.
- **SC-007**: Install, uninstall and reinstall of the three addons produce 0 warnings or errors in
  the log.
- **SC-008**: 0 cards in any test or demo scenario display a monetary amount.

## Assumptions

- The annual leave type is a company setting `hpe_annual_leave_type_id` owned by spec 005; the demo
  sets it to the demo type "Annual leave" (spec 018).
- The remaining balance is the native "virtual remaining" value of the leave type for the employee
  (allocated minus taken minus requested), as shown by Odoo's own time off dashboard; spec 005
  provides `_hpe_annual_leave_balance()` and `_hpe_annual_leave_remaining_days()` (gap G-L1-081).
- The "Pending requests" card of release 1.0 counts only time off; from spec 007 on it counts all
  requests and is owned by the core (gap G-L1-084).
- The attendance card and the persona tests of the core demo data were written by specs 004 and 001; this
  spec completes them.
- Release 1.0 is the first release, so the manifest version stays `19.0.1.0.0` and there is no
  migration script; "upgrade-safe" is checked by install / uninstall / reinstall and by stable XML
  ids (gap G-L1-087).
- Arabic means `ar_001` (Odoo's "Arabic"), whose catalog file is `ar.po`; Modern Standard Arabic on
  screens.
- Screenshots and the GIF are taken from the demo database in English and Arabic; the agent makes
  them with a headless browser (G-L1-086; the tool is not part of the code).
- The Odoo Apps Store publication is a decision of the author; this spec prepares the files only.

## Out of Scope

- The release 2.0 cards and tiles (assets in custody, expenses, maintenance, My Requests) and the release 3.0
  tiles; they come with their specs.
- A company switcher on the portal (G-GEN-005), a documents counter (G-GEN-014).
- Bottom navigation bar, installable app, push notifications (later).
- Translations other than Arabic.
- Paid Apps Store listing, pricing, support contracts.

## Related gaps

G-L1-080 (card failure isolation), G-L1-081 (which balance value), G-L1-082 (annual type in hours),
G-L1-083 (attendance card subtitle), G-L1-084 (pending card ownership after 007), G-L1-085 (Arabic
review by a native speaker), G-L1-086 (screenshot and GIF tooling), G-L1-087 (version of the first
release), G-L1-089 (performance budget of the
dashboard). See [docs/gaps/L1.md](../../docs/gaps/L1.md). Gaps found while completing the documents:
G-L1-101, G-L1-107 to G-L1-110 and G-L1-127 (`DRY_RUN` of the release script) in [docs/gaps/L1-part2.md](../../docs/gaps/L1-part2.md).
Found in the review, open for release 2.0: G-L1-128 (link rule), G-L1-129 (hook without a list) and G-L1-130 (card without a work location).
