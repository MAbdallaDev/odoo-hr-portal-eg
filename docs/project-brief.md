# Project brief: Employee Self-Service (ESS) HR Portal, for Odoo 19

> The binding decisions of the project. The other documents (constitution, architecture, specs, plans,
> tasks) follow this brief; a decision that changes is changed here first.
>
> Written 2026-12-08, updated 2026-12-31. Odoo source checked: Odoo 19.0 Community, commit `64caf95d` (2026-12-02).

## 1. Product

An **employee self-service (ESS) portal** for Odoo 19. Employees log in to the standard Odoo portal
(`/my`) and, from one area at `/my/ess`, see and request everything that concerns them: profile,
contract summary, geofenced attendance, time off, expenses, equipment, a catalog of configurable
requests with multi-level approval, and a conversation with HR about each request.

Employees do **not** need an internal Odoo user. A portal user linked to the `hr.employee` record is
enough. Approvers (managers, HR, finance, IT) are internal users and work in the Odoo backend.

### Goals

1. A public, self-built, production-quality addon suite, free under LGPL-3.
2. Usable by a real company: Odoo's own records, approvals and reports, with a portal on top.

### Non-goals (for releases 1.0 to 3.0)

- Anything that needs Odoo Enterprise (Payroll, Approvals app, Documents, Sign, Helpdesk).
- Payroll calculations, salary deductions, work entries.
- Continuous or background location tracking. Location is read only when the employee presses a
  button.
- A native mobile app. The portal is mobile-first web.
- A drag-and-drop form builder for request types.

### Users

| Persona | Odoo user type | What they do |
|---|---|---|
| Employee | Portal user (or an internal user who also uses the portal) | Everything under `/my/ess` |
| Direct manager / department manager | Internal user | Approves time off, expenses and catalog requests in the backend |
| HR officer | Internal user | Grants portal access, configures work locations and request types, approves, replies to employees |
| HR manager / ESS administrator | Internal user | Settings, security, all configuration |
| Fulfilment team member (IT, admin, finance) | Internal user | Executes approved catalog requests |

## 2. Releases and specs

Releases 1.0 to 3.0 form one **independent project** that runs on Community.

| Release | Specs |
|---|---|
| 1.0 | 001-006, 018, 019 |
| 2.0 | 007-011 |
| 3.0 | 012-017 |

| Spec | Title | Addon(s) |
|---|---|---|
| 001 | Project foundation: repository, tooling, addon skeletons, demo data | all skeletons of 1.0, `hr_portal_eg` |
| 002 | Portal access, security groups, portal shell | `hr_portal_eg` |
| 003 | Profile and contract summary | `hr_portal_eg` |
| 004 | Work locations and geofenced attendance | `hr_portal_eg_attendance` |
| 005 | Time off | `hr_portal_eg_leave` |
| 006 | Dashboard, translations, demo data, release 1.0 | all addons of 1.0 |
| 007 | My Requests center | `hr_portal_eg` (framework) + each source addon |
| 008 | Employee-visible conversation with HR | `hr_portal_eg` (helpers) + source addons |
| 009 | Expenses | `hr_portal_eg_expense` |
| 010 | Equipment, custody acknowledgement, maintenance requests | `hr_portal_eg_equipment` |
| 011 | Release 2.0 | all addons of 1.0 and 2.0 |
| 012 | Request types (catalog configuration) | `hr_portal_eg_request` |
| 013 | Request submission from the portal catalog | `hr_portal_eg_request` |
| 014 | Multi-level approval engine | `hr_portal_eg_request` |
| 015 | Fulfilment, tracking, conversation for catalog requests | `hr_portal_eg_request` |
| 016 | Attendance correction and overtime request types | `hr_portal_eg_request_attendance` |
| 017 | Borrow item request type, release 3.0 | `hr_portal_eg_request_equipment` |
| 018 | Changes after the first use of release 1.0 | all addons of 1.0 |
| 019 | Dark mode, the account menu, and rules after the first use | all addons of 1.0 |

Later ideas (not specified): Enterprise features such as payslips, documents and signing, and mobile features such as
an installable app and notifications. Releases 1.0 to 3.0 must never depend on them.

## 3. Platform

