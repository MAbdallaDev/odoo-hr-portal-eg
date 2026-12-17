# Research: Request submission from the portal catalog

Source checked: Odoo 19.0 Community, `odoo-src/odoo` at commit `64caf95d` (2026-12-02). Paths: apps
relative to `odoo-src/odoo/addons/`, framework paths start with `odoo/odoo/` (convention of
`docs/odoo19-reference.md`, cited as "ref §n"). Spec 012's research (`specs/012-request-types/
research.md`) is not repeated.

## Decisions

### D1. Employee request records are written only by narrow `sudo()` methods

- **Decision**: no ACL for employees and none that grants create or write to anyone; the controller
  resolves the employee and the owner, then calls `_hpe_portal_create` / `_hpe_portal_update` which
  run on `sudo()`.
- **Rationale**: brief §6.3 and §6.7; a write ACL for portal users would let RPC callers set `state`.
- **Alternatives**: ACL create/write for `group_hpe_employee` with a rule on `employee_id.user_id`
  (rejected: field-level protection would depend on a `write()` override alone and brief §6.3 forbids
  portal write access on models that have workflow state).

### D2. One savepoint per portal operation

- **Decision**: `_hpe_portal_create` and `_hpe_portal_update` wrap their work in
  `with self.env.cr.savepoint():`.
- **Rationale**: FR-012 (no trace after a failed submission). The HTTP controller can then render an
  error form in the same request: without a savepoint the cursor would hold half-written rows until
  the whole request rolled back.
- **Alternatives**: raising and letting Odoo roll back the whole request (cannot then render the
  form from the same cursor without a second request; the error would have to travel in the URL,
  which brief §6.12 forbids).

### D3. Parse by the visible field list

- **Decision**: `_hpe_parse_portal_values` iterates `type._hpe_portal_form_fields()` and reads the
  `inputs` of each entry from the `post` dict.
- **Rationale**: FR-005; hidden fields and unknown parameters are structurally unreachable.
- **Alternatives**: parsing every known input and dropping hidden ones afterwards (one forgotten
  `if` would store hidden values).

### D4. Dates are parsed server-side in the employee timezone

- **Decision**: "today" for the past-date rule is `datetime.now(pytz.timezone(tz)).date()` with
  `tz = employee._get_tz()`; stored dates are plain `Date` values.
- **Rationale**: brief §6.8. A server in UTC would reject "today" for an employee in Cairo after
  22:00 UTC. G-L3-017 notes that `_get_tz()` prefers the work calendar timezone.
- **Alternatives**: browser timezone (client controlled, rejected).

### D5. Numbers and uploads reuse the spec 002 helpers, with a pre-check for integers

- **Decision**: `parse_float`, `parse_int`, `parse_date`, `validate_upload` from
  `hr_portal_eg.tools.validation`; the quantity input is first matched against `^[0-9]{1,9}$`.
- **Rationale**: single place for finite-number and MIME logic (brief §12); the regex does not rely on
  the unspecified integer semantics of `parse_int` (G-L3-022).
- **Alternatives**: local parsing code (duplicates the helpers).

### D6. Reference numbers from `ir.sequence`

- **Decision**: `next_by_code('hr.portal.request')` on a `sudo()` env with the employee's company.
- **Rationale**: native, atomic (PostgreSQL sequence for the standard implementation), per-company
  capable. The year prefix uses the interpolation `%(year)s`.
- **Alternatives**: counting existing rows (race conditions), a custom counter table (needless).

### D7. Request files are served through the request, not the chatter

- **Decision**: files uploaded by the employee are `ir.attachment` rows linked with `res_model`,
  `res_id` and the many2many `attachment_ids`; download route 9 of `contracts/routes.md`.
- **Rationale**: they are part of the request data, not messages; brief §6.9 applies to chatter
  attachments only (G-L3-009).
- **Alternatives**: posting the files as a message (would make every upload a visible conversation
  entry and tie edit/remove to messages).

### D8. Detail page values built in the model

- **Decision**: `_hpe_portal_detail_values()` returns formatted plain values (dates and amounts
  formatted with Odoo's `format_date` / `format_amount`).
- **Rationale**: templates never receive a recordset (brief §6.7); one place for later specs to extend.

### D9. Errors re-render with HTTP 200

- **Decision**: form errors are shown inline with status 200; 404 only for unknown or foreign ids.
- **Rationale**: simplest for plain HTML forms; the employee keeps typed values; same behaviour with
  JavaScript disabled.
- **Alternatives**: 422 responses (no benefit without client scripting), flash redirect (loses the
  typed values).

## Verified Odoo 19 facts

| Fact | Source |
|---|---|
| `ir.sequence.next_by_code(sequence_code, sequence_date=None)` uses the sequence of the current company or the shared one; returns `False` when none exists; starts with `self.browse().check_access('read')` (so it needs `sudo()` for employees) | `odoo/odoo/addons/base/models/ir_sequence.py:286-297` |
| Sequence fields `prefix`, `padding`; prefix interpolation keys `year`, `month`, `day`, `y`, ... (`%(year)s` = `%Y`) | `ir_sequence.py:138`, `147`, `226` |
| `lock_for_update()` raises `LockError` at once if a row is already locked (no wait) | `odoo/odoo/orm/models.py:5583-5608` |
| `LockError(UserError)` | `odoo/odoo/exceptions.py:109` |
| `request.not_found(description=None)` | `odoo/odoo/http.py:2169` |
| `request.redirect(location, code=303, local=True)` | `odoo/odoo/http.py:2176` |
| `request.render(template, qcontext=None, lazy=True, **kw)` | `odoo/odoo/http.py:2192` |
| `request.csrf_token(time_limit=None)`; CSRF checked on non-safe methods from the `csrf_token` parameter | `odoo/odoo/http.py:2010`; ref §2 (`2568-2578`) |
| Uploaded files are read with `request.httprequest.files.getlist('<name>')` (example in the framework) | `web/controllers/binary.py:221` |
| `ir.binary._get_stream_from(record, field_name='raw', filename=None, filename_field='name', mimetype=None, default_mimetype='application/octet-stream')` | `odoo/odoo/addons/base/models/ir_binary.py:98-112` |
| `ir.binary._get_image_stream_from(record, field_name='raw', ..., placeholder=None, width=0, height=0, crop=False, quality=0)` | `ir_binary.py:166-170` |
| `odoo.http.Stream`, `Stream.from_binary_field`, `Stream.get_response(...)` | `odoo/odoo/http.py:513`, `575`, `612` |
| `mail.thread.message_subscribe` (public, checks access) and `_message_subscribe(partner_ids, subtype_ids, customer_ids)` (private, no check) | `mail/models/mail_thread.py:4648`, `4672` |
| `_mail_post_access` class attribute (default `'write'`) | `mail/models/mail_thread.py:132` |
| `message_post` is keyword-only; default type `notification` (ref §9) | `mail/models/mail_thread.py:2205` |
| `mail.activity.mixin`: `activity_schedule`, `activity_feedback`, `activity_unlink` (used by 014) | `mail/models/mail_activity_mixin.py:373`, `475`, `491` |
| `ir.attachment` fields `res_model`, `res_id` (`Many2oneReference`), `access_token` (`groups="base.group_user"`) | `ir_attachment.py:457-459`, `469` |
| `ir.attachment._check_access`: with `res_model`/`res_id` the attachment is accessible iff the linked record is accessible | `ir_attachment.py:515-575` |
| `ir.attachment.create` accepts `raw` and sniffs the mimetype from content | `ir_attachment.py:780`; ref §9 (`354`, `419`) |
| `hr.employee._get_tz()` returns the work calendar tz, else employee tz, else company calendar tz, else `'UTC'` | `hr/models/hr_employee.py:1580-1585` |
| `odoo.tools.misc.format_date`, `format_datetime`, `format_amount(env, amount, currency, lang_code=None, trailing_zeroes=True)` | `odoo/odoo/tools/misc.py:1417`, `1480`, `1640` |
| Many2one path in a record-rule domain is searched on the comodel with its access rules (no bypass unless the field has `bypass_search_access`) | `odoo/odoo/orm/domains.py:1002` |
| `portal.portal_layout`, `portal.portal_my_home` templates; `CustomerPortal._prepare_home_portal_values(counters)`; route `/my` | `portal/views/portal_templates.xml:144`, `204`; `portal/controllers/portal.py:166`, `184` |
| Test helpers `new_test_user`, `HttpCase.url_open`, `authenticate`, `make_jsonrpc_request` | `odoo/odoo/tests/common.py:195`, `2357`, `2393`, `2643` |
| `RPC` rejects methods starting with `_` | `odoo/odoo/service/model.py:45-68` (spec 012 research) |
| `fields.Monetary` with `currency_field` (ref §1) | ref §1 |
| `models.Constraint`, `_check_company_auto`, `check_company=True` (spec 012 research) | `odoo/odoo/orm/table_objects.py:79`, `odoo/odoo/orm/models.py:451`, `4015` |

## Facts not verifiable here (contracts of other specs)

| Item | Owner | Handling |
|---|---|---|
| `hr.portal.chatter.mixin` abstract model | 008 | Inherited by name (brief §12); if 008's mixin is not installed the addon cannot load, which is correct (it is part of `hr_portal_eg`) |
| `HrPortal._hpe_employee_or_redirect()`, `_hpe_render(template, values, page_key)` (the method pops `employee` from `values`, per `docs/architecture.md` §4.5) | 002 | Used as documented; UNVERIFIED until 002 is implemented (G-L3-022 style assumption) |
| `tools.validation.parse_int(value, minimum, maximum)` signature | 002 | G-L3-022 |
| Message texts of `validate_upload` | 002 | Shown as is |
| Service tile `sequence` values used by other addons (60 chosen here, free slot) | 002/006 | G-L3-021 (tile order and icon) |
| `hr.employee.hpe_portal_enabled`, `_hpe_service_tiles()` | 002/006 | brief §12 |
| Record-rule evaluation for `employee_id.user_id` with restricted `hr.employee` rules | core HR | UNVERIFIED for customised access rules; test `test_internal_user_sees_own_request` |
