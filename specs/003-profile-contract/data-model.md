# Data Model: Employee profile, job and contract summary

Addon `hr_portal_eg` (files under `addons/hr_portal_eg/`). Spec 003 adds **no** model and one
optional field on a native model (`resource.calendar.hpe_second_calendar_id`, section 8), no SQL constraint, no access row and no record rule. It reads native data through three model methods and
shows it through three templates. This document therefore describes: what is read and how (section 1), the plain
values returned (section 2), formats and states (sections 3 and 4), the security position (section 5), the never-exposed
list (section 6), constants, messages, views and demo data (sections 7 to 10).

Names of specs 001 and 002 are reused unchanged: `hr.employee._hpe_get_portal_employee()`, `_hpe_today()`,
`_hpe_service_tiles()`, `HrPortal`, `_hpe_employee_or_redirect()`, `_hpe_render()`, `_hpe_redirect()`,
`_hpe_notice_messages()`, the company field `res.company.hpe_show_wage`, groups `group_hpe_employee`.

## 1. Read map (page value -> native source -> access path)

All reads run in the three methods of `models/hr_employee_profile.py`, on `self.sudo()` (comment `# sudo:`), after the
caller resolved the employee through `_hpe_get_portal_employee()`. `employee` below is `self`; `version` is
`employee.sudo().current_version_id`.

| Page | Value | Source (model.field) | Native protection | Why sudo is needed |
|---|---|---|---|---|
| profile | `name` | `hr.employee.name`, or `hpe_name_ar` on an Arabic page (since spec 018, `_hpe_local_name()`) | none on the field | portal user has no access row on `hr.employee` (research F30) |
| profile | `avatar` | `hr.employee.avatar_128` (data URI) | none | same |
| profile | `job_title` | since spec 018 `_hpe_job_title_text()`: `version.job_id.name`, or `version.job_title` when it is custom or there is no job | field: none; model: HR | same |
| profile | `company` | `hr.employee.company_id.name` | none | same |
| profile | `department` | `version.department_id.name` | `hr.department` read: `base.group_user` | portal is not `base.group_user` |
| profile | `work_email`, `work_phone`, `mobile_phone` | `hr.employee.work_email`, `work_phone`, `mobile_phone` | none | same as name |
| contract | `job_title`, `department` | as above | | |
| contract | `manager` | `employee.parent_id._hpe_local_name()` (since spec 018) | none | same |
| contract | `work_location` | `version.work_location_id._hpe_local_name()` (since spec 018) | `hr.work.location` read: `base.group_user` | same |
| contract | `schedule_*` | `version.resource_calendar_id` (`name`, `hours_per_week`, `schedule_type`, `flexible_hours`, `two_weeks_calendar`, `hpe_second_calendar_id`, `attendance_ids.dayofweek/hour_from/hour_to/day_period/display_type`) | calendar: HR users | same |
| contract | `contract_type` | `version.contract_type_id.name` | field `groups="hr.group_hr_manager"` | needs manager group |
| contract | `contract_start`, `contract_end`, `trial_end` | `version.contract_date_start`, `contract_date_end`, `trial_date_end` | field `groups="hr.group_hr_manager"` | same |
| contract | `wage` | `version.wage` formatted with `version.currency_id` | field `groups="hr.group_hr_manager"` **and** company switch `hpe_show_wage` | only when the switch is on |
| department | `department` | `version.department_id.name` | | |
| department | `manager` | `department.manager_id._hpe_local_name()` (since spec 018) | | |
| department | `members` | `hr.employee` search `[('current_version_id.department_id', '=', department.id), ('company_id', '=', employee.company_id.id)]`, values `_hpe_local_name()` and `_hpe_job_title_text()` (since spec 018); order by `name` | model: HR | same |

The only field read **only when allowed** is `wage`. Fields not listed here are never read by this spec.

## 2. Values returned (plain Python, no recordset)

### 2.1 `_hpe_profile_values()`

| Key | Type | Content | Empty value |
|---|---|---|---|
| `name` | str | employee name | `""` |
| `avatar` | str | data URI of `avatar_128` (`data:image/...;base64,...`) | `""` |
| `job_title` | str | see section 1 | `""` |
| `company` | str | company name | `""` |
| `department` | str | department name | `""` |
| `work_email` | str | `work_email` | `""` |
| `work_phone` | str | `work_phone` | `""` |
| `mobile_phone` | str | `mobile_phone` | `""` |

