# Methods: Borrow item request type

All methods are in `addons/hr_portal_eg_request_equipment/models/`. Methods starting with `_` cannot be
called over RPC (`odoo/odoo/service/model.py:45-68`). Public `action_*` methods are RPC-callable buttons
and re-check permission themselves. Messages are fixed translated strings.

Common errors: `AccessError(_("You are not allowed to perform this action on this request."))`;
`UserError(_("This request is no longer waiting for this action. Reload the page."))` (wrong state).

## `maintenance.equipment` (file `maintenance_equipment.py`)

### `_hpe_borrow_domain(self, request_type)` (`@api.model`)

- **Inputs**: one `hr.portal.request.type` (sudo allowed) with behaviour `borrow_item`.
- **Returns**: the domain of `data-model.md` §3 (list). With no `borrow_category_ids` the domain contains
  `('category_id', 'in', [])` and so matches nothing.
- **Side effects**: none. **Callers**: `hr.portal.request.type._hpe_borrow_available_items`, `_hpe_borrow_check_item`.

### `_hpe_borrow_assign(self, employee, expected_return)`

- **Inputs**: `self` exactly one equipment; `employee` one `hr.employee`; `expected_return` a `date`
  (only used for the chatter note, the equipment has no field for it).
- **Behaviour** (all under `equipment = self.sudo()`, comment: "narrow write of the assignment fields;
  fulfilment users have no write ACL on equipment"):
  1. `equipment.lock_for_update()`; on `LockError` raise `UserError(_("This item is being updated by
     someone else. Try again in a moment."))`.
  2. `equipment.invalidate_recordset()`, then require: `active`, not `scrap_date`, `equipment_assign_to
     == 'employee'`, `not employee_id`, `not department_id`; otherwise `UserError(_("This item is no
     longer available. Use 'Cannot fulfil' to send the request back to HR."))`.
  3. `equipment.write({'equipment_assign_to': 'employee', 'employee_id': employee.id, 'department_id':
     False, 'assign_date': fields.Date.context_today(equipment)})`. Native `write` subscribes the
     employee's partner (`hr_maintenance/models/equipment.py:59-72`).
  4. `equipment.message_post(body=_("Lent to %(employee)s until %(date)s.", ...), subtype_xmlid='mail.mt_note')`.
- **Returns**: `True`. **Raises**: as above.
- **Callers**: `hr.portal.request._hpe_behaviour_on_done` only. Never exposed to routes.

### `_hpe_borrow_release(self, employee)`

- **Inputs**: one equipment, the employee the request belongs to.
- **Behaviour** (under `sudo()`, same comment): `lock_for_update()` (same `LockError` message as above);
  if `employee_id == employee`: `write({'employee_id': False, 'department_id': False, 'assign_date':
  False})` (keeps `equipment_assign_to = 'employee'`), unsubscribe the employee's partner
  (`message_unsubscribe(partner_ids=[employee.user_id.partner_id.id])` when the user exists), post the
  note "Returned by %(employee)s."; return `True`. Otherwise do nothing and return `False` (the item is
  assigned to someone else or already free).
- **Callers**: `hr.portal.request.action_borrow_confirm_return` only.

## `hr.portal.request.type` (file `hr_portal_request_type.py`)

### `_hpe_borrow_available_items(self, employee, exclude_request=None)`

- **Inputs**: one type; the employee resolved from the session; `exclude_request` a request recordset
  whose own hold must not count (used when re-checking the item of the request being edited).
- **Returns**: `maintenance.equipment` recordset (sudo, comment: "employees have no ACL on equipment; the
  caller already resolved the employee and the type eligibility"), ordered `category_id, name, id`:
  `search(equipment._hpe_borrow_domain(self) + [('id', 'not in', held_ids)])` where `held_ids` is
  `self.env['hr.portal.request'].sudo().search([('state', 'in', BORROW_OPEN_STATES),
  ('borrow_equipment_id', '!=', False), ('id', 'not in', exclude_request.ids)]).borrow_equipment_id.ids`.
  Returns an empty recordset when `self.behaviour != 'borrow_item'` or the type is not eligible for
  `employee` (`_hpe_is_eligible`).
- **Callers**: `_hpe_portal_borrow_groups`, `hr.portal.request._hpe_behaviour_parse`,
  `_hpe_behaviour_check_submit`.

### `_hpe_portal_borrow_groups(self, employee, exclude_request=None)`

- **Returns**: plain list for the template, grouped by category in category order:

```python
[{'category_id': 4, 'category_name': 'Loan pool',
  'items': [{'id': 21, 'name': 'Loan laptop 01', 'model': 'ThinkPad T14'}, ...]}]
```

  `model` is `equipment.model or ''`. No other equipment value is ever returned (no serial, cost,
  vendor, note, owner).
- **Callers**: `hr.portal.request._hpe_behaviour_form_values`.

## `hr.portal.request` (file `hr_portal_request.py`)

### Behaviour hooks (override of spec 013 hooks, always `res = super()...` then act only for `borrow_item`)

| Hook | Signature | Behaviour |
|---|---|---|
| `_hpe_behaviour_form_values` | `(self, request_type, employee)` `@api.model` | adds `{'borrow_groups': request_type._hpe_portal_borrow_groups(employee), 'borrow_has_items': bool}` |
| `_hpe_behaviour_parse` | `(self, request_type, employee, post, for_submit)` `@api.model` | reads only `post.get('borrow_equipment_id')`; empty: required on submit (`UserError(_("Please fill in: Item."))`), else no item; otherwise `parse_int(value, 1, 2**31 - 1)` (invalid: `UserError(_("Choose one of the available items."))`), then the id must be in `request_type._hpe_borrow_available_items(employee, exclude_request=<the request being edited, passed in context key 'hpe_exclude_request_id'>)` else the same message; returns `{'borrow_equipment_id': id, 'borrow_item_name': equipment.name, 'borrow_state': 'requested'}` (sudo read of the name), or `{'borrow_equipment_id': False, 'borrow_item_name': False, 'borrow_state': 'requested'}` when empty. Also enforces `date_to >= today in the employee timezone` (`UserError(_("The return date cannot be in the past."))`) when `date_to` is in `post` and `date_to` is required |
| `_hpe_behaviour_check_submit` | `(self)` | `ensure_one()`; locks the equipment row (`equipment.sudo().lock_for_update()`, `LockError` -> `UserError(_("This item is being updated by someone else. Try again in a moment."))`), then re-checks that the item is in `_hpe_borrow_available_items(employee, exclude_request=self)`; failure: `UserError(_("This item was just requested by someone else. Choose another item."))`. Empty item: `UserError(_("Please fill in: Item."))`. Order: this hook runs inside `_hpe_submit()` after the request row lock, so a double submit is already stopped by the state check |
| `_hpe_behaviour_on_approved` | `(self)` | internal note only: when the item is no longer available post "The item is no longer available; fulfilment will have to send the request back." (`mail.mt_note`); never raises |
| `_hpe_behaviour_on_done` | `(self)` | `ensure_one()`; calls `equipment._hpe_borrow_assign(employee, date_to)`; writes (under `self.sudo()`, comment: "protected borrow fields") `borrow_state='with_employee'`, `borrow_expected_return=date_to`, `borrow_assigned_date=today`, `borrow_item_name=equipment.name`; closes nothing else. A `UserError` rolls back the whole "Mark done" |
| `_hpe_behaviour_detail_rows` | `(self)` | returns the rows list of spec 013 plus, for `borrow_item`: `{'label': _('Item'), 'value': borrow_item_name}`, `{'label': _('Borrow status'), 'value': <selection label>}`, `{'label': _('Return by'), 'value': <date formatted with the user lang>}` when set, `{'label': _('Returned on'), 'value': ...}` when set |
| `_hpe_protected_fields` | `(self)` | `super() | BORROW_PROTECTED_FIELDS` |

### `_hpe_portal_detail_values(self)` (override)

- `res = super()`; for `borrow_item` adds `borrow_can_request_return` (`state == 'done' and borrow_state
  == 'with_employee'`), `borrow_return_requested` (`borrow_state == 'return_requested'`),
  `borrow_overdue` (`borrow_is_overdue`). Plain booleans only.

### `_hpe_borrow_request_return(self, employee)`

- **Inputs**: one request; the employee resolved from the session by the controller.
- **Checks**: `self.employee_id == employee` else `AccessError`; `behaviour == 'borrow_item'`;
  `state == 'done'`. `self._hpe_lock()` (spec 014) before reading `borrow_state`.
  `borrow_state == 'return_requested'`: `UserError(_("A return was already requested for this item."))`;
  `borrow_state != 'with_employee'`: `UserError(_("A return cannot be requested for this item."))`.
- **Effects** (under `self.sudo()`, comment: "protected borrow fields and activities for internal users;
  employee already checked"): `borrow_state='return_requested'`, `borrow_return_requested_at=now`;
  `_hpe_close_activities('hr_portal_eg_request_equipment.mail_act_hpe_borrow_overdue')`; one activity
  `mail_act_hpe_borrow_return` per user of `self._hpe_borrow_team_users()` with `date_deadline = today + 2`
  and note "<employee> wants to return <item>."; internal note in the chatter.
- **Returns**: `True`. **Callers**: route `hpe_request_return_item` only.

### `_hpe_borrow_team_users(self)`

- Returns `self.fulfilment_user_ids` filtered to active internal users; when empty, the HR officers
  (`self._hpe_hr_officer_users()` of spec 014). Never empty for an approved request (a borrow type needs
  a fulfilment team, and the officers are the fallback).

### `action_borrow_confirm_return(self)` (public button)

- **Who**: a user in `fulfilment_user_ids` or in `hr_portal_eg.group_hpe_officer`
  (`self.env.user in self.fulfilment_user_ids or self.env.user.has_group('hr_portal_eg.group_hpe_officer')`);
  otherwise `AccessError`.
- **Checks**: `ensure_one()`, `_hpe_lock()`, `behaviour == 'borrow_item'`, `state == 'done'`,
  `borrow_state in ('with_employee', 'return_requested')`, else `UserError` (wrong state message).
- **Effects** (`self.sudo()`, comment: "protected borrow fields; permission checked above"): release with
  `equipment._hpe_borrow_release(employee)` (when `borrow_equipment_id` exists); if it returns `False`
  an internal note "The item is no longer assigned to this employee; the equipment record was left
  unchanged."; set `borrow_state='returned'`, `borrow_returned_at=now`, `borrow_returned_by_id=env.user`;
  close both borrow activities (`activity_unlink` for others, `activity_feedback` for the confirming
  user: `mail/models/mail_activity_mixin.py:475-491`); `_hpe_notify_employee(_("Your return of %(item)s
  was recorded. Thank you.", item=borrow_item_name))` (spec 015).
- **Returns**: `True`.

### `_cron_borrow_overdue_reminders(self, batch_size=REMINDER_BATCH_SIZE)` (`@api.model`)

- **Who**: the cron user (`base.user_root`); an underscore method.
- **Domain**: `[('behaviour', '=', 'borrow_item'), ('state', '=', 'done'), ('borrow_state', '=',
  'with_employee'), ('borrow_expected_return', '<', today), '|', ('borrow_last_reminder_date', '=',
  False), ('borrow_last_reminder_date', '<=', today - 3 days)]`, `today = fields.Date.context_today(self)`.
- **Loop**: `batch = search(domain, limit=batch_size, order='borrow_expected_return, id')`; stop when
  empty. For each batch: `locked = batch.try_lock_for_update()` (skips rows in use,
  `odoo/odoo/orm/models.py` `try_lock_for_update`); for each locked request inside
  `with self.env.cr.savepoint()` and `try/except Exception` that logs
  `_logger.exception("Borrow reminder failed for request %s", request.id)` and continues: public message to
  the employee `_hpe_notify_employee(_("The item %(item)s was due back on %(date)s. Please return it as
  soon as possible.", ...))`, one `mail_act_hpe_borrow_overdue` activity per team user who has none open
  of that type on this request, then `borrow_last_reminder_date = today`. After each batch call
  `self.env['ir.cron']._commit_progress(len(batch))` (`odoo/addons/base/models/ir_cron.py:846`; when it
  returns a remaining time `<= 0`, stop). A failing request still gets its reminder date set in a second
  savepoint so it is not retried every run of the same day (idempotence).
- **Returns**: `None`. **Idempotence**: a second run the same day finds nothing (the date is today).

### `_search_borrow_is_overdue(self, operator, value)`

- Supports `=` and `!=` with a boolean `value`; returns the domain of the compute condition (or its
  negation). For any other operator it returns `[(1, '=', 0)]` (matches nothing).

## Wizards

None. "Confirm Return" is a one-click button with the browser confirmation `confirm="Confirm that the
item was returned?"` (translatable).
