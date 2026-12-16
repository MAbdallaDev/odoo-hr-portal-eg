<!--
Sync Impact Report
==================
Version change: 1.0.0 -> 1.0.1 (PATCH, 2026-12-14): product display name changed to
"Employee Self-Service (ESS) HR Portal – Egypt" (brief §5). Wording only; no principle or rule changed.
Earlier: template (unversioned placeholders) -> 1.0.0 (initial ratification)

Principles (template placeholder -> adopted title):
- [PRINCIPLE_1_NAME] -> I. Odoo 19 Community Only
- [PRINCIPLE_2_NAME] -> II. Security First (NON-NEGOTIABLE)
- [PRINCIPLE_3_NAME] -> III. Native Records Are the Source of Truth
- [PRINCIPLE_4_NAME] -> IV. Verified Odoo 19 Facts Only
- [PRINCIPLE_5_NAME] -> V. Small Tested Tasks, Test-First (NON-NEGOTIABLE)
- added -> VI. Mobile-First, RTL-Safe Frontend on the Interaction API
- added -> VII. Privacy by Design
- added -> VIII. Documentation and Gaps Discipline

Added sections:
- "Platform and Technology Constraints" (template [SECTION_2_NAME])
- "Development Workflow and Quality Gates" (template [SECTION_3_NAME])
- "Governance" filled (amendment procedure, versioning policy, compliance review)

Removed sections: none.

Templates and dependent files:
- .specify/templates/plan-template.md: OK, its "Constitution Check" gate reads this file at
  runtime; plans list one gate per principle (I-VIII) and per security rule S-01..S-13.
- .specify/templates/spec-template.md: OK, no change needed.
- .specify/templates/tasks-template.md: note, the template says tests are OPTIONAL; Principle V
  makes them mandatory in this repository. Generated tasks.md files MUST include test tasks.
  No template edit (templates are not modified by this command).
- .specify/templates/checklist-template.md: OK, no change needed.
- docs/project-brief.md: source of every rule below; no change.

Follow-up TODOs: none. No placeholder deferred.
-->

# odoo-hr-portal-eg Constitution

This constitution governs the Employee Self-Service (ESS) HR Portal – Egypt addon suite for Odoo 19 Community,
levels 1-3 (releases 1.0, 1.1, 1.2). It turns the binding decisions of
`docs/project-brief.md` into rules that every specification, plan, task, pull request and review
MUST satisfy. Where this file and the brief disagree, the brief wins and this file is amended.

## Core Principles

### I. Odoo 19 Community Only

- Every addon targets Odoo **19.0 Community** (Python 3.12, PostgreSQL 16). Manifest versions
  start with `19.0.`.
- No addon of levels 1-3 MAY list an Odoo Enterprise module (for example `approvals`,
  `hr_payroll`, `documents`, `sign`, `helpdesk`, `web_studio`) in `depends`, import from one,
  reference one of its XML ids, or test for its presence.
- Optional integration with a later level is done through the extension points of brief §12
  (`super()` hooks returning lists or dicts), never through `if module installed` checks.
- No addon MAY depend on an addon of a higher level. A missing optional addon MUST NOT break
  another addon (verified by installing each addon alone in a fresh database).

Rationale: the suite is a free LGPL-3 product that must install on a plain Community database;
Enterprise features are a separate future track (levels 4-5).

### II. Security First (NON-NEGOTIABLE)

The thirteen rules of brief §6 are restated here as testable statements. Each spec's plan MUST
show how it satisfies every rule, and each spec MUST ship the tests named in S-13.

- **S-01 Groups.** `hr_portal_eg.group_hpe_employee` MUST imply no other group.
  `group_hpe_officer` MUST imply `base.group_user` and `hr.group_hr_user`. `group_hpe_manager`
  MUST imply `group_hpe_officer` and `hr.group_hr_manager`. A test MUST assert these implications.
- **S-02 No portal-wide access.** No `ir.model.access` row and no `ir.rule` of this project MAY
  name `base.group_portal`. A portal user who is not a linked employee MUST receive zero records
  and zero pages from this project (HTTP 404 or redirect, and `AccessError` over RPC).