- Odoo **19.0 Community** only. No Enterprise module in any `depends` of releases 1.0 to 3.0.
- Python 3.12, PostgreSQL 16, Linux (developed on Ubuntu 24.04).
- Repository: GitHub `MAbdallaDev/odoo-hr-portal-eg`.
- Tooling: Makefile, `odoo.conf.example`, pre-commit with OCA hooks, GitHub Actions CI with
  Postgres 16 and the official Odoo 19 image, coverage. HTTP port **8020**, database role
  `odoo19_hr_portal`, demo database `hrp_demo`. `make setup` clones Odoo 19 into `odoo-src/`.
- License LGPL-3. Author "Mostafa Abdallah". Manifest versions `19.0.1.0.0` (release 1.0),
  `19.0.2.0.0` (release 2.0), `19.0.3.0.0` (release 3.0).

## 4. Addons

| Addon | Depends on | Auto-install | Release |
|---|---|---|---|
| `hr_portal_eg` | `hr`, `portal` | no | 1.0 |
| `hr_portal_eg_attendance` | `hr_portal_eg`, `hr_attendance` | no | 1.0 |
| `hr_portal_eg_leave` | `hr_portal_eg`, `hr_holidays` | no | 1.0 |
| `hr_portal_eg_suite` | the free addons above and, from release 2.0, the new ones | no | 1.0 |
| `hr_portal_eg_expense` | `hr_portal_eg`, `hr_expense` | no | 2.0 |
| `hr_portal_eg_equipment` | `hr_portal_eg`, `hr_maintenance` | no | 2.0 |
| `hr_portal_eg_request` | `hr_portal_eg` | no | 3.0 |
| `hr_portal_eg_request_attendance` | `hr_portal_eg_request`, `hr_portal_eg_attendance` | yes | 3.0 |
| `hr_portal_eg_request_equipment` | `hr_portal_eg_request`, `hr_portal_eg_equipment` | yes | 3.0 |

`hr_portal_eg` (core) owns: groups and security base, employee-to-user link and grant/revoke
access, the `/my/ess` shell and navigation, the dashboard framework (widgets contributed by other
addons), profile and contract pages, the My Requests framework (sources contributed by other
addons), employee-visible chatter helpers, shared validation helpers (uploads, numbers, dates).

`hr_portal_eg_suite` (the app, decided 2026-12-30) has no code: it installs all the others, so that the Apps menu and the
Apps Store show one app. It is the only addon with `application: True`, and each release adds its addons to its `depends`:
an update of the app then installs them.

No other addon may import from or depend on an addon of a later release. A missing optional addon must
never break another one (use extension hooks, not `if module installed` checks).

## 5. Naming conventions

- Product display name: **Employee Self-Service (ESS) HR Portal**. It is the
  manifest `name` of `hr_portal_eg_suite`, the Apps Store title and the README title. Other addons use
  "ESS HR Portal: <Feature>" (docs/conventions.md §3). Until 1.0.0 the names had "– Egypt"; it left on 2027-01-01, because
  the app is for companies in any country.
- Technical names stay `hr_portal_eg*` (decided 2026-12-14). Reasons: the `hr_` start follows
  Odoo's naming of HR addons; the `_eg` suffix keeps the names unique in a crowded Apps Store
  (`ess_portal`, `hr_ess_portal`, `om_hr_portal` and others already exist); "ESS" and
  "Employee" in the display name tell non-developers that the portal is for employees, not
  for the HR department. Considered and rejected: `hr_ess_eg` (close to `hr_ess_portal`) and
  `employee_portal_eg` (breaks the `hr_` convention; same benefit through the display name).
- New models: namespace `hr.portal.*`, for example `hr.portal.request.type`, `hr.portal.request`,
  `hr.portal.request.approval`.
- New fields and methods on existing Odoo models: prefix `hpe_` (for **h**r **p**ortal **e**g),
  for example `hr.work.location.hpe_latitude`, `hr.employee._hpe_get_portal_employee()`.
  Reason: avoids collisions with other ESS addons (other ESS addons use `ess_`).
- Security groups: `hr_portal_eg.group_hpe_employee`, `hr_portal_eg.group_hpe_officer`,
  `hr_portal_eg.group_hpe_manager`.
- Routes: everything under `/my/ess`, kebab-case, for example `/my/ess/attendance`,
  `/my/ess/time-off`, `/my/ess/requests`, `/my/ess/catalog`.
