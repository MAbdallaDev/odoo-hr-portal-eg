# Data Model: Attendance correction and overtime request types

Addon `hr_portal_eg_request_attendance`. One new model (`hr.portal.attendance.correction`), fields
added to two models of `hr_portal_eg_request` (`hr.portal.request.type`, `hr.portal.request`), no
field added to native models. Names are final. Times: every `Datetime` is naive UTC (Odoo
convention); form input and display use the employee timezone.

## 1. `hr.portal.request.type` (inherited)

File `addons/hr_portal_eg_request_attendance/models/hr_portal_request_type.py`,
`_inherit = 'hr.portal.request.type'`.

Module constants:

```text
BEHAVIOUR_ATTENDANCE = 'attendance_correction'
BEHAVIOUR_OVERTIME = 'overtime'
CANCEL_ALLOWED = ('never', 'before_decision', 'before_final_approval')
```

| Field | Type | Attributes |
|---|---|---|
| `behaviour` | Selection (`selection_add`) | `[('attendance_correction', 'Attendance correction'), ('overtime', 'Overtime request')]`, `ondelete={'attendance_correction': 'set default', 'overtime': 'set default'}` |
| `att_max_age_days` | Integer | `default=31`, string "Maximum Age (days)", help "Attendance records and dates older than this cannot be corrected or claimed. 1 to 365." Used by both behaviours (overtime: maximum age of the date) |
| `att_allow_missing` | Boolean | `default=True`, string "Allow Missing Attendances", help "Employees may ask to add an attendance that was never recorded." Attendance correction only |
| `ot_max_hours` | Float | `digits=(16, 2)`, `default=8.0`, string "Maximum Hours per Request", overtime only |
| `ot_approve_native_lines` | Boolean | `default=True`, string "Approve Native Overtime Lines", help "On final approval, approve the overtime lines of Odoo Attendances that wait for approval on that day." Overtime only |

The names `att_*`/`ot_*` carry no `hpe_` prefix because they are fields of the new model
`hr.portal.request.type` (brief §5 requires the prefix only on native models).

Constraints (`models.Constraint`):

| Name | Definition | Message |
|---|---|---|
| `_att_max_age_days_range` | `CHECK (att_max_age_days BETWEEN 1 AND 365)` | "The maximum age must be between 1 and 365 days." |
| `_ot_max_hours_range` | `CHECK (ot_max_hours >= 0.25 AND ot_max_hours <= 16)` | "The maximum overtime hours must be between 0.25 and 16." |

Python constraint `_check_hpe_attendance_behaviour` (`@api.constrains('behaviour', 'fulfilment_mode',
'allow_cancel_until')`): for types with a bridge behaviour,

- `fulfilment_mode` must be `'none'`: "Attendance corrections and overtime are applied
  automatically: set fulfilment to 'No fulfilment'."
- `allow_cancel_until` must be in `CANCEL_ALLOWED`: "These requests cannot be cancelled after the
  final approval, because the effect is already applied. Set 'Employee May Cancel' to 'Until final
  approval' or earlier."

## 2. `hr.portal.request` (inherited)

File `addons/hr_portal_eg_request_attendance/models/hr_portal_request.py`,
`_inherit = 'hr.portal.request'`.

| Field | Type | Attributes |
|---|---|---|
| `att_attendance_id` | Many2one `hr.attendance` | `ondelete='set null'`, `index=True`, `copy=False`, `tracking=False`, string "Attendance". Empty = missing-attendance mode (attendance correction) |
| `att_date` | Date | `copy=False`, string "Attendance Date". Local date (employee timezone) of the requested check-in |
| `att_check_in` | Datetime | `copy=False`, string "Requested Check-in" |
| `att_check_out` | Datetime | `copy=False`, string "Requested Check-out" |
| `att_original_check_in` | Datetime | `copy=False`, readonly, string "Recorded Check-in (at submission)". Empty in missing mode |
| `att_original_check_out` | Datetime | `copy=False`, readonly, string "Recorded Check-out (at submission)" |
| `att_correction_ids` | One2many `hr.portal.attendance.correction` / `request_id` | readonly, string "Applied Corrections" |
| `ot_date` | Date | `copy=False`, string "Overtime Date" |
| `ot_hours` | Float | `digits=(16, 2)`, `copy=False`, string "Overtime Hours" |
| `ot_result` | Char | `copy=False`, readonly, string "Overtime Result" (internal; set at approval) |

Protected fields: `_hpe_protected_fields()` returns
`super() | {'att_attendance_id', 'att_date', 'att_check_in', 'att_check_out',
'att_original_check_in', 'att_original_check_out', 'att_correction_ids', 'ot_date', 'ot_hours',
'ot_result'}`; the `write()` of spec 013 refuses them unless `self.env.su`.

