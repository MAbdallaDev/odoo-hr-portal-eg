# Implementation Plan: Time off

**Branch**: `005-time-off` | **Date**: 2026-12-09 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `specs/005-time-off/spec.md`

## Summary

Add the addon code of `hr_portal_eg_leave`: one checkbox on the native time off type, one company setting (annual leave
type), and the portal pages `/my/ess/time-off` (balances and list), `/my/ess/time-off/new` (form with a server-side
duration preview), `/my/ess/time-off/<id>` (detail with withdraw and cancel). There is **no new model, no ACL and no
record rule**: the controller resolves the session employee, then calls narrow `hr.employee._hpe_leave_*` methods that
use `sudo()` for the minimum operation and pin every domain to the employee. Submission calls the native
`hr.leave.create()` so Odoo keeps its computations, constraints, approval activity and notifications; approval stays in
the backend Time Off app. The duration preview is computed by a transient (`new()`) `hr.leave`, so it equals the stored
duration. Spec 006 consumes the data methods of this spec for the dashboard cards.

## Technical Context

**Language/Version**: Python 3.12, Odoo 19.0 Community, QWeb, SCSS, one Interaction (JavaScript ES module)
**Primary Dependencies**: `hr_portal_eg` (002: `HrPortal`, layout, notices, validation helpers, settings app, test base),
native `hr_holidays`
**Storage**: PostgreSQL 16; five fields on native models, no new table
**Testing**: `TransactionCase`, `HttpCase`, tags `post_install`, `-at_install`, `hpe_security`
**Target Platform**: Odoo portal, mobile-first (360 px), English and Arabic
**Project Type**: Odoo addon (backend views + portal controller)
**Performance Goals**: list page of 20 requests in under 1 s; query count independent of the number of rows (SC-006)
**Constraints**: no ACL for `group_hpe_employee` or `base.group_portal`; every id looked up with its owner; native error
texts never shown; no external JS library; logical Bootstrap classes only
**Scale/Scope**: ~5 Python model files, 1 controller, 1 Interaction, 4 QWeb templates, 2 backend view files, ~14 test files

## Constitution Check

Against brief §6, §7 and §10 (no separate constitution text is needed beyond them).

| Rule | How this plan satisfies it |
|---|---|
| §6.1 groups | the addon adds no group; it uses `group_hpe_employee` from 002 only through `_hpe_get_portal_employee()` |
| §6.2 no access for `base.group_portal` | no `ir.model.access.csv` file at all; test `test_no_acl_rows_in_addon` (T026) |
| §6.3 prefer no ACL, narrow sudo methods | all employee reads and writes of `hr.leave`, `hr.leave.type`, `hr.leave.allocation` are in `_hpe_*` methods of `hr.employee` (sudo inventory below) |
| §6.4 employee from session | `_hpe_employee_or_redirect()` first line of every route; no employee id in any parameter |
| §6.5 ids with owner | `_hpe_find_own_leave(leave_id)` is the single choke point; missing and foreign both answer 404 |
| §6.6 routes | `auth="user"`, state changes `POST` with CSRF, allow-listed parameters only |
| §6.7 sudo policy | only inside the methods of the inventory, after resolution, each with a `# sudo:` comment, results reduced to plain values |
| §6.8 validation | `parse_int`, `parse_float`, `parse_date`, `validate_upload` from 002; dates and hours checked server-side |
| §6.9 chatter | not exposed (spec 008); the cancellation reason is posted by native code as an internal note |
| §6.10 reports and downloads | no report; the own document of an own request, by `_hpe_leave_document` (spec 019, decision 20) |
| §6.12 fixed messages | every message is a literal translated string of `contracts/routes.md` §3; native errors are logged, never shown |
| §6.13 security tests | `test_time_off_security.py`: other employee, other company, customer, anonymous, CSRF, extra parameters, `call_kw` |
| §7 frontend | QWeb extending `hr_portal_eg.portal_hpe_layout`, Interaction API only, logical classes |
| §10 tests | model, controller and security tests; coverage >= 90 %, clean log |

Gate result: pass; deviations: none. One conscious departure from the architecture example (§4.4): the dashboard card code
is owned by spec 006 (gap G-L1-101).

