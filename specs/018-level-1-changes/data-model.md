# Data Model: Level 1 changes after the first use

No new model, no new access row and no new record rule. Two new fields, both optional, both in `hr_portal_eg`; the fourth round adds two
settings of the company (section 6).

## 1. New fields

| Model | Field | Type | Attributes | Who writes | Who reads |
|---|---|---|---|---|---|
| `hr.employee` | `hpe_name_ar` | `Char` | `string="Arabic Name"`, `groups="hr.group_hr_user"`, `copy=False`, `tracking=True` | `hr.group_hr_user` (so Portal Officer) | the same; the portal only through the methods of section 3 |
| `hr.work.location` | `hpe_name_ar` | `Char` | `string="Arabic Name"` | native rows: `hr.group_hr_manager`; with the attendance addon also Portal Officer | every internal user, as for `name`; the portal through the methods |

- Not required, no unique rule, not translatable, no default.
- Spaces only counts as empty: `local_name` strips the text when it is shown; the stored text is not changed.
- `hpe_name_ar` is not added to `hr.employee.public` or `res.users`. A test proves it (T012).
- The manifest version stays `19.0.1.0.0`: release 1.0 is not tagged, so there is no migration script.

## 2. Native fields that are read

| Model | Field | Use |
|---|---|---|
| `hr.version` | `job_id`, `job_title`, `is_custom_job_title` | rule of the job title (section 4) |
| `hr.department`, `hr.job` | `name` | translated by Odoo |
| `res.company` | `name`, `uses_default_logo` | header |
| `hr.employee` | `user_id`, `active` | is this user an employee? |

## 3. Plain values

### 3.1 Header values

`hr.employee._hpe_account_header_values()` returns exactly these keys:

| Key | Type | Meaning |
|---|---|---|
| `has_brand` | bool | the user is logged in: logo or initials, and the name of the company |
| `has_menu` | bool | portal user (not internal) with portal access: the menu with three items |
| `name` | str | name of the employee record of the session's company in the language of the page, with or without access; without a record `""` (the template then shows Odoo's user name) |
| `initials` | str | initials of the company of the session when `has_brand`, else `""` |

A visitor without a login gets `False`, `False`, `""`, `""` without a query.

### 3.2 Changed values

No key is added to or removed from the values of the pages, cards and messages; the values of the contract sheet are new
(`contracts/methods.md` §11). These keys change their text on an Arabic page:

| Method | Keys |
|---|---|
| `_hpe_portal_header_values` | `name`, `job_title` |
| `_hpe_profile_values` | `name`, `job_title` |
| `_hpe_contract_values` | `job_title`, `manager`, `work_location` |
| `_hpe_department_values` | `manager`, and `name`, `job_title` of each member |
| `_hpe_attendance_page_values` | `since_location`, `location_names`, `location` of each row |
| `_hpe_attendance_status_card` | `subtitle` |
| `_hpe_attendance_decide`, `_hpe_attendance_check` | the location inside the message, `location_name` |

The stored text of the native attendance (`geo_information["location"]`) keeps the normal name.

## 4. Rules

| # | Rule |
|---|---|
| R1 | Arabic name: the language of the page starts with `ar` **and** the stripped Arabic name is not empty; otherwise the normal name |
| R2 | Job title: `job_id.name` when there is a job and (`is_custom_job_title` is false or `job_title` is empty); otherwise `job_title`, or `""` |
| R3 | Initials: the first letter or digit of the first two words that have one, in capitals; `""` for an empty name |
| R4 | Colleagues are sorted by the normal name in both languages |
| R5 | Landing: internal user → Odoo decides; access → `/my/ess`; linked active employee → `/my?hpe_notice=no_access`; else Odoo decides |
| R6 | Order of the days: `(dayofweek - (week_start - 1)) mod 7` |
| R7 | Form of an amount: 0.5 half; 1 one; 2 two; whole and last two digits 3 to 10 few; 11 to 99 many; everything else other |

## 5. Demo data (Arabic texts)

