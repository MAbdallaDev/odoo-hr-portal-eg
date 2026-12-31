# Feature Specification: Employee profile, job and contract summary

**Feature Branch**: `003-profile-contract`

**Created**: 2026-12-12

**Status**: Implemented, quickstart pending (T035)

**Input**: User description: "Release 1.0, spec 003 of the HR Self-Service Portal: give a portal employee three read-only
pages inside `/my/ess`: My Profile (who I am and how to reach me), My Contract (job, department, manager, work
location, working schedule, contract type and dates, and the wage only when the company allows it) and My Department
(department, its manager, colleagues' names and job titles); contribute their three service tiles to the dashboard;
decide what the employee may change (nothing, in release 1.0) and close the last write path that lets a portal employee
edit HR-managed contact data (gap G-L1-023: the native "My account" page)."

Addon: `hr_portal_eg` only. Specs 001 and 002 already delivered the groups, `hr.employee._hpe_get_portal_employee()`,
the `HrPortal` base and its helpers, the layout, the tile and card hooks, the `/my/ess` shell, the company setting
`hpe_show_wage` and the `res.users.write` protection. This spec reuses their names and changes none of them.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - An employee reads the summary of her job and contract (Priority: P1)

Mona opens "My Contract" from the dashboard. She sees her job title, department, direct manager, work location,
working schedule (hours per week and the hours of each working day, with a second allowed time when there is one), contract type, contract start date, end
date (or "Open-ended"), the end of the trial period when there is one, and a status (Active, Not started yet, Ended,
or No contract recorded). The data is that of her **current** version in the native `hr.version` model; nothing of
older or future versions appears.

**Why this priority**: It is the main reason for the page and the dashboard tile "My Contract".

**Independent Test**: Give an employee three versions (past, current, future) with different job titles and dates,
open the page as that employee and compare each value.

**Acceptance Scenarios**:

1. **Given** Mona with a current version whose job title is "Sales Representative", department "Sales", manager Karim,
   work location "Cairo HQ", a working schedule, contract type "Permanent" and a contract start date in the past,
   **When** she opens `/my/ess/contract`, **Then** every one of those values is shown, the status is "Active", the end
   date reads "Open-ended" and the page answers 200 with `Cache-Control: no-store`.
2. **Given** an employee who also has an older version (other job title, other department) and a version dated in the
   future, **When** she opens the page, **Then** only the values of the current version are shown (the version in force
   today) and no value of the other two appears in the HTML.
3. **Given** a contract whose end date is before today, **When** the page renders, **Then** the status is "Ended";
   **Given** a contract start date after today, **Then** the status is "Not started yet"; **Given** no contract start
   date at all, **Then** the status is "No contract recorded" and the contract rows other than the job rows show "Not set".
4. **Given** a working schedule with two working periods on a day, **When** the page renders, **Then** that day shows
   both periods ("08:00 - 12:00, 13:00 - 17:00"); **Given** a flexible schedule, **Then** only the name and the hours per
   week are shown; **Given** a schedule whose "Second Schedule" has 10:00 - 18:00 on Sunday, **Then** Sunday shows
   "08:00 - 16:00 or 10:00 - 18:00" and a day without a second time shows one time.
5. **Given** an employee without a manager, without a work location or without a department, **When** the page
   renders, **Then** the page still renders and each missing value shows "Not set".
6. **Given** any request to the page that carries `employee_id`, `version_id` or `id` in the query string, **When** it
   is answered, **Then** the parameter is ignored and the page shows the session employee's own current version.

---

### User Story 2 - An employee sees her profile and knows how to change it (Priority: P1)

Mona opens "My Profile": her photo (or initials), name, job title, company, department, work location, work email, work phone and work mobile.
Every value is read-only. A short text tells her that these details are managed by HR and that she must contact HR to
change them. There is no form, no button and no POST route on the page: in release 1.0 the employee changes **nothing**
herself (decision of gap G-L1-023 and G-L1-031; requests for changes come with the catalog of release 1.2).

**Why this priority**: It is the second of the two pages the product promises (brief section 1) and it settles
what an employee may change.

**Independent Test**: Open the page as Mona and assert the listed values, the absence of any `<form>`, `<input>` or
`<button>` element in the page content, and that a POST to the URL is not answered with 200.

**Acceptance Scenarios**:

1. **Given** Mona, **When** she opens `/my/ess/profile`, **Then** she sees her own name, job title, company, department, work location, work email,
   work phone and work mobile, and the sentence that the details are managed by HR.
2. **Given** a work phone that is empty, **Then** the row shows "Not set".
3. **Given** Mona, **When** the page content is inspected, **Then** it contains no form control and no link that carries
   a record id.
4. **Given** a name that contains HTML such as `<b>x</b>`, **When** the page renders, **Then** it is shown as text.

---

### User Story 3 - The wage is hidden unless the company allows it (Priority: P1)

By default the wage appears nowhere. A company administrator switches on "Show Wage" (`hpe_show_wage`, owned by spec
002, per company); then the contract page, and only the contract page, shows one extra row "Monthly gross wage" with
the amount formatted in the company currency. With the setting off the row, its label and any placeholder are absent
from the page, and the value is never read, never put in a template value and never sent in any JSON payload.

**Why this priority**: Brief section 6 rule 11; a wage leaking on a phone screen is a confidentiality incident.

**Independent Test**: With the default setting fetch every ESS page as Mona and search the HTML for the amount; switch
the setting on for her company only and repeat as Mona and as Ahmed (other company).

**Acceptance Scenarios**:

1. **Given** the default setting (off), **When** Mona opens any of `/my/ess`, `/my/ess/profile`, `/my/ess/contract`,
   `/my/ess/department`, **Then** neither the amount nor the word "wage" appears in the response, whether the request
   asks for HTML or for JSON (`Accept` header).
2. **Given** the setting on for Mona's company and a wage of 5,233.00, **When** she opens `/my/ess/contract`, **Then**
   one row "Monthly gross wage" shows the amount of her current version, formatted with the company currency and her
   language; the dashboard, profile and department pages still show nothing about wages.
3. **Given** the setting on for Mona's company only, **When** Ahmed (other company) opens his contract page, **Then**
   his page shows no wage.
4. **Given** the setting on and a wage of 0, **When** the page renders, **Then** the wage row is absent.
5. **Given** the setting off, **When** Mona calls `read` on `hr.version` or `hr.employee` with the field `wage` through
   `/web/dataset/call_kw`, **Then** the call is refused (she has no access right on those models).

---

### User Story 4 - Nobody else's data, no other version and no sensitive field is ever shown (Priority: P1)

An employee never sees data that belongs to another employee, data of another version of her own contract, or any of
the sensitive HR fields listed in `data-model.md` section 6 (identity documents, private address and phones, bank
accounts, birthday and family data, emergency contact, badge and PIN, HR internal notes, tags, chatter, departure data,
salary structure). Employee A cannot read employee B's pages by guessing an id because no page takes an id. A user
whose access was revoked, an archived employee, a portal customer and an anonymous visitor are all turned away.

**Why this priority**: Brief section 6 rules 4, 5, 11 and 13; this is the security acceptance of the spec.

**Independent Test**: Fill the sensitive fields of an employee with unique marker values, open the four ESS pages
as that employee and search the HTML for each marker.

**Acceptance Scenarios**:

1. **Given** employee A with a marker in each sensitive field of `data-model.md` section 6, **When** A opens the profile,
   contract, department pages and the dashboard, **Then** no marker appears in any response.
2. **Given** employee B in the same company, **When** A opens the profile and contract pages, **Then** B's name and
   data appear nowhere; **When** A tries the URLs `/my/ess/contract/<B's id>`, `/my/ess/profile/<B's id>` or adds
   `?employee_id=<B's id>`, **Then** the first two answer 404 and the third shows A's own data.
3. **Given** Mona's manager with a work email, phones and private data, **When** Mona opens her contract page, **Then**
   only the manager's name is shown.
4. **Given** Sara (portal customer, not an employee) or Omar (group yes, flag off), **When** each opens any of the three
   pages, **Then** each is redirected (303) to `/my?hpe_notice=no_access`; **Given** an anonymous visitor, **Then** the
   login page is reached.
5. **Given** Mona logged in, **When** an officer revokes her access, **Then** her next request to each of the three pages
   is redirected to `/my?hpe_notice=no_access`; the same happens after archiving the employee, removing the group from
   the user, or clearing the flag.
6. **Given** Mona, **When** she calls `read`, `search_read` or `write` on `hr.employee`, `hr.version`, `hr.department`
   or `hr.job` through `/web/dataset/call_kw`, **Then** every call is refused; **When** she reads sensitive fields of
   her own user record, **Then** none of the marker values is returned (FR-053, G-L1-036 resolved).
7. **Given** an employee who has two employee records (two companies), **When** she opens the pages, **Then** only the
   record of her current company is shown.

---

### User Story 5 - An employee sees her department (Priority: P2)

"My Department" shows the department name, its manager's name and the list of colleagues of the same department and
company with their names and job titles (up to 100, most recent version only). It shows no email, phone, photo or any
other data of colleagues (gap G-GEN-015, option A).

**Why this priority**: The dashboard promises the tile "My Department"; it is useful but not essential.

**Independent Test**: Create a department with three employees and one in another department; open the page as one
of the three.

**Acceptance Scenarios**:

1. **Given** Mona in Sales with Youssef and another colleague, **When** she opens `/my/ess/department`, **Then** she
   sees "Sales", the department manager's name, and a list with the three names (hers marked "You") and their job
   titles, ordered by name.
2. **Given** an employee of another department or another company, **Then** that employee is not listed.
3. **Given** an archived colleague, **Then** the colleague is not listed.
4. **Given** more than 100 members, **Then** the first 100 are listed and a line states the total.
5. **Given** an employee without a department, **Then** the page shows the empty state "No department" with the text
   "You are not assigned to a department yet."
6. **Given** a colleague with email, phones and private data, **Then** none of it appears.

---

### User Story 6 - The native "My account" page cannot change HR-managed data (Priority: P2)

Today a portal employee can open the native page `/my/account` and change the name, email and phone of the contact
that is also her employee's work contact (`work_email` and `work_phone` of the employee follow it). This spec closes
that path (gap G-L1-023, decision B): for a user whose contact belongs to an active employee, `/my/account` redirects
to the profile page with a notice, the native address submission is refused with a fixed message and nothing is
written, and the native "delete my account" action is refused too (gap G-L1-030). Changing the password
(`/my/security`) keeps working. Portal customers who are not employees are not affected.

**Why this priority**: Without it the read-only promise of US2 is false; but it does not block the pages themselves.

**Independent Test**: As Mona post a name and email change to `/my/address/submit` with her partner id and read the
employee afterwards; as Sara do the same on her own partner.

**Acceptance Scenarios**:

1. **Given** Mona, **When** she opens `/my/account`, **Then** she is redirected (303) to
   `/my/ess/profile?hpe_notice=contact_managed` and sees "Your contact details are managed by HR. Please contact HR to
   change them."
2. **Given** Mona, **When** she posts `/my/address/submit` with `partner_id` set to her own partner and a new name,
   email and phone, **Then** the answer carries the message above, and her partner, her employee's `work_email` and
   `work_phone` are unchanged.
3. **Given** Mona posts `/my/address/submit` with the partner of employee B, **Then** it is refused the same way.
4. **Given** Sara (not an employee), **When** she opens `/my/account` and submits her own address, **Then** both work
   as in standard Odoo.
5. **Given** Mona, **When** she posts `/my/deactivate_account` with her correct login and password, **Then** she is
   redirected to `/my?hpe_notice=account_managed`, her user is still active and still linked; **Given** Sara, **Then**
   the native behaviour applies.
6. **Given** Mona opens `/my/security` and changes her password, **Then** it works as before.

---

### User Story 7 - The dashboard shows the three tiles and demo data illustrates them (Priority: P2)

The service tile grid of spec 002 shows "My Contract", "My Department" and "My Profile" (in this order, first three),
each leading to a page that answers 200. The demo data gives the personas a contract type, one fixed-term contract
and, for Mona, an older and a future-dated version so that every rule above can be seen by hand.

**Why this priority**: Spec 006 asserts these tiles and links; the demo data feeds the quickstart.

**Independent Test**: Read `employee._hpe_service_tiles()` and open every tile URL.

**Acceptance Scenarios**:

1. **Given** only `hr_portal_eg` installed, **When** `_hpe_service_tiles()` is read for an employee, **Then** it returns
   exactly three tiles with keys `contract`, `department`, `profile`, sequences 10, 20, 30, urls `/my/ess/contract`,
   `/my/ess/department`, `/my/ess/profile`, icons `fa-file-text-o`, `fa-sitemap`, `fa-user` and `badge` false.
2. **Given** the tiles, **When** each URL is opened as Mona, **Then** each answers 200.
3. **Given** the demo database, **When** Mona's contract page is opened, **Then** her contract type is shown and no value
   of her older or future version is shown.

### Edge Cases

- An employee whose only versions are dated in the future: the native "current" version is then the earliest one
  (`hr_employee.py:545-546`); the page shows it and the status reads "Not started yet" when its contract starts later.
- A request with the context key `version_id` is impossible from a browser, but the code never uses the employee's
  `version_id` field and a test sets the key in the environment to prove the page does not follow it.
- An employee whose work contact is shared by another employee (so `work_email` is not synchronised): the page shows
  the employee's own stored `work_email`.
- A work schedule with a lunch period: the lunch line is not shown as working time.
- A schedule in two-week mode: no day rows, only name and hours per week (gap G-L1-038).
- A very long name or job title: it wraps (Bootstrap) and is escaped.
- Right-to-left languages: only logical Bootstrap classes are used.
- The company currency changes after the wage was set: the amount is formatted with the current company currency
  (the model field is a monetary field of the company currency).
- A manager who is archived: the name is still shown (the many2one value), no link.
- `/my/account?redirect=/my/addresses` (the native link on the addresses page): the redirect still leads to the profile.
- An employee posts `/my/address/submit` without `partner_id` (a new delivery address): unaffected, native behaviour,
  unless a different Tax ID is sent (FR-061).
- A `partner_id` that is not a number: the guard ignores it and native code answers as before.
- Contract documents and attachments exist natively only as chatter attachments of the employee or Enterprise
  documents: none is shown (gap G-L1-033).

## Requirements *(mandatory)*

### Functional Requirements

**Pages**

- **FR-001**: The system MUST serve `GET /my/ess/profile`, `GET /my/ess/contract` and `GET /my/ess/department`, each
  `auth="user"`, rendered through `HrPortal._hpe_render` with the page keys `profile`, `contract` and `department`,
  answering 303 to `/my?hpe_notice=no_access` when no portal employee resolves from the session.
- **FR-002**: None of the three routes MAY read a record id, an employee id, a version id or any other selector from the
  URL, the query string, a form or a header; the employee MUST come only from `_hpe_get_portal_employee()`.
- **FR-003**: Each page MUST be read-only: no `<form>`, `<input>`, `<textarea>`, `<select>` or `<button>` in the page
  content, and no POST, PUT or DELETE route for the three URLs.
- **FR-004**: The pages MUST read their data only through the model methods `hr.employee._hpe_profile_values()`,
  `_hpe_contract_values()` and `_hpe_department_values()`, which return plain Python values (strings, booleans,
  integers, lists and dicts of those) and never a recordset; templates MUST NOT receive an employee, version or
  partner record.

**Profile**

- **FR-010**: The profile page MUST show exactly: photo (or generated initials), name, job title, company, department,
  work email, work phone, work mobile, and the fixed sentence "These details are managed by HR. To change them, please contact
  HR."; empty values show "Not set".
- **FR-011**: The profile page MUST NOT offer any way to change a value (decision G-L1-031).

**Contract**

- **FR-024**: A working schedule MAY name one "Second Schedule" (optional, set by HR on the native schedule form) that
  holds only the days with a second allowed time. A day of the main schedule that also exists there MUST show both times
  with "or" between them; a day that exists only in the second schedule is ignored. Check-in on the portal is possible in
  both times (since spec 018, FR-039); time off and overtime keep using the main schedule (gap G-L1-114). The schedule name MUST be hidden when
  day rows are shown.
- **FR-020**: The contract page MUST show, from the employee's current `hr.version` only: job title (the job
  position, which Odoo translates, or the custom title when HR wrote one; the version's job title when there is no job
  position; since spec 018), department, manager name, work location name (names in Arabic on an Arabic page when HR
  typed them, spec 018), hours per week and daily hours
  (the schedule name only when there are no day rows, FR-024), contract type name, contract status, contract start date, contract end date ("Open-ended"
  when empty and a start date exists), trial period end date ("Not set" when empty), and the wage only under FR-030.
