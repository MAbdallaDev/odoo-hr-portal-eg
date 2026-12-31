# Data model: Time off

Addon `hr_portal_eg_leave`. No new model, no new table. Five fields on native models (and their settings), module constants, and
**no ACL row and no record rule** (security-model §1.1: `group_hpe_employee` gets no model access).

## 1. Fields added to native models

### 1.1 `hr.leave.type` (file `addons/hr_portal_eg_leave/models/hr_leave_type.py`)

| Field | Type | Attributes |
|---|---|---|
| `hpe_portal_available` | Boolean | `string="Available on Employee Portal"`, `default=True`, `help="Untick to hide this time off type from the Employee Portal request form. HR can still use it in the Time Off app."`, `copy=True` |
| `hpe_past_days` | Integer | `string="Past Days on Employee Portal"`, default 0; constraint `_hpe_past_days_check`: 0 to 366 (spec 019, decision 19) |

No index (tiny table). View: `views/hr_leave_type_views.xml` inherits `hr_holidays.edit_holiday_status_form` and adds,
after `<group name="configuration">`, `<group name="hpe_portal" string="Employee Portal"><field name="hpe_portal_available"/><field name="hpe_past_days" invisible="not hpe_portal_available"/></group>`.
Visible to everyone who can open the type form (native: Time Off managers).

### 1.2 `res.company` (file `models/res_company.py`)

| Field | Type | Attributes |
|---|---|---|
| `hpe_annual_leave_type_id` | Many2one `hr.leave.type` | `string="Annual Leave Type"`, `ondelete='set null'`, `help="Time off type whose remaining balance is shown on the Employee Portal dashboard."`, `copy=False`, `check_company=False` |
| `hpe_authorization_type_id` | Many2one `hr.leave.type` | `string="Authorization Type"`, `ondelete='set null'`, `help="Time off type counted in hours that employees use to request an authorization on the portal. Empty: no authorization button."`, `copy=False`, `check_company=False` |
| `hpe_authorization_min_hours` | Float | `string="Shortest Authorization (hours)"`, `default=1.0` |
| `hpe_authorization_max_hours` | Float | `string="Longest Authorization (hours)"`, `default=3.0` |
| `hpe_authorization_notice_hours` | Float | `string="Ask for an Authorization Before (hours)"`, `default=1.0`; constraint `_hpe_authorization_notice_check`: 0 to 24 (spec 019, decision 16) |
| `hpe_authorization_days_ahead` | Integer | `string="Authorization Up To (working days ahead)"`, `default=1`; constraint `_hpe_authorization_days_check`: 0 to 20 (spec 019, decision 30) |
| `hpe_time_off_today_hours` | Float | `string="Time Off for Today Until (hours before the end)"`, `default=3.0`; constraint `_hpe_time_off_today_check`: 0 to 24 (spec 019, decision 18) |

`hr.leave` has these stored fields: `hpe_closed_unanswered` (Boolean), written by the job `ir_cron_hpe_close_unanswered` (spec 019, decision 29);
`hpe_schedule_change` (`moved` or `refused`), `hpe_schedule_hour_from` and `hpe_schedule_hour_to` (Float, the hours before), written when a version of
the employee gets another schedule (`models/hr_version.py`, spec 019, decisions 31 and 32). `hpe_schedule_note` and `hpe_schedule_label` are computed from them.
It has computed fields that are not stored, shown by `views/hr_leave_views.xml` (spec 019, decisions 15 and 21):
`hpe_attendance_warning` and `hpe_past_warning` (Char) on the native form, `hpe_attendance_label` and `hpe_past_label` (Char) in the list and
on the cards.

`_hpe_authorization_hours_check = models.Constraint("CHECK(hpe_authorization_min_hours > 0 AND hpe_authorization_max_hours >= hpe_authorization_min_hours AND hpe_authorization_max_hours <= 24)", "The authorization hours are not valid.")`.
`_check_hpe_authorization_type`: same company rule as below ("The authorization type must be shared or belong to this company.")
and `request_unit == "hour"` ("The authorization type must be counted in hours."); same `sudo()` and comment. If HR changes the
type's unit later, `_hpe_authorization_type()` returns nothing and the button disappears.

Constraint (Python, because it is cross-record):

```python
@api.constrains("hpe_annual_leave_type_id")
def _check_hpe_annual_leave_type_company(self):
    for company in self:
        leave_type = company.hpe_annual_leave_type_id
        # sudo: the constraint runs for a settings user who may not read every type
        leave_type_sudo = leave_type.sudo()
        if leave_type_sudo and leave_type_sudo.company_id and leave_type_sudo.company_id != company:
            raise ValidationError(self.env._("The annual leave type must be shared or belong to this company."))
```