The template prints `Not set` (translated) for every empty string.

### 2.2 `_hpe_contract_values()`

| Key | Type | Content | Empty value |
|---|---|---|---|
| `has_version` | bool | `False` only when the employee has no version | |
| `job_title` | str | as 2.1 | `""` |
| `department` | str | department name | `""` |
| `manager` | str | manager's name | `""` |
| `work_location` | str | work location name | `""` |
| `schedule_name` | str | calendar name; the template shows it only when `schedule_rows` is empty | `""` |
| `schedule_hours_per_week` | str | `format_hours(hours_per_week)`, for example `"40"`, `"37.5"` | `""` when 0 |
| `schedule_flexible` | bool | `schedule_type == 'flexible'` or `flexible_hours` | `False` |
| `schedule_rows` | list of `{"day": str, "hours": str, "second_hours": str}` | one per working day Monday to Sunday, periods joined by `", "`; `second_hours` from `hpe_second_calendar_id`, `""` when the day has no second time; empty for flexible, two-week or no calendar | `[]` |
| `contract_type` | str | contract type name | `""` |
| `contract_status` | str | `none`, `upcoming`, `active`, `ended` (section 4) | `"none"` |
| `contract_status_label` | str | translated label of the status | |
| `contract_start` | str | formatted `contract_date_start` | `""` |
| `contract_end` | str | formatted `contract_date_end`; the template prints "Open-ended" when empty **and** `contract_start` is set | `""` |
| `trial_end` | str | formatted `trial_date_end` | `""` |
| `wage` | str | **present only when allowed** (section 5.2): `format_amount(...)` | key absent |

### 2.3 `_hpe_department_values()`

| Key | Type | Content |
|---|---|---|
| `department` | str | department name, `""` without department |
| `manager` | str | department manager's name, `""` when none |
| `members` | list of `{"name": str, "job_title": str, "is_me": bool}` | at most `HPE_DEPARTMENT_MEMBERS_LIMIT`, ordered by name then id |
| `total` | int | number of members (active, same department and company) |
| `truncated` | bool | `total > len(members)` |

## 3. Formats

| Value | Function | Example (en_US) |
|---|---|---|
| dates | `odoo.tools.misc.format_date(env, date)` | `01/15/2026` |
| wage | `odoo.tools.misc.format_amount(env, wage, currency)` | `EGP 5,233.00` (symbol, position and grouping follow the currency and language) |
| hours of the day | `tools.profile.float_to_hhmm(value)` | `8.0 -> "08:00"`, `16.5 -> "16:30"`, `24.0 -> "24:00"` |
| hours per week | `tools.profile.format_hours(value)` | `40.0 -> "40"`, `37.5 -> "37.5"` |
| day names | `field._description_selection(env)` of `resource.calendar.attendance.dayofweek` | `Sunday` |

## 4. Contract status

`tools.profile.contract_status(today, start, end)`; `today` is `employee._hpe_today()`.

| Condition (first match) | Status | Label |
|---|---|---|
| `start` empty | `none` | "No contract recorded" |
| `start > today` | `upcoming` | "Not started yet" |
| `end` set and `end < today` | `ended` | "Ended" |
| otherwise | `active` | "Active" |

## 5. Security position

### 5.1 Access rows and record rules created by this spec

None. The module keeps exactly one access row and two record rules (spec 002); a scan test of spec 002 still passes.
`group_hpe_employee` and `base.group_portal` have no row on `hr.employee`, `hr.version`, `hr.department`, `hr.job`,
`hr.work.location`, `hr.contract.type`, `resource.calendar` (research F30), so the generic routes
(`/web/dataset/call_kw`, `/web/content`) give an employee nothing; the three pages are the only way.

### 5.2 Wage rule (single place of decision)

```text
show = employee.company_id.hpe_show_wage      # employee is the sudo recordset; per company, default False
if show and version.wage > 0:  values["wage"] = format_amount(env, version.wage, version.currency_id)
else:                          the key "wage" does not exist, and the field was not read when `show` is False
```

### 5.3 Ownership

There is no id in any URL. The employee is the session's (`_hpe_get_portal_employee()`); the version is
`employee.current_version_id` and is checked to belong to the employee; the department is that version's department;
the colleagues are searched with the department and the employee's company. Nothing in the request selects data.

### 5.4 sudo inventory

