# Contract: Python methods of spec 003

Addon `hr_portal_eg`. Names are fixed; spec 006 and the tests use them. Names of specs 001 and 002 are reused, never
redefined: `_hpe_get_portal_employee`, `_hpe_today`, `_hpe_portal_header_values`, `_hpe_service_tiles`,
`_hpe_dashboard_cards`, `HrPortal._hpe_employee_or_redirect`, `_hpe_redirect`, `_hpe_render`, `_hpe_breadcrumbs`,
`_hpe_notice_messages`, `_hpe_generic_error`, `_hpe_dashboard_items`.

Conventions: messages go through `self.env._()` (models) or `request.env._()` (controllers); every `sudo()` carries a
`# sudo:` comment; all methods start with `_hpe_` so they cannot be called remotely (`odoo/service/model.py:53`,
`odoo/orm/utils.py:73`); values returned are plain Python (`str`, `bool`, `int`, `list`, `dict`), never records.

## 1. `hr.employee` (file `models/hr_employee_profile.py`, class `HrEmployee`, `_inherit = "hr.employee"`)

Imports at the top: `from odoo import api, models`, `from odoo.tools.image import image_data_uri`,
`from odoo.tools.misc import format_amount, format_date`, `from ..tools import profile as hpe_profile`.

### 1.1 `_hpe_service_tiles(self)`

```python
def _hpe_service_tiles(self):
    tiles = super()._hpe_service_tiles()
    tiles.extend([
        {"key": "contract", "sequence": 10, "title": self.env._("My Contract"),
         "url": "/my/ess/contract", "icon": "fa-file-text-o", "badge": False},
        {"key": "department", "sequence": 20, "title": self.env._("My Department"),
         "url": "/my/ess/department", "icon": "fa-sitemap", "badge": False},
        {"key": "profile", "sequence": 30, "title": self.env._("My Profile"),
         "url": "/my/ess/profile", "icon": "fa-user", "badge": False},
    ])
    return tiles
```

Rules: call `super()` first and append (never replace); no `ensure_one`, no query, no sudo; never raises.

### 1.2 `_hpe_profile_values(self)`

- Signature `(self) -> dict`; `self.ensure_one()`. Caller: `HrPortalProfile.hpe_profile` (after resolution) and tests.
- Steps:
  1. `employee = self.sudo()`  # sudo: portal users have no access row on hr.employee; self is the session employee.
  2. `version = employee.current_version_id` (never `version_id`).
  3. Return the dict of `data-model.md` 2.1:
     `name = employee._hpe_local_name()` (since spec 018, as `job_title`); `company = employee.company_id.name or ""`; `work_email`, `work_phone`,
     `mobile_phone` from the employee, `or ""`; `job_title = employee._hpe_job_title_text()`;
     `department = version.department_id.name or ""`; `work_location = version.work_location_id._hpe_local_name()` (spec 019, decision 48);
     `avatar`: `raw = employee.avatar_128`; `""` when falsy; else `image_data_uri(raw if isinstance(raw, bytes) else raw.encode())`.
- Raises: nothing for missing data. Returns only strings.

### 1.3 `_hpe_contract_values(self)`

- Signature `(self) -> dict`; `self.ensure_one()`. Shape: `data-model.md` 2.2.
- Steps (the order matters for the wage rule):
  1. `employee = self.sudo()`  # sudo: contract fields need the HR manager group; self is the session employee.
  2. `version = employee.current_version_id`. If it is empty **or** `version.employee_id != employee`: return
     `self._hpe_empty_contract_values()` (all strings `""`, `has_version` False, `contract_status` `"none"` and its label,
     `schedule_rows` `[]`, no `wage` key).
  3. Job values: `job_title`, `department`, `manager = employee.parent_id._hpe_local_name()`,
     `work_location = version.work_location_id._hpe_local_name()` (since spec 018).
  4. Schedule: `calendar = version.resource_calendar_id`; `schedule_name = calendar.name or ""`;
     `schedule_hours_per_week = hpe_profile.format_hours(calendar.hours_per_week)` (`""` when falsy);
     `schedule_flexible = bool(calendar.flexible_hours or calendar.schedule_type == "flexible")`;
     rows through `self._hpe_schedule_rows(calendar)` (1.4).
  5. Contract: `start = version.contract_date_start`, `end = version.contract_date_end`, `trial = version.trial_date_end`;
     `contract_type = version.contract_type_id.name or ""`;
     `status = hpe_profile.contract_status(self._hpe_today(), start, end)`;
     `contract_status_label` from `{"none": _("No contract recorded"), "upcoming": _("Not started yet"), "active": _("Active"), "ended": _("Ended")}`;
     `contract_start`, `contract_end`, `trial_end` = `format_date(self.env, d)` or `""`.
  6. Wage, last: `if employee.company_id.hpe_show_wage:` (company read under the same sudo) then `wage = version["wage"]` and, if `wage > 0`:
     `values["wage"] = format_amount(self.env, wage, version.currency_id)`. Else the field is not read and the key
     is not created.
