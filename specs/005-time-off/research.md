# Research: Time off

Odoo source: Odoo 19.0 Community, commit `64caf95d` (see `docs/odoo19-reference.md` §6, gap G-GEN-011).
Paths are relative to `odoo-src/odoo/addons/` unless they start with `odoo/` (framework, relative to
`odoo-src/odoo/`). Facts already in `docs/odoo19-reference.md` §6 are repeated when this spec depends on them.

## Decisions

### D1. Create the leave with the native `create()` under `sudo()`, pinned to the session employee

- **Decision**: `hr.employee._hpe_leave_create(values, upload)` builds the vals itself (`employee_id = self.id`,
  `holiday_status_id`, `request_date_from`, `request_date_to`, periods or hours, `private_name`) and calls
  `self.env['hr.leave'].sudo().create(vals)` inside a savepoint.
- **Rationale**: the employee has no ACL on `hr.leave` (security-model §1.1). Native `create()` keeps every native
  computation, constraint, follower, activity and notification. `sudo()` keeps `env.user` = the portal user
  (`odoo/orm/models.py:5973-5997`), so the native check `has_group('hr_holidays.group_hr_holidays_user')` is false and the
  **mandatory day rule applies** (`hr_holidays/models/hr_leave.py:848-849`).
- **Alternatives**: give `group_hpe_employee` an ACL on `hr.leave` with the native rules (rejected: opens `call_kw`,
  `/web/content`, chatter routes; security-model §1.1); create with `with_user(manager)` (rejected: wrong author, wrong
  checks).

### D2. Half-day and hour inputs are driven by the type, not by a flag

- **Decision** (changed by the design review of 2026-12-17): for a `half_day` type the employee chooses full or half day.
  This is a portal choice, not the native flag: full day = periods `am` to `pm`; half day = one date with the same period
  twice. Hours are only in the separate authorization form (D13). `request_unit_half` and `request_unit_hours` are
  computed from the type (`leave_type_request_unit == 'half_day' / 'hour'`, `hr_leave.py:501-508`) and must not be
  written; the server sets `request_date_from_period` and `request_date_to_period` from the choice.
- **Rationale**: writing computed stored fields is silently overwritten or raises; the native form works the same way.
  This corrects the wording "half-day flag" of FR-006 (clarified there).
- **Alternatives**: two period selects for the first and last day (rejected: the maintainer found it hard to use).

### D3. The duration preview uses a transient `hr.leave` built with `new()`

- **Decision**: `_hpe_leave_preview(values)` builds `self.env['hr.leave'].sudo().new({...})` with the same vals as the
  create and reads `number_of_days`, `number_of_hours`, `duration_display`, `has_mandatory_day`,
  `dashboard_warning_message` from it. Nothing is written.
- **Rationale**: these are the computed fields the form onchange uses (`_compute_date_from_to` `hr_leave.py:464`,
  `_compute_duration` `:688`, `_get_durations` `:585`), so preview equals the stored duration (SC-004).
- **Alternatives**: calling `_get_durations()` directly (needs date_from/date_to computed first, duplicates logic);
  computing days by hand (wrong for calendars, public holidays).

### D4. Pre-checks mirror the native constraints but show only fixed messages

- **Decision**: the order of FR-008 is implemented in `_hpe_leave_check(values, full)`. Overlap uses the truthiness of
  the native `dashboard_warning_message` of the `new()` record (`hr_leave.py:298-346`, raised as `ValidationError` by
  `_check_date` `:791-798`); mandatory day uses `has_mandatory_day` (`:540-570`); balance uses
  `_hpe_leave_has_balance` (changed after the review, F-01): Odoo takes each part of a request from the allocations valid on
  those days, so a request over the change of year uses both years (`_get_consumed_leaves`, `hr_employee.py:415-629`, read by
  `_check_validity`, `hr_leave.py:808-846`). Odoo counts stored leaves only, so the method puts the new one, and the later ones, on
  top of Odoo's numbers. `TestLeaveCheckRules.test_balance_is_the_one_of_odoo` compares its answer with a real `create()`. The native error text is never shown (it contains employee names).
  After the pre-checks, the real `create()` still runs the native constraints; any `ValidationError`/`UserError` from it
  becomes the fixed submit-failure message and is logged.