- **FR-021**: The current version MUST be `employee.current_version_id` (the latest active version whose
  `date_version` is not after today, else the earliest one); the code MUST NOT use `employee.version_id`, a context key
  or any other version.
- **FR-022**: The contract status MUST be computed with the employee's own today (`_hpe_today()`) as: no contract start
  date: `none`; start after today: `upcoming`; end before today: `ended`; otherwise `active`; with the labels
  "No contract recorded", "Not started yet", "Ended", "Active".
- **FR-023**: Dates MUST be formatted server-side with the user's language; hours as `HH:MM`.

**Wage**

- **FR-030**: The wage row MUST be produced only when `employee.company_id.hpe_show_wage` is true and the current
  version's `wage` is greater than zero; it shows "Monthly gross wage" and the amount of `hr.version.wage` formatted with
  the company currency.
- **FR-031**: When the setting is off the field `wage` MUST NOT be read, the key `wage` MUST be absent from the values
  dictionary, and the page MUST contain neither the amount nor a label or placeholder for it.
- **FR-032**: The wage MUST appear on no other page, in no dashboard card, no tile badge, no log line and no JSON
  response.

**Department**

- **FR-040**: The department page MUST show the department name, the department manager's name and the colleagues of
  the same department and company with name and job title (current version), ordered by name, at most 100, with the
  employee's own row marked, a total line when truncated, and nothing else about colleagues.

