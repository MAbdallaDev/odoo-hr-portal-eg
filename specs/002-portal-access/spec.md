# Feature Specification: Portal access, security model and portal shell

**Feature Branch**: `002-portal-access`

**Created**: 2026-12-12

**Status**: Built

**Input**: User description: "Release 1.0, spec 002 of the HR Self-Service Portal: let HR officers give an
employee access to the portal (link a portal user to the employee, grant and revoke from the employee
form), make the portal shell real (the `/my/ess` landing with service tiles and summary cards, the entry
card on `/my`, navigation, notices, empty states), finish the security model (groups, access rights, record
rules, multi-company, no access rights for portal users), add the company-scoped "Employee Portal" settings
app, and close security finding G-L1-008 (a portal employee can change his own work location, work email and
PIN through `res.users.write`)."

Addon: `hr_portal_eg` only. Spec 001 already delivered the three groups, the field `hpe_portal_enabled`,
`hr.employee._hpe_get_portal_employee()`, the `HrPortal` controller base and its helpers, the layout,
breadcrumb, notice and empty-state templates, the validation helpers, the test base classes and the demo data.
This spec builds on all of it and changes none of those names.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - An HR officer gives an employee access to the portal (Priority: P1)

Hala (HR officer) opens the form of an employee who has no portal access, presses "Grant Portal Access", checks
the login (the work email) in a small dialog and confirms. If the employee has no user yet, a portal user is
created for the employee's work contact and linked to the employee; if the employee already has a user (portal
or internal), that user is kept. In both cases the user receives the "Portal Employee" group and the employee
is marked as having portal access. An invitation email is sent for a new user unless Hala unticks the option.

**Why this priority**: Without this nobody can use the portal; every other spec depends on an employee being
able to log in and be recognised.

**Independent Test**: Create an employee with a work email and no user, grant access as an officer, then
resolve the employee as the new user.

**Acceptance Scenarios**:

1. **Given** an employee with a valid work email and no user, **When** an officer grants access, **Then** a
   portal user (not internal) exists with that email as login, linked to the employee, in the employee's company
   only, with the group "Portal Employee" and no other group than the portal one, and the employee shows
   portal access "Active".
2. **Given** an employee already linked to an internal user, **When** an officer grants access, **Then** the
   user stays internal, keeps all its groups and gains only "Portal Employee"; no second user is created.
3. **Given** an employee that already has access, **When** an officer grants again, **Then** nothing is
   duplicated (one user, one group membership) and a missing group is repaired.
4. **Given** the grant of scenario 1 with the invitation option on, **When** it succeeds, **Then** one signup
   invitation is requested for the new user; if the mail server fails the access stays granted and the officer
   is told the invitation was not sent.
5. **Given** an archived employee, an employee without a valid email and no user, an email already used by an
   unlinked user, a linked user that is archived, or a linked user whose main company differs from the
   employee's company, **When** an officer grants access, **Then** the grant is refused with a fixed message
   and nothing is created or changed.
6. **Given** a user who is not an HR officer of this project (a plain internal user, a user with only the
   native HR officer group, an employee, a portal customer), **When** they call the grant by any route including
   JSON-RPC, **Then** it is refused and nothing changes.
7. **Given** an officer of company A and an employee of company B, **When** the officer tries to grant, **Then**
   the grant is refused (record rules) and nothing changes.

---

### User Story 2 - The employee lands on the Employee Self-Service home (Priority: P1)

Mona logs in, sees an "Employee Self-Service" card on her `/my` page, opens it and lands on `/my/ess`: a welcome
line with her name, job title, department and company, a row of summary cards (when an installed addon provides
any), and a grid of service tiles (three per row, icon above label, optional badge). Other ESS pages show a
compact navigation list of the same tiles. When no addon provides tiles she sees a friendly empty state.

**Why this priority**: It is the product's front door; specs 003 to 006 only add tiles and cards to it.

**Independent Test**: Log in as an employee with a patched list of tiles and cards and read the page.

**Acceptance Scenarios**:

1. **Given** Mona with access, **When** she opens `/my`, **Then** the card "Employee Self-Service" is shown and
   points to `/my/ess`.