- **Rationale**: FR-009, SC-005, constitution S-12.
- **Alternatives**: only rely on the native exception and map by text (rejected: translated, fragile).

### D5. One choke point for ownership

- **Decision**: `hr.employee._hpe_find_own_leave(leave_id)` searches
  `[('id', '=', leave_id), ('employee_id', '=', self.id)]` on `hr.leave` with `sudo()` and `limit=1`. Detail, withdraw and
  cancel all call it. Missing and foreign both return an empty recordset, the controller answers `request.not_found()`.
- **Rationale**: security-model §1.3, T1. One place to review.

### D6. Withdraw deletes; cancel is for second approval and approved requests

- **Decision**: withdraw allowed when `state == 'confirm'` and `request_date_from >= employee today`; cancel allowed when
  `state in ('validate1', 'validate')` and `request_date_from >= employee today`. Refused and cancelled: nothing.
- **Rationale**: native `_get_next_states_by_state` lets the owner cancel from `validate1`, `validate`, `refuse` but not
  from `confirm` (`hr_leave.py:1421-1465`); native `_unlink_if_correct_states` lets a non-officer delete `confirm`,
  `validate1`, `cancel` leaves that are not in the past (`:1020-1034`). `_check_approval_update` returns `True` under
  `sudo()` (`:1467-1470`), so the portal repeats the owner/state/date checks itself (security-model §4.3).
- **Same moment** (T018): the delete and an approval, or two deletes, touch the same leave row, so PostgreSQL refuses the later
  transaction and Odoo runs it again; it then finds an approved request (locked text) or none (404, also for a double click).
  Proof: `TestWithdraw.test_withdraw_at_the_moment_of_an_approval` and `test_double_click_on_withdraw`, with real transactions.
  Cancel writes the state of the same row, so it gets the same protection (T019): after a refusal, a reset or another
  cancellation at the same moment the second try finds a state it may not cancel. Proof: `TestCancel.test_cancel_at_the_moment_of_a_refusal`,
  `test_cancel_at_the_moment_of_a_reset`, `test_double_click_on_cancel`.
- **Alternatives**: delete also `validate1` (rejected: second-approval requests have a manager trail; cancelling keeps it;
  gap G-L1-063).

### D7. Types offered: explicit domain plus Python filter

- **Decision**: `_hpe_offered_leave_types()` runs a sudo search with the explicit multi-company domain (the record rule is
  bypassed by sudo) and `hpe_portal_available = True` and `active = True`, with context `employee_id` and
  `default_employee_id` = the employee, then keeps in Python the types with `not requires_allocation or
  has_valid_allocation`.
- **Rationale**: the native `_search_valid` only returns types that have validated allocations; it does not add types that
  need none (`hr_leave_type.py:136-155`), so a search on `has_valid_allocation = True` would hide the free types. The
  computed `has_valid_allocation` (`:213-241`) is batch-computed and reads the employee from the context.
- **Later allocations** (changed after the review, F-02): `has_valid_allocation` looks at `default_date_from` and `default_date_to` of
  the context, today when absent; Odoo's form puts the dates of the request there. The portal asks for "valid today or later", because
  its type list is there before the dates; the balance check then looks at the dates.
- **Alternatives**: `('has_valid_allocation', '=', True)` in the domain (rejected, as above).

### D8. Balances through `get_allocation_data` in one call

- **Decision**: balances come from `leave_types.get_allocation_data(employee, today)[employee]` once for all offered
  allocation types; each tuple `(name, data, requires_allocation, type_id)` gives `virtual_remaining_leaves` and
  `request_unit` (`hr_leave_type.py:497-531`). This is the same source as the native Time Off dashboard (SC-003).
