# Methods: Request submission from the portal catalog

All methods are in `addons/hr_portal_eg_request/models/hr_portal_request.py` (class
`HrPortalRequest`) unless another file is named. Methods starting with `_` cannot be called over
RPC (`odoo/odoo/service/model.py:45-68`). Every method that writes runs on a `sudo()` record and
is called only by a controller (or another method) after the employee was resolved from the session
and the owner of the record was checked. User-facing messages are fixed translated strings
(`self.env._(...)`); they are listed in the "Messages" table at the end.

Shared notation: `post` is a plain `dict` `{input_name: str | None}` built by the controller from
the allow-list of the form (never `**kw`); `uploaded_files` is a list of validated tuples
`(filename, mimetype, raw_bytes)`.

## 1. Create and update from the portal

### `_hpe_portal_create(self, employee, request_type, post, uploaded_files, submit)` (`@api.model`)

- **Inputs**: `employee` one `hr.employee` returned by `_hpe_get_portal_employee()`;
  `request_type` one `hr.portal.request.type` (any env); `post`, `uploaded_files` as above;
  `submit` bool (True for the "Submit" button).
- **Returns**: `int`, the id of the new request.
- **Raises**: `UserError` with a fixed message (validation, eligibility, no approver, limits).
- **Steps** (all inside `with self.env.cr.savepoint():`, so any failure leaves nothing behind,
  FR-012):
  1. `request_type = request_type.sudo()` (comment: "narrow method; employee already resolved");
     `if not request_type._hpe_is_eligible(employee): raise UserError("This request type is no
     longer available to you.")`.
  2. `vals = self._hpe_parse_portal_values(request_type, employee, post, for_submit=submit)`.
  3. Count check: `len(uploaded_files) <= request_type.attachment_max_count` else "You can attach
     at most %(max)s files."
  4. `record = self.sudo().create({**vals, 'type_id': request_type.id, 'employee_id':
     employee.id, 'company_id': employee.company_id.id, 'department_id':
     employee.department_id.id, 'name': self._hpe_next_reference(employee.company_id)})`
     (comment: "employees have no create access; the values come from the parsed allow-list").
  5. `record._hpe_save_uploads(request_type, uploaded_files)`.
  6. Subscribe the employee: `record._message_subscribe(partner_ids=[employee.user_id.partner_id.id],
     subtype_ids=[self.env.ref('mail.mt_comment').id])` (FR-016: only public comments reach the
     employee by email).
  7. If `submit`: `record._hpe_submit()`.
  8. `return record.id`.
- **Side effects**: one `hr.portal.request` row, attachments, one follower, a reference number
  consumed (not rolled back by the savepoint, G-L3-010).
- **Callers**: `HrPortalCatalog.hpe_catalog_create` only.

### `_hpe_portal_update(self, employee, post, uploaded_files, remove_attachment_ids, submit)`

- **Inputs**: `self` one request owned by `employee` and in `EDITABLE_STATES` (the controller
  checked both; the method checks again and raises `UserError("This request can no longer be
  edited.")` for any other state); `remove_attachment_ids` list of ints.
- **Returns**: `True`.
- **Steps** (inside a savepoint): `self = self.sudo()`; type eligibility check as in create; parse
  values with `for_submit=submit`; every id of `remove_attachment_ids` must be in
  `self.attachment_ids.ids`, otherwise raise `UserError("The selected file does not belong to this
  request.")` (the controller maps this case to 404 before calling, see routes.md); check
  `len(self.attachment_ids) - len(removed) + len(uploaded_files) <= max_count`; `self.write(vals)`
  (the record is a `sudo()` record, so the protected-field guard passes); unlink the removed
  attachments (`self.env['ir.attachment'].sudo().browse(ids).unlink()`), add the new ones with
  `_hpe_save_uploads`; refresh `department_id` from the employee; if `submit`, `self._hpe_submit()`.
- **Callers**: `HrPortalRequestDetail.hpe_request_update`.

### `_hpe_next_reference(self, company)` (`@api.model`)

- Returns `str` such as `HPR/2026/00001`: `self.env['ir.sequence'].sudo().with_company(company)
  .next_by_code('hr.portal.request')`. Raises `UserError("The request reference sequence is
  missing. Please contact HR.")` when the result is falsy. Comment for `sudo()`: "the sequence is
  not readable by employees; no request data is passed".

## 2. Parsing and validation

### `_hpe_parse_portal_values(self, request_type, employee, post, for_submit)` (`@api.model`)