2. **Given** Mona with access, **When** she opens `/my/ess`, **Then** she sees the heading, the welcome line
   with her own name, job title, department and company, and nothing of any other employee.
3. **Given** two tiles with sequences 20 and 10, **When** the page renders, **Then** the sequence-10 tile comes
   first (ties by key), each tile links to its URL, and a badge appears only when it is truthy.
4. **Given** cards are provided, **When** the page renders, **Then** a card section shows them two per row,
   each with title, value, optional subtitle and a tone class; **Given** no cards, **Then** no card section is
   rendered.
5. **Given** a tile whose URL does not start with `/my/ess` (for example an external address), or whose icon is
   not a Font Awesome class, **When** the page renders, **Then** the tile is dropped or uses a default icon, so
   a faulty addon cannot inject links or markup.
6. **Given** a tile title containing HTML, **When** the page renders, **Then** it is shown as text.
7. **Given** no tiles at all, **When** the page renders, **Then** the empty state "Nothing to show yet" with
   the text "No services are available for you yet. Please contact HR." is shown instead of the grid.
8. **Given** any other ESS page rendered through `_hpe_render`, **When** it is read, **Then** it shows the
   navigation list of the tiles with the current page highlighted, sorted like the grid.

---

### User Story 3 - Only linked, enabled employees get in; a revoked employee is locked out at once (Priority: P1)

Sara (a portal customer, not an employee), an anonymous visitor, an internal user without portal access and an
employee whose access was just revoked can never open `/my/ess` or see its card. A user whose access is revoked
while logged in is not logged out, but the very next ESS request is refused with the standard notice.

**Why this priority**: This is the access boundary of the whole project (brief §6.2, §6.13).

**Independent Test**: Log in as Mona, open `/my/ess`, revoke her access as an officer, open `/my/ess` again in
the same session.

**Acceptance Scenarios**:

1. **Given** Sara, **When** she opens `/my/ess`, **Then** she is redirected (303) to `/my?hpe_notice=no_access`
   and `/my` shows the fixed message "Your account does not have access to Employee Self-Service. Please contact HR."
   and no Employee Self-Service card.
2. **Given** an anonymous visitor, **When** they open `/my/ess`, **Then** they are redirected to the login page.
3. **Given** Mona is logged in and an officer revokes her access, **When** her browser requests `/my/ess`
   again with the same session, **Then** it answers 303 to `/my?hpe_notice=no_access`, `/my` itself still works
   (she is still logged in) and the card is gone; **When** access is granted again, **Then** `/my/ess` works
   again without a new login.
4. **Given** her employee is archived, her user loses the group, or her flag is cleared by any means, **When**
   she requests `/my/ess`, **Then** the same redirect happens.
5. **Given** an internal user whose employee has the flag and the group, **When** they open `/my/ess`, **Then**
   it works; **Given** an internal user without flag, **Then** they are redirected like Sara.
6. **Given** Ahmed (company B), **When** he opens `/my/ess`, **Then** he sees only his own header values.

---

### User Story 4 - A portal employee cannot change protected HR data through RPC (Priority: P1)

A portal employee must not be able to call `res.users.write` on his own user and change fields that Odoo copies
to his employee record: work location (which would switch off the attendance geofence of spec 004), work email,
badge, PIN, phone numbers, private data, name, photo, timezone. The call is refused with a fixed message and
nothing is written. Harmless preference fields (for example language) still work. Internal users keep the
native "My Preferences" behaviour; server code running with elevated rights is not affected.

**Why this priority**: Security finding G-L1-008; without it the geofence of spec 004 can be bypassed with one
JSON-RPC call by any portal employee.

**Independent Test**: As Mona, post `res.users.write` on her own user with `work_location_id` through
`/web/dataset/call_kw`, and read the employee afterwards.

**Acceptance Scenarios**:

1. **Given** Mona (portal employee), **When** she writes any of the protected fields (currently 35; the sentinel
   test `test_protected_fields_cover_hr_self_writeable` is the real rule) of her own user by RPC or in the ORM
   with her own rights, **Then** an access error with the fixed message "You are not allowed to change these
   details yourself. Please contact HR." is raised and her employee is unchanged.