(`sudo()` here is allowed because it only reads `company_id` of the type being validated; listed in the plan inventory.)

### 1.3 `res.config.settings` (file `models/res_config_settings.py`)

`hpe_annual_leave_type_id = fields.Many2one(related="company_id.hpe_annual_leave_type_id", readonly=False)`, and the same for
`hpe_authorization_type_id`, `hpe_authorization_min_hours`, `hpe_authorization_max_hours`, `hpe_authorization_notice_hours`, `hpe_time_off_today_hours`.
View `views/res_config_settings_views.xml` inherits `hr_portal_eg.res_config_settings_view_form` (spec 002) and adds with
`xpath //app[@name='hr_portal_eg']` position `inside`:

```xml
<block title="Time Off" name="hpe_time_off_block">
    <setting id="hpe_annual_leave_type_setting" string="Annual Leave Type" company_dependent="1"
             help="The balance of this time off type is shown on the portal dashboard.">
        <field name="hpe_annual_leave_type_id"
               domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]"/>
    </setting>
    <setting id="hpe_authorization_setting" string="Authorization" company_dependent="1"
             help="Short absence in hours. For a monthly balance, use an allocation with an accrual plan in Time Off.">
        <field name="hpe_authorization_type_id"
               domain="[('request_unit', '=', 'hour'), '|', ('company_id', '=', False), ('company_id', '=', company_id)]"/>
        <div>From <field name="hpe_authorization_min_hours"/> to <field name="hpe_authorization_max_hours"/> hours</div>
        <div>Asked for at least <field name="hpe_authorization_notice_hours"/> hours before it starts</div>
        <div>For today and the next <field name="hpe_authorization_days_ahead"/> working days (0: today only)</div>
    </setting>
</block>
```

## 2. Module constants (file `models/hr_leave.py`, module level)

| Constant | Value |
|---|---|
| `HPE_LEAVE_STATUS_MAP` | `{'confirm': 'pending', 'validate1': 'pending', 'validate': 'approved', 'refuse': 'refused', 'cancel': 'cancelled'}` (keys of `hr.leave.state`, values of brief §12 `portal_status`) |
| `HPE_LEAVE_PAGE_SIZE` | `20` |
| `HPE_LEAVE_MAX_DAYS` | `1096` (longest request, first and last day included; G-L1-124) |
| `HPE_LEAVE_MAX_DISTANCE` | `366` (the first day of a request is at most this many days before or after today; G-L1-124) |
| `HPE_LEAVE_DESCRIPTION_MAX` | `1000` |
| `HPE_LEAVE_REASON_MAX` | `500` |
| `HPE_LEAVE_HOUR_STEPS` | `[i / 2 for i in range(0, 48)]` (0.0, 0.5 ... 23.5); the form offers only those inside the working hours |
| `HPE_LEAVE_ACTIVE_STATES` | `('confirm', 'validate1', 'validate')` (states that use balance; the overlap check is Odoo's own) |

## 3. Selection fields and state machine (native, not changed)

`hr.leave.state`: `confirm` → (`validate1`) → `validate`; `refuse`; `cancel`. The portal causes only:

| Transition | Portal action | Guard (portal) |
|---|---|---|
| (none) → `confirm` | submit (create) | all FR-008 checks; for `no_validation` types the native `create()` auto-approves (state `validate`) |
| `confirm` → deleted | withdraw | owner, `state == 'confirm'`, `request_date_from >= today` |
| `validate1` / `validate` → `cancel` | cancel | owner, state in (`validate1`, `validate`), `request_date_from >= today` |

Approval, refusal, second approval stay native.

## 4. ACL and record rules

| Item | Content |
|---|---|
| `ir.model.access.csv` | **not created** by this addon (`group_hpe_employee` and `base.group_portal` get nothing). The manifest `data` list has no csv. |
| `ir_rules.xml` | **not created** |
| Native ACL used | none by the employee. Officers and managers use the native Time Off app with native groups. |
| New field visibility | `hpe_portal_available`, `hpe_annual_leave_type_id` and the `hpe_authorization_*` fields follow the native ACL of their models (no `groups=` attribute). Only the settings app (`group_hpe_manager`) edits the company fields. |

## 5. Data written by the portal (summary for review)

| Record | Fields set by `_hpe_leave_create` | Forced by the server |
|---|---|---|
| `hr.leave` | `holiday_status_id`, `request_date_from`, `request_date_to`, `request_date_from_period`, `request_date_to_period` (half-day types), `request_hour_from`, `request_hour_to` (authorization), `private_name` (description, may be empty) | `employee_id = self.id`, nothing else (state, company, user, dates computed natively) |
| `ir.attachment` | `name` (safe base name), `raw`, `mimetype` (sniffed), `res_model='hr.leave'`, `res_id` | created under `sudo()` after the leave exists |