- **S-03 Prefer no ACL.** Portal pages MUST read and create records through a narrow model method
  called after employee resolution and an ownership check. Any ACL given to `group_hpe_employee`
  MUST be read-only and paired with a record rule limiting it to `employee_id.user_id = user.id`.
  `group_hpe_employee` MUST NOT receive write, create or unlink access on `hr.leave`,
  `hr.expense`, `hr.attendance`, `maintenance.equipment` or `maintenance.request`.
- **S-04 Employee from the session.** The acting employee MUST come only from
  `hr.employee._hpe_get_portal_employee()` (active, linked to `env.user`, in `env.company`,
  `hpe_portal_enabled = True`). No route MAY accept an employee id from a URL, form field or JSON
  payload.
- **S-05 Ownership or 404.** Every record id received in a URL or form MUST be searched together
  with its owner condition. A record that does not exist and a record owned by someone else MUST
  produce the same HTTP 404 response.
- **S-06 Routes.** Every route MUST use `auth='user'`. Every state change MUST be an HTTP `POST`
  on a `type='http'` route with CSRF validation enabled (Odoo 19 does not check CSRF on
  `type='jsonrpc'` routes). Controllers MUST read only explicitly allow-listed parameters; passing
  `**kw` (or any unfiltered dict) to `create` or `write` is forbidden.
- **S-07 `sudo()` policy.** `sudo()` MAY be called only after employee resolution and the
  ownership check, only inside the narrow model method, and every call MUST carry a one-line
  comment explaining why. A sudo recordset MUST NOT be passed to a template; templates receive
  plain values (dicts, strings, numbers, dates).
- **S-08 Validation.** Numbers MUST be finite and inside declared ranges; dates and datetimes
  MUST be parsed on the server in the employee's timezone; uploads MUST be limited in size
  (default 10 MB) and to the MIME allow-list (PDF, JPEG, PNG, WEBP; HEIC only where a spec enables
  it), detected from the file content, and stored as `ir.attachment` linked on the server.
- **S-09 Chatter.** An employee MUST see only messages with `message_type = 'comment'`, subtype
  `mail.mt_comment` and `is_internal = False`, and only the attachments of those messages. Internal
  notes, tracking values and other attachments of the record MUST never be shown or downloadable.
- **S-10 Reports and downloads.** Every PDF or download MUST check ownership and state inside
  the model or the report's `_get_report_values`, not only in the controller, because the
  generic `/report/<converter>/<reportname>/<docids>` and `/web/content` routes exist.
- **S-11 Wage.** The wage MUST be hidden unless the company setting `hpe_show_wage` (default
  `False`) is enabled, and then only on the contract page. It MUST never appear on the dashboard,
  in a card, a tile, a counter or a log line.
- **S-12 Errors.** User-facing messages MUST be fixed, translatable strings. `str(exception)`, a
  traceback or a raw database error MUST never reach a response body, a URL or a flash message.
- **S-13 Security tests.** Every spec MUST include tests proving: employee A cannot read or act on
  employee B's data (404); a portal user without `group_hpe_employee` gets nothing; an anonymous
  visitor is redirected to `/web/login`; `/web/dataset/call_kw` on every model the spec touches
  returns an access error for the employee user.

Rationale: the portal exposes HR data to users who are outside the backend's usual trust
boundary; one leak of a colleague's leave, wage or location is a product failure.

### III. Native Records Are the Source of Truth

- Data that Odoo already models MUST be stored in the native model: attendance in
  `hr.attendance`, time off in `hr.leave` and `hr.leave.allocation`, expenses in `hr.expense`,
  custody in `maintenance.equipment`, repairs in `maintenance.request`, the contract in
  `hr.version`, work locations in `hr.work.location`, conversations in `mail.message`, to-dos in
  `mail.activity`, files in `ir.attachment`.
- A new model is allowed only for something Odoo 19 Community does not model (the request
  catalog of level 3). No parallel location model, no parallel leave or expense engine, no
  copy of native states.
- Native business methods (duration computation, approval, cancellation, submission) MUST be
  called rather than re-implemented. Where a native method trusts `env.user` in a way that a
  `sudo()` call would bypass, the portal method MUST perform the equivalent check itself first and
  the spec MUST say so.
- New fields and methods on native models MUST use the `hpe_` prefix; new models use the
  `hr.portal.*` namespace.

Rationale: approvers keep working in the standard backend apps, reports stay correct, and
upgrades follow Odoo.

### IV. Verified Odoo 19 Facts Only

