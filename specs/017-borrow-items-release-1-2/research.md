# Research: Borrow item request type and release 1.2

Source checked: Odoo 19.0 Community in WSL `~/odoo_projects/odoo-real-estate-eg/odoo-src/odoo`
(`addons/` for apps, `odoo/` for the framework; see G-GEN-011 for the commit). Paths below are relative to
`odoo-src/odoo/addons/` unless they start with `odoo/odoo/`.

## Decisions

### D1. What "available" means

- **Decision**: an item is lendable when it is active, not scrapped, of the type's company, in a lendable
  category, "Used by: Employee" with no employee and no department, and not held by another open request.
- **Rationale**: `hr_maintenance` has no availability flag; assignment is the pair `equipment_assign_to` +
  `employee_id` / `department_id`, and its default is `employee` (so a new unassigned item is
  `equipment_assign_to = 'employee'`, `employee_id = False`). "Department" and "Other" mean the item is in
  use or not a pool item.
- **Alternatives**: "no employee" only (would lend department equipment); a custom availability boolean
  (duplicates native data and drifts).

### D2. Empty lendable categories lend nothing

- **Decision**: a borrow type lends only from `borrow_category_ids`; empty means nothing (and an active
  type cannot be saved empty).
- **Rationale**: secure by default; the pool must be chosen on purpose, so servers or vehicles are never
  exposed to every employee. Alternative "empty = all categories" rejected for that reason (G-L3-041).

### D3. Soft hold plus hard check, no calendar

- **Decision**: an item requested in an open request (`submitted`, `in_approval`, `approved`,
  `in_fulfilment`) is hidden from others; a partial unique index enforces it; the physical state is
  re-checked at handover. Drafts hold nothing.
- **Rationale**: approval can take days; without a hold two employees would wait for the same laptop and
  one would fail at handover. A hold is cheap (one query) and enforced by the database. A calendar of
  periods is a much bigger feature (G-L3-042).
- **Alternatives**: no reservation (late failures); writing a reservation on `maintenance.equipment`
  (touches a native model and its record, needs sudo at submission).

### D4. Borrow status in fields, not in new request states

- **Decision**: the request is `done` at handover; `borrow_state` (`requested`, `with_employee`,
  `return_requested`, `returned`) tracks the loan.
- **Rationale**: brief §9 fixes the states; spec 015 maps portal statuses from them; adding states would
  change 007/014/015 and the My Requests mapping. The loan is a property of this behaviour only (G-L3-040).
- **Alternatives**: states `lent` and `returned` (cross-spec change); a separate loan model (more tables for
  a one-to-one relation).

### D5. Assignment happens in the "Mark done" transaction

- **Decision**: `_hpe_behaviour_on_done()` (hook of design §12) calls the narrow equipment method that locks
  and checks the row, so either the request is done and the item assigned, or neither.
- **Rationale**: the fulfilment user has no write access to equipment; the narrow sudo method writes only the
  assignment fields (brief §6.3, §6.7). Failure raises `UserError`, rolling back the transition.

### D6. Return flow: employee asks, team confirms

- **Decision**: the employee's route only flags `return_requested` and creates to-dos; only fulfilment
  members and officers unassign the item.
- **Rationale**: the item is physical; a return exists when someone has it in hand. An employee must not
  be able to free an item by a click.

### D7. Overdue reminders with a date column, not a log table

- **Decision**: `borrow_last_reminder_date` (Date) on the request, interval 3 days, batches of 100, one
  savepoint per request, `_commit_progress` between batches.
- **Rationale**: idempotence needs one value per request; a log table is not needed. `ir.cron` of Odoo 19
  offers `_commit_progress` for batches (`odoo/odoo/addons/base/models/ir_cron.py:846`).

### D8. Display snapshot of the item name

- **Decision**: store `borrow_item_name` (equipment `name`, not `display_name`) on the request.
- **Rationale**: fulfilment users and employees cannot always read the equipment (follower rule only,
  `maintenance/security/maintenance.xml:28-33`); the native `display_name` appends the serial number
  (`maintenance/models/maintenance.py:122-126`), which must not reach the employee.

### D9. Release: per-addon versions, scripted upgrade test, approval gate

- **Decision**: all three level 3 addons are new (`19.0.1.2.0`); older addons are bumped only when their
  files changed since `v1.1.0`; the upgrade test installs the level 3 addons on a database created from the
  `v1.1.0` tree and asserts the 1.1 data; publishing needs the author's written approval.
- **Rationale**: conventions §8 and implementation guide §6.4; brief §1 (public Apps Store listing is a
  goal, but it must never happen by accident).

## Verified Odoo 19 facts

