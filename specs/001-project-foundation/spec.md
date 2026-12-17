# Feature Specification: Project foundation

**Feature Branch**: `001-project-foundation`

**Created**: 2026-12-09

**Status**: Draft

**Input**: User description: "Level 1, spec 001 of the HR Self-Service Portal: create the repository
tooling (Makefile, odoo.conf.example, pre-commit, CI, log checker, release script), the three
level 1 addons as installable skeletons (`hr_portal_eg`, `hr_portal_eg_attendance`,
`hr_portal_eg_leave`), the core security groups, the shared extension points of brief §12 (employee
resolution, portal controller base, layout templates, validation helpers), the shared test base
classes and the demo data of the personas of brief §13."

Addons: `hr_portal_eg` (real content), `hr_portal_eg_attendance` and `hr_portal_eg_leave`
(skeletons that install and have an empty test package).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A developer sets up and runs the quality gates (Priority: P1)

A developer (or a coding agent) clones the repository in WSL, runs `make setup`, then `make test`,
`make lint` and `make demo`. Each command finishes without manual fixes and tells clearly when
something is wrong (for example a warning in the Odoo log).

**Why this priority**: Every later spec is implemented and accepted through these commands.

**Independent Test**: On a clean checkout run `make test` (three addons installed in a fresh
database, tests run, log checked) and `make lint`.

**Acceptance Scenarios**:

1. **Given** a fresh clone with Odoo 19 cloned by `make setup`, **When** `make test` runs, **Then**
   the three addons install in database `hrp_test`, the tests of the addons run, and
   `scripts/check_odoo_log.sh` prints "OK".
2. **Given** a log containing one `WARNING` line, **When** the log checker runs, **Then** it exits
   with status 1 and prints the line.
3. **Given** a log in which no test of a named addon ran, **When** the checker is called with that
   addon name, **Then** it fails with "no <addon> test ran".
4. **Given** `make test ADDON=hr_portal_eg TEST_TAGS=hpe_security`, **When** it runs, **Then** only
   tests carrying the tag `hpe_security` run for the installed modules.
5. **Given** `make lint`, **When** it runs on the skeleton, **Then** every hook passes.

---

### User Story 2 - The core addon installs with its security groups (Priority: P1)

An administrator installs `hr_portal_eg`. Three groups appear: `group_hpe_employee` (implies
nothing), `group_hpe_officer` (implies `base.group_user` and `hr.group_hr_user`) and
`group_hpe_manager` (implies the officer group and `hr.group_hr_manager`). No access right for
portal users is created.

**Why this priority**: Every other spec builds on these groups; a wrong implication is a security
defect.

**Independent Test**: Install the addon, read the group records and their implied groups, scan
`ir.model.access` and `ir.rule` for rows owned by the module.

**Acceptance Scenarios**:

1. **Given** the addon is installed, **When** the groups are read, **Then** the implied groups are
   exactly those above.
2. **Given** the addon is installed, **When** all access rows and rules of module `hr_portal_eg`
   are listed, **Then** none names `base.group_portal` or `group_hpe_employee`.
3. **Given** an HR user, **When** the employee form is opened (spec 002 adds the button), **Then**
   the technical field `hpe_portal_enabled` exists on `hr.employee`, defaults to false and is
   visible only to `hr.group_hr_user`.

---

### User Story 3 - Later specs reuse one set of extension points (Priority: P1)

A developer of specs 002-006 calls `hr.employee._hpe_get_portal_employee()` to know the acting
employee, subclasses `HrPortal`, calls `_hpe_employee_or_redirect()`, `_hpe_render()`,
`_hpe_redirect()`, uses the layout, breadcrumb and empty-state templates and the validation
helpers, and never writes this plumbing again.

**Why this priority**: These are the contracts of brief §12; if they are vague, specs diverge.

**Independent Test**: Unit tests of each helper plus HTTP tests of the redirect and the notice on
`/my`.

**Acceptance Scenarios**:

1. **Given** Mona (portal user, group, flag on), **When** `_hpe_get_portal_employee()` is called
   in her environment, **Then** it returns her employee record, not in superuser mode.
2. **Given** Sara (portal customer, no employee), a user without the group, a user whose
   employee has the flag off, an archived employee, or a user whose employee belongs to another
   company, **When** the method is called, **Then** it returns an empty recordset and never raises.
3. **Given** Sara opens a page that uses `_hpe_employee_or_redirect()`, **When** it answers,
   **Then** she is redirected (303) to `/my?hpe_notice=no_access` and `/my` shows the fixed
   message "Your account does not have access to Employee Self-Service. Please contact HR."
4. **Given** a page rendered with `_hpe_render`, **When** the HTML is read, **Then** it shows the
   breadcrumb Home > Employee Self-Service > page title, and a notice only for a known
   `hpe_notice` code.
