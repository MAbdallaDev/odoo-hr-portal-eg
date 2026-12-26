# Contracts: methods of spec 018

All model methods are private (`_hpe_*`), so RPC cannot call them. They return plain values, never recordsets. A method without `sudo()` that
reads a protected field is called on a record that its caller already holds under `sudo()`.

## 1. Pure helpers: `hr_portal_eg/tools/profile.py`

```python
def local_name(lang: str | None, name: str | None, name_ar: str | None) -> str: ...   # rule R1
def job_title_text(job_name: str | None, job_title: str | None, is_custom: bool) -> str: ...   # rule R2
def company_initials(name: str | None) -> str: ...   # rule R3
```

None of them reads Odoo. `None`, `False` and `""` give `""`, never the text "False".

| Call | Result |
|---|---|
| `local_name("ar_001", "Mona Adel", " منى عادل ")` | `"منى عادل"` |
| `local_name("ar_001", "Mona Adel", "   ")` | `"Mona Adel"` |
| `local_name("en_US", "Mona Adel", "منى عادل")`, `local_name(None, ...)` | `"Mona Adel"` |
| `job_title_text("Sales Representative", "Sales Representative", False)` | the first value |
| `job_title_text("Sales Representative", "Key Account Lead", True)` | `"Key Account Lead"` |
| `job_title_text("Sales Representative", "", True)` | `"Sales Representative"` |
| `job_title_text("", "Consultant", False)` | `"Consultant"` |
| `company_initials("Nile Heights Developments")` | `"NH"` |
| `company_initials("(acme) - 7 sons")` | `"A7"` |
| `company_initials("شركة النيل")` | `"شا"` |

## 2. `hr.employee` in `hr_portal_eg/models/hr_employee.py`

### 2.1 `_hpe_user_is_employee()` (`@api.model`, sudo)

Returns `True` when an **active** employee of any company is linked to `self.env.user`. No argument. The public user gets `False` without a
query. Callers: `HpeHome._hpe_landing`, `_hpe_account_header_values`, and `HrPortalAccountGuard._hpe_user_has_employee`, which becomes
`return request.env["hr.employee"]._hpe_user_is_employee()` and loses its own `sudo()`.

### 2.2 `_hpe_account_header_values()` (`@api.model`, sudo)

Returns the four keys of `data-model.md` §3.1. Order of work: public user → empty values; `_hpe_get_portal_employee()`; only when it is empty,
`_hpe_user_is_employee()`. The name is read under `sudo()` from the employee that `_hpe_get_portal_employee()` gave. The company is
`self.env.company`, read without `sudo()`.

It never raises for a missing link, an archived employee or a user without a group. It takes no argument: the page cannot ask for the header
of another person.

### 2.3 `_hpe_local_name()`

`hr.employee` and `hr.work.location` (new file `hr_portal_eg/models/hr_work_location.py`):

```python
def _hpe_local_name(self):
    """Return the name in the language of the page; an empty record gives ""."""
```

At most one record. No `sudo()`: the caller holds the record. The language is `self.env.lang`.

## 3. `hr.employee._hpe_job_title_text()` in `hr_portal_eg/models/hr_employee.py`

Applies `job_title_text` to `job_id.name`, `job_title`, `is_custom_job_title` of `current_version_id`. At most one record; an empty one, or an
employee without a version, gives `""`. No `sudo()`: the caller holds the record. It is not a method of `hr.version`, because the catalog would
then hold the name of that model, which changes when Odoo's Time Off is installed (gap G-L1-139).

`_hpe_portal_header_values` uses `current_version_id`, as the three methods of `hr_employee_profile.py` do.

## 4. `HpeHome` in `hr_portal_eg/controllers/web.py`