- XML ids: `<model_with_underscores>_view_<type>`, `action_hpe_<name>`, `menu_hpe_<name>`,
  `portal_hpe_<page>` for portal templates.
- Python: one model per file under `models/`, controllers under `controllers/`, business logic as
  model methods (no separate service-layer framework).

## 6. Security model (non-negotiable)

1. **Groups.** `group_hpe_employee` is given to every linked employee user (portal or internal). It
   implies nothing. `group_hpe_officer` implies `base.group_user` and `hr.group_hr_user`.
   `group_hpe_manager` implies `group_hpe_officer` and `hr.group_hr_manager`.
2. **Never grant model access to `base.group_portal`.** Portal-facing ACLs and record rules are
   given to `group_hpe_employee` only. A portal customer or vendor who is not a linked employee must
   have zero access to anything from this project (test this in every spec).
3. **Prefer no ACL at all.** If the portal page only needs to read or create a record, the
   controller resolves the employee, checks ownership, then calls a narrow model method that uses
   `sudo()` for the minimum operation. ACLs for `group_hpe_employee` are read-only and limited by
   record rules to `employee_id.user_id = user.id`. Write access for portal users is forbidden on
   native models (`hr.leave`, `hr.expense`, `hr.attendance`, `maintenance.*`).
4. **Employee resolution.** The employee always comes from the session:
   `env.user.employee_ids` (active, in the user's companies, with `hpe_portal_enabled`). Never from
   a URL, form field or JSON payload. One user may have several employees in different companies:
   releases 1.0 to 3.0 use the employee of the current company; a company selector is a gap (see gaps).
5. **Every id in a URL or form** is looked up together with its owner. Not owned = HTTP 404
   (never 403, never a different message).
6. **Routes.** `auth='user'` always (never `public` or `none`). State changes are `POST` with CSRF.
   Only explicit, allow-listed fields are read from requests; never `**kw` into `create`/`write`.
7. **`sudo()` policy.** Only after employee resolution and ownership check, only inside the narrow
   method, never returned to templates as a sudo recordset without reducing it to plain values.
   Every `sudo()` call has a one-line comment saying why.
8. **Validation.** Numbers must be finite and inside ranges; dates parsed server-side in the
   employee's timezone; uploads limited by size (default 10 MB) and MIME allow-list (PDF, JPEG,
   PNG, WEBP; HEIC optional), stored as `ir.attachment` linked server-side.
9. **Chatter.** Employees see only messages of type `comment` with subtype `mail.mt_comment` that
   are not internal, and attachments attached to those messages. Never internal notes, tracking
   values or other attachments of the record.
10. **Reports and downloads.** Any PDF or download checks ownership and state in the model or
    report code itself (`_get_report_values`), not only in the controller, because generic
    `/report/...` routes exist.
11. **Wage.** Hidden by default. A company setting `hpe_show_wage` (default off) allows showing it on
    the contract page. Never on the dashboard.
12. **Errors.** User-facing messages are fixed, translated strings. Never `str(exception)` in a
    response or URL.
13. **Security tests** in every spec: employee A cannot read or act on employee B's data; a portal
    user without `group_hpe_employee` gets nothing; anonymous users are redirected to login;
    JSON-RPC (`/web/dataset/call_kw`) cannot bypass the portal.

## 7. Frontend

- Server-rendered QWeb portal pages that extend `portal.portal_layout`, plus an entry on the
  `/my` home (`portal.portal_my_home`). Bootstrap 5 classes (shipped with Odoo 19).
- JavaScript only through the Odoo 19 **Interaction** API (`@web/public/interaction`, registry
  `public.interactions`; the `portal` addon itself uses it, for example
  `portal/static/src/interactions/portal_home_counters.js`). No `publicWidget`, no OWL app, no
  external JS libraries.
- Mobile-first: the dashboard is a grid of service tiles with summary cards on top (see
  `docs/architecture.md`). A bottom navigation bar is a later idea.
- Arabic RTL comes from Odoo's language direction; templates must not hard-code `left`/`right`
  (use Bootstrap logical classes `ms-*`, `me-*`, `text-start`, `text-end`).

## 8. Geofenced attendance (release 1.0)

