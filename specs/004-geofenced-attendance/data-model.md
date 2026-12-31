# Data model: Work locations and geofenced attendance

Addon `hr_portal_eg_attendance`. No new model: only fields on `hr.work.location`, `hr.employee`,
`hr.attendance`, `res.company`, `res.config.settings`. All field names carry the `hpe_` prefix. Column names
equal field names (Odoo default), which the `models.Constraint` definitions below use.

## 1. `hr.work.location` (file `models/hr_work_location.py`)

| Field | Type and attributes | Notes |
|---|---|---|
| `hpe_geofence_enabled` | `Boolean(string="Geofence", compute="_compute_hpe_geofence_enabled", store=True, readonly=False, precompute=True)` | `@api.depends("location_type")`; value `location_type != "home"`; HR may overwrite it |
| `hpe_latitude` | `Float(string="Latitude", digits=(10, 7), default=0.0)` | `0.0` together with longitude `0.0` = "not configured" |
| `hpe_longitude` | `Float(string="Longitude", digits=(10, 7), default=0.0)` | |
| `hpe_radius_m` | `Integer(string="Allowed radius (m)", default=150)` | |
| `hpe_max_accuracy_m` | `Integer(string="Maximum accuracy (m)", default=50, help="...")` | The position accuracy reported by the phone must be at most this value |

Constraints (class attributes, `models.Constraint(definition, message)`):

```python
_hpe_latitude_range = models.Constraint(
    "CHECK(hpe_latitude BETWEEN -90 AND 90)", "The latitude must be between -90 and 90.")
_hpe_longitude_range = models.Constraint(
    "CHECK(hpe_longitude BETWEEN -180 AND 180)", "The longitude must be between -180 and 180.")
_hpe_radius_range = models.Constraint(
    "CHECK(hpe_radius_m BETWEEN 10 AND 5000)", "The allowed radius must be between 10 and 5000 metres.")
_hpe_max_accuracy_range = models.Constraint(
    "CHECK(hpe_max_accuracy_m BETWEEN 5 AND 500)", "The maximum accuracy must be between 5 and 500 metres.")
```

Methods: `_hpe_is_usable()`, `action_hpe_open_map()` (see `contracts/methods.md`).

ACL (`security/ir.model.access.csv`): see section 6. Record rules: none new (native company rules stay).

## 2. `hr.employee` (file `models/hr_employee.py`)

| Field | Type and attributes |
|---|---|
| `hpe_extra_work_location_ids` | `Many2many("hr.work.location", relation="hr_employee_hpe_extra_work_location_rel", column1="employee_id", column2="work_location_id", string="Extra allowed work locations", domain="[('company_id', '=', company_id)]", check_company=True, copy=False, groups="hr.group_hr_user")` |

Constraint: `@api.constrains("hpe_extra_work_location_ids", "company_id")` `_check_hpe_extra_work_location_company` raises
`ValidationError("The extra work locations must belong to the employee's company.")`, because `check_company=True` is
not enforced on `hr.employee` (no `_check_company_auto`, research).

Methods: `_hpe_allowed_work_locations`, `_hpe_attendance_check`, `_hpe_attendance_page_values`,
`_hpe_attendance_status_card`, `_hpe_service_tiles` (override), `_hpe_dashboard_cards` (override).
No ACL change: `hr.employee` is already read/write for `hr.group_hr_user` (so for `group_hpe_officer`).

## 3. `hr.attendance` (file `models/hr_attendance.py`)

| Field | Type and attributes |
|---|---|
| `in_mode` | `selection_add=[("hpe_portal", "Employee Portal")]`, `ondelete={"hpe_portal": "set default"}` |
| `out_mode` | same |
| `hpe_in_work_location_id` | `Many2one("hr.work.location", string="Check-in location", readonly=True, copy=False, ondelete="set null", index="btree_not_null", groups="hr_attendance.group_hr_attendance_officer")` |
| `hpe_in_distance_m` | `Integer(string="Check-in distance (m)", readonly=True, copy=False, groups=<same>)`: rounded metres to the centre; `0` when the matched location has no geofence |
| `hpe_in_accuracy_m` | `Integer(string="Check-in accuracy (m)", readonly=True, copy=False, groups=<same>)` |
| `hpe_out_work_location_id`, `hpe_out_distance_m`, `hpe_out_accuracy_m` | same for check-out |