- **Inputs**: as above; `request_type` already checked as eligible.
- **Returns**: `dict` of field values for `create`/`write`, containing **only keys of fields that
  are visible for the type** (mode `optional` or `required`): `date_from`, `date_to`,
  `single_date`, `amount`, `currency_id`, `quantity`, `item_reference`, `location`, `description`
  plus the keys returned by `_hpe_behaviour_parse(...)`. Empty optional inputs give `False`. Hidden
  fields never appear, whatever `post` contains (FR-005). Keys of `post` that no visible field uses
  are ignored.
- **Raises**: `UserError` with the first failing message. Order of checks: field by field in
  `FIELD_KEYS` order (format and range), then the required check (only when `for_submit`), then the
  behaviour hook.
- **Rules per field** (`label = request_type._hpe_field_label(key)`; text is first stripped, NUL
  characters removed):

| Key | Rule | Message |
|---|---|---|
| `date_from`, `date_to` | `parse_date(value)` of spec 002; a parse failure gives the message on the right | "%(label)s: enter a valid date." |
| `date_range` | when both present: `date_from <= date_to` | "The end date cannot be before the start date." |
| `date_range` | when `date_range_max_days > 0` and both present: `(date_to - date_from).days + 1 <= max` | "The date range cannot be longer than %(days)s days." |
| `date_range`, `single_date` | unless `allow_past_dates`: every given date `>= today` in the employee timezone (`today = datetime.now(pytz.timezone(self._hpe_employee_tz(employee))).date()`) | "Dates in the past are not allowed for this request type." |
| `date_range`, `single_date` | every given date `<= today + 2 years` (`relativedelta(years=MAX_YEARS_AHEAD)`) | "Dates more than two years ahead are not allowed." |
| `amount` | non-empty: `parse_float(value, amount_min, amount_max)` of spec 002 (accepts only finite numbers; `nan`, `inf`, `1e400` fail), rounded to 2 decimals; any `UserError` of the helper is replaced by the message on the right with the range formatted `'{:,.2f}'` | "%(label)s: enter a number between %(min)s and %(max)s." |
| `currency_id` | when an amount is present: the posted value must be an integer id in `request_type._hpe_allowed_currencies().ids`; when the posted value is empty and exactly one currency is allowed, that currency is used; otherwise error | "Choose one of the allowed currencies." |
| `quantity` | non-empty: must match `^[0-9]{1,9}$` and `parse_int(value, quantity_min, quantity_max)`; `2.5`, `-1`, `1e3` fail | "%(label)s: enter a whole number between %(min)s and %(max)s." |
| `item_reference`, `location` | length <= 200 | "%(label)s is too long (%(max)s characters maximum)." |
| `description` | length <= 5000 | same message |

- **Required check** (only when `for_submit`): collect the labels of visible fields with mode
  `required` whose value is empty (`date_range` is empty when `date_from` or `date_to` is empty;
  `amount` empty when no amount; `description` after strip). If any: `UserError("Please fill in:
  %(fields)s.", fields=", ".join(labels))`. The attachment requirement is checked in
  `_hpe_check_submittable()` because files are stored separately.
- **Side effects**: none. **Callers**: `_hpe_portal_create`, `_hpe_portal_update`.

### `_hpe_employee_tz(self, employee)` (`@api.model`)

- Returns the timezone name: `employee.sudo()._get_tz()` (`hr/models/hr_employee.py:1580`).

### `_hpe_behaviour_parse(self, request_type, employee, post, for_submit)` (`@api.model`)

- Hook of the shared contract (design §4). Core: returns `{}`. Bridges (016, 017) override, call
  `super()`, return extra vals. Declared here, used by `_hpe_parse_portal_values`.

## 3. Attachments

### `_hpe_save_uploads(self, request_type, uploaded_files)`

