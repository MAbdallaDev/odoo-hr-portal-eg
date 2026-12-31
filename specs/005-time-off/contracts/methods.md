# Contract: Python methods of `hr_portal_eg_leave`

General rules (security-model §4): every `_hpe_*` method of `hr.employee` is called on the **non-sudo** employee returned
by `_hpe_get_portal_employee()`; it starts with `self.ensure_one()`; each `sudo()` has a `# sudo:` comment and the result is
reduced to plain dicts, lists, numbers, strings, `bool`, `int` (never a sudo recordset). "Fixed message" means a literal
translated string from `routes.md` §3. Callers: only `HrPortalLeave` (controller), `hr.employee` hooks and tests.

Constants are in `data-model.md` §2. `employee_tz_today = self._hpe_today()` (spec 002).

## 1. `hr.employee` (file `addons/hr_portal_eg_leave/models/hr_employee.py`)

### 1.1 `_hpe_service_tiles(self)`

`tiles = super()._hpe_service_tiles()`; appends
`{"key": "time_off", "sequence": 50, "title": self.env._("Time Off"), "url": "/my/ess/time-off", "icon": "fa-calendar", "badge": False}`;
returns `tiles`.

### 1.2 `_hpe_dashboard_cards(self)` (owned by spec 006, not implemented in this spec)

The dashboard cards `leave_balance` (sequence 10) and `pending_requests` (sequence 20) are implemented by spec 006 in
`addons/hr_portal_eg_leave/models/hr_employee_dashboard.py` (006 `contracts/methods.md` §3-5, task T005 of 006), not in this
spec's `hr_employee.py`. This spec only provides the data methods they call: `_hpe_annual_leave_balance()` (1.15) and
`_hpe_pending_leave_count()` (1.17). The card shapes below are kept as the agreed reference (gap G-L1-101); 006 wins on any
difference of wording or formatting.

Reference shapes (each only when its condition holds); a card method never raises for a normal data state (spec 006 FR-009).

1. **Annual leave balance** if `balance = self._hpe_annual_leave_balance()` is not `None`:

   ```python
   {
       "key": "leave_balance",
       "sequence": 10,
       "title": self.env._("Annual leave balance"),
       "value": self.env._("%(amount)s days", amount=amount_text),   # or "%(amount)s hours" when balance["unit"] == "hours"
       "subtitle": self.env._("Available"),   # or "5 days pending approval"
       "url": "/my/ess/time-off",
       "tone": "neutral" if remaining > 0 else ("warning" if remaining == 0 else "danger"),
   }
   ```

   `amount_text = formatLang(self.env, remaining, digits=0 if float(remaining).is_integer() else 2)` (an integer shows
   without decimals).
2. **Pending requests**: `count = self._hpe_pending_leave_count()`:

   ```python
   {
       "key": "pending_requests",
       "sequence": 20,
       "title": self.env._("Pending requests"),
       "value": str(count),
       "subtitle": self.env._("Waiting for approval"),
       "url": "/my/ess/time-off",
       "tone": "warning" if count > 0 else "neutral",
   }
   ```

   (Spec 007 moves this card to the core; the key and shape stay.)

No wage, no money amount, no data of another employee in any card.

### 1.3 `_hpe_chatter_sources`, `_hpe_collect_requests`

Not in this spec (007, 008).

### 1.4 `_hpe_offered_leave_types(self)` [STRONG]

- Returns: `hr.leave.type` **sudo recordset** (internal helper; never returned to a controller or template: callers in
  this addon reduce it immediately). Name starts with `_hpe_` and the docstring says "internal".
- Steps: `employee = self.sudo()`; `company = employee.company_id`; search on `hr.leave.type` with `sudo()` and
  `with_context(employee_id=employee.id, default_employee_id=employee.id)`:
  `[("active", "=", True), ("hpe_portal_available", "=", True), "|", ("company_id", "=", company.id), "&", ("company_id", "=", False), ("country_id", "in", [False, company.country_id.id])]`, `order="sequence, id"`;
  then `.filtered(lambda t: not t.requires_allocation or t.has_valid_allocation)`, read with `default_date_from=date.max` and
  `default_date_to=today`, so an allocation that is valid today **or later** counts (F-02 of `review.md`), and
  `.filtered(lambda t: t.request_unit != "hour" or t == company.hpe_authorization_type_id)`.
- `# sudo:` no ACL on `hr.leave.type` for the employee; the domain is bound to the employee's company; the employee is
  fixed in the context.

### 1.4b `_hpe_authorization_type(self)` [STRONG] (internal)