| Record | English | Arabic |
|---|---|---|
| `hpe_employee_karim` | Karim Fathy | كريم فتحي |
| `hpe_employee_hala` | Hala Samir | هالة سمير |
| `hpe_employee_mona` | Mona Adel | منى عادل |
| `hpe_employee_youssef` | Youssef Hassan | يوسف حسن |
| `hpe_employee_mostafa` | Mostafa Abdalla | مصطفى عبد الله |
| `hpe_employee_omar` | Omar Nabil | عمر نبيل |
| `hpe_employee_ahmed` | Ahmed Saleh | أحمد صالح |
| `hpe_department_sales` | Sales | المبيعات |
| `hpe_department_hr` | Human Resources | الموارد البشرية |
| `hpe_department_it` | IT | تقنية المعلومات |
| `hpe_job_sales_rep` | Sales Representative | مندوب مبيعات |
| `hpe_job_sales_manager` | Sales Manager | مدير المبيعات |
| `hpe_job_hr_officer` | HR Officer | مسؤول موارد بشرية |
| `hpe_job_it_support` | IT Support | دعم تقني |
| `hpe_work_location_cairo_hq` | Cairo HQ | المقر الرئيسي بالقاهرة |
| `hpe_work_location_alexandria` | Alexandria Branch | فرع الإسكندرية |
| `hpe_work_location_riyadh` | Riyadh Office | مكتب الرياض |
| `hpe_work_location_home` | Home | المنزل |
| `hpe_work_location_minya` | Minya Branch | فرع المنيا |

Time off types, in `hr_portal_eg_leave/demo/` (no company, no country; "days" is the example allocation):

| Record | English | Arabic | Unit | Days | Approval |
|---|---|---|---|---|---|
| `hpe_leave_type_annual` | Annual leave | إجازة سنوية | day | 14 | manager, then HR |
| `hpe_leave_type_casual` | Casual leave | إجازة عارضة | day | 7 | manager |
| `hpe_leave_type_sick` | Sick leave | إجازة مرضية | day, with a document | - | HR |
| `hpe_leave_type_unpaid` | Unpaid leave | إجازة بدون أجر | half day | - | manager, then HR |
| `hpe_leave_type_maternity` | Maternity leave | إجازة وضع | day | - | HR |
| `hpe_leave_type_hajj` | Hajj leave | إجازة حج | day | - | HR |
| `hpe_leave_type_bereavement` | Bereavement leave | إجازة وفاة | day | - | HR |
| `hpe_leave_type_authorization` | Authorization | إذن | hour | 8 hours a month (fifth round, D28) | manager |

Mona, Youssef, Mostafa and Ahmed get both allocations, and one on the plan `hpe_leave_plan_authorization` that starts on the first day of the month before the installation. "Minya Branch" is in the extra locations of Mostafa.

Sara is a customer and not an employee: her name stays as it is. A native speaker reads these texts in T030 (G-L1-085).

## 6. Fourth round: attendance rules

New fields of `res.company` in `hr_portal_eg_attendance`, with a related field on `res.config.settings`:

| Field | Type | Default | Rule |
|---|---|---|---|
| `hpe_check_in_early_minutes` | `Integer`, "Check-in before work (minutes)" | 60 | constraint `_hpe_check_in_early_range`: 0 to 720, "The minutes before work must be between 0 and 720." |
| `hpe_several_check_ins` | `Boolean`, "Several check-ins a day" | off | - |

Both have `groups="base.group_user"`: Odoo lets every portal user read the own company (`base/security/ir.model.access.csv:44`), and nobody there needs them. The code of
the portal reads them with `sudo()`, from the company of the employee.

No new field on `hr.attendance`. A forgotten check-out is `check_out = check_in + 1 second`, `out_mode = technical`, `in_mode != technical` (research D24).

Native fields that are read: `resource.calendar.leaves` (`date_from`, `date_to`, `resource_id`, `company_id`, `calendar_id`, `time_type`), `hr.version.resource_calendar_id`,
`resource.calendar` (`flexible_hours`, `hours_per_day`, `hpe_second_calendar_id`), `hr.attendance` (`check_in`, `check_out`, `date`, `in_mode`, `out_mode`).

| Constant | Value | Where |
|---|---|---|
| `HPE_OPEN_HOURS` | 16 | `models/hr_employee_shifts.py` |
| `HPE_MISSED_LIMIT` | 3 forgotten days shown, the newest first | the same |

Demo: `hpe_calendar_any_time`, "Demo: every day, any time" (seven days, 00:00 to 24:00, Africa/Cairo, Nile Heights), given to nobody. HR sets it for Mona or Mostafa to try the page
on a Friday or at night (quickstart §7).