2. **Given** a request that mixes a protected field with a harmless one, **Then** the whole request is refused.
3. **Given** Mona writes only a harmless own field (language), **Then** it works as before.
4. **Given** Sara (portal customer, no employee), **When** she writes a protected field of her own user,
   **Then** it is refused as well (the rule is about portal users, not only employees).
5. **Given** an internal employee (not portal) writes own private data through the native preferences, **Then**
   it works as before; **Given** code running as superuser (HR flows, signup), **Then** it works as before.
6. **Given** a future Odoo update adds a self-writable HR field, **When** the test suite runs, **Then** a test
   fails and tells the maintainer to extend the protected list.

---

### User Story 5 - An HR officer revokes access (Priority: P2)

Hala presses "Revoke Portal Access" on an employee and confirms. The employee loses the flag and the portal
group; the user itself is kept, never deleted or archived, because it may also be an internal user or have other
portal documents. A note is logged on the employee. Archiving an employee revokes access automatically.

**Why this priority**: Needed for leavers and mistakes, but nothing else depends on it.

**Independent Test**: Revoke access of an employee with access and read the flag, the groups and the user.

**Acceptance Scenarios**:

1. **Given** an employee with access, **When** an officer revokes, **Then** the flag is off, the user no longer
   has "Portal Employee", the user is still active and keeps its type, and a note is logged.
2. **Given** a user that belongs to two flagged employees (two companies), **When** one is revoked, **Then** the
   group stays because the other employee still needs it.
3. **Given** an employee without access, **When** an officer revokes, **Then** nothing breaks (idempotent).
4. **Given** a non-officer, **When** they call revoke, **Then** it is refused.
5. **Given** an employee with access, **When** HR archives them, **Then** access is revoked; un-archiving does
   not bring it back (an officer must grant again).
6. **Given** an employee with the flag on but the group removed by hand, or a linked user that is archived,
   **Then** the employee's portal access status reads "Needs Attention" and the grant button can repair it.

---

### User Story 6 - An administrator configures the "Employee Portal" settings (Priority: P2)

In Settings the app "Employee Portal" (visible to the ESS administrator group) holds company-scoped options:
whether the wage may be shown on the portal contract page (default off) and the maximum upload size in MB
(default 10). Later specs add their own blocks to the same app.

**Why this priority**: Spec 003 needs the wage switch; specs 004 and 005 need the app to extend.

**Independent Test**: Save the settings as an administrator and read the company; check the view anchors.

**Acceptance Scenarios**:

1. **Given** a fresh company, **When** its values are read, **Then** the wage switch is off and the upload
   limit is 10 MB.
2. **Given** the settings form for company B, **When** saved, **Then** only company B changes.
3. **Given** a limit of 0 or 26, **When** saved, **Then** it is rejected; 1 and 25 are accepted.
4. **Given** the settings view, **When** inherited by another addon at `//app[@name='hr_portal_eg']`,
   **Then** the anchor exists (specs 004 and 005 rely on it).
5. **Given** a user with the ESS administrator group but without native administrator rights, **When** they
   save settings, **Then** the native refusal "Only administrators can change the settings" applies (gap
   G-L1-021).

---

### User Story 7 - The security model is complete, minimal and proven (Priority: P1)

Every access right and record rule of the project core is listed and tested: portal users and the employee group
have **no** access right on any model; officers and managers inherit native HR rights; the only new access
rows are for the grant dialog, with record rules limiting it to its creator and to the officer's companies.
Through JSON-RPC a portal employee can read nothing of HR except himself.

**Why this priority**: Brief §6.2, §6.3 and §6.13; every later spec relies on these statements.

**Independent Test**: Scan `ir.model.access` and `ir.rule` rows of the addon; as Mona, call `search_read` on HR
models and on users and companies.

**Acceptance Scenarios**:

1. **Given** the installed addon, **When** its access rows and rules are listed, **Then** exactly one access row
   exists (the grant dialog, officer group) and exactly two rules exist, none names `base.group_portal` or
   `group_hpe_employee`.
2. **Given** Mona, **When** she calls `search_read` by RPC on `hr.employee`, `hr.version`, `hr.department`,
   `hr.job`, `hr.work.location`, `hr.employee.public`, `res.groups`, `ir.model.access`, `ir.rule`, **Then** each
   is refused.
