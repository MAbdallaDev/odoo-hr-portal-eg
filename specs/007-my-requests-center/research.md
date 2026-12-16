# Research: My Requests center

All facts checked in Odoo 19.0 Community, commit `64caf95d` (2026-12-02), clone at
`~/odoo_projects/odoo-real-estate-eg/odoo-src/odoo` (the brief cites `64caf95d`, which is the
real-estate repository commit; see gap G-GEN-011). Paths are relative to `odoo-src/odoo/addons/`,
or to `odoo-src/odoo/` when they start with `odoo/`. Facts already listed in
`docs/odoo19-reference.md` are repeated here only when this spec relies on them directly.

## Decisions

### D1. Where filtering, sorting and pagination happen

- **Decision**: sources return at most `limit_per_source` (500) rows each, newest first, honouring
  only the date bounds; the core merges, validates, filters (status, source, search), sorts and
  paginates in Python.
- **Rationale**: keeps the §12 contract simple (a list of dicts) and identical for every source;
  one indexed query per source; an employee rarely has more than a few hundred requests.
- **Alternatives considered**: (a) a SQL `UNION` view over all sources: couples the core to every
  source table, breaks the "missing addon never breaks another" rule; (b) passing status and search
  down to each source: every source would re-implement the mapping in reverse, more code, more
  bugs; (c) no cap: unbounded memory for very old employees. Cap recorded as gap G-L2-006.

### D2. Request date

- **Decision**: the row `date` is the record's `create_date` (UTC). The period of a time-off
  request is shown in `summary`.
- **Rationale**: "when did I ask" is the same notion for every source (time off, expense,
  maintenance, catalog); sorting by it is meaningful across sources.
- **Alternatives considered**: leave start date (meaningless for expenses and maintenance); the
  expense date (the date of the spending, not of the request).

### D3. Date range semantics

- **Decision**: the employee enters local calendar days; the controller converts them with the
  employee timezone (`hr.employee._get_tz()`) to `[start_utc, end_utc)`; sources filter
  `create_date >= start_utc` and `create_date < end_utc`.