**Exposure and isolation**

- **FR-050**: The pages MUST NOT contain any field listed in `data-model.md` section 6 (the "never exposed" list), any
  value of a non-current version, any data of another employee except the names and job titles of FR-040 and the
  manager's name, and no database id of an employee, version, partner or user in text, links or attributes.
- **FR-051**: The spec MUST add no `ir.model.access` row and no `ir.rule`; `group_hpe_employee` and `base.group_portal`
  keep zero model access (brief section 6 rules 2 and 3).
- **FR-052**: Every `sudo()` MUST live inside the three model methods (and the two small guard helpers of FR-061), carry
  a `# sudo:` comment, and its result MUST be reduced to plain values before leaving the method.
- **FR-053**: A portal user must not read, through any RPC on their own user, a field that Odoo limits to a group.

**Account guard (G-L1-023, G-L1-030)**

- **FR-060**: `GET /my/account` MUST redirect (303) a user whose partner belongs to an active employee to
  `/my/ess/profile?hpe_notice=contact_managed` (or to `/my?hpe_notice=contact_managed` when no portal employee
  resolves); other users MUST get the native page.
- **FR-061**: `POST /my/address/submit` MUST answer, without writing anything, the JSON
  `{"invalid_fields": [], "messages": ["Your contact details are managed by HR. Please contact HR to change them."]}`
  when `partner_id` is the work contact of an active employee, or when a user linked to an active employee sends a Tax ID
  (`vat`) that differs from the one on their main contact (Odoo copies the Tax ID of an address to an empty one on its
  parent, G-L1-118); otherwise the native method MUST run unchanged.