```python
def _hpe_landing(self, uid):
    """Return the first page of a portal employee, or None: Odoo decides."""
    if is_user_internal(uid):
        return None
    # The request has no user yet while the second factor is open.
    env = request.env(user=uid)
    # Then its company is the one of the website, which may not be the user's.
    companies = env.context.get("allowed_company_ids") or []
    if not set(companies) <= set(env.user._get_company_ids()):
        own = env.user.company_id.ids
        env = env(context={**env.context, "allowed_company_ids": own})
    employees = env["hr.employee"]
    if employees._hpe_get_portal_employee():
        return "/my/ess"
    if employees._hpe_user_is_employee():
        return "/my?hpe_notice=no_access"
    return None

def _login_redirect(self, uid, redirect=None):
    if not redirect:
        redirect = self._hpe_landing(uid)
    return super()._login_redirect(uid, redirect=redirect)

def _hpe_session_landing(self):
    """The landing page of the open session, or None."""
    uid = request.session.uid
    if uid and security.check_session(request.session, request.env, request):
        return self._hpe_landing(uid)
    return None
```

`index` and `web_client` call `_hpe_session_landing()` and answer `request.redirect(landing)`, else `super()`. No `sudo()` in this file.

## 5. `HrPortal` in `hr_portal_eg/controllers/portal.py`

| Method | Change |
|---|---|
| `_prepare_home_portal_values` | sets `hpe_own_menu = hpe_has_access and not request.env.user._is_internal()` beside `hpe_has_access` |
| `_hpe_is_own_url(url)` | adds: `_LOCAL_PATH_RE.fullmatch(url)`, no space at an end (browsers remove it, T028), no `%2e` in any case, no part `..` in the path before `?` and `#` |
| `_hpe_safe_hook(employee, name)` | a result that is not a `list`: one `_logger.error` (hook, type name, employee id), then `[]` |

The log line holds no name of a person and no content of the result.

## 6. `hr.employee` in `hr_portal_eg_attendance/models/hr_employee.py`

Every name of a location that is **shown** comes from `_hpe_local_name()`; the text that is **stored** (`geo_information["location"]`) stays
`matched.name`. `_hpe_attendance_status_card`: not checked in and `_hpe_allowed_work_locations()` empty → `subtitle` is `""`. Checked in: the
allowed locations are not read.

## 7. Templates (`hr_portal_eg/views/portal_templates.xml`)

| Id | Inherits | Priority | Content |
|---|---|---|---|
| `portal_hpe_header_brand` | `portal.frontend_layout` | **5** (research D5) | sets `hpe_header`; logo or initials, and the name |
| `portal_hpe_user_menu` | `portal.user_dropdown` | 40 | own name in `<bdi>`, own menu; the native menu only without `has_menu` |
| `portal_hpe_my_home_cards` | `portal.portal_my_home` | 40 | the two cards only when not `hpe_own_menu` |
| `portal_hpe_header_avatar` (spec 002) | `portal.frontend_layout` | as before | the photo of the user on our pages, as before; on every other page of an employee Odoo's user icon (`_icon`): phones hide the name, and the photo costs 5 queries (G-L1-137) |

`portal.user_dropdown` can be called without our variable: always write `hpe_header and hpe_header['has_menu']`. The content of `/my` is drawn
before the layout, so `hpe_header` does not exist there: `portal_hpe_my_home_cards` uses the value of the controller.

## 8. Backend views

| View | Change |
|---|---|
| `hr_portal_eg/views/hr_employee_views.xml` | `hpe_name_ar` under the name in `hr.view_employee_form`, `groups="hr.group_hr_user"`, `dir="rtl"` not set (the browser decides) |
| `hr_portal_eg/views/hr_work_location_views.xml` (new) | `hpe_name_ar` after `name` in `hr.hr_work_location_form_view` |

## 9. New texts

"Arabic Name" (two fields), the help text "Shown on Arabic portal pages. Empty: the normal name is shown.", "My Profile", "Password",
"Log out". Arabic: الاسم بالعربية، ملفي الشخصي، كلمة المرور، تسجيل الخروج. If the glossary has another word for one of them, the glossary wins.