## Project Structure

### Documentation

```text
specs/005-time-off/
├── spec.md  plan.md  research.md  data-model.md  quickstart.md  tasks.md
├── contracts/routes.md  contracts/methods.md
└── checklists/requirements.md
```

### Source code (every file this spec creates (C) or changes (M))

```text
addons/hr_portal_eg_leave/
├── __init__.py                                  (M) from . import controllers, models           [skeleton by 001]
├── __manifest__.py                              (M) data, demo, assets lists (below)
├── controllers/__init__.py                      (M) from . import portal
├── controllers/portal.py                        (C) HrPortalLeave(HrPortal): 9 routes
├── demo/hr_portal_eg_leave_demo.xml             (C) allocations, requests, Hala role, annual type, authorization type
├── models/__init__.py                           (M) imports below
├── models/hr_leave_type.py                      (C) hpe_portal_available
├── models/res_company.py                        (C) hpe_annual_leave_type_id, hpe_authorization_* + constraints
├── models/res_config_settings.py                (C) related fields
├── models/hr_leave.py                           (C) module constants, _hpe_time_off_state_labels, _hpe_portal_status
├── models/hr_employee.py                        (C) tiles hook and all _hpe_* methods of contracts/methods.md §1
├── models/native_guard.py                       (C) refuses native methods that answered a portal user (research.md)
├── static/src/interactions/time_off_preview.js  (C) HpeTimeOffPreview
├── static/src/scss/hpe_time_off.scss            (C)
├── views/hr_leave_type_views.xml                (C) checkbox on the type form
├── views/res_config_settings_views.xml          (C) block hpe_time_off_block
├── views/portal_templates.xml                   (C) portal_hpe_time_off, portal_hpe_time_off_new, portal_hpe_time_off_authorization, portal_hpe_time_off_detail
└── tests/
    ├── __init__.py                              (M)
    ├── common.py                                (C) HpeLeaveMixin + HpeLeaveCommon / HpeLeaveHttpCommon
    ├── test_leave_type_field.py  test_company_setting.py  test_offered_types.py  test_balances.py
    ├── test_find_own_leave.py  test_page_values.py  test_detail_values.py  test_form_values.py
    ├── test_leave_check.py  test_leave_create.py  test_preview.py  test_withdraw_cancel.py
    ├── test_annual_balance.py  test_tiles.py  test_authorization.py
    ├── test_time_off_controller.py  test_time_off_security.py  test_native_guard.py
    └── test_preview_script.py  test_query_count.py  test_time_off_design.py  test_time_off_demo.py
```

Files that are NOT created: `security/ir.model.access.csv`, `security/ir_rules.xml`, `data/*.xml`, any model file for a new
model, `i18n/*` (spec 006). `README.rst` exists since spec 001 and is filled in T033.

Manifest additions (order binding, extending the skeleton of spec 001):

```python
"data": [
    "views/hr_leave_type_views.xml",
    "views/res_config_settings_views.xml",
    "views/portal_templates.xml",
],
"demo": ["demo/hr_portal_eg_leave_demo.xml"],
"assets": {"web.assets_frontend": [
    "hr_portal_eg_leave/static/src/interactions/**/*",
    "hr_portal_eg_leave/static/src/scss/**/*",
]},
```

The manifest `depends` stays `["hr_portal_eg", "hr_holidays"]` (spec 001). The views files inherit
`hr_holidays.edit_holiday_status_form` and `hr_portal_eg.res_config_settings_view_form`, so `hr_portal_eg` must be loaded
first (it is a dependency).

## Design decisions (details in research.md)

1. Native `create()` under `sudo()`, pinned to the session employee (D1). 2. Full or half day is a choice for
half-day types; hours are only in the authorization form (D2, D13). 3. Preview through a transient `hr.leave` (D3). 4. Pre-checks mirror native constraints with
fixed messages (D4). 5. One choke point for ownership (D5). 6. Withdraw deletes `confirm`; cancel covers `validate1` and
`validate` (D6). 7. Offered types: explicit domain plus a Python filter (D7). 8. Balances by one `get_allocation_data` call
(D8). 9. Employee row lock before create (D9). 10. Supporting document always offered, required by the portal when the type needs it (D10). 11. Annual leave
type is a company setting (D11). 12. Fixed messages and notice codes (D12).