- Extend the existing `hr.work.location` with `hpe_geofence_enabled`, `hpe_latitude`,
  `hpe_longitude`, `hpe_radius_m` (default 150), `hpe_max_accuracy_m` (default 50). No new location
  model.
- Allowed locations of an employee: the employee's current work location plus
  `hr.employee.hpe_extra_work_location_ids`. A location with the geofence disabled (for example
  `location_type == 'home'`) accepts any position.
- The browser sends latitude, longitude, accuracy and the position timestamp. The **server**
  validates ranges, accuracy (≤ location maximum), freshness (position not older than 120 s),
  computes the Haversine distance to every allowed location, picks the nearest, and accepts a
  check-in only if `distance <= radius`. A check-out from outside is accepted and marked
  "Off-site check-out". Rejections return a clear reason (outside, low accuracy, stale, no location
  configured).
- Accepted events create or close a native `hr.attendance` and fill its native fields
  (`in_latitude`, `in_longitude`, `in_ip_address`, `in_browser`, `in_mode`, and the `out_*`
  equivalents; check the allowed `in_mode` values in the source). Extra fields:
  `hpe_in_work_location_id`, `hpe_in_distance_m`, `hpe_out_work_location_id`,
  `hpe_out_distance_m`.
- Concurrency: lock the employee row (`SELECT ... FOR UPDATE`) before reading the open attendance,
  so double taps cannot create two open attendances.
- Browser geolocation needs HTTPS or `localhost`. Manual testing uses Chrome DevTools location
  override. GPS can be faked: documentation must say so and never claim otherwise.

## 9. Request catalog (release 3.0)

- `hr.portal.request.type`: name, description, icon/image, active, company, sequence, category,
  eligibility (all employees, departments, job positions), and a **fixed field set**, each field
  set to `required`, `optional` or `hidden`: date range, single date, amount + currency, quantity,
  item reference (product or equipment), location, description, attachment. No form builder.
- Approval steps (ordered lines): approver kind = direct manager (`employee.parent_id.user_id`),
  department manager, HR officers group, a specific user, or a specific group; minimum one step,
  configurable "skip if approver is the requester".
- Optional fulfilment step: a team (group or users) that executes and closes the request.
- `hr.portal.request` states: `draft` → `submitted` → `in_approval` → `approved` →
  `in_fulfilment` → `done`, plus `refused`, `returned` (back to employee for correction) and
  `cancelled`. Every transition is logged in chatter and creates/closes a `mail.activity` for the
  next actor.
- Request types with effects (release 3.0 bridge addons): attendance correction (applies the approved
  times to `hr.attendance` and keeps the original values), overtime, borrow item (links to
  `maintenance.equipment`).

## 10. Testing and quality

- Odoo tests (`TransactionCase`, `HttpCase`), tagged `post_install`, `-at_install`. Every spec has
  model tests, controller tests and security tests. Coverage target ≥ 90 % per addon.
- `make test`, `make lint` (pre-commit), CI must be green before merge.
- A task is done only when its tests pass on a local Odoo 19 database. Never claim tests passed
  without running them.

## 11. How the specs are written and used

- Each spec folder `specs/NNN-name/` follows Spec Kit: `spec.md` (what and why, user stories,
  acceptance scenarios, requirements, success criteria), `plan.md` (technical approach),
  `research.md` (verified Odoo 19 facts with file paths), `data-model.md`, `contracts/` (routes and
  public methods), `quickstart.md` (manual test script), `tasks.md` (small tasks).
- Tasks are small: one model, one method, one route, one template or one test group each, with exact
  file paths and names, and the test that proves it. Tasks that touch security, `sudo()`,
  concurrency or record rules are marked **[STRONG]**: they need a careful second review.
- Anything not decided goes into `docs/gaps/` with an id, never left as silent guesswork.

## 12. Shared extension points (contract between releases)

These signatures are fixed so that the specs of different releases fit together. A spec may add
optional keyword arguments or extra dict keys, never change or remove these.

