# Data Model: Borrow item request type

Addon `hr_portal_eg_request_equipment`. No new table. It extends three existing models (two of its own
level, one native) and adds one relation table, two activity types and one cron. Field names are final.

## 1. `hr.portal.request.type` (extension)

File `addons/hr_portal_eg_request_equipment/models/hr_portal_request_type.py`,
`class HrPortalRequestType(models.Model): _inherit = 'hr.portal.request.type'`.

| Field | Type | Attributes |
|---|---|---|
| `behaviour` | Selection | `selection_add=[('borrow_item', 'Borrow item')]`, `ondelete={'borrow_item': 'set default'}` |
| `borrow_category_ids` | Many2many `maintenance.equipment.category` | relation `hr_portal_request_type_borrow_category_rel`, columns `type_id`, `category_id`; string "Lendable Categories", help "Equipment in these categories can be borrowed through this request type. Empty: nothing can be borrowed." |

Python constraint `_check_borrow_config` (`@api.constrains('behaviour', 'active', 'borrow_category_ids',
'date_range_mode', 'item_mode', 'fulfilment_mode')`), for each record with `behaviour == 'borrow_item'`:

| Rule | Message (`ValidationError`) |
|---|---|
| `active` and no `borrow_category_ids` | "Select at least one equipment category to lend." |
| `date_range_mode != 'required'` | "A borrow item type needs the date range to be required (it is the borrow period)." |
| `item_mode != 'hidden'` | "The generic item field must be hidden: the borrow item list replaces it." |
| `fulfilment_mode == 'none'` | "A borrow item type needs a fulfilment team: the team hands the item over." |

The constraint is checked on active and inactive types except the first rule (inactive types may have no
category yet, so HR can build the type in steps). `allow_cancel_until` has no restriction: a done request
cannot be cancelled in any case (spec 015), and nothing is assigned before "Done".

## 2. `hr.portal.request` (extension)

File `addons/hr_portal_eg_request_equipment/models/hr_portal_request.py`,
`class HrPortalRequest(models.Model): _inherit = 'hr.portal.request'`.

Constants (module level): `BORROW_STATES = [('requested', 'Requested'), ('with_employee', 'With the
employee'), ('return_requested', 'Return requested'), ('returned', 'Returned')]`,
`BORROW_OPEN_STATES = ('submitted', 'in_approval', 'approved', 'in_fulfilment')` (request states that
hold an item), `REMINDER_INTERVAL_DAYS = 3`, `REMINDER_BATCH_SIZE = 100`,
`BORROW_PROTECTED_FIELDS = frozenset({'borrow_equipment_id', 'borrow_item_name', 'borrow_state',
'borrow_expected_return', 'borrow_assigned_date', 'borrow_return_requested_at', 'borrow_returned_at',
'borrow_returned_by_id', 'borrow_last_reminder_date'})`.

| Field | Type | Attributes |
|---|---|---|
| `borrow_equipment_id` | Many2one `maintenance.equipment` | `ondelete='restrict'`, `index='btree_not_null'`, `copy=False`, `check_company=True`, `tracking=True`, string "Borrowed Item"; `groups` none (the form shows it only to officers, see views) |
| `borrow_item_name` | Char | `copy=False`, string "Item"; snapshot of `equipment.name` (never `display_name`, which appends the serial number) taken at submission and at handover; shown to everyone who can read the request (so the equipment record need not be readable) |
| `borrow_state` | Selection `BORROW_STATES` | `copy=False`, `tracking=True`, string "Borrow Status"; set to `requested` by `_hpe_behaviour_parse`; empty on non-borrow requests |
| `borrow_expected_return` | Date | `copy=False`, string "Expected Return" (set at handover from `date_to`) |
| `borrow_assigned_date` | Date | `copy=False`, string "Handed Over On" |
| `borrow_return_requested_at` | Datetime | `copy=False` |
| `borrow_returned_at` | Datetime | `copy=False`, string "Returned On" |
| `borrow_returned_by_id` | Many2one `res.users` | `copy=False`, `ondelete='set null'` |
| `borrow_last_reminder_date` | Date | `copy=False` |
| `borrow_is_overdue` | Boolean | `compute='_compute_borrow_is_overdue'`, `search='_search_borrow_is_overdue'` (not stored): `borrow_state == 'with_employee' and borrow_expected_return and borrow_expected_return < fields.Date.context_today(self)`; search operators `=`/`!=` with a boolean, domain built from the same condition |