### Template `hr_portal_eg_leave.portal_hpe_time_off` (views/portal_templates.xml)

`<template id="portal_hpe_time_off" name="ESS: Time Off">` calling `hr_portal_eg.portal_hpe_layout`. Logical classes only,
prefix `o_hpe_`.

- `<section class="o_hpe_page o_hpe_time_off">`; header row with `h2` "Time Off" and the button
  `<a class="btn btn-primary" href="/my/ess/time-off/new">Request time off</a>`, then, `t-if="can_request_authorization"`,
  `<a class="btn btn-outline-primary" href="/my/ess/time-off/authorization">Request authorization</a>` (`.o_hpe_heading_actions`).
- balances block (`t-if="balances"`): one `<div class="col-6 col-md-4">` per balance with `name` and `remaining_text`
  (`o_hpe_card o_hpe_card_neutral`; the same classes as the dashboard cards of spec 006).
- request list: table `table table-sm d-none d-md-table` (columns Type, From, To, Duration, Status) and cards
  `d-md-none` (one `<a class="o_hpe_leave_card" t-att-href="row['url']">` per row). Status badge by `portal_status`:
  `pending` -> `text-bg-warning`, `approved` -> `text-bg-success`, `refused` -> `text-bg-danger`, `cancelled` ->
  `text-bg-secondary`; the text is the translated `status_label`.
- empty state (`t-if="not rows"`): `portal_hpe_empty_state` with title "No time off yet", text "You have no time off requests
  yet." and the "Request time off" button.
- pager: `<t t-call="portal.pager"/>` with `pager` from the controller.

### Template `portal_hpe_time_off_new`

Form `<form method="post" action="/my/ess/time-off/new" enctype="multipart/form-data" class="o_hpe_time_off_form">`,
hidden `csrf_token` (`t-att-value="request.csrf_token()"`), error alert `<div class="alert alert-danger" t-if="hpe_error"
role="alert" t-out="hpe_error"/>`. Fields (names as in `routes.md` §2.1):

- `<select name="holiday_status_id" required="required">` with one `<option>` per type carrying
  `t-att-data-unit="t['request_unit']"`, `t-att-data-support="'1' if t['support_document'] else '0'"`,
  `t-att-data-balance="t['remaining_text'] or ''"`; the label is the type name only.
- `<output class="o_hpe_balance">` "Available balance", filled by the Interaction ("Not needed" for a type without allocation; both
  texts come from the server as data attributes; the preview replaces it with the balance on the first day). Without JavaScript the block is hidden: the list page shows the balances.
- `.o_hpe_choice`: radios `leave_length` `full` (checked) and `half`, shown by the Interaction only when `data-unit == "half_day"`.
- `.o_hpe_full`: two `<input type="date">` (`request_date_from`, `request_date_to`; `min` not set: past dates are native behaviour,
  G-L1-064). `.o_hpe_half`: one date `half_day_date` and radios `half_day_period` `am`/`pm`, labels "Morning" and "Afternoon" with the
  hours of `half_day_hours` when known. No date has `required` in the HTML, because one block is always hidden; the server checks.
  The style sheet shows the block of the chosen `leave_length` (`:has()`), also without JavaScript; the server reads the same one.
