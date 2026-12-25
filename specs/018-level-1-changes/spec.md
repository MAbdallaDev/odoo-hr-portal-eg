# Feature Specification: Level 1 changes after the first use

**Feature Branch**: `018-level-1-changes`

**Created**: 2026-12-25

**Status**: Draft, three decisions to confirm (see "Decisions to confirm")

**Input**: The maintainer used level 1 by hand and wrote down what must change before the release 1.0 pictures and tag:
`docs/level-1-changes.md`, rows C-01 and C-03 to C-13. Dark mode (C-02) is not part of this spec.

The number 018 only means "the next free number": 007 to 017 belong to levels 2 and 3. This spec is built before 007.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Land on my page after login (Priority: P1)

Mona logs in and sees her dashboard at once. Today she lands on Odoo's page `/my` and has to press "Employee Self-Service". Omar is an
employee without portal access: he is told so at once, not only when he opens `/my/ess`.

**Why this priority**: every employee meets it at every login.

**Independent Test**: log in as Mona, Omar, Sara and Karim, and look at the first page.

**Acceptance Scenarios**:

1. **Given** Mona has portal access, **When** she logs in without a target page, **Then** the first page is `/my/ess`.
2. **Given** Mona opened `/my/ess/time-off` while logged out, **When** she logs in, **Then** she lands on that page, not on the dashboard.
3. **Given** Omar is linked to an employee without portal access, **When** he logs in, **Then** he lands on `/my` with "Your account does not
   have access to Employee Self-Service. Please contact HR."
4. **Given** Sara is a customer and not an employee, **When** she logs in, **Then** she sees Odoo's normal `/my` without that message.
5. **Given** Karim is an internal user, **When** he logs in, **Then** he lands in the Odoo backend as before.
6. **Given** HR revoked Mona's access, **When** she logs in again, **Then** scenario 3 applies to her.

---

### User Story 2 - A header with my company, and one account menu (Priority: P1)

On every portal page Mona sees the logo and the name of her company, as in the approved mockup. "Addresses" and "Connection & Security" are
no longer cards on a page: what she needs is in the menu under her name.

**Why this priority**: it is the first thing people notice, and "Your logo" looks unfinished.

**Independent Test**: open the dashboard, an inner page and `/my/security` with a company with a logo and a company without one.

**Acceptance Scenarios**:

1. **Given** the company has a logo, **When** Mona opens a portal page, **Then** the header shows the logo and the company name.
2. **Given** the company has no logo, **When** she opens a page, **Then** the header shows the initials and the name of the company, and
   nowhere the text "Your logo".
3. **Given** Mona opens the menu under her name, **Then** it offers My Profile, Password and Log out, in this order.
4. **Given** she presses Password, **Then** the page opens where she can change her password, with the same header.
5. **Given** Mona opens `/my`, **Then** the cards "Addresses" and "Connection & Security" are not there.
6. **Given** Sara opens `/my`, **Then** both cards are there as in standard Odoo.
7. **Given** a 360 px wide phone and a long company name, **Then** the name is cut or wrapped and the page does not scroll sideways.

---

### User Story 3 - My data in Arabic (Priority: P2)

When Mona uses Arabic, her name, job, department and work location are Arabic too, not only the labels around them.

**Why this priority**: the pages work without it, but a page in two languages looks half translated.

**Independent Test**: open the dashboard, profile, contract, department and attendance pages as Mona in Arabic and in English.

**Acceptance Scenarios**:

1. **Given** HR filled in the Arabic name of Mona, **When** she opens a page in Arabic, **Then** the welcome line, the profile and the list
   of colleagues show the Arabic name; in English they show the normal name.
2. **Given** the Arabic name is empty, **When** the page is Arabic, **Then** the normal name is shown, never an empty place.
3. **Given** the job and the department have an Arabic translation in Odoo, **When** the page is Arabic, **Then** both are shown in Arabic.
4. **Given** HR wrote a custom job title for one employee, **Then** exactly that title is shown in both languages.
5. **Given** HR filled in the Arabic name of a work location, **When** Mona checks in with an Arabic page, **Then** the card, the message and
   the history name the location in Arabic.
6. **Given** a fresh demo, **Then** every persona, job, department and work location of the demo has its Arabic text.

---

### User Story 4 - Findings of the review (Priority: P3)

The three findings left open by the review of spec 006 are closed, and two documents name a menu correctly.

**Independent Test**: the tests named in the tasks, each seen red first.

**Acceptance Scenarios**:

1. **Given** a card or tile whose link is `/my/ess/..`, holds `%2e` or a backslash, **Then** it is dropped (G-L1-128).
2. **Given** an addon returns something that is not a list of cards, **Then** the failure is logged and the page still opens (G-L1-129).
3. **Given** an employee without an allowed work location, **Then** the attendance card does not say "Tap to check in" and shows no
   second line (option B of G-L1-130).

### Edge Cases

- A login link with a target outside the site keeps Odoo's own protection; this spec adds no new rule for targets.
- An employee with access who also has invoices or quotations still opens `/my` by its address; only the two cards are gone.
- An employee in two companies: the company of the session decides the header, as it decides the employee today.
- A name typed with spaces only counts as empty.
- The person who loses access while logged in is handled as in spec 002: the next `/my/ess` request goes to `/my` with the message.
- Sorting of colleagues stays by the normal name in both languages.

## Requirements *(mandatory)*

### Functional Requirements

**Login and navigation**

