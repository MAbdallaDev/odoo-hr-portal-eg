# Implementation Plan: My Requests center

**Branch**: `007-my-requests-center` | **Date**: 2026-12-08 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/007-my-requests-center/spec.md`

## Summary

Add a read-only page `/my/ess/requests` that merges the requests of the logged-in employee from
every installed source into one list with filters, search, sorting, pagination, empty states and a
mobile card layout. The core addon `hr_portal_eg` owns the framework: the extension point
`hr.employee._hpe_collect_requests()` (brief §12), row validation, filtering, sorting, the page,
the status badge template, the "My Requests" service tile and the "Pending requests" dashboard
card. The addon `hr_portal_eg_leave` contributes the time-off source, mapping all five Odoo 19
`hr.leave` states. Each source reads at most 500 rows with one bounded query; the core filters,
sorts and paginates the merged list in Python.

## Technical Context

**Language/Version**: Python 3.12, Odoo 19.0 Community (commit `64caf95d`, see
`docs/odoo19-reference.md`), QWeb, Bootstrap 5.3 classes shipped with Odoo.

**Primary Dependencies**: `hr_portal_eg` (release 1.0: `hr`, `portal`, `mail`), `hr_portal_eg_leave`
(release 1.0: `hr_holidays`). No new Python or JS dependency. No JavaScript in this spec.

**Storage**: PostgreSQL 16. No new table, no new field.

**Testing**: Odoo `TransactionCase` and `HttpCase`, tagged `post_install`, `-at_install`;
`make test ADDON=<addon> TEST_TAGS=/<addon>:<Class>`; coverage with `make coverage`.

**Target Platform**: Odoo 19 server in WSL2 Ubuntu 24.04 (port 8020); browsers: current Chrome,
Firefox, Safari mobile.

**Project Type**: Odoo addons (server-rendered portal pages).

**Performance Goals**: first page in under 2 s for 500 requests per source (SC-003); query count
independent of the number of requests (SC-004).

**Constraints**: read-only page; `auth='user'`; no ACL for `group_hpe_employee`; sources read with
`sudo()` inside narrow model methods after employee resolution; rows are plain dicts.

**Scale/Scope**: one employee sees at most 500 rows per source; 20 rows per page; 2 sources in
this release (time off here, expenses in 009, maintenance in 010).

## Constitution Check

*GATE: passed before research and re-checked after design.*

| Gate | How this plan satisfies it |
|---|---|
| I. Odoo 19 Community only | Depends only on release 1.0 addons and Community modules; sources plug in through `super()` on `_hpe_collect_requests()`, no "module installed" checks. |
| II. Security first | See S-01..S-13 below. |
| III. Native records are the source of truth | Rows are read from `hr.leave` (and later `hr.expense`, `maintenance.request`); no copy of states, no new model. The shared status is computed on the fly. |
| IV. Verified facts | Every native name is in `research.md` with `path:line` or in `docs/odoo19-reference.md`. |
| V. Small tested tasks | 24 tasks, each with a named test; tests written before code. |
| VI. Mobile-first, RTL-safe, Interaction API | Table on `md+`, stacked cards below `md`; logical classes only (`ms-*`, `me-*`, `text-start`, `text-end`); no JS needed. |
| VII. Privacy | Only the employee's own rows; time-off rows show the type name, never the private description; no colleague data. |
| VIII. Docs and gaps | Undecided points are gaps G-L2-006, 013, 016, 024. |
| S-01 Groups | No group change. |
| S-02 No portal-wide access | No ACL, no rule added. Test: `sara.customer` (portal, no employee group) is redirected, sees no row. |
| S-03 Prefer no ACL | The page reads through `hr.employee._hpe_collect_requests()`; each source uses `sudo()` on its native model with the domain `employee_id = self.id`. |
| S-04 Employee from session | The controller uses `HrPortal._hpe_employee_or_redirect()`; no employee id is read from the request. |
| S-05 Ownership or 404 | The page takes no record id; each row link leads to a page that does its own ownership check (005, 008, 009, 010). |
| S-06 Routes | One `GET` route, `type='http'`, `auth='user'`, explicit parameters only; no state change. |
| S-07 sudo policy | `sudo()` only in `hr.employee._hpe_time_off_request_rows()` with a one-line comment; it returns plain dicts. |
| S-08 Validation | `status`, `source`, `sortby` checked against allow-lists; dates parsed with `parse_date()` and converted with the employee timezone; `search` cut to 100 characters; `page` is an `int` route converter. |
| S-09 Chatter | Not touched. |
| S-10 Reports | No report or download. |
| S-11 Wage | No wage data. |
| S-12 Errors | Fixed translated messages only ("The date filter was ignored because it is not valid."). |
| S-13 Security tests | `TestHpeRequestsPage` and `TestTimeOffRequestsPage`: other employee's rows absent; `sara.customer` redirected; anonymous redirected to `/web/login`; `call_kw` on `hr.leave` as the employee raises an access error. |

Complexity Tracking: no violation.

## Project Structure

### Documentation (this feature)

```text
specs/007-my-requests-center/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── routes.md
│   └── methods.md
├── checklists/
│   └── requirements.md
└── tasks.md
```

### Source Code (repository root)

```text
addons/hr_portal_eg/
├── __manifest__.py                              # CHANGE: add views/portal_requests_templates.xml to data
├── models/
│   └── hr_employee.py                           # CHANGE: constants + My Requests framework methods,
│                                                #   tile and card contributions
├── controllers/
│   ├── __init__.py                              # CHANGE: import requests
│   └── requests.py                              # NEW: class HrPortalRequests(HrPortal), route /my/ess/requests
├── views/
│   └── portal_requests_templates.xml            # NEW: portal_hpe_requests, _filters, _table, _cards,
│                                                #   portal_hpe_status_badge
└── tests/
    ├── __init__.py                              # CHANGE: import the new test modules
    ├── common_l2.py                             # NEW: HpeL2Fixtures (shared by all release 1.1 tests)
    ├── test_requests_filter.py                  # NEW: TestHpeRequestsFilter (TransactionCase)
    ├── test_requests_dashboard.py               # NEW: TestHpeRequestsDashboard (TransactionCase)
    └── test_requests_page.py                    # NEW: TestHpeRequestsPage (HttpCase)