- Every native model, field, selection value, method, XML id, template, route, group and JS
  module referenced by a spec, plan, task or code MUST exist in the Odoo 19.0 source clone
  (`odoo-src/`) and MUST be recorded with `path:line` in the spec's `research.md` or in
  `docs/odoo19-reference.md`.
- A fact that cannot be verified MUST be marked `UNVERIFIED` and recorded as a gap; code MUST NOT
  rely on it until it is verified.
- Knowledge of Odoo 16, 17 or 18 is not evidence. Known traps (no `hr.contract`, no
  `hr.expense.sheet`, `list` not `tree`, `models.Constraint` not `_sql_constraints`,
  `type='jsonrpc'` not `type='json'`, `group_ids` not `groups_id`, `privilege_id` on groups,
  Interaction API not `publicWidget`) are listed in `docs/odoo19-reference.md` and MUST be
  respected.

Rationale: weaker models confidently produce Odoo 14-17 code; the source clone is the only
reliable reference.

### V. Small Tested Tasks, Test-First (NON-NEGOTIABLE)

- Work is split into tasks of about one file or one method plus its test (roughly under 150
  changed lines). Each task names exact file paths, the names to use and the test that proves it.
- For each task the failing test MUST be written first, then the code, then `make test` MUST pass
  on a local Odoo 19 database. Nobody MAY claim a test passed without running it.
- Every spec delivers model tests (`TransactionCase`), controller tests (`HttpCase`) and security
  tests (S-13), all tagged `post_install` and `-at_install`, all running as real test users
  created in the test (never as admin, never relying on demo data).
- Coverage target: at least 90 % of statements per addon (`make coverage`).
- Tasks touching security groups, ACLs, record rules, `sudo()`, concurrency, report access or
  chatter filtering are marked `[STRONG]` and MUST be implemented or reviewed by a strong model or
  a human.

Rationale: small verified steps let any implementing agent make progress without silent
regressions.

### VI. Mobile-First, RTL-Safe Frontend on the Interaction API

- Portal pages are server-rendered QWeb templates that call `portal.portal_layout`, plus an
  entry on `/my` (`portal.portal_my_home`). Layout uses the Bootstrap 5 classes shipped with
  Odoo 19.
- JavaScript MUST use the Odoo 19 Interaction API (`Interaction` from `@web/public/interaction`,
  registered in `registry.category("public.interactions")`). `publicWidget`, OWL applications,
  jQuery-style widgets and external JS or CSS libraries are forbidden.
- Every page MUST be usable at 360 px width without horizontal scrolling; the dashboard is a grid
  of service tiles under summary cards.
- Templates and SCSS MUST NOT hard-code a physical direction: use logical Bootstrap classes
  (`ms-*`, `me-*`, `ps-*`, `pe-*`, `text-start`, `text-end`, `float-start`, `float-end`). Arabic
  right-to-left layout comes from the language direction (`res.lang.direction`) and `rtlcss`.
- Every user-visible string is translatable and has an Arabic translation at release time.

Rationale: employees use the portal on phones, in Arabic and English.

### VII. Privacy by Design

- The browser location is read only when the employee presses a check-in or check-out button.
  No background, periodic or page-load location reading, ever.
- Only the data needed for the decision is sent and stored: latitude, longitude, accuracy and
  the position timestamp in the request; the native `hr.attendance` geo fields plus the matched
  work location and distance in the database. No address lookup is required by this project.
- Documentation, UI text and tests MUST state that browser GPS can be faked; the geofence is a
  deterrent and an audit trail, not proof of presence.
- Retention of location data is configurable per company; the default keeps it as long as the
  attendance record it belongs to.
