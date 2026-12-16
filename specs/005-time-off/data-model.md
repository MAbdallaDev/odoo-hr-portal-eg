# Data model: Time off

Addon `hr_portal_eg_leave`. No new model, no new table. Three fields on native models, module constants, and
**no ACL row and no record rule** (security-model §1.1: `group_hpe_employee` gets no model access).

## 1. Fields added to native models

### 1.1 `hr.leave.type` (file `addons/hr_portal_eg_leave/models/hr_leave_type.py`)

| Field | Type | Attributes |
|---|---|---|
| `hpe_portal_available` | Boolean | `string="Available on Employee Portal"`, `default=True`, `help="Untick to hide this time off type from the Employee Portal request form. HR can still use it in the Time Off app."`, `copy=True` |

No index (tiny table). View: `views/hr_leave_type_views.xml` inherits `hr_holidays.edit_holiday_status_form` and adds,
after `<group name="configuration">`, `<group name="hpe_portal" string="Employee Portal"><field name="hpe_portal_available"/></group>`.
Visible to everyone who can open the type form (native: Time Off managers).

### 1.2 `res.company` (file `models/res_company.py`)

| Field | Type | Attributes |
|---|---|---|
| `hpe_annual_leave_type_id` | Many2one `hr.leave.type` | `string="Annual Leave Type"`, `ondelete='set null'`, `help="Time off type whose remaining balance is shown on the Employee Portal dashboard."`, `copy=False`, `check_company=False` |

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

`hpe_annual_leave_type_id = fields.Many2one(related="company_id.hpe_annual_leave_type_id", readonly=False)`.
View `views/res_config_settings_views.xml` inherits `hr_portal_eg.res_config_settings_view_form` (spec 002) and adds with
`xpath //app[@name='hr_portal_eg']` position `inside`:

```xml
<block title="Time Off" name="hpe_time_off_block">
    <setting id="hpe_annual_leave_type_setting" string="Annual Leave Type" company_dependent="1"
             help="The balance of this time off type is shown on the portal dashboard.">
        <field name="hpe_annual_leave_type_id"
               domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]"/>
    </setting>
</block>
```

## 2. Module constants (file `models/hr_leave.py`, module level)

| Constant | Value |
|---|---|
| `HPE_LEAVE_STATUS_MAP` | `{'confirm': 'pending', 'validate1': 'pending', 'validate': 'approved', 'refuse': 'refused', 'cancel': 'cancelled'}` (keys of `hr.leave.state`, values of brief §12 `portal_status`) |
| `HPE_LEAVE_PAGE_SIZE` | `20` |
| `HPE_LEAVE_DESCRIPTION_MAX` | `1000` |
| `HPE_LEAVE_REASON_MAX` | `500` |
| `HPE_LEAVE_HOUR_STEPS` | `[i / 2 for i in range(0, 48)]` (0.0, 0.5 ... 23.5) |
| `HPE_LEAVE_ACTIVE_STATES` | `('confirm', 'validate1', 'validate')` (states that block overlapping requests) |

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
| New field visibility | `hpe_portal_available` and `hpe_annual_leave_type_id` follow the native ACL of their models (no `groups=` attribute). Only the settings app (`group_hpe_manager`) edits the company field. |

## 5. Data written by the portal (summary for review)

| Record | Fields set by `_hpe_leave_create` | Forced by the server |
|---|---|---|
| `hr.leave` | `holiday_status_id`, `request_date_from`, `request_date_to`, `request_date_from_period`, `request_date_to_period` (half-day types), `request_hour_from`, `request_hour_to` (hour types), `private_name` (description, may be empty) | `employee_id = self.id`, nothing else (state, company, user, dates computed natively) |
| `ir.attachment` | `name` (safe base name), `raw`, `mimetype` (sniffed), `res_model='hr.leave'`, `res_id` | created under `sudo()` after the leave exists |