- **FR-062**: `POST /my/deactivate_account` MUST redirect (303) to `/my?hpe_notice=account_managed` without deactivating
  anything when an active employee is linked to the current user; otherwise native behaviour.
- **FR-063**: The two notice codes `contact_managed` and `account_managed` MUST be added through
  `HrPortalAccountGuard._hpe_notice_messages()`, which calls `super()` first; `HrPortal._hpe_notice_messages()` keeps
  its base `no_access` code.

**Tiles and demo**

- **FR-070**: `hr.employee._hpe_service_tiles()` MUST append, after `super()`, the tiles `contract` (10), `department` (20)
  and `profile` (30) with the urls, icons and titles "My Contract", "My Department", "My Profile".
- **FR-071**: Demo data MUST add contract types to the personas and, for Mona, one older and one future-dated version,
  only with demo data enabled, with stable XML ids.
- **FR-072**: All templates MUST use logical Bootstrap classes only, escape every value and add no JavaScript.

### Key Entities

- **Current version**: the `hr.version` record `employee.current_version_id`; the only source of job and contract data.
- **Profile values**: the plain dictionary of `_hpe_profile_values()`.
- **Contract values**: the plain dictionary of `_hpe_contract_values()` (contract status, formatted dates, schedule rows,
  optional wage).