5. **Given** `parse_float("nan", 0, 10)`, `parse_float("11", 0, 10)`, `parse_int("1.5", 0, 5)`,
   `parse_date("2026-02-30")`, **When** called, **Then** each raises `HpeUserError` with a fixed
   message.
6. **Given** a file whose bytes are HTML but whose name is `a.pdf`, **When**
   `validate_upload` runs, **Then** it raises "This file type is not allowed. Allowed types: PDF,
   JPEG, PNG, WEBP."

---

### User Story 4 - Tests and CI share one base (Priority: P2)

Every addon test class extends `HpeTestCommon` (model tests) or `HpeHttpCommon` (HTTP tests),
which create two companies, five employees and the test users once per class, and offer helpers
to log in, post with CSRF, and assert 404, login redirect and refused JSON-RPC calls.

**Independent Test**: Tests of the base itself (fixtures exist, helpers behave).

**Acceptance Scenarios**:

1. **Given** a class calling `_hpe_setup_base()`, **When** the fixtures are read, **Then**
   `employee_a`, `employee_b` (same company) and `employee_c` (other company) exist with portal
   access and logins `hpe_emp_a`, `hpe_emp_b`, `hpe_emp_c`; `user_customer` (`hpe_customer`),
   `user_officer`, `user_manager`, `user_internal_plain` exist.
2. **Given** a GitHub push, **When** CI runs, **Then** pre-commit, tests and the demo install all
   pass on a clean Odoo 19 image.

---

### User Story 5 - Demo database with the personas (Priority: P2)

A tester runs `make demo` and logs in as `mona`, `youssef`, `mostafa`, `karim`, `hala`, `omar`, `ahmed`,
`sara.customer` (password `demo`) in database `hrp_demo`, with Arabic loaded.

**Independent Test**: Install with demo data; check the records by XML id (task test
`TestDemoData`, runs only when demo data is loaded).

**Acceptance Scenarios**:

1. **Given** demo data is loaded, **When** the personas are read, **Then** Mona, Youssef and Mostafa are
   portal employees of Nile Heights Developments (Mona and Mostafa at Cairo HQ, Youssef at Alexandria Branch), Karim is their manager,
   Hala has `group_hpe_officer`, Ahmed is a portal employee of Nile Heights KSA, Sara is a portal
   user without employee.
2. **Given** a database without demo data, **When** the addons install, **Then** no demo user or
   company exists.

---

### User Story 6 - Release tooling skeleton (Priority: P3)

`make release-apps` builds the `19.0` branch with the three addons at the repository root (dry run
available), and `make coverage` reports per addon.

**Independent Test**: `DRY_RUN=1 scripts/release_apps.sh` lists three module folders.

**Acceptance Scenarios**:

1. **Given** the committed addons, **When** the dry run executes, **Then** it prints the three
   module names and versions and pushes nothing.

### Edge Cases

- `make test` with an unknown `ADDON`: Odoo fails; the Makefile does not hide it.
- Test or demo run while port 8020 is used: not relevant (`--stop-after-init`, no HTTP needed for
  `-i`); HttpCase uses a random port.
- `hpe_portal_enabled` true but the group removed by hand: resolution returns empty.
- A user with employees in two companies: only the employee of `env.company` is returned (G-GEN-005).
- `hpe_notice` with unknown code or HTML: ignored, nothing echoed.
- Template that calls `portal.portal_layout` directly (not our wrapper): must include the
  breadcrumbs template itself (documented in plan).
- Demo database created before the demo files change: `make demo` always recreates the database.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The repository MUST contain the tooling files listed in `plan.md` (Makefile,
  `odoo.conf.example`, `requirements-dev.txt`, pre-commit and linter configs, `.coveragerc`,
  `.gitignore`, `.gitattributes`, `CHANGELOG.md`, `LICENSE`, `scripts/`, `docker/`,
  `.github/workflows/ci.yml`).
- **FR-002**: `make` MUST offer `help`, `rtlcss`, `setup`, `run`, `test`, `coverage`, `demo`,
  `shell`, `lint`, `test-ci`, `demo-ci`, `release-apps`; `test` and `coverage` MUST accept `ADDON`
  and `TEST_TAGS`.
- **FR-003**: Odoo MUST listen on port 8020 on `127.0.0.1` with database role `odoo19_hr_portal`;
  the password MUST come from `~/.pgpass`, never from a repository file.
- **FR-004**: `scripts/check_odoo_log.sh` MUST fail on any `WARNING`, `ERROR` or `CRITICAL` line and
  when a named addon ran no test (unless `--no-tests`).
- **FR-005**: Three addons MUST exist with manifests as in `plan.md` (license LGPL-3, author
  "Mostafa Abdallah", version `19.0.1.0.0`, `installable`, `auto_install` false) and install on a
  fresh database with a clean log.