- **Rationale**: constant query count (SC-006). `virtual_remaining_leaves` already subtracts pending requests.
- **Alternatives**: reading `leave_type.virtual_remaining_leaves` per type with the employee context (works,
  `_compute_leaves` `:289-301`, but one `get_allocation_data` call per type).

### D9. Employee row lock on create

- **Decision** (corrected on 2026-12-24 in T015): `_hpe_leave_create` runs `UPDATE hr_employee SET id = id WHERE id = %s`
  before the overlap pre-check and the create. It changes no value.
- **Rationale**: two simultaneous submits (double tap, two tabs) could both pass the overlap check. The first plan was
  `SELECT ... FOR UPDATE`, as in spec 004 D7. That works for a punch only because the punch also updates the employee row. A
  leave does not: Odoo runs in REPEATABLE READ, so the second request waits, gets the lock and goes on with its old view,
  without the first leave. After an update PostgreSQL refuses the second transaction ("could not serialize access"), Odoo runs
  the request again (`odoo/service/model.py:28-30`, `160-174`) and the overlap check sees the first leave.
- **Proof**: two real transactions through `retrying()`: `FOR UPDATE` left 2 leaves, the update leaves 1 and the second request
  gets the overlap message on its second try. `TestLeaveCreateRobustness.test_second_transaction_must_start_again` keeps it.
- **Alternatives**: rely only on native `_check_date` (it also runs in the second transaction but cannot see the
  uncommitted first one); an advisory lock (same old view as `FOR UPDATE`).

### D10. Supporting document: required by the portal, optional natively

- **Decision**: the form always offers one optional file (changed on 2026-12-17; before, only for types that need it). When
  `support_document` is true the portal requires it. Any file is validated and linked as an
  `ir.attachment` (`res_model='hr.leave'`, `res_id=leave.id`, created under `sudo()`). Natively the flag only shows an
  upload widget; no constraint enforces it (grep of `support_document` in `hr_leave.py` finds only the related field
  `:207`). Gap G-L1-060.
- **Rationale**: the flag's label is "Require Supporting Document" (`hr_leave_type_views.xml:96`).

### D11. Settings and annual leave type

- **Decision**: `res.company.hpe_annual_leave_type_id` (Many2one `hr.leave.type`, no default) edited in the core settings
  app block `hpe_time_off_block`; a Python constraint refuses a type that has a company different from the company
  (`company_id` empty or equal). The dashboard method returns "no value" when the type is empty, archived, of another
  company, or does not require an allocation (no balance exists).
- **Rationale**: spec 006 FR-003; `models.Constraint` cannot express a cross-record check, so `@api.constrains` is used.

### D12. Messages and notices are fixed

- **Decision**: every message is a literal translated string of `contracts/routes.md`; success and "locked" outcomes
  travel as notice codes (`?hpe_notice=<code>`), form errors are shown inside the form page.
- **Rationale**: constitution S-12, architecture §11.

### D13. Authorization is a native leave with its own form

- **Decision**: one company setting names the authorization type (`request_unit == 'hour'`). The form posts date, start
  and end hour; the server adds the type. After building the transient leave (D3) the check compares `number_of_hours`
  with the requested length and refuses any difference. The monthly balance is the native allocation and accrual plan.
- **Rationale**: approval, list and pending card keep working. For a fixed schedule Odoo counts only the hours inside the
  employee's schedule (`_get_durations`, `hr_leave.py:585`): with 08:00 - 16:00, 15:00 - 17:00 counts 1 hour and
  16:00 - 18:00 counts 0. Equality refuses both without a second hour computation of our own.
- **Why a setting**: "the first type counted in hours" would pick a wrong one. Odoo's own "Unpaid" and "Extra Hours"
  types are counted in hours (`hr_holidays/data/hr_leave_type_data.xml:55,83`).