SQL constraints (`models.Constraint`):

| Name | Definition | Message |
|---|---|---|
| `_att_times_order` | `CHECK (att_check_in IS NULL OR att_check_out IS NULL OR att_check_out > att_check_in)` | "The check-out must be after the check-in." |
| `_ot_hours_range` | `CHECK (ot_hours IS NULL OR (ot_hours >= 0 AND ot_hours <= 24))` | "The overtime hours must be between 0 and 24." |

(Strict business ranges are validated in the parse and submit hooks, not only here, because the
type limits vary.)

No computed fields. Views read the values directly.

## 3. `hr.portal.attendance.correction` (new, immutable log)

File `addons/hr_portal_eg_request_attendance/models/hr_portal_attendance_correction.py`, class
`HrPortalAttendanceCorrection(models.Model)`.

- `_name = 'hr.portal.attendance.correction'`
- `_description = 'Employee Portal Attendance Correction Log'`
- `_order = 'applied_at desc, id desc'`
- `_check_company_auto = True`

| Field | Type | Attributes |
|---|---|---|
| `request_id` | Many2one `hr.portal.request` | `required=True`, `ondelete='restrict'`, `index=True`, `readonly=True` |
| `employee_id` | Many2one `hr.employee` | `required=True`, `ondelete='restrict'`, `index=True`, `readonly=True`, `check_company=True` |
| `company_id` | Many2one `res.company` | `related='request_id.company_id'`, `store=True`, `index=True` |
| `attendance_id` | Many2one `hr.attendance` | `ondelete='set null'`, `index=True`, `readonly=True`. Kept empty if HR later deletes the attendance |
| `kind` | Selection | `[('updated', 'Updated'), ('created', 'Created')]`, `required=True`, `readonly=True` |
| `original_check_in` | Datetime | `readonly=True`. Empty when `kind == 'created'` |
| `original_check_out` | Datetime | `readonly=True`. Empty when `kind == 'created'` |
| `new_check_in` | Datetime | `required=True`, `readonly=True` |
| `new_check_out` | Datetime | `required=True`, `readonly=True` |
| `applied_by_id` | Many2one `res.users` | `required=True`, `readonly=True`, `ondelete='restrict'`. The user whose approval applied the correction (`self.env.uid`) |
| `applied_at` | Datetime | `required=True`, `readonly=True`, `default=fields.Datetime.now` |

Constraints:

| Name | Kind | Definition | Message |
|---|---|---|---|
| `_request_uniq` | `models.Constraint` | `UNIQUE (request_id)` | "This request has already been applied." (a request is applied once) |
| `_times_order` | `models.Constraint` | `CHECK (new_check_out > new_check_in)` | "The check-out must be after the check-in." |
| `_kind_originals` | `models.Constraint` | `CHECK ((kind = 'created' AND original_check_in IS NULL AND original_check_out IS NULL) OR (kind = 'updated' AND original_check_in IS NOT NULL))` | "Original times are required for an updated attendance only." |

Immutability (Python):

- `write(vals)` always raises `UserError(_("Attendance correction log entries cannot be modified."))`
  (also under `sudo`).
- `unlink()` always raises `UserError(_("Attendance correction log entries cannot be deleted."))`.
- `create` is allowed only inside `_hpe_apply_request` (it is called with `sudo()` there); direct
  creation by users is closed by the ACL (no create right).

The deletion of an employee or of a request is blocked by `ondelete='restrict'`; HR archives instead.

## 4. State machine

No new state. The bridge only acts at two points of the state machine of spec 014:

| Transition (spec 014) | Hook | Effect |
|---|---|---|
| final approval (`submitted`/`in_approval` to `approved`) | `_hpe_behaviour_on_approved()` | correction: apply; overtime: record and approve waiting native lines |
| any submission (`draft`/`returned` to `submitted`) | `_hpe_behaviour_check_submit()` | validations and snapshot of original times |
| `in_fulfilment` to `done` | `_hpe_behaviour_on_done()` | not reachable (fulfilment forbidden); kept as a no-op override |

## 5. Access rights (`security/ir.model.access.csv`)

```csv
id,name,model_id:id,group_id:id,perm_read,perm_write,perm_create,perm_unlink
access_hr_portal_attendance_correction_user,hr.portal.attendance.correction user,model_hr_portal_attendance_correction,base.group_user,1,0,0,0
access_hr_portal_attendance_correction_officer,hr.portal.attendance.correction officer,model_hr_portal_attendance_correction,hr_portal_eg.group_hpe_officer,1,0,0,0
```

No row with write, create or unlink for any group (the log is created by the narrow `sudo()` method
only). No row for `hr_portal_eg.group_hpe_employee`, `base.group_portal` or `base.group_public`.
No ACL is added on `hr.attendance` or `hr.attendance.overtime.line` (native rights unchanged; see
`research.md`).