| Fact | Source |
|---|---|
| `maintenance.equipment` is `_inherit = ['mail.thread', 'mail.activity.mixin', 'maintenance.mixin']`, `_check_company_auto = True` | `maintenance/models/maintenance.py:111-114` |
| `maintenance.mixin` defines `company_id` (inherited by equipment) | `maintenance/models/maintenance.py:70-74` |
| Equipment fields: `name` (Char, required, translate), `active`, `owner_user_id`, `category_id`, `serial_no` (unique), `assign_date`, `cost`, `note`, `scrap_date`, `maintenance_ids` | `maintenance/models/maintenance.py:131-146` |
| `display_name` of equipment is `name/serial_no` when a serial exists | `maintenance/models/maintenance.py:122-126` |
| `maintenance.equipment.category` model with `name`, `company_id`, `equipment_ids` (one2many on `category_id`) | `maintenance/models/maintenance.py:24`, `36`, `41` |
| `hr_maintenance` adds `employee_id` (compute, store, readonly=False, tracking), `department_id`, `equipment_assign_to` (`department` / `employee` / `other`, required, default `employee`), `assign_date` (compute, store, readonly=False) | `hr_maintenance/models/equipment.py:9-19` |
| `_compute_equipment_assign` depends on `equipment_assign_to` and sets `assign_date` to today | `hr_maintenance/models/equipment.py:30-42` |
| Equipment `write()` subscribes the employee's user partner when `employee_id` is written | `hr_maintenance/models/equipment.py:59-72` |
| `hr.employee.equipment_ids` (one2many `employee_id`, group `hr.group_hr_user`), `equipment_count` | `hr_maintenance/models/hr_employee.py:7-8` |
| Equipment ACL: `base.group_user` read only; `group_equipment_manager` full; category likewise | `maintenance/security/ir.model.access.csv:2-3`, `5-6` |
| Equipment rules: users see equipment they follow; managers all; company rule `company_id in company_ids + [False]` | `maintenance/security/maintenance.xml:28-33`, `42-47`, `55-59` |
| HR officer groups imply `maintenance.group_equipment_manager` | `hr_maintenance/security/equipment.xml:5` |
| `res.users._is_internal()` | `odoo/odoo/addons/base/models/res_users.py:1171` |
| `lock_for_update()` raises `LockError` (`FOR UPDATE SKIP LOCKED`, count check); `try_lock_for_update()` returns the lockable subset; both `@api.private` | `odoo/odoo/orm/models.py:5583-5603` (and the following method) |
| `LockError(UserError)`, HTTP 409 | `odoo/odoo/exceptions.py:109-117` |
| `models.UniqueIndex(definition, message)` with partial `WHERE` | `odoo/odoo/orm/table_objects.py:185-200`; used in `hr/models/hr_version.py:202-205` |
| `ir.cron` fields `active`, `interval_number`, `interval_type`, `nextcall`, `priority` | `odoo/odoo/addons/base/models/ir_cron.py:111-120` |
| `ir.cron._commit_progress(processed, remaining, deactivate)` returns remaining time; plain commit outside a cron | `odoo/odoo/addons/base/models/ir_cron.py:846-880` |
| `ir.cron` XML with `model_id`, `state` `code`, `code`, `interval_number`, `interval_type` | `hr_attendance/data/hr_attendance_data.xml:4-11`; `hr_holidays/data/ir_cron_data.xml:4` |
| `mail.activity.type` fields `name`, `delay_count`, `icon`, `res_model`, `category`, `summary` | `mail/models/mail_activity_type.py:27-68` |
| `activity_schedule(act_type_xmlid, date_deadline, summary, note, **act_values)`, `activity_feedback`, `activity_unlink` | `mail/models/mail_activity_mixin.py:373`, `475`, `491` |
| `message_post(..., subtype_xmlid=...)` | `mail/models/mail_thread.py:2205-2208` |
| `hr.employee._get_tz()` (calendar tz, employee tz, company calendar tz, UTC) | `hr/models/hr_employee.py:1580-1585` |
| Test helpers, `RPC` private-method rule, `@api.private` | `odoo/odoo/service/model.py:45-68` (ref §2) |
| Odoo 19 CLI `i18n export` writes into the module `i18n/` folder; `-l` matches iso_code or code | `odoo/odoo/cli/i18n.py:129-151` (conventions §9) |

## Facts not verifiable here

| Item | Owner | Handling |
|---|---|---|
| Names of the custody-acknowledgement fields on `maintenance.equipment` | 010 (spec text is a placeholder) | this addon never writes them (G-L3-043) |
| Hook contract names (`_hpe_behaviour_*`, `_hpe_protected_fields`, `_hpe_lock`, `_hpe_notify_employee`, `_hpe_close_activities`, `_hpe_hr_officer_users`, `fulfilment_user_ids`) | 013-015 (design notes) | used exactly as in `design.md` §4 and §12 |
| Variable names inside spec 013 templates (`type_values`, `form_values`, `post`, `detail`, `request_id`) | 013 | G-L3-045 |
| Whether `web_read` of a many2one to equipment works for a user without read access | native | UNVERIFIED; avoided by showing `borrow_item_name` and restricting the many2one to officers |
| Tag `v1.1.0` and the `make` targets `i18n`, `upgrade-test` | 011 / 001 | `make upgrade-test` and `make i18n` are created by this spec (T040, T036); the tag is created by spec 011 (G-L3-049) |