- **Alternatives**: our own monthly limit (rejected: duplicates accrual plans and misses backend requests); letting the
  employee use the second allowed time (rejected for 1.0, gap G-L1-114).

## Verified Odoo 19 facts

| Fact | Source |
|---|---|
| `hr.leave.state` selection `confirm`, `refuse`, `validate1`, `validate`, `cancel`; default `confirm` | `hr_holidays/models/hr_leave.py:129-135` |
| `name` is computed from `private_name` only for officer, the leave user or the leave manager, otherwise `'*****'`; under `sudo()` the user is still the portal user, so the portal reads `private_name` directly; `private_name` has `groups='hr_holidays.group_hr_holidays_responsible'` (irrelevant under `sudo()`) | `hr_leave.py:127-128`, `356-372` |
| `attachment_ids` is a One2many on `ir.attachment.res_id`; `supported_attachment_ids` mirrors it; `leave_type_support_document` is related to `support_document` | `hr_leave.py:199-207`, `765-787` |
| No constraint enforces the supporting document | `hr_holidays/models/hr_leave.py` (only `:207`, `:765`) |
| `date_from`, `date_to` computed from `request_date_*` (and hours) | `hr_leave.py:170-175`, `464-480` |
| `request_date_from`, `request_date_to` (Date); `request_hour_from`, `request_hour_to` (Float, computed stored, writable) | `hr_leave.py:212-216` |
| `request_date_from_period` (default `am`), `request_date_to_period` (default `pm`), selection `am`/`pm` | `hr_leave.py:218-223` |
| `request_unit_half`, `request_unit_hours` are computed stored from the type's `request_unit` | `hr_leave.py:225-226`, `501-508` |
| `_get_hour_from_to` falls back to `(0, 24)` without calendar | `hr_leave.py:1668-1682` |
| `has_mandatory_day` computed from `employee._get_mandatory_days(from, to)` with department and calendar domain | `hr_leave.py:230`, `540-570`; `hr_holidays/models/hr_employee.py:380` |
| `_check_validity`: allocation rules per type (`requires_allocation`, `allows_negative`, `max_allowed_negative`), raises `ValidationError` with messages containing the employee name; mandatory day refused unless the user is a time off officer | `hr_leave.py:808-849` |
| `_check_date` raises `ValidationError(dashboard_warning_message)` for overlapping leaves (states not `refuse`/`cancel`, types without `allow_request_on_top`) | `hr_leave.py:291-298`, `791-798`; `hr_leave_type.py:118` |
| `dashboard_warning_message` is the overlap text, listing employee names | `hr_leave.py:298-346` |
| `create()` checks double validation, requires an employee, runs `_compute_duration`, `_check_validity`, adds follower, subscribes the leave manager, auto-approves `no_validation` types, schedules the approval activity (all under `holiday.sudo()`) | `hr_leave.py:925-967` |
| `write()` for non-officers restricts changes (only attachments) when the leave already began | `hr_leave.py:969-975` |
| `_unlink_if_correct_states`: non-officers may delete only `confirm`, `validate1`, `cancel`, and not when `date_from.date() < today (UTC)` | `hr_leave.py:1020-1034` |
| `_action_user_cancel(reason)` raises `ValidationError('This time off cannot be cancelled.')` when `not can_cancel`, then `_force_cancel(reason, 'mail.mt_note')`; the reason is escaped through `Markup(...).format` and posted as an internal note and notified to responsibles | `hr_leave.py:1351-1400` |
| `can_cancel` computed with `_check_approval_update('cancel', raise_if_not_possible=False)`; `_check_approval_update` returns `True` for `env.is_superuser()` | `hr_leave.py:752-758`, `1467-1470` |
| `action_approve(check_state=False)` validates in one step only types whose `validation_type != 'both'`; `_action_validate(check_state=False)` validates any leave (used by demo data) | `hr_leave.py:1193-1207`, `1285-1306` |
| Allocation `action_approve()` exists (demo data calls it) | `hr_holidays/models/hr_leave_allocation.py:910`; `hr_holidays/data/hr_holidays_demo.xml:122-124` |
| `hr.leave.type` fields: `company_id` (domain on companies), `country_id` (default company country), `has_valid_allocation` (compute `_compute_valid`, search `_search_valid`), `support_document`, `allow_request_on_top`, `allows_negative`, `max_allowed_negative`, `hide_on_dashboard`, `employee_requests`, `request_unit` | `hr_leave_type.py:73-80`, `106`, `117-118`, `125-131`, `56`, `93`, `109-112` |
| `_search_valid` returns only types having a `validate` allocation overlapping the period (employee from context `default_employee_id` / `employee_id`), not types without allocation | `hr_leave_type.py:136-155` |
| `_compute_valid` reads context `default_date_from`, `default_date_to`, `default_employee_id` / `employee_id`; `requires_allocation` false means valid | `hr_leave_type.py:213-241` |
| `_compute_leaves` (balance fields) reads the employee through `hr.employee._get_contextual_employee()` (context `employee_id`, `default_employee_id`, else `env.user.employee_id`) and calls `get_allocation_data` | `hr_leave_type.py:289-301`; `hr_holidays/models/hr_employee.py:407-413` |
| `get_allocation_data(employees, target_date=None)` returns per employee a list of `(name, data, requires_allocation, type_id)`; `data` has `virtual_remaining_leaves`, `max_leaves`, `leaves_taken`, `request_unit`, `virtual_excess_data` | `hr_leave_type.py:497-531` |
| `_search_virtual_remaining_leaves` compares `requires_allocation != "yes"` (a Boolean in 19): do not search on `virtual_remaining_leaves` | `hr_leave_type.py:278-281` |
| Multi-company rule of `hr.leave.type`: `company_id in company_ids`, or no company and country in the user's companies' countries or empty | `hr_holidays/security/hr_holidays_security.xml:255-266` |
| Rules `hr_leave_rule_employee` (own read), `hr_leave_rule_employee_update` | `hr_holidays/security/hr_holidays_security.xml:34-52` |
| Paid Time Off type `hr_holidays.leave_type_paid_time_off`: requires allocation, validation `both`, company and country empty; in `data`, not demo | `hr_holidays/data/hr_leave_type_data.xml:4-18` |
| Time off type form `hr_holidays.edit_holiday_status_form` with `<group name="configuration">` | `hr_holidays/views/hr_leave_type_views.xml:18`, `91` |
| `hr.leave.type.leave_validation_type` selection `no_validation`, `hr`, `manager`, `both`; `requires_allocation` is a Boolean; `request_unit` selection `day`, `half_day`, `hour` | `hr_holidays/models/hr_leave_type.py:87-92`, `109-112` |
| `responsible_ids` of the type (second approvers) | `hr_holidays/models/hr_leave_type.py:81` |
| `_get_responsible_for_approval`: first approver is `leave_manager_id`, else the employee's manager user, else the type's responsibles; second approval goes to the type's `responsible_ids` | `hr_holidays/models/hr_leave.py:1548-1562` |
| `_get_next_states_by_state`: the owner may cancel from `validate1`, `validate`, `refuse` when not in the past; Time Off officers may do every transition | `hr_holidays/models/hr_leave.py:1421-1465` |
| `_force_cancel(reason, msg_subtype)` posts the escaped reason with the subtype and notifies responsibles | `hr_holidays/models/hr_leave.py:1358-1400` |
| `hr.employee.create` sets `leave_manager_id` from the manager's user and adds it to `hr_holidays.group_hr_holidays_responsible` | `hr_holidays/models/hr_employee.py:194-210` |
| Groups `group_hr_holidays_responsible` ("Time Off Responsible"), `group_hr_holidays_user` ("Officer: Manage all requests", implies responsible and `hr.group_hr_user`), `group_hr_holidays_manager` ("Administrator") | `hr_holidays/security/hr_holidays_security.xml:9-30` |
| ACL on `hr.leave.type`: write only for `group_hr_holidays_manager`; read for `group_hr_holidays_user` and `base.group_user` | `hr_holidays/security/ir.model.access.csv:8-10` |
| Menus: "Time Off > Management > Time Off" (`menu_open_department_leave_approve`, visible to the responsible group); "Time Off > Configuration > Time Off Types" (manager only) | `hr_holidays/views/hr_holidays_views.xml:44-56`, `99-105` |
| Form buttons "Approve", "Validate", "Refuse", "Cancel" (`action_approve`, `action_refuse`, `action_cancel`) | `hr_holidays/views/hr_leave_views.xml:336-340` |
| `hr.leave.mandatory.day` fields `name`, `start_date`, `end_date`, `department_ids`, `job_ids`; read for `base.group_user`, write for the manager | `hr_holidays/models/hr_leave_mandatory_day.py:8-21`; `ir.model.access.csv:25-26` |
| `_get_mandatory_days` filters by `self.env.companies` and the employee calendar | `hr_holidays/models/hr_employee.py:380-392` |
| `hr.employee.resource_calendar_id` is related to the version (writable through it); `_get_tz()` falls back employee calendar, employee `tz`, company calendar, UTC | `hr/models/hr_employee.py:87`, `1580-1585` |
| Paid Time Off type: `leave_validation_type` `both`, `responsible_ids` = admin | `hr_holidays/data/hr_leave_type_data.xml:4-18` |
| `<function>` tag calls the method with `getattr` (private names allowed) and skips when `noupdate` and not init mode | `odoo/tools/convert.py:185-200`, `272-275` |
| `_action_validate(check_state=False)` writes state `validate` and sets the second approver for `both` types | `hr_holidays/models/hr_leave.py:1285-1309` |
| `hr.leave.allocation` demo creation pattern: fields `name`, `holiday_status_id`, `number_of_days`, `employee_id`, `state='confirm'`, `date_from`, `date_to`, then `action_approve` | `hr_holidays/data/hr_holidays_demo.xml:83-91`, `122-124` |
| `hr.employee.leave_manager_id` | `hr_holidays/models/hr_employee.py:19` |
| `formatLang(env, value, digits=2, ...)` | `odoo/tools/misc.py:1347` |
| `format_date(env, value)` | `odoo/tools/misc.py:1417` |
| Settings `<app name=... groups=...>`, `<block>`, `<setting>`; attendance example with `company_dependent="1"` | `hr_attendance/views/res_config_settings_views.xml:10-30` |
| `Request.csrf_token(self)` pattern in HttpCase | `portal/tests/test_addresses.py:85` |
| `/my/counters` and portal routes use `readonly=True` for GET | `portal/controllers/portal.py:175` |
| Interaction API, `waitFor`, `debounced`, `locked` | `web/static/src/public/interaction.js:192`, `253`, `345` |
| `pager(url, total, page=1, step=30, scope=5, url_args=None)` | `portal/controllers/portal.py:22` |
| `HttpCase.make_jsonrpc_request(route, params)` raises `JsonRpcException` on error | `odoo/tests/common.py:2643-2662` |
| `request.make_json_response`, `request.not_found`, `request.redirect` | `odoo/http.py:2150`, `2169`, `2176` |
| `has_valid_allocation` has no `depends_context`: its cache does not know the employee, so two employees in one transaction share the first answer; reset it before reading (proven by `TestOfferedTypes.test_no_allocation_for_other_employee`) | `hr_leave_type.py:213-241` |
| `virtual_remaining_leaves` of an `hour` type is in hours, while an allocation stores days: 5 days of 8 hours give 40.0 (proven by `TestBalances.test_hour_type_balance_unit`) | `hr_leave_type.py:497-531` |
| A day that already has an approved leave counts 0 in the duration of a new leave, a pending one does not (proven by `TestLeaveCheckRules.test_overlap_with_approved`) | `hr_leave.py:585-686` |
| `_check_validity` works out the allocations (accruals too) for the first day of the leave, not today, and refuses what no allocation covers; an allocation that starts later in the leave covers its own days | `hr_leave.py:808-846` |