- Returns the type of `_hpe_offered_leave_types()` that equals the company's `hpe_authorization_type_id` and has
  `request_unit == "hour"`, else an empty recordset. Sudo recordset, reduced by the callers like 1.4.

### 1.4c `_hpe_working_hours(self)` (internal)

- Returns `(start, end)`: smallest `hour_from` and largest `hour_to` of the employee's main schedule (lines without
  `display_type`, not `lunch`), rounded inwards to half hours; `(0.0, 23.5)` when there is no schedule, it is flexible or has no
  line; the end is at most 23.5. Used only for the choices and the hint of the form; the real check is step 5 of 1.10.
- `_hpe_half_day_hours(self)` returns `{"am": "08:00 - 12:00", "pm": "12:00 - 16:00"}` from the native
  `calendar._get_hours_for_date(date, "morning" | "afternoon")` of every working day of the next 7 days when all days agree; `{}` otherwise.
- `# sudo:` no ACL on `resource.calendar`; schedule of `self` only.

### 1.5 `_hpe_time_off_balances(self)`

- Returns `list[dict]` sorted like the types: `{"type_id": int, "name": str, "remaining": float, "unit": "days"|"hours", "remaining_text": str, "pending_text": str, "available_text": str}`
  for every offered type with `requires_allocation` true. `unit` is `"hours"` when `request_unit == "hour"`.
  `remaining_text` is `formatLang(...)` plus the unit word (translated `"%(amount)s days"` / `"%(amount)s hours"`).
- Implementation: one call `types.get_allocation_data(employee, today)[employee]` where `types` is the allocation subset
  of `_hpe_offered_leave_types()`; map tuples by id. The authorization type shows the number of 1.9c for this month instead (spec 018).
- `# sudo:` same as 1.4.

### 1.6 `_hpe_time_off_page_values(self, page=1)`

- Input: `page` int (>= 1, the controller already clamped it).
- Returns `{"can_request_authorization": bool(self._hpe_authorization_type()), "balances": [...1.5...], "rows": [row, ...], "total": int, "page": int, "step": 20}`.
- `row = {"id", "type_name", "date_from", "date_to", "duration", "portal_status", "status_label", "state_label", "url"}`:
  `date_from`/`date_to` are `format_date(env, request_date_from/to)` strings, `duration` is `_hpe_leave_duration_text(leave)` since spec 018 (before: the native `duration_display`)
  string, `portal_status` from `HPE_LEAVE_STATUS_MAP`, `status_label` translated (`Pending`, `Approved`, `Refused`,
  `Cancelled`), `state_label` the native selection label, `url = "/my/ess/time-off/%d" % id`.