addons/hr_portal_eg_leave/
├── models/
│   ├── __init__.py                              # CHANGE if needed: import hr_leave, hr_employee
│   ├── hr_leave.py                              # NEW or CHANGE: HPE_LEAVE_STATUS_MAP, _hpe_time_off_state_labels(),
│   │                                            #   _hpe_request_row()
│   └── hr_employee.py                           # CHANGE (created by 005): _hpe_collect_requests() override,
│                                                #   _hpe_time_off_request_rows()
└── tests/
    ├── __init__.py                              # CHANGE
    ├── test_time_off_requests_source.py         # NEW: TestTimeOffRequestsSource (TransactionCase)
    └── test_time_off_requests_page.py           # NEW: TestTimeOffRequestsPage (HttpCase)
```

**Structure Decision**: framework in the core addon, one source per source addon, as fixed by
brief §4 and §12. The files `models/hr_employee.py` of both addons already exist from release 1.0
(002 and 005); this spec appends methods to them, keeping "one model per file".

## Design decisions

1. **Extension point.** `hr.employee._hpe_collect_requests(self, date_from=None, date_to=None,
   limit_per_source=HPE_REQUESTS_SOURCE_LIMIT)` is a record method (`self` is the employee,
   `ensure_one()`); the core returns `[]`; each source calls `super()`, then appends its rows.
   The optional keyword arguments are allowed by brief §12 ("a spec may add optional keyword
   arguments").
2. **Date semantics.** `date_from` and `date_to` are naive UTC `datetime`s, `date_from <= row date
   < date_to` (end exclusive). The controller converts the employee's local calendar days to these
   bounds with `hr.employee._hpe_requests_utc_bounds()`, using `employee._get_tz()`.
3. **Merge then filter.** Sources honour only the date bounds and the limit (cheap, index-friendly
   on `create_date`); status, source, search, sort and pagination run in Python on at most
   `500 x sources` rows (gap G-L2-006). This keeps the source contract small and identical for
   release 1.2.
4. **Row validation in the core.** `_hpe_validate_request_row()` drops rows with missing keys, an
   unknown `portal_status`, a non-`datetime` date or a `url` that does not start with `/my/ess/`,
   and logs one warning per dropped row. A broken source can never inject links or crash the page.
5. **Status labels and badge colours** are owned by the core (`_hpe_request_status_labels()`,
   `HPE_REQUEST_STATUS_BADGE`), so every source and every later page shows the same words and
   colours. The badge is a reusable template `hr_portal_eg.portal_hpe_status_badge`.
6. **Source filter options** are derived from the rows actually returned (distinct
   `source_key`/`source_label`, ordered by label). No extra extension point is added; the filter
   is hidden when fewer than two sources have rows.
7. **Time-off row content**: name = leave type name (translated), summary = local request dates and
   `duration_display`, date = `create_date`. The private description (`private_name`) is never read
   (privacy, brief §6 and constitution VII).
8. **Dashboard card and tile** are added in the core because the count is source-independent:
   `_hpe_pending_request_count()` counts rows with `portal_status == 'pending'`.
9. **No JavaScript**: the filter form is a plain `GET` form; the page works without JS.

## Risks

| Risk | Mitigation |
|---|---|
| Release 1.0 helper names differ slightly from brief §12 | Only the §12 names are used; if 002 differs, fix 002 or record a gap, never invent aliases. |
| Time-off detail page `/my/ess/time-off/<id>` not yet built when 007 is implemented | Spec 005 defines it (005 spec, user story 1, scenario 5); tests of 007 check the link `href` only, never follow it. |
| Large histories (over 500 per source) | Documented cap (G-L2-006); the date filter reaches older requests. |
| Translation of the type name | `hr.leave.type.name` is `translate=True`; reading it in the request environment gives the employee's language. |
| Badge or card value types expected by 002/006 templates | Pass a string for `value` and `None`/int for `badge` (gap G-L2-024). |

## Dependencies on other specs

| Spec | What this plan needs from it |
|---|---|
| 001 | Repository, `make test ADDON=... TEST_TAGS=...`, `make coverage`, manifests of `hr_portal_eg` and `hr_portal_eg_leave`, `tests/__init__.py` packages. |
| 002 | `hr.employee._hpe_get_portal_employee()`, `hpe_portal_enabled`, group `hr_portal_eg.group_hpe_employee`, `HrPortal`, `_hpe_employee_or_redirect()`, `_hpe_render(template, values, page_key)`, `_hpe_service_tiles()`, `odoo.addons.hr_portal_eg.tools.validation.parse_date`. |
| 005 | Addon `hr_portal_eg_leave`, its `models/hr_employee.py`, the time-off pages `/my/ess/time-off` and `/my/ess/time-off/<int:leave_id>` (defined in the 005 spec). |
| 006 | `hr.employee._hpe_dashboard_cards()` and the dashboard template that renders the cards. |
| 008 | Adds the conversation section to the time-off detail page (G-L2-001); nothing needed by 007. |
| 009, 010 | Add the expense and maintenance sources to `_hpe_collect_requests()` (mapping tables already fixed in `data-model.md` of this spec). |
| 011 | Arabic translations, demo data, release. |