- The portal shows an employee only their own data plus the minimum colleague data a page needs
  (for example a manager's name). Private fields of `hr.employee` and `hr.version` that the
  employee did not enter themselves are not shown unless a spec justifies it.

Rationale: location and HR data are personal data; collecting less is the strongest protection.

### VIII. Documentation and Gaps Discipline

- Specs, plans and tasks follow Spec Kit and are written so that a weaker model can implement
  them without guessing: exact paths, names, signatures, routes, messages and tests.
- Anything not decided is recorded in `docs/gaps/` with an id (`G-GEN-nnn`, `G-L1-nnn`,
  `G-L2-nnn`, `G-L3-nnn`), its options, the default chosen and whether it blocks. Silent guesses
  and `TODO` markers are forbidden in committed documents and code.
- When implementation reveals that a document is wrong, the document is corrected in the same
  pull request (or a gap is opened), never left stale.
- `docs/odoo19-reference.md` is the shared list of verified facts; new facts found while
  implementing are added there with `path:line`.

Rationale: the documentation is the contract between the author, the reviewers and any
implementing agent.

## Platform and Technology Constraints

- Runtime: Odoo 19.0 Community, Python 3.12, PostgreSQL 16, wkhtmltopdf 0.12.6.1 with patched
  Qt, `fonts-noto-core` for Arabic PDFs, `rtlcss` for right-to-left CSS.
- Development: WSL2 Ubuntu 24.04, repository `~/odoo_projects/odoo-hr-portal-eg`, Odoo source
  cloned by `make setup` into `odoo-src/` (gitignored), HTTP port 8020, PostgreSQL role
  `odoo19_hr_portal`, demo database `hrp_demo`.
- Addons (brief §4): `hr_portal_eg`, `hr_portal_eg_attendance`, `hr_portal_eg_leave` (level 1);
  `hr_portal_eg_expense`, `hr_portal_eg_equipment` (level 2); `hr_portal_eg_request`,
  `hr_portal_eg_request_attendance`, `hr_portal_eg_request_equipment` (level 3).
- Shared extension points (brief §12) have fixed signatures; a spec MAY add optional keyword
  arguments or extra dict keys, never change or remove them.
- License LGPL-3, author "Mostafa Abdallah", website
  `https://github.com/MAbdallaDev/odoo-hr-portal-eg`.
- Code style: OCA pre-commit hooks (ruff, ruff-format, pylint-odoo, oca-checks-odoo-module,
  oca-checks-po, prettier for XML/JS/SCSS), as in the author's `odoo-real-estate-eg` repository.
- Views use `<list>`, never `<tree>`. SQL constraints use `models.Constraint`,
  `models.Index` or `models.UniqueIndex`. Translations in Python use `self.env._()` or `_()`
  with named placeholders.

## Development Workflow and Quality Gates

1. **Specify, plan, tasks.** A feature starts as `specs/NNN-name/` (spec, plan, research,
   data model, contracts, quickstart, tasks). The plan's Constitution Check lists principles
   I-VIII and rules S-01..S-13 with how each is met; a violation needs a justified entry in the
   plan's Complexity Tracking table or the plan is rejected.
2. **Branch per spec.** Work happens on a branch named like the spec folder
   (`NNN-short-name`), merged into `main` by pull request.
3. **Per task.** Write the failing test, implement, run `make test` (with `ADDON` and
   `TEST_TAGS` to narrow it), run `make lint`, tick the task in `tasks.md`, record any gap.
4. **Pull request gate.** CI (pre-commit and the Odoo test run in the official Odoo 19 image)
   MUST be green. The review checklist in `docs/implementation-guide.md` MUST be completed;
   `[STRONG]` tasks need an explicit security review.
5. **Release gate.** A level is released only when all its specs meet their definition of done,
   `make demo` installs cleanly with Arabic loaded, the quickstarts pass by hand with the demo
   personas, `CHANGELOG.md` is updated and the release is tagged `vX.Y.Z`.

## Governance

- This constitution supersedes conventions found elsewhere in the repository, except
  `docs/project-brief.md`, from which it is derived. Conflicts are resolved by amending the
  brief first, then this file, then dependent documents.
- **Amendments** are made by pull request that changes this file, updates the Sync Impact Report
  comment, lists affected specs and documents, and is approved by the maintainer
  (Mostafa Abdallah). An amendment that weakens a security rule (S-01..S-13) also needs a written
  justification and a gap entry recording the risk accepted.
- **Versioning** follows semantic versioning: MAJOR for removing or redefining a principle or
  security rule; MINOR for adding a principle, a section or materially expanding guidance; PATCH
  for wording and clarifications.
- **Compliance review.** Every plan contains a Constitution Check; every pull request review
  uses the checklist in `docs/implementation-guide.md`; every release re-runs the security tests
  of all specs. Runtime guidance for agents lives in `AGENTS.md`.

**Version**: 1.0.1 | **Ratified**: 2026-12-08 | **Last Amended**: 2026-12-14