`_compute_borrow_is_overdue` depends on `borrow_state`, `borrow_expected_return`.

### 2.1 Indexes and constraints

```python
_borrow_open_item_uniq = models.UniqueIndex(
    "(borrow_equipment_id) WHERE borrow_equipment_id IS NOT NULL "
    "AND state IN ('submitted', 'in_approval', 'approved', 'in_fulfilment')",
    'This item was just requested by someone else. Choose another item.',
)
_borrow_lent_item_uniq = models.UniqueIndex(
    "(borrow_equipment_id) WHERE borrow_state IN ('with_employee', 'return_requested')",
    'This item is already lent in another request.',
)
```

`models.UniqueIndex(definition, message)`: `odoo/odoo/orm/table_objects.py:185-192`; example
`hr/models/hr_version.py:202`. The first index is the hard guarantee of the soft hold (a draft or a
returned request holds nothing). The second prevents two requests from lending the same item.

Python constraint `_check_borrow_request` (`@api.constrains('behaviour', 'borrow_equipment_id',
'borrow_state')`): when `behaviour == 'borrow_item'` and `state != 'draft'` the item must be set (message
"Please fill in: Item." is raised earlier by the parse hook, this is a last line of defence with the same
text); when `borrow_equipment_id` is set, `borrow_equipment_id.company_id == company_id` (message
"The item belongs to another company.").

### 2.2 State mapping

The request states of brief §9 are unchanged. A borrow request is `done` as soon as the team hands the
item over; the borrow status then tells the rest:

```text
(parse)            borrow_state = 'requested'      request: draft ... in_fulfilment
_hpe_behaviour_on_done  -> 'with_employee'          request: done
_hpe_borrow_request_return -> 'return_requested'    request: done
action_borrow_confirm_return -> 'returned'          request: done
```

The portal status (`portal_status`) of the request stays `done` throughout; the detail page adds the
borrow rows. Requests refused, cancelled or returned to the employee keep `borrow_state = 'requested'`
(meaningless, ignored; the hold ends because the request state leaves `BORROW_OPEN_STATES`).

### 2.3 Protected fields

`_hpe_protected_fields()` returns `super()._hpe_protected_fields() | BORROW_PROTECTED_FIELDS`, so a write
of these fields without `env.su` raises `AccessError` (rule of spec 013).

## 3. `maintenance.equipment` (native, extension)

File `addons/hr_portal_eg_request_equipment/models/maintenance_equipment.py`,
`class MaintenanceEquipment(models.Model): _inherit = 'maintenance.equipment'`. No new field. Only
methods (`contracts/methods.md`): `_hpe_borrow_domain`, `_hpe_borrow_assign`, `_hpe_borrow_release`.

Native fields used (see `research.md`): `active`, `scrap_date`, `company_id`, `category_id`, `name`,
`model`, `display_name`, `equipment_assign_to`, `employee_id`, `department_id`, `assign_date`.

"Available" (domain of `_hpe_borrow_domain(request_type)`):

```python
[('active', '=', True), ('scrap_date', '=', False),
 ('company_id', '=', request_type.company_id.id),
 ('category_id', 'in', request_type.borrow_category_ids.ids),
 ('equipment_assign_to', '=', 'employee'),
 ('employee_id', '=', False), ('department_id', '=', False)]
```

plus "not held": `id not in` the `borrow_equipment_id` of requests in `BORROW_OPEN_STATES` (searched in
`hr.portal.request.type._hpe_borrow_available_items`).

## 4. Activity types (`data/mail_activity_type_data.xml`, `noupdate="1"`)

| XML id | Name | Summary | Icon | `res_model` | `delay_count` | Created by |
|---|---|---|---|---|---|---|
| `mail_act_hpe_borrow_return` | Collect the borrowed item | Collect the borrowed item | `fa-undo` | `hr.portal.request` | 2 (days) | `_hpe_borrow_request_return` |
| `mail_act_hpe_borrow_overdue` | Borrowed item overdue | Borrowed item overdue | `fa-clock-o` | `hr.portal.request` | 0 | cron |

Both have `category` default (not `upload_file`); fields: `mail/models/mail_activity_type.py:27-68`.

## 5. Cron (`data/ir_cron_data.xml`)