## 6. Record rules (`security/hr_portal_attendance_correction_security.xml`)

| XML id | Model | Groups | Domain | Perms |
|---|---|---|---|---|
| `hr_portal_attendance_correction_rule_company` | `hr.portal.attendance.correction` | global | `[('company_id', 'in', company_ids)]` | all |
| `hr_portal_attendance_correction_rule_involved` | same | `base.group_user` | `[('request_id', 'any', ['|', '|', ('approval_ids', 'any', [('approver_user_ids', 'in', [user.id]), ('status', '!=', 'waiting')]), ('approval_ids.decided_by_id', '=', user.id), ('fulfilment_user_ids', 'in', [user.id])])]` (same domain as `hr_portal_request_rule_involved` of spec 014) | read |
| `hr_portal_attendance_correction_rule_officer` | same | `hr_portal_eg.group_hpe_officer` | `[(1, '=', 1)]` | read |

Rules of one group combine with OR; the global rule with AND (Odoo rule semantics).

## 7. Backend views

`views/hr_portal_request_type_views.xml`: `hr_portal_request_type_view_form_attendance` (inherits
`hr_portal_eg_request.hr_portal_request_type_view_form`): adds a group "Attendance and overtime"
after `behaviour` in the *Form* page, visible when `behaviour in ('attendance_correction',
'overtime')`, with `att_max_age_days`, `att_allow_missing` (visible for correction), `ot_max_hours`,
`ot_approve_native_lines` (visible for overtime).

`views/hr_portal_request_views.xml`: `hr_portal_request_view_form_attendance` (inherits
`hr_portal_eg_request.hr_portal_request_view_form`): a notebook page "Attendance" (visible for
`behaviour == 'attendance_correction'`) with `att_attendance_id`, `att_date`, the original and
requested times, `att_correction_ids` (embedded list), and a page "Overtime" (visible for
`behaviour == 'overtime'`) with `ot_date`, `ot_hours`, `ot_result`; all fields `readonly="1"`.

`views/hr_portal_attendance_correction_views.xml`: `hr_portal_attendance_correction_view_list`
(`<list create="0" edit="0" delete="0">`), `_view_form` (`create="0" edit="0" delete="0"`, all fields
readonly), `_view_search` (employee, kind, filters "Updated"/"Created", group by employee and
kind), action `action_hpe_attendance_correction`; menu `menu_hpe_attendance_correction` "Attendance
Corrections" under `hr_portal_eg_request.menu_hpe_request_root`, sequence 90, groups
`hr_portal_eg.group_hpe_officer`.

## 8. Demo data

`demo/hr_portal_request_attendance_demo.xml`:

| XML id | Model | Values |
|---|---|---|
| `hpe_request_category_attendance` | category | name "Attendance", sequence 50, icon `fa-clock-o` |
| `hpe_request_type_attendance_correction` | type | name "Attendance correction", category attendance, `behaviour` `attendance_correction`, icon `fa-history`, `short_description` "Fix a wrong or missing check-in or check-out.", `description_mode` required with `description_label` "Reason", steps `direct_manager` then `hr_officers`, `fulfilment_mode` none, `allow_cancel_until` `before_final_approval`, `att_max_age_days` 31, `att_allow_missing` True, company `base.main_company` |
| `hpe_request_type_overtime` | type | name "Overtime request", category attendance, `behaviour` `overtime`, icon `fa-hourglass-half`, `short_description` "Ask for approval of extra hours you worked.", `description_mode` required, label "Reason", one step `direct_manager`, fulfilment none, cancel `before_final_approval`, `ot_max_hours` 8, `ot_approve_native_lines` True |
| `hpe_attendance_mona_d1`, `hpe_attendance_mona_d2`, `hpe_attendance_youssef_d1` | `hr.attendance` | employees found with `search="[('user_id.login', '=', 'mona')]"` (and `youssef`); `d1` = yesterday 07:00 to 15:00 UTC, `d2` = two days ago 07:00 to 16:30 UTC (built with `eval` and `DateTime`/`timedelta`, `odoo/odoo/tools/convert.py:47-49`); `in_mode`/`out_mode` `manual` |

Steps use `Command.create` like spec 012. Demo attendances exist only to run the quickstart.

## 9. Relations summary

```text
hr.portal.request 1 --- 0..1 hr.attendance (att_attendance_id)
hr.portal.request 1 --- 0..1 hr.portal.attendance.correction (applied once) --- 0..1 hr.attendance
hr.portal.attendance.correction * --- 1 hr.employee, * --- 1 res.users (applied_by_id)
hr.portal.request.type 1 --- * hr.portal.request (behaviour attendance_correction / overtime)
```