The two items that were UNVERIFIED are proven: the unit of an hour balance (`TestBalances.test_hour_type_balance_unit`) and the
duration of a transient leave built with `new()` (`TestLeavePreview.test_preview_equals_created_duration`), G-L1-062.

## Native routes and methods a portal employee can call

Tested on 2026-12-24 (T034) with real requests of a portal employee and of a portal customer:
`tests/test_native_guard.py` class `TestNativeLeaveGuard`. `request.env.user` is a sudo record, so `env.user.employee_id` is one
too: a method that continues from it skips access rights. Internal users keep the native behaviour everywhere.

**Guarded in `models/native_guard.py`, because they answered:**

| Entry point | What a portal user got | Now |
|---|---|---|
| `hr.employee.get_public_holidays_data`, `get_mandatory_days_data`, `get_special_days_data`, `get_mandatory_days` (`hr_holidays/models/hr_employee.py:290-378`) | names and dates of public holidays and mandatory days, also as a customer; a posted `allowed_company_ids` gave **any company**, because `env.companies` is not checked under sudo | `AccessError` |
| `res.users.leave_date_to`, `res.partner.leave_date_to` | the return date of a colleague, only when both contacts have the same parent contact (native rule `res_users_rule_portal`, G-L1-029) | `AccessError`; the own date stays readable |
| `im_status` of a user or partner | "on leave" of such a colleague | the status without "on leave" |
| `display_name` of a user with `formatted_display_name` in the context | "Back on <date>" of such a colleague | the name only |