- Query: `search(domain=[("employee_id", "=", self.id)], order="request_date_from desc, id desc", limit=20, offset=(page-1)*20)`
  and `search_count` of the same domain (two queries, independent of the number of rows; the types' names are prefetched).
- `# sudo:` no ACL on `hr.leave`; domain pinned to `self.id`.

### 1.7 `_hpe_find_own_leave(self, leave_id)` [STRONG]

- Returns the sudo `hr.leave` record with `[("id", "=", leave_id), ("employee_id", "=", self.id)]` (`limit=1`), or an empty
  recordset. `leave_id` must be an `int` (otherwise returns empty). Internal; used by 1.8, 1.12, 1.13.
- `# sudo:` no ACL on `hr.leave`; ownership is in the domain.

### 1.8 `_hpe_leave_detail_values(self, leave_id)`

- Returns `None` when not found or not owned; else a dict:
  `{"id", "type_name", "date_from", "date_to", "period_text" (str, "" for day types; "Morning"/"Afternoon" for a half day, "" for full days; "HH:MM to HH:MM" for an authorization), "is_authorization" (bool: `request_unit` is `hour`), "duration", "portal_status", "status_label", "state_label", "description" (private_name or ""), "attachments": [{"id": int, "name": str}] , "can_withdraw": bool, "can_cancel": bool, "created": str}`.
- `can_withdraw` / `can_cancel` use the same predicates as 1.12 / 1.13 (shared private helpers
  `_hpe_leave_can_withdraw(leave)` and `_hpe_leave_can_cancel(leave)` returning bool; they use `self._hpe_today()`).
- Attachments: only files the employee's own user added (S-09, G-L1-123), `_hpe_leave_own_documents(leave)`.
- `_hpe_leave_document(leave_id, attachment_id)` returns `(name, mimetype, content)` of such a file, or `None` (spec 019, decision 20).
- `# sudo:` via `_hpe_find_own_leave`.

### 1.9 `_hpe_leave_form_values(self)`

- Returns `{"types": [{"id", "name", "request_unit" ("day"|"half_day"), "support_document": bool, "requires_allocation": bool, "available_text": str|"", "first_day": "YYYY-MM-DD"}], "half_day_hours": dict (1.4c), "first_day": "YYYY-MM-DD" (without a type), "earliest_day": "YYYY-MM-DD" (of all types), "description_max": 1000, "max_upload_mb": int}`.
- Types from `_hpe_offered_leave_types()` without the authorization type; `available_text` from the balances of 1.5.

### 1.9b `_hpe_authorization_form_values(self)`, `_hpe_authorization_limits(self)` (internal)

- `_hpe_authorization_limits` returns `(min, max)` hours of the employee's company.
- Returns `None` when `_hpe_authorization_type()` is empty, else
  `{"hour_options": [{"value": "8.0", "label": "08:00"}, ...], "work_start": "08:00", "work_end": "16:00", "min_hours": float, "max_hours": float, "length_text": "From 1 hour to 3 hours.", "notice_text": "Ask for it at least 1 hour before it starts." or "", "has_quota": bool, "remaining_text": str|"", "left_text": str|"", "first_day": "YYYY-MM-DD", "description_max": 1000}`.
  `has_quota`: the type needs an allocation; `remaining_text` and `left_text`: amount and sentence of 1.9c for today.
  `hour_options` are the half hours from start to end of `_hpe_working_hours()`.

### 1.9c `_hpe_authorization_left(self, leave_type, day)` [STRONG] (internal, spec 018 D29)

- `None` when the type needs no allocation, the month of `day` is past, or no allocation is valid on `day`; else
  `{"amount": float, "amount_text": str, "text": str, "monthly": bool}`. `monthly`: one of the valid allocations has an accrual plan.
- `amount`: the sum of Odoo's `virtual_remaining_leaves` over the allocations valid on `day`, from `_get_consumed_leaves(leave_type, last day of the month)`; for a type that
  allows a negative balance less what the allocations do not cover.
- `text`: "Left this month: %(amount)s.", "Left in %(month)s: %(amount)s." or, without a plan, "Left: %(amount)s.".
- `# sudo:` no ACL on allocations and leaves; the employee is `self`, the type is the one of the settings or of an own request.

### 1.9d `_hpe_leave_is_authorization(self, leave_id)` (spec 018)

- `True` when the own request (`_hpe_find_own_leave`) has hours; `False` for any other id. It only chooses the notice code of a change.

### 1.10 `_hpe_leave_check(self, values, full=True, upload=None, authorization=False)` [STRONG] (internal)

- `values`: dict of **raw strings or None** (as posted): keys `holiday_status_id`, `leave_length`, `request_date_from`,
  `request_date_to`, `half_day_date`, `half_day_period`, `name`; with `authorization`: `request_date_from`, `request_hour_from`,
  `request_hour_to`, `name`. Every other key is ignored (with `authorization` also `holiday_status_id`).
- Returns `(leave_type_id: int, vals: dict, new_leave: sudo transient hr.leave, document)`; `document` is the tuple of `validate_upload` or `None`, because an upload can be read only once. Raises `HpeUserError(fixed message)`; its text is `str(exception)` (a lazy translation, so not `args[0]`).
- Order (FR-008), stop at first failure:
  1. `holiday_status_id`: `parse_int(value, 1, 2**31 - 1)`; id must be in `_hpe_offered_leave_types().ids` and must not be the authorization type -> else "This time off type is not available." With `authorization` the type is `_hpe_authorization_type()`; empty -> the same message.
  2. dates: `leave_length` is `full` (default when absent) or `half`, else "The selected period is not valid."; `half` on a type that is not `half_day` -> "This time off type cannot be taken as a half day." Full: `parse_date` both ("Please enter a valid date."); `to >= from` else "The end date must be on or after the start date."; more than `HPE_LEAVE_MAX_DAYS` days -> "Please enter a valid date." (G-L1-124). Half: `parse_date(half_day_date)` is both dates. Authorization: `parse_date(request_date_from)` is both dates. Every first day more than `HPE_LEAVE_MAX_DISTANCE` days before or after today -> "Please enter a valid date." (G-L1-124).
  3. periods and hours: `half_day` type, full: `request_date_from_period = "am"`, `request_date_to_period = "pm"`; half: `half_day_period` must be in `("am", "pm")`, else "The selected period is not valid.", and is written to both. Authorization: hours via `parse_float(value, 0, 23.5)`, multiple of 0.5, `to > from`, else "Please choose a start and end time. The end must be after the start."; then `min_hours <= to - from <= max_hours` of the employee's company, else "An authorization must be from %(min)s to %(max)s hours." `day` type: neither is written.
  4. description length <= 1000 else "The description is too long. The maximum is 1000 characters."
  5. build `new_leave = self.env["hr.leave"].sudo().new(vals_with_employee)`. Time off: if `new_leave.number_of_days <= 0` -> the overlap message when step 7 applies (Odoo counts days with an approved leave as free), else "The selected dates contain no working time." Authorization: if `float_compare(new_leave.number_of_hours, to - from, precision_digits=2) != 0` -> also the overlap message when step 7 applies, else "Please choose a working day and a time inside your working hours. For another time, please contact HR."
  6. if `not full`: return.
  6b. authorization with an accrual plan: longer than what is left in its month (1.9c, spec 018 FR-054) -> "This authorization is longer than what is left. %(left)s You can request time off instead."; it stands after the overlap and before the balance.
  7. overlap: if the type's `allow_request_on_top` is false and `new_leave.dashboard_warning_message` -> the text of `_hpe_leave_conflict_text` (spec 018, D15), or "You already have time off on some of these days."
  8. balance: for `requires_allocation` types: `_hpe_leave_has_balance(new_leave)` is false (research D4: the same count as native `_check_validity`, each part of the request taken from the allocations valid on its days) -> "You do not have enough balance for this time off type."
  9. `new_leave.has_mandatory_day` -> "These dates include a mandatory working day."
  10. time off only: a `support_document` type with `upload` `None` -> "Please attach a supporting document for this time off type."; any `upload` that is not `None` -> `validate_upload(upload)` (its fixed messages), for every type. Authorization: no document is asked or read.
- `# sudo:` transient record needs access to type, calendar and mandatory days; employee fixed in vals.

### 1.11 `_hpe_leave_preview(self, values, authorization=False)`

- Input as 1.10. Returns `{"ok": True, "display": str, "days": float, "hours": float}` or `{"ok": False, "message": str}`
  (the message of the `UserError` raised by `_hpe_leave_check(values, full=False, authorization=authorization)`). Never raises `UserError`. Creates nothing.
  `psycopg2.OperationalError` is raised again, so that Odoo can retry. Any other unexpected exception is logged (`_logger.exception`) and returned as `{"ok": False, "message": "The duration could not be calculated."}`.
- `display` = `_hpe_leave_duration_text` of the transient leave (spec 018; before: the native `duration_display`).
- A type that needs an allocation adds `"balance": str`, for example "5 days": its balance on the first day of the request. The
  form shows today's balance until the dates are known. An authorization adds the sentence of 1.9c for the month of its date, `""` for a past month.

### 1.12 `_hpe_leave_create(self, values, upload=None, authorization=False)` [STRONG]

- Input: as 1.10; `upload` is a werkzeug `FileStorage` or `None`.
- Returns: `int` id of the created `hr.leave`. Raises `UserError(fixed message)`.
- Steps:
  1. `self.ensure_one()`; lock the employee row with `_hpe_leave_lock()`: `UPDATE hr_employee SET id = id WHERE id = %s` (`FOR UPDATE` is not enough, research D9).
  2. `type_id, vals, _new, document = self._hpe_leave_check(values, full=True, upload=upload, authorization=authorization)`.
  3. `with self.env.cr.savepoint():` `leave = self.env["hr.leave"].sudo().create({**vals, "employee_id": self.id})`; on `(ValidationError, UserError)` from the native code: `_logger.info("time off create refused: %s", exception)` (no coordinates or personal data beyond the native text) and raise `UserError("Your time off request could not be submitted. Please check the dates and try again.")`; an authorization has a text of its own (routes.md §3.1).
  4. in the same savepoint, if there is a `document`: `filename, mimetype, raw = document` and create `ir.attachment` with `sudo()`: `{"name": filename, "raw": raw, "mimetype": mimetype, "res_model": "hr.leave", "res_id": leave.id}`.
  5. return `leave.id`.
- Side effects: native follower, activity for the approver, notification (native). The employee row stays locked until commit.
- `# sudo:` no ACL; `employee_id` is forced to `self.id`; vals are built only from the allow-list; attachment linked server-side.

### 1.13 `_hpe_leave_withdraw(self, leave_id)` [STRONG]

- Returns `True` when withdrawn, also for a second click; `False` when not found or not owned (controller -> 404). Raises
  `UserError("This request can no longer be changed from the portal. Please contact HR.")` when found but the guard fails
  (`state != 'confirm'`), and also when Odoo refuses (`UserError`).
- Steps: `leave = self._hpe_find_own_leave(leave_id)`; guard `self._hpe_leave_can_withdraw(leave)`; in a savepoint delete the own files, set `hpe_withdrawn` and `_force_cancel()` with a note (spec 019, decision 46).
- `# sudo:` via `_hpe_find_own_leave`; the guard repeats what the record rules would check.

### 1.14 `_hpe_leave_cancel(self, leave_id, reason=None)` [STRONG]

- `reason`: `None` or plain text already stripped; method re-checks `len(reason) <= 500` ("The reason is too long. The maximum is 500 characters.").
- Returns `True` / `False` (not found) / raises the same locked `UserError` as 1.13 when the guard fails
  (`state not in ('validate1', 'validate')` or `request_date_from < today`) or when the native cancel raises.
- Steps: find, guard `_hpe_leave_can_cancel`, then `leave._action_user_cancel(reason or "The employee gave no reason.")` (native
  posts the reason as an internal note and notifies approvers; without a reason it would do neither). Native `ValidationError` -> locked message.
- `# sudo:` `_check_approval_update` returns `True` under `sudo()` (`hr_leave.py:1467-1470`), therefore the portal guard is
  the only guard; the reason is escaped by the native `Markup(...).format`.

### 1.15 `_hpe_annual_leave_balance(self)`

- Returns `None` or `{"remaining": float, "pending": float, "unit": "days"|"hours"}`: left after the approved requests, and what pending ones would take.
- `leave_type = employee.company_id.hpe_annual_leave_type_id`; `None` if empty, `not leave_type.active`, the type has a
  company different from the employee's company, or `not leave_type.requires_allocation`. Otherwise
  `get_allocation_data(employee, today)[employee]`, the tuple with the type id; no tuple (no allocation) -> `remaining = 0.0`.
  `unit = "hours"` when `request_unit == "hour"`.
- `# sudo:` as 1.4.

### 1.16 `_hpe_annual_leave_remaining_days(self)`

- Returns `float | None`: `balance["remaining"]` of 1.15 (`None` when 1.15 is `None`). Used by architecture §4.4 and spec 006.

### 1.17 `_hpe_pending_leave_count(self)`

- Returns `int`: `search_count([("employee_id", "=", self.id), ("state", "in", ("confirm", "validate1"))])` under `sudo()`.
- `# sudo:` no ACL on `hr.leave`; domain pinned to `self.id`.

## 2. `hr.leave` (file `models/hr_leave.py`)

### 2.1 `@api.model _hpe_time_off_state_labels(self)`

Returns `{state_key: translated label}` from `self._fields["state"]._description_selection(self.env)`.

### 2.2 `_hpe_portal_status(self)`

Returns `HPE_LEAVE_STATUS_MAP.get(self.state)` (single record).

## 3. `res.company`, `hr.leave.type`

`_check_hpe_annual_leave_type_company`, `_check_hpe_authorization_type` and the hours check (data-model §1.2). No other method.

## 4. Native guards (file `models/native_guard.py`)

- `hr.employee.get_public_holidays_data`, `get_mandatory_days_data`, `get_mandatory_days`: `AccessError` when `env.user` is not
  internal; `get_special_days_data` calls the first two.
- `res.users` and `res.partner`: `leave_date_to` is not readable by a portal user except on the own record;
  `_get_on_leave_ids` and `_compute_display_name` tell a portal user nothing about others.

What was tried and what Odoo refuses by itself: `research.md`, "Native routes and methods".

## 5. Who may call what

| Method | Caller | Guard |
|---|---|---|
| `_hpe_service_tiles` | `HrPortal` dashboard, navigation | employee resolved |
| `_hpe_annual_leave_balance`, `_hpe_annual_leave_remaining_days`, `_hpe_pending_leave_count` | spec 006 card methods | employee resolved |
| `_hpe_time_off_page_values`, `_hpe_leave_form_values`, `_hpe_authorization_form_values`, `_hpe_leave_detail_values` | `HrPortalLeave` GET routes | employee resolved |
| `_hpe_leave_preview`, `_hpe_leave_create`, `_hpe_leave_withdraw`, `_hpe_leave_cancel` | `HrPortalLeave` POST routes (CSRF) | employee resolved, ownership in `_hpe_find_own_leave` |
| `_hpe_find_own_leave`, `_hpe_offered_leave_types`, `_hpe_authorization_type`, `_hpe_authorization_left`, `_hpe_working_hours`, `_hpe_half_day_hours`, `_hpe_leave_check` | the methods above only | private |

None of these methods is reachable through JSON-RPC by the employee: `_hpe_*` names starting with an underscore are
private to `call_kw`, and the employee has no ACL on `hr.employee` anyway (test `test_call_kw_denied`).