- Raises nothing for missing data. Never logs values.

### 1.4 `_hpe_schedule_rows(self, calendar)` (helper, private)

- Signature `(self, calendar) -> list[dict]`; `calendar` may be an empty recordset (sudo recordset of the caller).
- Returns `[]` when the calendar is empty, flexible (`schedule_type == "flexible"` or `flexible_hours`) or
  `two_weeks_calendar`.
- Otherwise, over `calendar.attendance_ids` filtered with `not line.display_type and line.day_period != "lunch"`, grouped by
  `line.dayofweek`, sorted by `int(dayofweek)` then `hour_from`: `{"day": <label>, "hours": "HH:MM - HH:MM, HH:MM - HH:MM", "second_hours": <str>}`
  where `<label>` is `dict(self.env["resource.calendar.attendance"]._fields["dayofweek"]._description_selection(self.env))[dayofweek]`
  and each period is `float_to_hhmm(hour_from) + " - " + float_to_hhmm(hour_to)`. Periods that touch are merged first
  (08:00 - 12:00 and 12:00 - 16:00 give "08:00 - 16:00").
- `second_hours`: the same text computed from `calendar.hpe_second_calendar_id` for the same `dayofweek`; `""` when there is no
  second schedule, it is archived, flexible or in two-week mode, or it has no line for that day. Its own second schedule is never followed.

### 1.5 `_hpe_department_values(self)`

- Signature `(self) -> dict`; `self.ensure_one()`. Shape: `data-model.md` 2.3.
- Steps:
  1. `employee = self.sudo()`  # sudo: members of a department are not readable by portal users; self is the session employee.
  2. `department = employee.current_version_id.department_id`. If empty: `{"department": "", "manager": "", "members": [], "total": 0, "truncated": False}`.
  3. `domain = [("current_version_id.department_id", "=", department.id), ("company_id", "=", employee.company_id.id)]`
     (active employees only: default `active_test`).
  4. `total = Employee.search_count(domain)`;
     `members = Employee.search(domain, order="name, id", limit=hpe_profile.HPE_DEPARTMENT_MEMBERS_LIMIT)` where
     `Employee = self.env["hr.employee"].sudo()`  # sudo: same reason.
  5. Rows: `{"name": m._hpe_local_name(), "job_title": m._hpe_job_title_text(), "is_me": m == employee}` (since spec 018).
  6. `manager = department.manager_id._hpe_local_name()` (since spec 018); `truncated = total > len(members)`.
- Nothing else about colleagues is read (no email, phone, photo, id).

### 1.6 `_hpe_empty_contract_values(self)` (helper)

Returns the all-empty contract dict of step 2 of 1.3. No query. Exists so that the shape is defined once.

## 2. Pure helpers (file `tools/profile.py`, no Odoo import except `datetime`)

| Function | Signature | Result |
|---|---|---|
| `contract_status` | `(today: date, start: date \| False, end: date \| False) -> str` | `"none"` if `not start`; `"upcoming"` if `start > today`; `"ended"` if `end and end < today`; else `"active"` |
| `float_to_hhmm` | `(value: float) -> str` | clamps to `0..24`; `minutes = round(value * 60)`; `"%02d:%02d" % divmod(minutes, 60)`; `24.0 -> "24:00"`; `None` or falsy -> `"00:00"` |
| `format_hours` | `(value: float) -> str` | `""` when falsy or <= 0; else `("%.2f" % value).rstrip("0").rstrip(".")` (`40.0 -> "40"`, `37.5 -> "37.5"`) |
| `HPE_DEPARTMENT_MEMBERS_LIMIT` | constant | `100` |

All three functions are deterministic and never raise for `None`.

## 3. Controllers

### 3.1 `HrPortalProfile(HrPortal)` (file `controllers/profile.py`)