- **FR-001**: After a login without a target page, a portal user with portal access MUST land on `/my/ess`.
- **FR-002**: A login with a target page MUST keep that target, with the checks Odoo makes today.
- **FR-003**: After such a login, a portal user who is linked to an employee without portal access MUST land on `/my` with the existing "no
  access" message.
- **FR-004**: Login of internal users and of portal users who are not employees MUST NOT change.
- **FR-005**: The decision MUST use the same employee check as `/my/ess`; nothing from the request may choose the employee.

**Header and account menu**

- **FR-006**: The header of every portal page of an employee MUST show the company logo and the company name.
- **FR-007**: For a company without its own logo the header MUST show the initials and the name of the company, not Odoo's placeholder.
- **FR-008**: The user menu of an employee with portal access MUST offer My Profile, Password and Log out.
- **FR-009**: Changing the password MUST stay possible; the page of the password keeps Odoo's own checks.
- **FR-010**: `/my` MUST NOT show the cards "Addresses" and "Connection & Security" to an employee with portal access. Customers and
  employees without access keep them.
- **FR-011**: The protection of the contact data from spec 003 (`/my/account`, `/my/address/submit`) MUST stay as it is: hiding a card is not
  a protection.

**Data in Arabic**

- **FR-012**: HR MUST be able to type an Arabic name for an employee and for a work location. Employees cannot change either.
- **FR-013**: On a page in Arabic the portal MUST show these Arabic names, and the normal name when the Arabic one is empty.
- **FR-014**: The portal MUST show the job title in the language of the page, unless HR wrote a custom title for the employee.
- **FR-015**: Department and job MUST use Odoo's own translation; no second field is added for them.
- **FR-016**: The names MUST be shown the same way in the welcome line, profile, contract, department, attendance page, card and messages.
- **FR-017**: The demo data MUST hold the Arabic text of every persona, job, department and work location of the project.
- **FR-018**: `docs/translation-glossary.md` MUST say which data is translated and by whom; its rule "names are not translated" is replaced.

**Findings and documents**

- **FR-019**: The link rule of cards and tiles MUST also refuse a backslash, `%2e` in any case and a final `/..`.
- **FR-020**: A hook result that is not a list MUST be treated as a failed hook; a database error MUST still reach Odoo.
- **FR-021**: The attendance card MUST NOT invite to check in when the employee has no allowed work location.
- **FR-022**: The quickstarts of specs 004 and 006 MUST name the menu Employees > Employee Portal.
- **FR-023**: The three catalogs MUST stay complete, and the changes MUST be listed under `[1.0.0]` in `CHANGELOG.md`: the version is not
  tagged yet.

### Key Entities

- **Employee**: gets an optional Arabic name, typed by HR.
- **Work location**: gets an optional Arabic name, typed by HR.
- **Department, job**: no change; Odoo already translates their names.

## Success Criteria *(mandatory)*

- **SC-001**: An employee reaches the dashboard with one step, the login, instead of two.
- **SC-002**: "Your logo" appears on no portal page of an employee.
- **SC-003**: With the demo data in Arabic, the five pages of an employee show no English word except brand names, codes and e-mail
  addresses.
- **SC-004**: The dashboard stays within its limit of 80 queries, and the number does not grow with the number of colleagues or records.
- **SC-005**: No person sees data that they could not see before; every security test of level 1 stays green.
- **SC-006**: Coverage of each addon stays at 90 % or more.

## Decisions to confirm

The spec uses the first choice of each row. The maintainer confirms or changes them before the plan is written.

| # | Question | Used here | Other choice |
|---|---|---|---|
| 1 | Who sees the "no access" message after login? | Only employees without access (Omar). Sara keeps the normal `/my`, where a customer finds invoices and quotations | Everyone without access, Sara too |
| 2 | How do names become Arabic? | HR types an Arabic name; empty shows the normal name | Names stay as they are, or an automatic spelling, which makes mistakes in names |
| 3 | Dark mode | Its own spec after this one: Odoo Community has no dark mode for portal pages, so it touches every page | Part of this spec |

## Assumptions

- Specs 001 to 006 are merged. Release 1.0 is not tagged, so the manifest version stays `19.0.1.0.0` and no migration script is needed.
- The name of the company in the header stays as it is written in Odoo, in both languages.
- Odoo facts read on 2026-12-25: the login sends portal users to `/my` (`portal/controllers/web.py:18-21`); `hr.department.name` and
  `hr.job.name` are translatable (`hr/models/hr_department.py:19`, `hr_job.py:15`); `hr.employee.name`, `hr.work.location.name` and
  `hr.version.job_title` are not (`hr_employee.py:84`, `hr_work_location.py:13`, `hr_version.py:131`); a custom job title is marked by
  `is_custom_job_title` (`hr_version.py:133`); `res.company.uses_default_logo` exists (`base/models/res_company.py:66`).
- The change of the login and of the controller is `[STRONG]`, and `docs/implementation-guide.md` §7 asks for a final independent review.

## Out of Scope

- Dark mode (C-02).
- Arabic names of companies, contract types and time off types beyond Odoo's own translations.
- New content on the dashboard, and any page of level 2.
- The pictures, the checks by hand and the tag of release 1.0: tasks T019, T031 and T034 to T037 of spec 006, after this spec.

## Related gaps

G-L1-023 (contact data is managed by HR), G-L1-085 (Arabic read by a native speaker), G-L1-128 (link rule), G-L1-129 (hook without a list),
G-L1-130 (card without a work location). See `docs/gaps/`.