Five functions make six `.sudo()` calls in four files; `controllers/profile.py` and
`models/resource_calendar.py` have none.

| Where | What | Why it is safe |
|---|---|---|
| `models/hr_employee_profile.py` `_hpe_profile_values` | one `self.sudo()` read of 8 listed values | portal user cannot read `hr.employee`; only the employee resolved from the session; result is plain strings |
| `models/hr_employee_profile.py` `_hpe_contract_values` | one `self.sudo()` read of the current version and `employee.company_id.hpe_show_wage`; wage only when on | fields need the HR manager group; reduced to strings |
| `models/hr_employee_profile.py` `_hpe_department_values` | two calls: `self.sudo()` for the department name and manager, then `self.env["hr.employee"].sudo()` for the member count and search in the employee's department and company | names and job titles only |
| `controllers/account_guard.py` `_hpe_partner_is_employee_contact` | one `partner.sudo()` call for `employee_ids` truthiness (`portal_address_submit` checks existence with `browse(pid).exists()`, no sudo) | returns a bool only; the portal user cannot read `employee_ids` |
| `models/hr_employee.py` `_hpe_user_is_employee` (since spec 018; before it, the `sudo()` was in `controllers/account_guard.py` `_hpe_user_has_employee`, which now calls this method) | one `self.sudo()` call for `search_count([("user_id", "=", uid)], limit=1)` | returns a bool only |

No `sudo()` in templates and none returns a recordset.

### 5.5 Portal self-read of `res.users` (FR-053, G-L1-036)

`models/res_users.py` overrides `_self_accessible_fields()` (no cache, no `sudo()`): it calls `super()` and, when
`self.env.user.share` is true, removes from the readable set every field of `self._fields` that has `groups`. A portal
user therefore gets the native field-access refusal (`AccessError`) for every group-limited field of their own user
through any RPC (`read`, `search_read`, `web_read`, a search domain on the field). Internal users keep the native
self-read. The `write()` protection of spec 002 and its 35 protected fields are unchanged. No access row or record rule
is added.

## 6. The never-exposed list

No portal page of this spec (and no dashboard card or tile) shows any of the following. Each row is a marker in the test
fixture of `TestNeverExposed` (task T021); the marker is a unique string (or a date or number that is checked in its
formatted form) searched in the HTML of `/my/ess`, `/my/ess/profile`, `/my/ess/contract` and `/my/ess/department`.

### 6.1 Other people