| Extension point | Defined in | Signature and contract |
|---|---|---|
| Employee resolution | 002 | `hr.employee._hpe_get_portal_employee()` (model method, `@api.model`): returns the single `hr.employee` record linked to `self.env.user` in `self.env.company` that is active and has `hpe_portal_enabled = True`, or an empty recordset. Never raises. |
| Portal controller base | 002 | `odoo.addons.hr_portal_eg.controllers.portal.HrPortal(CustomerPortal)`. Helpers: `_hpe_employee_or_redirect()` (returns employee, or a redirect to `/my` with a fixed message when none), `_hpe_render(template, values, page_key)` (adds layout values: employee, nav items, active page, breadcrumbs). Source addons subclass `HrPortal` for their routes. |
| Navigation and service tiles | 002 / 006 | `hr.employee._hpe_service_tiles()` returns a list of dicts `{key, sequence, title, url, icon, badge}`; each addon overrides, calls `super()`, appends its tiles. `icon` is a Font Awesome 4 class shipped with Odoo (`fa-...`). |
| Dashboard cards | 006 | `hr.employee._hpe_dashboard_cards()` returns a list of dicts `{key, sequence, title, value, subtitle, url, tone}`; `tone` in `neutral`, `success`, `warning`, `danger`. Same `super()` pattern. Never includes wage or other confidential values. |
| My Requests rows | 007 | `hr.employee._hpe_collect_requests()` returns a list of dicts `{source_key, source_label, res_model, res_id, name, date, portal_status, state_label, url}`; `portal_status` in `draft`, `pending`, `returned`, `approved`, `refused`, `done`, `cancelled`; `date` is a `datetime` (UTC). Each source addon extends with `super()`. The core page sorts, filters and paginates the merged list. |
| Employee-visible chatter | 008 | Abstract model `hr.portal.chatter.mixin`, added to native models by source addons (`_inherit = ['hr.leave', 'hr.portal.chatter.mixin']`). Methods: `_hpe_portal_messages()` returns safe dicts `{id, author_name, date, body_html, attachments: [{id, name, mimetype, url}]}` (only rule 9 of §6), `_hpe_portal_post(body, uploaded_files)` posts as the employee's partner with subtype `mail.mt_comment`. Routes `/my/ess/messages/<string:source_key>/<int:res_id>` (GET list fragment, POST new message) with an allow-list `hr.employee._hpe_chatter_sources()` returning `{source_key: model_name}`, extended by addons. |
| Validation helpers | 002 | Module `odoo.addons.hr_portal_eg.tools.validation`: `parse_float(value, minimum, maximum)`, `parse_int(...)`, `parse_date(value)`, `parse_datetime_local(value, tz_name)`, `validate_upload(file_storage, max_bytes, allowed_mimetypes)` returning `(filename, mimetype, raw_bytes)` or raising `UserError` with a fixed message. |
| Company settings | each spec | Fields on `res.company` prefixed `hpe_`, exposed through `res.config.settings` related fields in one "Employee Portal" settings block owned by `hr_portal_eg`. |

## 13. Demo personas (used by every quickstart and test)

Demo data is loaded only with demo data enabled. Passwords are `demo` in the demo database only.

| Login | Name | Type | Role |
|---|---|---|---|
| `mona` | Mona Adel | Portal | Employee, Cairo HQ, manager Karim, department Sales |
| `youssef` | Youssef Hassan | Portal | Employee, Alexandria branch, manager Karim, department Sales |
| `mostafa` | Mostafa Abdalla | Portal | Employee, Cairo HQ, manager Karim, department Sales |
| `karim` | Karim Fathy | Internal | Sales department manager, direct manager of Mona, Youssef and Mostafa |
| `hala` | Hala Samir | Internal | HR officer (`group_hpe_officer`) |
| `omar` | Omar Nabil | Portal | Employee without portal access; IT fulfilment team in release 3.0 |
| `ahmed` | Ahmed Saleh | Portal | Employee of the second company (multi-company tests) |
| `sara.customer` | Sara Customer | Portal | A customer, **not** an employee (negative security tests) |

Companies: "Nile Heights Developments" (Cairo, EGP) and "Nile Heights KSA" (Riyadh, SAR).
Work locations (`hr.work.location`, geofence enabled unless noted):
Cairo HQ `30.0712, 31.0175` radius 150 m; Alexandria Branch `31.2001, 29.9187` radius 200 m;
Riyadh Office `24.7136, 46.6753` radius 150 m; Minya `28.1099, 30.7503` radius 5000 m; Home (`location_type = 'home'`, geofence disabled).