| XML id | Name | Model | Code | Interval | User |
|---|---|---|---|---|---|
| `ir_cron_hpe_borrow_overdue` | Borrowed items: send overdue reminders | `hr.portal.request` (`model_hr_portal_request`) | `model._cron_borrow_overdue_reminders()` | 1 day | `base.user_root` |

`state` `code`; fields `name`, `model_id`, `state`, `code`, `interval_number`, `interval_type`, `user_id`
as in `hr_attendance/data/hr_attendance_data.xml:4-11`.

## 6. Access rights and record rules

- No new model, so no `ir.model.access.csv` file. Nothing is granted to `group_hpe_employee` or
  `base.group_portal`.
- Equipment: fulfilment users are plain internal users with read through the follower rule only
  (`maintenance/security/maintenance.xml:28-33`) and no write ACL (`maintenance/security/ir.model.access.csv:2`).
  All equipment writes of this addon run in `_hpe_borrow_assign` / `_hpe_borrow_release` under `sudo()`
  after permission checks of the caller. HR officers have `maintenance.group_equipment_manager`
  (`hr_maintenance/security/equipment.xml:5`) but go through the same methods.
- Request visibility (spec 014 rules): fulfilment users see requests where they are in
  `fulfilment_user_ids`.

## 7. Views (summary; details in `plan.md`)

- `views/hr_portal_request_type_views.xml`: inherits `hr_portal_request_type_view_form`, adds page
  "Borrow" (`invisible="behaviour != 'borrow_item'"`) with `borrow_category_ids` (`many2many_tags`) and a
  help text; adds `behaviour` filter use is generic.
- `views/hr_portal_request_views.xml`: inherits `hr_portal_request_view_form` (button "Confirm Return"
  `action_borrow_confirm_return`, `invisible="behaviour != 'borrow_item' or borrow_state not in
  ('with_employee', 'return_requested')"`, group "Borrow" with `borrow_item_name`, `borrow_state`,
  `borrow_expected_return`, `borrow_assigned_date`, `borrow_return_requested_at`, `borrow_returned_at`,
  `borrow_returned_by_id`, `borrow_equipment_id` with `groups="hr_portal_eg.group_hpe_officer"` and
  `options="{'no_create': True}"`), `hr_portal_request_view_search` (filters "Borrowed items out"
  `[('borrow_state', 'in', ('with_employee', 'return_requested'))]`, "Overdue returns"
  `[('borrow_is_overdue', '=', True)]`), `hr_portal_request_view_list` (optional column
  `borrow_expected_return`).
- `views/portal_borrow_templates.xml`: `portal_hpe_borrow_form_fields`, `portal_hpe_borrow_detail_actions`.

## 8. Demo data

`demo/maintenance_equipment_demo.xml` (the demo is loaded only with demo data; no dependency on native
demo records):

| XML id | Model | Values |
|---|---|---|
| `hpe_borrow_category_pool` | `maintenance.equipment.category` | name "Loan pool", company `base.main_company` |
| `hpe_borrow_category_vehicle` | same | name "Company vehicles" (not lendable) |
| `hpe_borrow_laptop_1` | `maintenance.equipment` | "Loan laptop 01", model "ThinkPad T14", serial `HPE-LAP-001`, category pool, `equipment_assign_to` employee, unassigned |
| `hpe_borrow_laptop_2` | same | "Loan laptop 02", serial `HPE-LAP-002`, assigned to Youssef (`employee_id` found by `search="[('user_id.login', '=', 'youssef')]"`), `assign_date` today |
| `hpe_borrow_projector` | same | "Portable projector", serial `HPE-PRJ-001`, category pool, unassigned |
| `hpe_borrow_van` | same | "Company van", serial `HPE-VAN-001`, category vehicle (never offered) |

`demo/hr_portal_request_type_demo.xml`: category `hpe_request_category_equipment` "Equipment" (sequence
50, icon `fa-laptop`) and type `hpe_request_type_borrow_item` (name "Borrow an item", company
`base.main_company`, behaviour `borrow_item`, `borrow_category_ids` = `hpe_borrow_category_pool`,
`date_range_mode` required with label "Borrow period", `description_mode` optional label "Why do you need
it?", `item_mode` hidden, one step `direct_manager`, `fulfilment_mode` users with
`search="[('login', '=', 'omar')]"`, `allow_cancel_until` `before_done`, `date_range_max_days` 30, icon
`fa-laptop`, card text "Borrow a laptop or a projector for a few days.").