**Refused by Odoo itself (tests, no code):**

| Entry point | Result |
|---|---|
| `GET /leave/approve`, `/leave/validate`, `/leave/refuse`, `/allocation/validate`, `/allocation/refuse` (`hr_holidays/controllers/main.py`) with a **valid** token | a redirect; own and foreign records unchanged. The same links work for HR |
| a portal user as `leave_manager_id` | Odoo refuses to save it (G-L1-125); with the value forced by SQL the links and `action_approve`, `action_refuse` of `hr.leave` and `hr.leave.report.calendar` are refused |
| `hr.employee.get_time_off_dashboard_data`, `get_allocation_requests_amount`; `hr.leave.type.get_allocation_data_request`, `has_accrual_allocation` | `AccessError`; `has_accrual_allocation` is a constant `False` for a customer |
| `get_unusual_days` of `hr.leave`, `hr.leave.report.calendar`, `calendar.event` | `AccessError`; for a user without employee every day is `False` |
| `res.partner.get_working_hours_for_all_attendees` (`hr_calendar`, installed by itself): reads employees under sudo and would show a colleague's days off | `AccessError` on the schedule; `[]` for an employee without a contract |
| `hr.leave.report`, `hr.leave.report.calendar`, `hr.leave.employee.type.report`; the wizards that cancel, generate and print | `AccessError` |
| `/report/html/hr_holidays.report_holidayssummary` with a form | 403 |
| files of a colleague's request through `/web/content` and `/web/image` | not served |
| `mail.message`, `calendar.event` | only the own request: comments that are not internal, and the own calendar event |

Besides these, every public method of every installed model (66,440 calls with guessed arguments, all addons installed) was called
once as both users: none returned the type, reason, name or dates of a colleague's request. That was a search, not a test
that stays in the repository, and it proves nothing about other arguments or modules installed later. `hr_holidays`,
`hr_holidays_attendance` and `hr_calendar` do not extend `lazy_session_info` or `session_info`, and declare no `auth="public"` route.