- **Rationale**: brief §6.8 (dates parsed server-side in the employee's timezone); an exclusive end
  avoids `23:59:59.999` tricks.

### D4. Row validation

- **Decision**: the core drops invalid rows (missing key, unknown status, `date` not a `datetime`,
  `url` not starting with `/my/ess/`) and logs a warning.
- **Rationale**: a buggy or future source must not crash the page or inject an external link.

### D5. Time-off row name

- **Decision**: name = `holiday_status_id.name` (translated type name).
- **Rationale**: `hr.leave.name` is computed and shows `*****` to non-officers who are not the
  owner, and the stored `private_name` is restricted to
  `hr_holidays.group_hr_holidays_responsible`; the type name is not private and is what employees
  recognise. The description is shown on the request page (005/008).

### D6. Time-off status mapping

| `hr.leave.state` | Native label | `portal_status` | `state_label` shown to the employee |
|---|---|---|---|
| `confirm` | To Approve | `pending` | Waiting for approval |
| `validate1` | Second Approval | `pending` | Waiting for second approval |
| `validate` | Approved | `approved` | Approved |
| `refuse` | Refused | `refused` | Refused |
| `cancel` | Cancelled | `cancelled` | Cancelled |

- **Rationale**: there is no `draft` state in Odoo 19 (new leaves start in `confirm`); both
  approval steps are "waiting" from the employee's point of view; a validated leave whose period
  has passed stays `approved` (no extra "done" logic, avoids timezone edge cases).
- **Alternatives considered**: `validate` with `date_to` in the past mapped to `done`: rejected,
  adds a time-dependent status that would change without any record change.

### D7. Badge colours

- **Decision**: Bootstrap 5.3 classes `text-bg-secondary` (draft), `text-bg-warning` (pending),
  `text-bg-info` (returned), `text-bg-success` (approved), `text-bg-danger` (refused),
  `text-bg-primary` (done), `text-bg-light border` (cancelled).
- **Rationale**: classes shipped with Odoo 19 (used by core views, see facts); no custom SCSS.

### D8. No new extension point for the list of sources

- **Decision**: source filter options come from the returned rows.
- **Alternatives considered**: a new `hr.employee._hpe_request_sources()` method: would be one more
  cross-level contract not listed in brief §12.

### D9. Shared test fixtures

- **Decision**: level 2 tests use one fixture mixin `HpeL2Fixtures` in
  `addons/hr_portal_eg/tests/common_l2.py`, creating their own companies, users and employees with
  test logins prefixed `hpe_` (never demo data, never admin). Gap G-L2-013 records the option to
  reuse a level 1 fixture class if 002 provides one.

## Verified Odoo 19 facts

| Fact | Source |
|---|---|
| `hr.leave` `_name`, `_inherit = ['mail.thread.main.attachment', 'mail.activity.mixin']`, `_mail_post_access = 'read'` | `hr_holidays/models/hr_leave.py:69`, `72`, `73` |
| `hr.leave.state` selection `confirm`, `refuse`, `validate1`, `validate`, `cancel`, default `confirm` | `hr_holidays/models/hr_leave.py:129-135` |
| `hr.leave.name` computed (`_compute_description`: shows `*****` unless officer, owner or leave manager); `private_name` restricted to `hr_holidays.group_hr_holidays_responsible` | `hr_holidays/models/hr_leave.py:127-128`, `355-365` |
| `hr.leave.user_id` related `employee_id.user_id`, stored, indexed | `hr_holidays/models/hr_leave.py:136` |
| `hr.leave.holiday_status_id` (`hr.leave.type`, required, stored) | `hr_holidays/models/hr_leave.py:138-141` |
| `hr.leave.employee_id` (required, `index=True`, `ondelete="restrict"`) | `hr_holidays/models/hr_leave.py:153-155` |
| `hr.leave.date_from` (stored, indexed), `date_to` | `hr_holidays/models/hr_leave.py:172-175` |
| `hr.leave.duration_display` (Char, computed, stored) | `hr_holidays/models/hr_leave.py:183` |
| `hr.leave.request_date_from`, `request_date_to` (Date) | `hr_holidays/models/hr_leave.py:212-213` |
| `hr.leave.write()` calls `_check_approval_update(state)` when `state` is written | `hr_holidays/models/hr_leave.py:967-991` |
| `_check_approval_update()` returns `True` when `env.is_superuser()` (so tests may set any state with `sudo().write`) | `hr_holidays/models/hr_leave.py:1467-1470` |
| `hr.leave.type.name` (`translate=True`), `requires_allocation` (Boolean), `leave_validation_type` (`no_validation`, `hr`, `manager`, `both`) | `hr_holidays/models/hr_leave_type.py:44`, `92`, `87-91` |
| `hr.leave.create()` subscribes the employee's user partner (`add_follower`) and, for `manager` validation, the leave manager | `hr_holidays/models/hr_leave.py:906-909`, `941-961` |
| `hr.employee.leave_manager_id` | `hr_holidays/models/hr_employee.py:19` |
| `hr.employee._get_tz()` returns the calendar tz, the employee tz, the company calendar tz or `'UTC'` | `hr/models/hr_employee.py:1580-1585` |
| `hr.employee.user_id`, `company_id`, `active` | `hr/models/hr_employee.py:88-96`, `118`, `119` |
| `BaseModel.search_fetch(domain, field_names, offset=0, limit=None, order=None)` (one query that also fills the cache) | `odoo/odoo/orm/models.py:1396` |
| `Cursor.sql_log_count` is incremented on every query (used to compare query counts in tests) | `odoo/odoo/sql_db.py:347`, `450-451` |
| `TransactionCase.assertQueryCount(default=0, flush=True, **counters)` | `odoo/odoo/tests/common.py:604` |
| `pager(url, total, page=1, step=30, scope=5, url_args=None)` returns `page_count`, `offset`, `page`, `page_first`, `page_previous`, `page_next`, `page_last`, `pages`; clamps `page` into `[1, page_count]` | `portal/controllers/portal.py:22-90` |
| Page URL scheme of `pager`: `<url>/page/<n>` plus `?<url_args>` | `portal/controllers/portal.py:48-52` |
| Template `portal.pager` (renders the dict returned by `pager`) | `portal/views/portal_templates.xml:621` |
| Template `portal.portal_layout`; `portal.portal_searchbar` supports only one filter dropdown (`filterby`), so this page uses its own `GET` form | `portal/views/portal_templates.xml:144`, `311-360` |
| `/my` route options `type='http', auth="user", website=True` (convention reused for `/my/ess/requests`) | `portal/controllers/portal.py:184` |
| Bootstrap 5.3 `text-bg-*` utility classes are used by Odoo 19 core views | `hr_holidays/views/hr_leave_allocation_views.xml:413-414` |
| Font Awesome 4 classes `fa-inbox`, `fa-list-alt` are shipped | `web/static/src/libs/fontawesome/css/font-awesome.css:224`, `237` |
| `/web/dataset/call_kw` (`type='jsonrpc'`, `auth='user'`) is the generic RPC entry used in the security test | `web/controllers/dataset.py:28-29` |
| `HttpCase.make_jsonrpc_request()` raises `JsonRpcException` when the response holds an error | `odoo/odoo/tests/common.py:2643-2662`, `2224` |
| `hr_holidays` ACL gives `hr.leave` to `base.group_user` only (portal users have no access) | `hr_holidays/security/ir.model.access.csv:4` |

## Level 1 names relied upon (brief §4-§6, §12; not yet implemented)

| Name | Defined by |
|---|---|
| `hr.employee._hpe_get_portal_employee()` | 002 |
| `hr.employee.hpe_portal_enabled` | 002 |
| `hr_portal_eg.group_hpe_employee`, `group_hpe_officer`, `group_hpe_manager` | 002 |
| `odoo.addons.hr_portal_eg.controllers.portal.HrPortal`, `_hpe_employee_or_redirect()`, `_hpe_render(template, values, page_key)` | 002 |
| `hr.employee._hpe_service_tiles()` returning `{key, sequence, title, url, icon, badge}` | 002 / 006 |
| `hr.employee._hpe_dashboard_cards()` returning `{key, sequence, title, value, subtitle, url, tone}` | 006 |
| `odoo.addons.hr_portal_eg.tools.validation.parse_date(value)` | 002 |