- `<textarea name="name" maxlength="1000">`, `<input type="file" name="attachment" accept="application/pdf,image/jpeg,image/png,image/webp">`
  always visible, help "PDF, JPEG, PNG or WEBP, up to 10 MB." (the company's limit). When `data-support == "1"` the Interaction
  sets `required` and shows `.o_hpe_support` ("This type needs a document.").
- `<div class="o_hpe_duration" role="status" aria-live="polite"/>` filled by the Interaction.
- submit `<button type="submit" class="btn btn-primary">Send request</button>` and a link "Back" to `/my/ess/time-off`.
- re-fill after an error: `form.get('<name>')` as `value`/`selected`.

### Template `portal_hpe_time_off_authorization`

Form `<form method="post" action="/my/ess/time-off/authorization" class="o_hpe_time_off_form o_hpe_authorization_form">` with
`csrf_token`, a hidden `form` = `authorization` (read only by the preview route), the same error alert, `<input type="date" name="request_date_from" required>`, two
`<select required>` (`request_hour_from`, `request_hour_to`) from `hour_options`, help `length_text` ("From 1 hour to 3 hours."), the hint of `routes.md` §1.2b,
`<output>` "Available balance" only with `remaining_text`, `.o_hpe_duration`, `<textarea name="name" maxlength="1000">`, "Send request"
and "Back". The Interaction keeps only end times from start + `data-min-hours` to start + `data-max-hours`; without JavaScript
every time is listed and the server checks.

### Template `portal_hpe_time_off_detail`

Definition list: Type, From, To (for an authorization "Date" and "Time" instead), Period (only when `period_text`), Duration, Status (badge + native `state_label` in small
text), Description (only when not empty), Documents (names, `t-out`), Requested on. Buttons per `can_withdraw` and
`can_cancel` exactly as in `routes.md` §1.3: Withdraw: no inline JavaScript (`onsubmit`, `confirm()`) is allowed; the confirmation is a Bootstrap collapse: a
button "Withdraw" toggles a block with the text "Withdraw this request?" and a form `method="post"
action="/my/ess/time-off/<id>/withdraw"` whose submit button says "Yes, withdraw". Cancel:
a collapse with the optional `<textarea name="reason" maxlength="500">` and the submit button "Cancel request". Both forms
carry `csrf_token`.

### Interaction `static/src/interactions/time_off_preview.js` (behaviour)

```javascript
import { Interaction } from "@web/public/interaction";
import { registry } from "@web/core/registry";

export class HpeTimeOffPreview extends Interaction {
    static selector = ".o_hpe_time_off_form";
    dynamicContent = {
        "select, input[type=date], input[type=radio]": { "t-on-change": this.onChange },
    };
    // start(): apply the selected type (.o_hpe_choice, .o_hpe_full or .o_hpe_half, balance, document required)
    //   or, on the authorization form, the allowed end times; then refresh().
    // onChange(): the same at once, empty .o_hpe_duration, then refresh() after 300 ms.
    // refresh(): only when every shown field has a value: collect the preview fields into FormData with csrf_token,
    //   POST /my/ess/time-off/preview, write result.display or result.message into .o_hpe_duration and result.balance, when present, into the <output>
    //   (textContent, never innerHTML).
}
registry.category("public.interactions").add("hr_portal_eg_leave.time_off_preview", HpeTimeOffPreview);
```

Rules: `waitFor` around every `fetch`; on a network error the area stays empty (the server still checks at submit); an
expired session (Odoo redirects to the login page, or answers 400 for the token of an older session) shows the hidden text
`.o_hpe_msg[data-key="expired"]` of the form; an answer that belongs to an older choice is dropped; no `_t()`
(all texts come from the server), therefore no `ir.http` override is needed for this addon (spec 006 T011 confirms with
a grep); no `console.log`.

### XML of the backend views (anchors verified in research.md)

- `hr_leave_type_view_form_hpe`: inherits `hr_holidays.edit_holiday_status_form`; `<xpath expr="//group[@name='configuration']"
  position="after">` the group of `data-model.md` §1.1.
- `res_config_settings_view_form_hpe_leave`: inherits `hr_portal_eg.res_config_settings_view_form`; `<xpath
  expr="//app[@name='hr_portal_eg']" position="inside">` the block of `data-model.md` §1.3.

### SCSS (`hpe_time_off.scss`)

`.o_hpe_time_off .o_hpe_leave_card { display: block; }`, `.o_hpe_time_off_form .o_hpe_duration { min-height: 1.5rem; }`.
The classes `o_hpe_choice`, `o_hpe_half`, `o_hpe_balance`,
`o_hpe_heading_actions` follow `docs/design/portal-level-1.html`. No `left`/`right` (spec 006 T016 scans for them).

## sudo inventory (security-model §4.2)

| File | Method | Why sudo | Bound by |
|---|---|---|---|
| `models/hr_employee.py` | `_hpe_offered_leave_types` | portal employee has no ACL on `hr.leave.type` / allocations | domain on the employee's company; employee fixed in the context |
| `models/hr_employee.py` | `_hpe_authorization_type`, `_hpe_authorization_limits`, `_hpe_authorization_notice`, `_hpe_leave_open_from`, `_hpe_hours_left_today`, `_hpe_calendar_on`, `_hpe_authorization_days_ahead`, `_hpe_half_day_hours` | no ACL on company settings, types, `resource.calendar` | company and schedule of `self`; plain values leave the method |
| `models/hr_employee.py` | `_hpe_time_off_balances` | same | types of the previous method; employee is `self` |
| `models/hr_employee.py` | `_hpe_authorization_left` (spec 018) | no ACL on allocations and `hr.leave` | employee is `self`; the type of the settings or of an own request; one number and two texts leave the method |
| `models/hr_employee.py` | `_hpe_time_off_page_values` | no ACL on `hr.leave` | `employee_id = self.id` |
| `models/hr_employee.py` | `_hpe_find_own_leave` | no ACL on `hr.leave` | `employee_id = self.id` in the domain |
| `models/hr_employee.py` | `_hpe_leave_check` | transient `hr.leave` needs type, calendar, mandatory days | `employee_id` forced to `self.id` |
| `models/hr_employee.py` | `_hpe_leave_check_document` | no ACL on company settings | upload limit of the company of `self`; one number |
| `models/hr_employee.py` | `_hpe_leave_form_values` | same | upload limit of the company of `self`; one number |
| `models/hr_employee.py` | `_hpe_leave_detail_values` | no ACL on `resource.calendar` | timezone of `self` only |
| `models/hr_employee.py` | `_hpe_leave_create` | native create without ACL | `employee_id` forced, allow-listed vals, row lock |
| `models/hr_employee.py` | `_hpe_leave_attach` | no ACL on `hr.leave` for the file | the leave created in the same call |
| `models/hr_employee.py` | `_hpe_annual_leave_balance`, `_hpe_pending_leave_count` | no ACL on types / `hr.leave` | `self.id`, company of the employee |
| `models/hr_leave.py` | `_hpe_attendances` (spec 019) | who asks for or approves time off may not read `hr.attendance` | the employees and the days of the requests; `_hpe_worked_days` gives only dates to the callers |
| `models/hr_leave.py` | `_cron_hpe_close_unanswered` (spec 019) | a scheduled job for every company | authorizations of the types of the settings, not approved, after the end of their day |
| `models/hr_leave.py` | `_hpe_before_new_schedule` (spec 019) | who changes a schedule may not read time off | coming requests of the employees whose schedule changes; the records stay sudo for `_hpe_after_new_schedule`, which refuses or marks them |
| `models/res_company.py` | `_check_hpe_annual_leave_type_company`, `_check_hpe_authorization_type` | settings user may not read every type | reads `company_id` and `request_unit` of the validated type only |

Withdraw and cancel call `_hpe_find_own_leave` and then act on the record it returned; they add no `sudo()` of their own.
`grep -rn "sudo(" addons/hr_portal_eg_leave/models addons/hr_portal_eg_leave/controllers` must list only the methods above
(the controller has none).

## Test fixtures

`tests/common.py`:

- `HpeLeaveMixin` (plain mixin) with `_hpe_leave_setup(cls)`: calls `cls._hpe_setup_base()`, then (as superuser) gives
  `employee_a`, `employee_b` (same company) and `employee_c` (company B) the calendar `resource.resource_calendar_std`
  (Monday to Friday) by writing `resource_calendar_id` on the employee (related to the version, `hr/models/hr_employee.py:87`),
  and creates in company A:
  `cls.type_paid` ("HPE Paid", `requires_allocation=True`, `request_unit="day"`, `leave_validation_type="manager"`),
  `cls.type_free` ("HPE Free", `requires_allocation=False`, `request_unit="day"`, `leave_validation_type="hr"`),
  `cls.type_noalloc` ("HPE NoAlloc", `requires_allocation=True`, no allocation for anyone),
  `cls.type_half` ("HPE Half", `requires_allocation=False`, `request_unit="half_day"`),
  `cls.type_hours` ("HPE Hours", `requires_allocation=False`, `request_unit="hour"`; the authorization type of company A from T004 on),
  `cls.type_hours_other` ("HPE Other Hours", `requires_allocation=False`, `request_unit="hour"`, not the authorization type),
  `cls.type_doc` ("HPE Doc", `requires_allocation=False`, `support_document=True`),
  `cls.type_hidden` ("HPE Hidden", `requires_allocation=False`, `hpe_portal_available=False`),
  `cls.type_other_company` ("HPE Other", `requires_allocation=False`, `company_id=company_b`),
  `cls.type_auto` ("HPE Auto", `requires_allocation=False`, `leave_validation_type="no_validation"`),
  and a validated allocation of 10 days of `type_paid` for `employee_a` and `employee_b` (created under `sudo()` with
  `state="confirm"` then `action_approve()`, the demo pattern of `hr_holidays/data/hr_holidays_demo.xml:83-91,122-124`).
- Date helpers: `_hpe_monday(cls, weeks=1)` returns the Monday `weeks` weeks after today (a working day with the standard
  calendar); `_hpe_day(cls, offset, weeks=1)` returns `monday + offset days`. All tests build dates with them, never with
  literals, so tests do not age.
- `_hpe_values(self, type, start, end, **extra)` returns the raw-string dict of an allow-listed submission
  (`holiday_status_id=str(type.id)`, `request_date_from=start.isoformat()`, ...).
- `_hpe_make_leave(self, employee, type, start, end, state="confirm")`: `self.env["hr.leave"].sudo().create({...})`
  then, for `validate`, `_action_validate(check_state=False)`; for `validate1`, `write({"state": "validate1"})`; for
  `refuse`/`cancel` the native `action_refuse()` / `_force_cancel()`. Returns the record.
- `HpeLeaveCommon(HpeLeaveMixin, HpeTestCommon)` and `HpeLeaveHttpCommon(HpeLeaveMixin, HpeHttpCommon)`, each with
  `setUpClass` calling `super().setUpClass()` then `cls._hpe_leave_setup()`.
- Tests never use demo data and never rely on the real clock except through the date helpers.

## Risks

| Risk | Mitigation |
|---|---|
| `new()` computed fields may behave differently from the form onchange (D3) | task T017 compares the preview with the duration of a real created leave for full days, half day, hours and a non-working day inside the range; failing test blocks the task (gap G-L1-062) |
| `virtual_remaining_leaves` unit for hour types (D8) | test `test_hour_type_balance_unit` in T006; mismatch becomes a gap, not a code workaround |
| Native refusal messages leak employee names | never shown; `test_native_error_is_not_shown` (T015) forces one |
| Double tap creates two requests | row lock by an update that changes nothing (D9); test with two real transactions; manual two-tab check in quickstart |
| Past-date check differs by one day around midnight (G-L1-065) | tested with a frozen "today" (`unittest.mock.patch` on `_hpe_today`) |
| Native `hr.leave` signature changes in a newer Odoo commit | research table rows and the create/cancel tests fail loudly |
| Portal user sees native "validate1" as plain Pending | status mapping fixed by FR-004; the detail page shows the native label |

## Dependencies on other specs

| Spec | What this spec needs |
|---|---|
| 001 | addon skeleton `hr_portal_eg_leave` (manifest with depends, empty `models`, `controllers`, `tests` packages), demo companies, personas, employees, calendars; Makefile targets |
| 002 | `HrPortal`, `_hpe_employee_or_redirect`, `_hpe_render`, `_hpe_redirect`, `_hpe_generic_error`, `_hpe_notice_messages`, `portal_hpe_layout`, `portal_hpe_empty_state`, `tools.validation` helpers, settings app `hr_portal_eg`, `_hpe_today()`, `_hpe_service_tiles` base hook, `HpeTestCommon` / `HpeHttpCommon` |
| 006 | consumes `_hpe_annual_leave_balance()`, `_hpe_annual_leave_remaining_days()`, `_hpe_pending_leave_count()` and the tile `time_off`; writes the dashboard cards, the Arabic catalog and the README |
| 007 / 008 | later: My Requests rows and conversation for time off (out of scope here) |
