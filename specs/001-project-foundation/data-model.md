# Data Model: Project foundation

## 1. Field added to `hr.employee`

| Field | Type | Attributes | Notes |
|---|---|---|---|
| `hpe_portal_enabled` | Boolean | string "Employee Portal Access", `default=False`, `copy=False`, `readonly=True`, `groups="hr.group_hr_user"`, `tracking=False` | set only by spec 002 actions (via `sudo`-free write by officers through the action) |

No other field, no SQL constraint, no new model, no `ir.model.access.csv`, no `ir.rule`.

## 2. Groups

| XML id | Name | Implies | Privilege |
|---|---|---|---|
| `hr_portal_eg.res_groups_privilege_hpe` | Employee Self-Service | - | category `base.module_category_human_resources` |
| `hr_portal_eg.group_hpe_employee` | Portal Employee | nothing | none (D4) |
| `hr_portal_eg.group_hpe_officer` | Portal Officer | `base.group_user`, `hr.group_hr_user` | `res_groups_privilege_hpe` |
| `hr_portal_eg.group_hpe_manager` | Portal Manager | `group_hpe_officer`, `hr.group_hr_manager` | `res_groups_privilege_hpe` |

## 3. Constants

| Name | Where | Value |
|---|---|---|
| `HPE_ALLOWED_MIMES` | `tools/validation.py` | `("application/pdf", "image/jpeg", "image/png", "image/webp")` |
| `HPE_DEFAULT_MAX_BYTES` | `tools/validation.py` | `10 * 1024 * 1024` |
| `HPE_NOTICE_PARAM` | `controllers/portal.py` | `"hpe_notice"` |

## 4. Demo data (only with demo data loaded; XML ids in module `hr_portal_eg`)

| Kind | XML id | Content |
|---|---|---|
| Company | `hpe_company_nile_heights` | "Nile Heights Developments", currency EGP |
| Company | `hpe_company_nile_heights_ksa` | "Nile Heights KSA", currency SAR |
| Calendar | `hpe_calendar_cairo` | Sun-Thu 08:00-16:00 (company Nile Heights Developments, tz `Africa/Cairo`) |
| Calendar | `hpe_calendar_riyadh` | Sun-Thu 08:00-16:00 (tz `Asia/Riyadh`) |
| Department | `hpe_department_sales`, `hpe_department_hr`, `hpe_department_it` | Nile Heights Developments |
| Job | `hpe_job_sales_rep`, `hpe_job_sales_manager`, `hpe_job_hr_officer`, `hpe_job_it_support` | Nile Heights Developments |
| Work location | `hpe_work_location_cairo_hq`, `hpe_work_location_alexandria`, `hpe_work_location_riyadh`, `hpe_work_location_home` | type office, home for the last; coordinates added by spec 004 |
| User | `hpe_user_mona` (login `mona`), `hpe_user_youssef` (`youssef`), `hpe_user_mostafa` (`mostafa`), `hpe_user_karim` (`karim`), `hpe_user_hala` (`hala`), `hpe_user_omar` (`omar`), `hpe_user_ahmed` (`ahmed`), `hpe_user_sara_customer` (`sara.customer`) | password `demo` |
| Employee | `hpe_employee_mona`, `_youssef`, `_mostafa`, `_karim`, `_hala`, `_omar`, `_ahmed` | see table 5 |

## 5. Personas (brief §13)

| Persona | Company | Job / department | Manager | Work location | Groups | Portal flag |
|---|---|---|---|---|---|---|
| Mona | Nile Heights Developments | Sales Representative / Sales | Karim | Cairo HQ | portal + `group_hpe_employee` | on |
| Youssef | Nile Heights Developments | Sales Representative / Sales | Karim | Alexandria Branch | portal + `group_hpe_employee` | on |
| Mostafa | Nile Heights Developments | Sales Representative / Sales | Karim | Cairo HQ | portal + `group_hpe_employee` | on |
| Karim | Nile Heights Developments | Sales Manager / Sales | - | Cairo HQ | `base.group_user` only | off |
| Hala | Nile Heights Developments | HR Officer / HR | - | Cairo HQ | `group_hpe_officer` | off |
| Omar | Nile Heights Developments | IT Support / IT | - | Home | portal + `group_hpe_employee` | off (no portal access, for access tests) |
| Ahmed | Nile Heights KSA | Sales Representative / Sales | - | Riyadh | portal + `group_hpe_employee` | on |
| Sara | - | - | - | - | `base.group_portal`, no employee | - |

Each employee carries version fields set directly: `job_id`, `department_id`, `parent_id`,
`work_location_id`, `resource_calendar_id`, `date_version`, `contract_date_start`, `wage`.

## 6. Test fixtures (`tests/common.py`)

Companies `company_a`, `company_b`; employees `employee_a`, `employee_b` (company A), `employee_c` (company B);
users with logins `hpe_emp_a`, `hpe_emp_b`, `hpe_emp_c` (portal + `group_hpe_employee`, flag on), `hpe_customer`
(portal, no employee), `hpe_officer` (`group_hpe_officer`), `hpe_manager` (`group_hpe_manager`),
`user_internal_plain` (`base.group_user` only, login `hpe_plain`).