| Item | Marker |
|---|---|
| Name and data of employee B (same company, other department) | B's name `HPE Marker Bea`, B's `work_email` `b.marker@example.test` |
| Name of employee C (other company) | `HPE Marker Cyd` |
| Manager's work email, work phone, mobile phone, private phone, birthday | `mgr.marker@example.test`, `MARK-MGRPHONE-01`, `MARK-MGRMOBILE-02`, `MARK-MGRPRIV-03`, birthday `1971-02-03` |
| Colleague (same department) email, phone, private phone | `col.marker@example.test`, `MARK-COLPHONE-04`, `MARK-COLPRIV-05` (the colleague's **name** and **job title** are shown by design on the department page only) |
| Members of another department or company | names `HPE Marker Dan` (other department), `HPE Marker Cyd` (other company) absent from the department page |

### 6.2 Other versions of the employee

| Item | Marker |
|---|---|
| Older version: job title, wage, department, work location, contract type | `MARK-OLDTITLE-06`, wage `7311.00`, department `HPE Marker Old Dept`, location `HPE Marker Old Loc` |
| Future version: job title, wage | `MARK-FUTURETITLE-07`, wage `9477.00` |

### 6.3 Sensitive fields of the employee (all hidden from portal pages)

| Group | Fields (model) | Marker value |
|---|---|---|
| Identity documents | `identification_id`, `ssnid`, `passport_id`, `permit_no`, `visa_no` (`hr.employee`/`hr.version`) | `MARK-ID-10`, `MARK-SSN-11`, `MARK-PASS-12`, `MARK-PERMIT-13`, `MARK-VISA-14` |
| Document dates | `passport_expiration_date`, `visa_expire`, `work_permit_expiration_date` | `2033-03-09`, `2032-02-08`, `2034-04-10` (formatted form checked) |
| Personal | `birthday`, `place_of_birth`, `country_of_birth`, `country_id` (nationality), `sex`, `marital`, `spouse_complete_name`, `spouse_birthdate`, `children`, `legal_name` | `1987-06-23`, `MARK-BIRTHPLACE-15`, country `Egypt`, nationality `Egypt`, `MARK-SPOUSE-16`, `1988-07-24`, `MARK-LEGAL-17`; labels "Birthday", "Marital", "Nationality" absent |
| Private contact | `private_street`, `private_street2`, `private_city`, `private_zip`, `private_state_id`, `private_country_id`, `private_phone`, `private_email`, `private_car_plate`, `km_home_work`, `distance_home_work` | `MARK-STREET-18`, `MARK-STREET2-19`, `MARK-CITY-20`, `MARK-ZIP-21`, `MARK-PHONE-22`, `mark-private-23@example.test`, `MARK-PLATE-24`, distance `8731` |
| Emergency contact | `emergency_contact`, `emergency_phone` | `MARK-EMERG-25`, `MARK-EPHONE-26` |
| Bank and pay | `bank_account_ids`, `salary_distribution`, `contract_wage`, `structure_type_id`, `wage` when the switch is off | account number `MARK-IBAN-27`; wage `5233.00` |
| Badge and PIN | `barcode`, `pin` | `MARK-BADGE-28`, `290029` (digits only, G-L1-116) |
| Education | `certificate`, `study_field`, `study_school` | `MARK-FIELD-30`, `MARK-SCHOOL-31` |
| HR internal | `additional_note`, `hr_responsible_id`, `departure_reason_id`, `departure_description`, `departure_date`, `contract_template_id`, `category_ids` (tags), `employee_properties`, `hr.department.note` | `MARK-NOTE-32`, officer user name, tag `MARK-TAG-33`, department note `MARK-DEPTNOTE-34` |
| Chatter and activities | `message_ids`, `activity_ids`, followers | message body `MARK-CHATTER-35` |
| Technical | database ids of employee, version, partner and user; `user_id.login`; `work_contact_id`; `resource_id` | the ids are checked by regex: no `employee_id=`, `version_id=`, `/web/image/hr.employee` or `/hr.version/` in the HTML; the login `hpe_emp_a` absent |

Count: 48 markers (42 string markers and 6 date markers; the exact fixture table is in task T002). A new sensitive field added by a later Odoo update is
not shown because the methods read an explicit list; the test list is the documentation of that decision.

### 6.4 Other exposure channels checked by tests

| Channel | Check |
|---|---|
| JSON-RPC `call_kw` read/search on `hr.employee`, `hr.version`, `hr.department`, `hr.job`, `hr.work.location`, `hr.contract.type`, `resource.calendar` | refused for the employee and for Sara |
| `call_kw` on the private methods `_hpe_profile_values`, `_hpe_contract_values`, `_hpe_department_values` | refused (leading underscore) |
| `res.users` read of own sensitive fields | grouped fields refused with `AccessError`; none of the markers returned (gap G-L1-036, FR-053) |
| Responses with `Accept: application/json` | still HTML, wage absent |

## 7. Constants

| Name | File | Value |
|---|---|---|
| `HPE_DEPARTMENT_MEMBERS_LIMIT` | `tools/profile.py` | `100` |
| `HPE_PROFILE_MAX_QUERIES` | `tests/test_profile_pages.py` | `40` |
| `HPE_NOT_SET` | `views/portal_profile_templates.xml` | the translated text "Not set" |

## 8. Fixed messages (all translated; `self.env._` or QWeb)

| Where | Text |
|---|---|
| Titles | "My Profile", "My Contract", "My Department" |
| Tile titles | "My Contract", "My Department", "My Profile" |
| Empty value | "Not set" |
| Profile note | "These details are managed by HR. To change them, please contact HR." |
| Contract end, open | "Open-ended" |
| Wage row label | "Monthly gross wage" |
| Contract status | "No contract recorded", "Not started yet", "Active", "Ended" |
| Contract empty state | title "No contract information", text "HR has not recorded your job and contract details yet." |
| Department empty state | title "No department", text "You are not assigned to a department yet." |
| Department self row | "You" |
| Department truncated line | "Showing %(shown)s of %(total)s colleagues." |
| Notice `contact_managed` and JSON refusal | "Your contact details are managed by HR. Please contact HR to change them." |
| Notice `account_managed` | "Your account is linked to your employee record, so it cannot be deleted here. Please contact HR." |
| Between two allowed times of a day | "or" |
| Hours per week | "%(hours)s hours per week" |
| Section headings | "Job", "Working schedule", "Contract", "Colleagues" |

### Field added to `resource.calendar` (file `models/resource_calendar.py`)

| Field | Type | Attributes |
|---|---|---|
| `hpe_second_calendar_id` | Many2one `resource.calendar` | `string="Second Schedule"`, `ondelete="set null"`, `copy=False`, `help="Optional schedule that holds only the days with a second allowed time. Shown on the Employee Portal, and check-in there is possible in both. Time off and overtime keep using the main schedule."` |

Constraint `_check_hpe_second_calendar` (`@api.constrains("hpe_second_calendar_id", "company_id")`): the second schedule is
not the schedule itself ("A schedule cannot be its own second schedule.") and is shared or belongs to the same company
("The second schedule must be shared or belong to the same company."). Access follows the native access of schedules.
View `resource_calendar_view_form_hpe` inherits `resource.resource_calendar_form`: the field after `company_id` in
`<group name="resource_company">`, `invisible="flexible_hours or two_weeks_calendar"`.

## 9. Views (QWeb) of `views/portal_profile_templates.xml`

| XML id | Content |
|---|---|
| `portal_hpe_profile` | calls `hr_portal_eg.portal_hpe_layout`; `<section class="o_hpe_page o_hpe_profile" id="hpe_profile">`: heading, one card with `.o_hpe_identity` (avatar `<img class="o_hpe_avatar rounded-circle">` beside a `<dl>` with name and job title, whose `<dt>` are `visually-hidden`) and a second `<dl class="o_hpe_info row">` with the other rows, the profile note; no form control |
| `portal_hpe_contract` | `<section class="o_hpe_page o_hpe_contract" id="hpe_contract">`: blocks "Job", "Working schedule", "Contract" as `<div class="card mb-3">`; status badge `badge text-bg-success` (active), `text-bg-warning` (upcoming), `text-bg-secondary` (ended, none); schedule rows `<ul class="list-unstyled o_hpe_rows o_hpe_week">`, the second time after "or"; wage row only `t-if="contract.get('wage')"`; empty state `portal_hpe_empty_state` when `not contract['has_version']` |
| `portal_hpe_department` | `<section class="o_hpe_page o_hpe_department" id="hpe_department">`: department, manager, list `<ul class="list-group">` of members, truncated line; empty state when no department |
| `portal_hpe_info_row` | helper `<t t-call>` with `label`, `value`: `<dt class="col-sm-4 text-muted">` and `<dd class="col-sm-8">`, `Not set` when `value` is falsy |

All text output uses `t-out` (escaped). Logical classes only (`ms-*`, `me-*`, `text-start`, `text-end`).

## 10. Demo data (`data/hpe_demo_contracts.xml`, only with demo data)

| XML id (module `hr_portal_eg`) | Model | Content |
|---|---|---|
| `hpe_employee_mona` (existing record of spec 001, fields added) | `hr.employee` | `contract_type_id` = `hr.contract_type_permanent` |
| `hpe_employee_youssef` (existing) | `hr.employee` | `contract_type_id` = `hr.contract_type_temporary`, `contract_date_end` = today + 6 months, `trial_date_end` = today + 1 month |
| `hpe_employee_ahmed` (existing) | `hr.employee` | `contract_type_id` = `hr.contract_type_full_time`, `parent_id` empty (Odoo gives a new department manager to every member without one; Ahmed works for the other company) |
| `hpe_department_sales` (existing) | `hr.department` | `manager_id` = `hpe_employee_karim` (brief section 13); set before Ahmed's record |
| `hpe_version_mona_old` | `hr.version` | `employee_id` Mona, `date_version` `2020-01-01`, `job_title` `Junior Sales Representative`, `wage` `7311`, no contract dates, same department and company; never visible on her pages |
| `hpe_calendar_cairo_second` | `resource.calendar` | "Cairo late start Sun, Thu 10:00-18:00", company Nile Heights, tz `Africa/Cairo`, Sunday and Thursday 10.0-14.0 and 14.0-18.0; set as `hpe_second_calendar_id` of `hpe_calendar_cairo` |

Spec 001's `date_version` for Mona is later than 2020-01-01, so her current version does not change. The old version has
no contract start date, so the constraint "end requires start" is not triggered.