- **Inputs**: `self` one request (sudo); `uploaded_files` validated tuples.
- **Returns**: `ir.attachment` recordset (the new ones).
- **Rules**: for each tuple, defensive re-check `mimetype in request_type._hpe_allowed_mimetypes()`
  and `len(raw) <= attachment_max_size_mb * 1024 * 1024` (else the message of the shared upload
  check: "This file type or size is not allowed."); the stored name is `os.path.basename(
  filename.replace('\\', '/'))[:200] or 'file'`; create with `self.env['ir.attachment'].sudo()
  .create({'name': name, 'raw': raw, 'mimetype': mimetype, 'res_model': 'hr.portal.request',
  'res_id': self.id, 'type': 'binary'})` (comment: "attachment linked server-side to the request,
  never to a client-supplied model or id"); then `self.write({'attachment_ids': [Command.link(id)]})`.
- **Callers**: create and update only.

## 4. Submission

### `_hpe_submit(self)`

- **Inputs**: `self` one request on a `sudo()` env.
- **Returns**: `True`.
- **Raises**: `UserError` ("This request has already been submitted." when the state is not in
  `EDITABLE_STATES`; the messages of `_hpe_check_submittable`; "This request is being updated by
  someone else. Reload the page and try again." on lock failure; spec 014 raises "This request
  cannot be submitted because no approver is available. Please contact HR.").
- **Steps**:
  1. `self.ensure_one()`; `self._hpe_lock()`; `self.invalidate_recordset(['state'])` (comment:
     "re-read the state after taking the lock").
  2. `if self.state not in EDITABLE_STATES: raise UserError(...already been submitted)`.
  3. `self._hpe_check_submittable()`.
  4. `self.write({'state': 'submitted', 'submitted_date': fields.Datetime.now(), 'department_id':
     self.employee_id.department_id.id})`.
  5. `self._hpe_start_approval()`.
  6. `return True`.
- **Callers**: `_hpe_portal_create`, `_hpe_portal_update`, controller route `hpe_request_submit`.
- **Spec 014** overrides step 5 only by redefining `_hpe_start_approval()`; the method order above
  must not change (design §4 lists `_hpe_submit` as "013 entry, 014 engine").

### `_hpe_start_approval(self)`

- Hook. In this spec: `return None` (empty body with a docstring). Spec 014 replaces the body
  (round counter, approval lines, activities, notification). Called only by `_hpe_submit()`.

### `_hpe_lock(self)`

- `try: self.lock_for_update() except LockError: raise UserError("This request is being updated by
  someone else. Reload the page and try again.")` (`odoo/odoo/orm/models.py:5583`: raises at once
  when a row is locked, it does not wait).

### `_hpe_check_submittable(self)`

- **Inputs**: `self` one request (sudo).
- **Raises**: `UserError`:
  1. type no longer available: `not self.type_id._hpe_is_eligible(self.employee_id)` or
     `self.company_id != self.employee_id.company_id` or `not self.employee_id.hpe_portal_enabled`
     or `not self.employee_id.active` -> "This request type is no longer available to you.";
  2. required values of the **current** type configuration missing (same collection as in the
     parser, applied to the stored values: a draft saved before HR made a field required fails
     here) -> "Please fill in: %(fields)s.";
  3. attachment mode `required` and `attachment_ids` empty -> "Please add at least one file:
     %(label)s.";
  4. stored values still inside the current ranges (amount, quantity, currency allowed, date range
     length; dates in the past are **not** re-checked, only formats and ranges) -> the messages of
     the parser;
  5. `self._hpe_behaviour_check_submit()`.
- **Returns**: `None`. **Side effects**: none.

### `_hpe_behaviour_check_submit(self)`

- Hook. Core: `return None`. Bridges override and raise `UserError` for behaviour rules.

## 5. Portal read helpers

### `_hpe_portal_detail_values(self)`

- **Inputs**: `self` one request (sudo, owner already checked).
- **Returns**: plain dict for `portal_hpe_request_detail`:

```python
{
    'id': 12, 'name': 'HPR/2026/00001', 'type_name': 'Business trip',
    'category_name': 'Travel', 'state': 'draft', 'state_label': 'Draft',
    'submitted_date': '12/09/2026 10:30:00' or False,    # format_datetime(env, ..., tz of employee)
    'rows': [{'label': 'Dates', 'value': '12/10/2026 - 12/12/2026'}, ...],   # visible, non-empty values
    'attachments': [{'id': 5, 'name': 'quote.pdf', 'mimetype': 'application/pdf',
                     'size': '1.2 MB', 'url': '/my/ess/requests/catalog/12/attachments/5'}],
    'can_edit': True,        # state in EDITABLE_STATES and the type is still eligible
    'can_submit': True,      # state == 'draft' and the type is still eligible
    'edit_url': '/my/ess/requests/catalog/12/edit',
    'behaviour_rows': [...], # from _hpe_behaviour_detail_rows()
}
```

  Dates use `odoo.tools.format_date(env, value)`, amounts `format_amount(env, amount, currency)`
  (`odoo/odoo/tools/misc.py:1417`, `1640`). Rows use the labels of the type
  (`_hpe_field_label`). Spec 015 adds `timeline`, `can_cancel`, `messages` keys.
- **Callers**: `hpe_request_detail`.

### `_hpe_portal_form_prefill(self)`

- Returns `dict {input_name: str}` for the edit form (`date_from` as `YYYY-MM-DD`, `amount` as
  `'1250.50'`, empty string for empty values, `currency_id` as str id) plus the keys of
  `_hpe_behaviour_form_prefill()`.

### `_hpe_behaviour_form_values(self, request_type, employee)` (`@api.model`)

- Hook. Core: `{}`. Bridges return extra template values (plain dicts). The controllers merge the
  result into the form template values.

### `_hpe_behaviour_detail_rows(self)`

- Hook. Core: `[]`. Returns `[{'label': str, 'value': str}]`.

### `_hpe_behaviour_form_prefill(self)`

- Hook. Core: `{}`. Extra prefill for the edit form of bridge types.

### `_hpe_protected_fields(self)`

- Returns the `set` of field names that `write()` refuses outside `sudo()`: core returns
  `set(PROTECTED_FIELDS)`. Bridges extend (`res = super()...; res |= {...}`).

## 6. ORM overrides

- `write(self, vals)`, `unlink(self)`: guards of `data-model.md` §1.3. Messages: "You are not allowed
  to modify this request directly." and "Only draft or cancelled requests can be deleted."

## 7. Other models

### `hr.portal.request.type`

- `_compute_request_count(self)`: `self.env['hr.portal.request']._read_group([('type_id', 'in',
  self.ids)], ['type_id'], ['__count'])`; sets 0 for types without rows. Wrapped so that a user
  without read access on requests sees 0 (`check_access('read')` in a `try`, no sudo).
- `action_view_requests(self)`: public (smart button). Returns `{'type': 'ir.actions.act_window',
  'name': _("Requests"), 'res_model': 'hr.portal.request', 'view_mode': 'list,form', 'domain':
  [('type_id', 'in', self.ids)], 'context': {'create': False}}`.
- `write(self, vals)`: when `'company_id' in vals`, `sudo().env['hr.portal.request'].search_count(
  [('type_id', 'in', self.ids), ('company_id', '!=', vals['company_id'])], limit=1)` > 0 raises
  `UserError("The company of a request type that already has requests cannot be changed.")`
  (sudo comment: "count over all companies so that the guard cannot be bypassed by company
  rules").

### `hr.employee` (file `models/hr_employee.py`)

- `_hpe_service_tiles(self)`: `tiles = super()._hpe_service_tiles()`; appends
  `{'key': 'catalog', 'sequence': 60, 'title': _("Requests"), 'url': '/my/ess/catalog', 'icon':
  'fa-th-large', 'badge': returned or False}` where `returned = self.env['hr.portal.request']
  .sudo().search_count([('employee_id', '=', self.id), ('state', '=', 'returned')])` (sudo comment:
  "count of the employee's own returned requests; employees have no ACL on requests"). Called on
  the single resolved employee (`self.ensure_one()`).

## 8. Messages (fixed strings, all translatable, Arabic in release task of spec 017)

| Code | English text |
|---|---|
| fill | "Please fill in: %(fields)s." |
| fill_file | "Please add at least one file: %(label)s." |
| date_invalid | "%(label)s: enter a valid date." |
| date_order | "The end date cannot be before the start date." |
| date_past | "Dates in the past are not allowed for this request type." |
| date_future | "Dates more than two years ahead are not allowed." |
| date_max | "The date range cannot be longer than %(days)s days." |
| amount_range | "%(label)s: enter a number between %(min)s and %(max)s." |
| currency | "Choose one of the allowed currencies." |
| quantity_range | "%(label)s: enter a whole number between %(min)s and %(max)s." |
| too_long | "%(label)s is too long (%(max)s characters maximum)." |
| files_max | "You can attach at most %(max)s files." |
| upload | "This file type or size is not allowed." (when the spec 002 helper raises its own message, that message is shown instead) |
| unavailable | "This request type is no longer available to you." |
| submitted | "This request has already been submitted." |
| not_editable | "This request can no longer be edited." |
| lock | "This request is being updated by someone else. Reload the page and try again." |
| seq | "The request reference sequence is missing. Please contact HR." |
| flash saved | "Your draft was saved." |
| flash submitted | "Your request was submitted." |
| catalog empty | "No request types are available to you yet." |