3. **Given** Mona and Youssef in the same company, **When** Mona reads `res.users` by RPC, **Then** she sees
   only her own user and a direct read of Youssef's user is refused; **When** she reads `res.company`, **Then**
   she sees only her own company.
4. **Given** the officer of company A, **When** he opens the grant dialog of an employee of company B, **Then**
   it is refused.
5. **Given** an officer, **When** he opens a grant dialog created by another officer, **Then** it is not
   visible to him.
6. **Given** the administrator user, **When** the addon is installed, **Then** he belongs to the ESS manager
   group (so he sees the menus and the settings app).

---

### User Story 8 - Officers find and manage portal access from the backend (Priority: P3)

An "Employee Portal" menu under the Employees app lists employees with their portal access status, offers
filters (granted, not granted, needs attention) and leads to the settings. Specs 004 and later add entries
under the same menu.

**Why this priority**: Convenience; the employee form buttons already cover the flow.

**Independent Test**: Load the menu and view definitions as an officer and as a plain internal user.

**Acceptance Scenarios**:

1. **Given** an officer, **When** the menu tree is read, **Then** "Employee Portal" with "Portal Access" is
   visible; **Given** a plain internal user, **Then** it is not.
2. **Given** the employee form, **When** loaded by an officer, **Then** the two buttons and the status badge
   exist; **Given** an HR user without the officer group, **Then** the buttons are absent.
3. **Given** the list "Portal Access", **When** the filter "Needs Attention" is applied, **Then** employees with
   the flag but without an active linked user are listed.

### Edge Cases

- Work email in capitals or with spaces: normalised to a lower-case address before it becomes the login.
- Two employees sharing one work contact: the grant still works only when the contact has no user yet; a contact
  that already has a user is refused with the "already exists" message.
- A grant for an employee whose linked user has the flag on another company's employee: allowed; the group
  is shared, the flag is per employee.
- Mail server down or not configured (development): the grant succeeds, the officer sees the warning, the log
  has no warning line (the failure is caught and logged at info level without the address).
- The `/my` page cached counters of Odoo (`portal_counters` in the session) never decide whether the card is
  shown, so a revoked employee does not keep the card.
- `hpe_notice` codes added by later specs are rendered on `/my/ess` like on any ESS page; unknown codes are
  ignored.
- A tile or card dictionary with missing keys (`badge`, `subtitle`, `tone`): defaults are used, the page still
  renders.
- Right-to-left languages: the templates use only logical Bootstrap classes.
- Demo data: Omar has the group but the flag off; granting him access only sets the flag (his user exists).
- The grant dialog is a transient record: after closing it nothing remains that identifies the employee.

## Requirements *(mandatory)*

### Functional Requirements

**Granting and revoking access**

- **FR-001**: The employee form MUST show, to `group_hpe_officer` only, a button "Grant Portal Access" (hidden when
  the status is "Active" or the employee is archived) and a button "Revoke Portal Access" with a confirmation
  (hidden when the flag is off), and the read-only status "Portal Access" with the values "Not Granted",
  "Active" and "Needs Attention".
- **FR-002**: "Grant Portal Access" MUST open the dialog model `hr.portal.access.wizard` with the employee, the
  login (work email, normalised, shown as read-only text when a user is already linked), and the option "Send
  invitation email" (default on).
- **FR-003**: Granting to an employee without a user MUST create a portal user from the portal template user
  (never an internal user), with login and email equal to the normalised login, the employee's work contact as
  partner, the employee's company as main and only company; link it to the employee; add the group
  `group_hpe_employee`; set `hpe_portal_enabled`; and log an internal note.
- **FR-004**: Granting to an employee with a linked user MUST keep that user, change no group except adding
  `group_hpe_employee` (and never alter the user type), set the flag and log a note.
- **FR-005**: The grant MUST refuse with fixed, translated messages: archived employee; missing or invalid
  email when a user must be created; an existing unlinked user or contact user with that login or email; a
  linked user that is archived; a linked user whose main company is not the employee's company.
- **FR-006**: The grant MUST be idempotent: repeating it creates no second user, no second membership and no new
  invitation; it repairs a missing group.