- **Department values**: the plain dictionary of `_hpe_department_values()` (department, manager, members).
- **Work contact**: the partner of the employee (`work_contact_id`), also the user's partner; protected by the account
  guard.
- **Never-exposed list**: the explicit list of fields that no portal page may show (`data-model.md` section 6).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Each of the three pages answers 200 for an employee, in at most 40 SQL queries (regression guard
  `HPE_PROFILE_MAX_QUERIES = 40`; the final budget belongs to spec 006, gap G-L1-089).
- **SC-002**: 100% of the marker values of the never-exposed list (48 markers: 42 strings and 6 dates) are absent from the four ESS pages
  (test `TestNeverExposed`).
- **SC-003**: 0 occurrences of the wage amount in 4 pages x 2 `Accept` headers with the setting off; exactly 1 on the
  contract page with the setting on for the employee's company; 0 for the other company.
- **SC-004**: 0 of 7 identifier-guessing attempts (the path form `/my/ess/<page>/<id>` on each of the three pages, and the
  query parameters `employee_id`, `id`, `version_id`, `department_id`) return data of another employee.
- **SC-005**: 100% of the 4 lock-out variants (revoke, archive, group removed, flag cleared) and of the 4 non-employee
  cases (Sara, Omar, plain internal user, anonymous) are redirected on each of the three pages.