Imports: `from odoo import models`, `from odoo.http import route`, `from .portal import HrPortal`.

| Method | Signature | Behaviour |
|---|---|---|
| `hpe_profile` | `(self, **kw)` | route `GET /my/ess/profile`, see `routes.md` section 1 |
| `hpe_contract` | `(self, **kw)` | route `GET /my/ess/contract` |
| `hpe_department` | `(self, **kw)` | route `GET /my/ess/department` |

### 3.2 `HrPortalAccountGuard(HrPortal)` (file `controllers/account_guard.py`)

Imports: `import json`, `from odoo.http import request, route`, `from .portal import HrPortal`.

| Method | Signature | Behaviour |
|---|---|---|
| `_hpe_user_has_employee` | `(self) -> bool` | since spec 018: `request.env["hr.employee"]._hpe_user_is_employee()` (a bool only; active employees of any company); no `sudo()` of its own |
| `_hpe_partner_is_employee_contact` | `(self, partner) -> bool` | `bool(partner) and bool(partner.sudo().employee_ids)`  # sudo: a bool only |
| `_hpe_contact_managed_message` | `(self) -> str` | `request.env._("Your contact details are managed by HR. Please contact HR to change them.")` |
| `_hpe_changes_contact_vat` | `(self, vat) -> bool` | true when `str(vat).strip()` is not empty (`None` counts as empty; a file part counts as a value, because Odoo stores `str(value)`), differs from the stripped `request.env.user.partner_id.commercial_partner_id.vat` and `_hpe_user_has_employee()`; no new `sudo()` |
| `_hpe_contact_managed_refusal` | `(self) -> str` | `json.dumps({"invalid_fields": [], "messages": [self._hpe_contact_managed_message()]})` |
| `_hpe_notice_messages` | `(self) -> dict` | `messages = super()._hpe_notice_messages()`; adds `contact_managed` and `account_managed`; returns it |
| `account` | `(self, **kwargs)` | `@route()`; see `routes.md` 2.1 |
| `portal_address_submit` | `(self, partner_id=None, **form_data)` | `@route()`; first, if `_hpe_changes_contact_vat(form_data.get("vat"))` return `_hpe_contact_managed_refusal()`; then parses `partner_id` with `int()` inside `try/except (TypeError, ValueError)` (failure: delegate to `super()`); `partner = request.env["res.partner"].browse(pid).exists()` (`exists()` is a raw existence query and needs no `sudo()`); if `_hpe_partner_is_employee_contact(partner)` return `_hpe_contact_managed_refusal()`; else `return super().portal_address_submit(partner_id=partner_id, **form_data)` |
| `deactivate_account` | `(self, validation, password, **post)` | `@route()`; if `_hpe_user_has_employee()` return `self._hpe_redirect("/my", notice="account_managed")`; else `super()` |

`account` body: `partner = request.env.user.partner_id`; if `_hpe_partner_is_employee_contact(partner)`: `employee =
request.env["hr.employee"]._hpe_get_portal_employee()`; return `self._hpe_redirect("/my/ess/profile" if employee else "/my",
notice="contact_managed")`; else `return super().account(**kwargs)`.

The three guards never call `super()` for a refused case, never write, never log values.

## 4. Test helpers (file `tests/common_profile.py`)

| Item | Signature | Behaviour |
|---|---|---|
| `HpeProfileMixin._hpe_profile_setup` | `classmethod (cls) -> None` | idempotent (`cls._hpe_profile_ready`); builds the fixture of task T002 on top of `_hpe_setup_base()` |
| attributes | | `dept_sales`, `dept_other`, `job_sales`, `manager`, `colleague`, `location`, `calendar`, `contract_type`, `old_version`, `current_version`, `future_version`, `partner_bank`, `HPE_MARKERS` (dict of the never-exposed markers) |
| `_hpe_set_show_wage` | `(self, company, value: bool) -> None` | `company.sudo().hpe_show_wage = value` |
| `_hpe_get_page` | `(self, path, login="hpe_emp_a", headers=None) -> Response` (HttpCase) | `_hpe_login(login)` then `url_open(path, allow_redirects=False, headers=headers)` |
| `HpeProfileCommon` | `HpeProfileMixin, HpeTestCommon` | model tests |
| `HpeProfileHttpCommon` | `HpeProfileMixin, HpeHttpCommon` | HTTP tests |