- **FR-007**: When requested, the grant MUST send one signup invitation for a newly created user (or for a
  linked user who never logged in, if the option is on); a mail failure MUST NOT undo the grant.
- **FR-008**: Only members of `group_hpe_officer` (which includes `group_hpe_manager`) MUST be able to grant or
  revoke; the check MUST be inside the model methods, not only in the view, and MUST apply to JSON-RPC calls.
- **FR-009**: Revoking MUST clear the flag, remove `group_hpe_employee` from the linked user unless another
  employee of that user still has the flag, never archive, delete or retype the user, and log a note;
  repeating it MUST be harmless.
- **FR-010**: Archiving an employee MUST clear the flag and remove the group under the same rule as FR-009;
  un-archiving MUST NOT restore access.
- **FR-011**: An employee with the flag on MUST have a linked user; a write that would break this MUST raise a
  validation error.
- **FR-012**: The effect of grant and revoke MUST be immediate for logged-in users: the acting employee is
  resolved from the database on every request, nothing about access is cached in the session.

**Portal shell**

- **FR-020**: `GET /my/ess` MUST render `hr_portal_eg.portal_hpe_dashboard` for the resolved employee, with
  welcome line, optional card section, tile grid or empty state, and answer 303 to `/my?hpe_notice=no_access`
  when no employee resolves; anonymous users MUST be redirected to login by `auth="user"`.
- **FR-021**: `HrPortal._hpe_dashboard_items(employee)` MUST return `(cards, tiles)`, both sorted by
  `(sequence, key)`; spec 006 later wraps it with failure isolation without changing its name or result shape.
- **FR-022**: Tiles with a URL that does not start with `/my/ess`, or that is not a string, MUST be dropped;
  tiles whose icon is not `fa-` followed by letters, digits and hyphens MUST use `fa-circle`; all values MUST be
  output escaped.
- **FR-023**: The dashboard MUST use the layout classes that spec 006 tests: container `o_hpe_cards row g-2`
  with one `col-6` per card holding `o_hpe_card o_hpe_card_<tone>`; container `o_hpe_tiles row g-2` with one
  `col-4` per tile holding `o_hpe_tile`; no card container when there are no cards.
- **FR-024**: Every page rendered by `_hpe_render` MUST show the navigation of the tiles sorted by
  `(sequence, key)` with the item whose key equals the page key marked active; the dashboard itself shows the
  grid instead of the navigation.
- **FR-025**: `/my` MUST show an "Employee Self-Service" entry card (id `portal_hpe_category`) only when the
  current user resolves to an employee, decided on the server for that request, not through Odoo's portal
  counters.
- **FR-027**: On the pages rendered by `_hpe_render`, Odoo's own portal header MUST be white with a bottom
  border, as wide as the page content, with the company logo and the user's photo (Odoo's `_avatar` option),
  each 32 px high. The user's name MUST be hidden visually on phones and stay readable for screen readers.
  Other portal pages keep Odoo's header unchanged for customers; since spec 018 every portal page of an employee shows
  the logo (or the initials) and the name of the company.
- **FR-026**: All templates MUST use logical Bootstrap classes only and output values with escaping.

**Security model**

- **FR-030**: The core addon MUST define exactly one new access row (grant dialog, `group_hpe_officer`, read,
  write, create, no delete) and exactly two record rules for that model: global
  `[('employee_id.company_id', 'in', company_ids)]` and, for `group_hpe_officer`, `[('create_uid', '=', user.id)]`.
- **FR-031**: No access row or rule of the project core MAY name `base.group_portal` or `group_hpe_employee`.
- **FR-032**: `res.users.write` MUST refuse, for a portal user not running as superuser, any request that
  contains one of the protected fields listed in `data-model.md` §5 (currently 35; the sentinel test
  `test_protected_fields_cover_hr_self_writeable` is the real rule), raising an access error with the fixed
  message "You are not allowed to change these details yourself. Please contact HR."; safe fields and other
  users types are unaffected.
- **FR-033**: A test MUST fail when the Odoo list of self-writable HR fields or of fields synchronised from
  the user to the employee contains a name that is not protected.
- **FR-034**: The ESS administrator group MUST contain the administrator user and the superuser after
  installation (as the native HR administrator group does).