- **SC-006**: 0 new access rows and 0 new record rules are created by this spec (the 002 scan test still passes).
- **SC-007**: 3 of 3 account paths (`/my/account`, `/my/address/submit`, `/my/deactivate_account`) are refused for
  Mona and unchanged for Sara.
- **SC-008**: Coverage of the code written by this spec is at least 90%, measured as the total of `models/hr_employee_profile.py`,
  `models/resource_calendar.py`, `tools/profile.py`, `controllers/profile.py` and `controllers/account_guard.py` (`make coverage`).

## Assumptions

- Odoo 19.0 Community at commit `64caf95d`; specs 001 and 002 are implemented with the names of their contracts.
- Paths use the `addons/<addon>/` layout of `docs/architecture.md`, like spec 002 (gap G-L1-020).
- In Odoo 19 contract data lives on `hr.version` (`hr_version.py:35`), not `hr.contract`; "contract" in this project
  means the contract fields of the current version.
- The wage field shown is `hr.version.wage` (monthly gross wage, `hr_version.py:178-179`), formatted with the company
  currency (gap G-L1-035).
- Employees change nothing in release 1.0; HR changes data in the backend (gap G-L1-031).
- Private data is not shown even to its owner (gap G-L1-032); contract documents are excluded (gap G-L1-033).
- The department list shows names and job titles only (gap G-GEN-015, option A) and at most 100 rows (gap G-L1-038).
- Hours per week are read from the calendar's stored `hours_per_week`; day order is Monday to Sunday (gap G-L1-038).
- The notice texts are translated by spec 006; here they are English strings.

## Out of Scope

- Editing any profile or contract value, profile change requests (release 1.2 catalog; gap G-L1-031).
- Private data of the employee, bank accounts, identity documents, emergency contact (gap G-L1-032).
- Contract documents, signed contracts, payslips, salary history and any Enterprise feature (gap G-L1-033).
- Contract history and other versions, announcements of future versions (gap G-L1-034).
- A company selector (G-GEN-005); the `/my` card and the shell (spec 002); the final dashboard budget and translations
  (spec 006).
- Changing the native "Connection & Security" page (password change stays allowed).
- Hiding the "Edit information" link of the native `/my` sidebar (cosmetic, gap G-L1-039).

## Related gaps

G-L1-023 (resolved here), G-L1-008 (spec 002 closed the `res.users` path), G-L1-024; new G-L1-030 to G-L1-039 (see
`docs/gaps/L1.md`); project-wide G-GEN-005, G-GEN-008 (wage policy), G-GEN-015 (colleague contact data).