Method: `_cron_hpe_clear_old_locations()` (see `contracts/methods.md`).
`hpe_*_accuracy_m` is an addition to the four fields of brief §8 (the spec stores the accuracy, FR-010).
ACL and rules: native only (attendance officers read/write; no row for `group_hpe_employee`).

## 4. `res.company` (file `models/res_company.py`)

| Field | Definition |
|---|---|
| `hpe_location_retention_days` | `Integer(string="Location retention (days)", default=180, help="0 keeps the stored positions as long as the attendance.")` |

```python
_hpe_location_retention_range = models.Constraint(
    "CHECK(hpe_location_retention_days BETWEEN 0 AND 3650)",
    "The location retention must be between 0 and 3650 days.")
```

`res.config.settings` (file `models/res_config_settings.py`):
`hpe_location_retention_days = fields.Integer(related="company_id.hpe_location_retention_days", readonly=False)`.
Written only through the settings view, restricted to `group_hpe_manager` (settings `<app>` of spec 002).

Since spec 018 also `hpe_check_in_early_minutes` (0 to 720, default 60) and `hpe_several_check_ins` (off), both with
`groups="base.group_user"`: data model of spec 018, §6.

## 5. State machine of the employee's attendance state (native, read only here)

```text
checked_out --check_in accepted--> checked_in --check_out accepted--> checked_out
checked_in  --check_in--> already_checked_in (no change)
checked_out --check_out--> not_checked_in (no change)
```

Since spec 018 a check-in is also refused outside the working time and after a check-out on the same day, and an open attendance of an
earlier day counts as `checked_out` for the portal (its contracts/methods.md §12.2 and §12.3).

The state comes from the native `attendance_state` after the employee row lock. Nothing else holds state; rejected
attempts are not stored.

## 6. Access control

`security/ir.model.access.csv`:

```csv
id,name,model_id:id,group_id:id,perm_read,perm_write,perm_create,perm_unlink
access_hr_work_location_hpe_officer,hr.work.location hpe officer,hr.model_hr_work_location,hr_portal_eg.group_hpe_officer,1,1,1,0
```

| Model | Group | R | W | C | D | Source |
|---|---|---|---|---|---|---|
| `hr.work.location` | `base.group_user` | 1 | 0 | 0 | 0 | native |
| `hr.work.location` | `hr.group_hr_manager` | 1 | 1 | 1 | 1 | native |
| `hr.work.location` | `group_hpe_officer` | 1 | 1 | 1 | 0 | this addon (row above) |
| `hr.work.location`, `hr.attendance`, `hr.employee` | `group_hpe_employee`, `base.group_portal` | 0 | 0 | 0 | 0 | no row (brief §6.2-3) |

Record rules: none added. Field-level `groups` protect the `hpe_*` fields on `hr.attendance` (attendance officers
only) and `hpe_extra_work_location_ids` (`hr.group_hr_user`).

## 7. Data files

- `data/ir_cron_data.xml`: `ir.cron` id `ir_cron_hpe_clear_old_locations` (`model_id` `hr_attendance.model_hr_attendance`,
  `state` code, `code` `model._cron_hpe_clear_old_locations()`, `interval_number` 1, `interval_type` days, `active`
  True). In `<odoo noupdate="1">` (the OCA lint refuses a `<data>` node).
- `demo/hr_portal_eg_attendance_demo.xml`: coordinates, radius and accuracy of the four demo locations (records
  `hr_portal_eg.hpe_work_location_*`, brief §13), attendance officer group for Hala, closed attendances of Mona and
  Youssef for the last working days.

## 8. Migration

First release: none.