- **FR-035**: Public methods that grant or revoke MUST be limited to officers; their cores start with `_hpe_`
  and cannot be called remotely.

**Settings, menus**

- **FR-040**: `res.company` MUST get `hpe_show_wage` (default false) and `hpe_max_upload_mb` (default 10, between 1
  and 25), exposed on `res.config.settings` as related fields.
- **FR-041**: The settings view `hr_portal_eg.res_config_settings_view_form` MUST add the app "Employee Portal"
  (`name="hr_portal_eg"`, visible to `group_hpe_manager`) with blocks `hpe_contract_block` and `hpe_uploads_block`.
- **FR-042**: `hr.employee._hpe_max_upload_bytes()` MUST return the limit of the employee's company in bytes,
  readable by portal code without any access right.
- **FR-043**: The backend MUST get the menu `menu_hpe_root` "Employee Portal" (officers) under the Employees app
  with "Portal Access" (list of employees, filters) and "Settings" (managers).

### Key Entities

- **Portal access** (flag `hpe_portal_enabled` plus the group on the linked user): both together let an
  employee resolve; status `hpe_portal_state` summarises it.
- **Grant dialog** (`hr.portal.access.wizard`): a transient record holding employee, login and the invitation
  option.
- **Portal shell**: the `/my/ess` landing, its tile grid, card section, navigation and the `/my` entry card.
- **Protected user fields**: the fields of `res.users` (currently 35; the sentinel test
  `test_protected_fields_cover_hr_self_writeable` is the real rule) that a portal user may not write.
- **Company settings**: `hpe_show_wage`, `hpe_max_upload_mb` on the company.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An officer grants access in at most 3 clicks from the employee form (button, confirm login, confirm).
- **SC-002**: 100% of the grant refusals of User Story 1 leave the database unchanged (tests compare user,
  employee and group counts before and after).
- **SC-003**: 0 of the protected fields (currently 35) can be written by a portal user through the ORM or RPC
  (one test case per field); 1 of 1 harmless field still works; the sentinel test
  `test_protected_fields_cover_hr_self_writeable` is the real rule for future Odoo fields.
- **SC-004**: After a revoke, the next ESS request of the revoked user is redirected: 100% of 4 variants
  (revoke, archive, group removed, flag cleared).
- **SC-005**: The module's access rows are exactly one and its rules exactly two; 0 name the portal or employee
  group (automated scan).
- **SC-006**: `GET /my/ess` for an employee with 5 tiles and 3 cards stays under a query bound kept as the test
  constant `HPE_SHELL_MAX_QUERIES = 20` (a regression guard measured on a warm request by a counter difference; spec 006 owns the
  final budget, G-L1-089).
- **SC-007**: Coverage of the code written by this spec is at least 90%.

## Assumptions

- Odoo 19.0 Community at commit `64caf95d`; spec 001 is implemented (names and behaviour of its contracts).
- Paths use the `addons/<addon>/` layout of `docs/architecture.md`, like specs 004 to 006 (gap G-L1-020).
- The portal user is created from Odoo's portal template user, like the native portal wizard does.
- A new user's invitation uses Odoo's own signup email; no custom mail template is written.
- Internal users who are also employees keep native "My Preferences" (gap G-L1-024).
- HR officers cannot link an arbitrary existing user to an employee; an administrator does that on the
  employee's Settings tab (gap G-L1-025).
- No demo file is added by this spec; the personas of spec 001 already have the flags (gap G-L1-020).

## Out of Scope

- Profile, department and contract pages and their tiles (spec 003); attendance (004); time off (005); cards
  and release (006).
- A company selector for users with employees in several companies (G-GEN-005).
- Bulk granting from a list, import of users, self-registration of employees, single sign-on.
- Editing profile data from the portal (spec 003 decides; this spec only closes the RPC path).
- Blocking the native "My account" page edits of the work contact (gap G-L1-023).
- Translations (spec 006) and any JavaScript.

## Related gaps

G-L1-008 (resolved here), G-L1-009 (resolved here), G-L1-002, G-L1-006; new G-L1-020 to G-L1-029 (see
`docs/gaps/L1.md`); project-wide G-GEN-005, G-GEN-017.