- **FR-006**: `hr_portal_eg` MUST define the three groups with the implications of brief §6.1 and
  declare no access right or rule for `base.group_portal` or `group_hpe_employee`.
- **FR-007**: `hr.employee` MUST have `hpe_portal_enabled` (Boolean, default false, copy false,
  `groups="hr.group_hr_user"`).
- **FR-008**: `hr.employee._hpe_get_portal_employee()` MUST follow brief §12 exactly (never raises,
  never superuser result).
- **FR-009**: `hr.employee._hpe_today()` MUST return today's date in the employee's timezone;
  `_hpe_portal_header_values()` MUST return plain values only.
- **FR-010**: `hr.employee._hpe_service_tiles()` and `_hpe_dashboard_cards()` MUST exist and return
  empty lists; contributors extend them with `super()`.
- **FR-011**: `HrPortal(CustomerPortal)` MUST offer `_hpe_employee_or_redirect`, `_hpe_render`,
  `_hpe_redirect`, `_hpe_breadcrumbs`, `_hpe_notice_messages`, `_hpe_generic_error`,
  `_hpe_error_message`, `_hpe_sort_items` as in `contracts/methods.md`, and MUST add the notice to `/my`.
- **FR-012**: Templates `portal_hpe_layout`, `portal_hpe_breadcrumbs`, `portal_hpe_empty_state`
  MUST exist, use logical Bootstrap classes only and escape all values.
- **FR-013**: `odoo.addons.hr_portal_eg.tools.validation` MUST provide `parse_float`, `parse_int`,
  `parse_date`, `parse_datetime_local`, `validate_upload` (brief §12) and `clean_text`, with the
  fixed messages of `contracts/methods.md`.
- **FR-014**: `hr_portal_eg/tests/common.py` MUST provide `HpeTestCommon`, `HpeHttpCommon`,
  `_hpe_setup_base()` and the helpers of `contracts/methods.md` §6.
- **FR-015**: Demo data MUST create the companies, work locations, departments, jobs, users and
  employees of brief §13 with the XML ids of `data-model.md` §4, only with demo data enabled, and
  never be needed by tests.
- **FR-016**: XML ids of demo records MUST stay stable after release 1.0.
- **FR-017**: `scripts/release_apps.sh` MUST publish the three addons (dry run by default in docs).
- **FR-018**: No Enterprise module, no external Python or JavaScript dependency.

### Key Entities

- **Employee portal flag** (`hr.employee.hpe_portal_enabled`): says that HR allowed the employee
  to use the portal; together with the group it lets the employee resolve.
- **Groups**: employee, officer, manager (see brief §6).
- **Test fixtures**: two companies, employees A and B (company A), C (company B), a customer, an
  officer, a manager, a plain internal user.
- **Demo personas**: Mona, Youssef, Mostafa, Karim, Hala, Omar, Ahmed, Sara and two demo companies.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On a clean checkout, `make test` finishes with exit code 0 and a clean log in under
  10 minutes.
- **SC-002**: `make lint` reports no error on the skeleton.
- **SC-003**: 100% of the resolution cases of User Story 3 return an empty recordset or the single
  expected employee, with no exception.
- **SC-004**: 0 rows in `ir.model.access` or `ir.rule` of the three addons name `base.group_portal`
  or `group_hpe_employee`.
- **SC-005**: `make demo` creates all eight personas and the log is clean.
- **SC-006**: Coverage of `hr_portal_eg` code written by this spec is at least 90%.

## Assumptions

- Odoo 19.0 Community at commit `64caf95d`; Python 3.12; PostgreSQL 16 role created by the author
  (`docs/dev-environment.md`); this spec never installs system packages.
- Tooling is copied from `odoo-real-estate-eg` and adapted (names, port 8020, three addons).
- The virtual environment folder is `venv` (gap G-L1-001); the extension points live in this spec
  although brief §12 names 002 (gap G-L1-002).
- Node.js and `rtlcss` are installed in WSL (G-GEN-012, resolved).
- Mail is not sent in development (G-GEN-017).
- CI files were not run before the first push (G-L1-004).

## Out of Scope

- Granting and revoking portal access, the `/my/ess` tile grid, the `/my` card, the settings app,
  backend menus (spec 002).
- Profile and contract pages (003), attendance (004), time off (005), translations and release (006).
- Models of levels 2 and 3, the chatter mixin, the My Requests framework.

## Related gaps

G-L1-001, G-L1-002, G-L1-003, G-L1-004, G-L1-005, G-L1-006, G-L1-007, G-L1-008, G-L1-009; project-wide G-GEN-005,
G-GEN-012, G-GEN-017 (see `docs/gaps/L1.md`).
