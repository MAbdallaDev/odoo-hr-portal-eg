# Research: Employee profile, job and contract summary

All paths are relative to the Odoo source root `odoo-src/odoo/` (commit `64caf95d`, read in WSL). `addons/` is the apps
folder, `odoo/` the framework folder. Anything not read, or not executable here, is marked `UNVERIFIED` and has a gap.
Facts about specs 001 and 002 come from their own `research.md` and contracts.

## Verified facts

### Contract data on `hr.version`

| # | Fact | Source |
|---|---|---|
| F1 | There is no `hr.contract` model in Odoo 19 core `hr`; the model is `hr.version` (`_name = 'hr.version'`, `_order = 'date_version'`) | `addons/hr/models/hr_version.py:35-39` |
| F2 | `hr.employee` inherits the version fields with `_inherits = {'hr.version': 'version_id'}` | `addons/hr/models/hr_employee.py:45` |
| F3 | `version_id` is a computed, non-stored many2one (`compute_sudo=True`, `groups="hr.group_hr_user"`); `current_version_id` is a stored computed many2one; `version_ids` is the one2many `hr.version.employee_id` | `hr_employee.py:48-56`, `:57-62`, `:68-73` |
| F4 | How the "current" version is chosen: the latest `hr.version` of the employee with `date_version <= today` (default `active_test`, so inactive versions are skipped); if none, the first of `version_ids`; recomputed when `version_ids.date_version`, `version_ids.active` or `active` change | `hr_employee.py:534-549` |
| F5 | `version_id` follows `current_version_id` **unless** the context key `version_id` names a version of the same employee, so a context can select another version; this spec never reads `version_id` | `hr_employee.py:504-515` |
| F6 | Searching `version_id` is mapped to `current_version_id` | `hr_employee.py:554-563` |
| F7 | Version fields used by the pages: `department_id :127`, `job_id :130`, `job_title :131-132` (stored, `compute` from the job, `inverse` sets `is_custom_job_title`), `work_location_id :142`, `resource_calendar_id :150`, `contract_date_start :156`, `contract_date_end :157`, `trial_date_end :160`, `currency_id :177` (related `company_id.currency_id`), `wage :178-179`, `contract_type_id :185` | `addons/hr/models/hr_version.py` |
| F8 | Contract fields carry `groups="hr.group_hr_manager"` (`contract_date_start`, `contract_date_end`, `trial_date_end`, `wage`, `contract_wage`, `contract_type_id`, `structure_type_id`, `date_start`, `date_end`, `is_*`); the same fields on the employee are `related="version_id.<f>", inherited=True, groups="hr.group_hr_manager"` | `hr_version.py:156-185`; `hr_employee.py:181-192` |
| F9 | `wage` is documented as "Employee's monthly gross wage" (Monetary, `aggregator="avg"`) | `hr_version.py:178-179` |
| F10 | `hr.version._is_in_contract(self, date=fields.Date.today())` has a default argument evaluated once at import, so it is not used; this spec computes the status itself | `hr_version.py:412-416` |
| F11 | `date_start`/`date_end` of a version are computed from `date_version`, the next version and the contract dates; they are not used (they describe a version span, not the contract) | `hr_version.py:564-580` |
| F12 | Sensitive version fields (all `groups="hr.group_hr_user"`): `country_id :71`, `identification_id :73`, `ssnid :78`, `passport_id :79`, `sex :81`, `private_street :87` to `private_country_id :96`, `distance_home_work :99`, `km_home_work :100`, `marital :107`, `spouse_complete_name :114`, `spouse_birthdate :115`, `children :116`, `employee_type :119`, `departure_reason_id/description/date :145-148`, `contract_template_id :169`, `additional_note :187`, `hr_responsible_id :192` | `hr_version.py` |
| F13 | Sensitive employee fields (all `groups="hr.group_hr_user"`): `legal_name :127`, `private_phone :129`, `private_email :130`, `place_of_birth :132`, `country_of_birth :133`, `birthday :134`, `bank_account_ids :137`, `salary_distribution :151`, `permit_no :162`, `visa_no :163`, `visa_expire :164`, `certificate :169`, `study_field :170`, `emergency_contact :172`, `emergency_phone :173`, `category_ids :203`, `barcode :210`, `pin :211`, `id_card :214`, `driving_license :215`, `private_car_plate :216`, `employee_properties :220`, chatter fields | `hr_employee.py` |
| F14 | Public (not group-protected) employee fields used: `name :84` (related to the resource, stored), `company_id :119`, `work_phone :122`, `mobile_phone :123`, `work_email :124` (computed from the work contact, stored), `work_contact_id :125`, `parent_id :195` (label "Manager"), `avatar_128` from `avatar.mixin` | `hr_employee.py`; `odoo/addons/base/models/avatar_mixin.py:33` |
| F15 | `avatar_128` is always filled: when the employee has no image an SVG with the initial is generated | `avatar_mixin.py:62-70` |
| F16 | `hr.employee._get_tz()` exists (`resource_calendar_id.tz`, then `tz`, company calendar, `UTC`) | `hr_employee.py:1580-1585` |
| F17 | `create_version(values)` is the native way to add a version (copies the version in force on that date; `date_version` required) | `hr_employee.py:578-651` |
| F18 | Unique active `(employee_id, date_version)`; contract end requires a start | `hr_version.py:197-205` |

### Related models

| # | Fact | Source |
|---|---|---|
| F20 | `hr.department`: `name` (translate), `complete_name`, `manager_id` (`hr.employee`), `parent_id`, `member_ids`, `note` (internal text) | `addons/hr/models/hr_department.py:19-33` |
| F21 | `hr.job`: `name` (translate), `department_id` | `addons/hr/models/hr_job.py:15,38` |
| F22 | `hr.work.location`: `name`, `location_type`, `address_id`, `location_number` | `addons/hr/models/hr_work_location.py:13-20` |
| F23 | `hr.contract.type`: `name` (translate), `code`, `country_id`; demo-safe XML ids `hr.contract_type_permanent`, `hr.contract_type_temporary` (and `contract_type_full_time`) | `addons/hr/models/hr_contract_type.py:12-15`; `addons/hr/data/hr_data.xml:75,80,95` |
| F24 | `resource.calendar`: `name :62`, `attendance_ids :65`, `schedule_type :77`, `flexible_hours :90`, `hours_per_week :104`, `two_weeks_calendar :108`, `tz :110`; `resource.calendar.attendance`: `dayofweek :15` (`'0'` Monday to `'6'` Sunday), `hour_from :24`, `hour_to :27`, `day_period :35` (`morning`, `lunch`, `afternoon`, `full_day`), `display_type :45` | `addons/resource/models/resource_calendar.py`; `resource_calendar_attendance.py` |
| F25 | Selection labels are read with `field._description_selection(env)` | `odoo/orm/fields_selection.py:199` |
| F26 | `res.lang.week_start` exists (not used, gap G-L1-038) | `odoo/addons/base/models/res_lang.py:91` |

### Access rights and rules (why sudo is needed and what stays closed)

| # | Fact | Source |
|---|---|---|
| F30 | No access row for portal users on `hr.employee` (`group_hr_user` full, `base.group_system` read), `hr.version` (`group_hr_manager` and `group_hr_user` only), `hr.contract.type` (`group_hr_user` only), `resource.calendar` (HR users); `hr.department` and `hr.job` are readable by `base.group_user` (not portal); `hr.work.location` by `base.group_user` | `addons/hr/security/ir.model.access.csv:4,5,8-11,16-17,19-21,26-27` |
| F31 | `hr.employee.public` is readable by `base.group_user` only | `ir.model.access.csv:6` |
| F32 | Employee company rule includes `('user_id', '=', user.id)` but needs an access row first | `addons/hr/security/hr_security.xml:28-37` |
| F33 | `res.users` exposes HR fields of the user's own employee as related fields and lists them in `SELF_READABLE_FIELDS` (`HR_READABLE_FIELDS :15-25`, `HR_WRITABLE_FIELDS :27-49`, property `:119-120`); most are `related_sudo=False`, so reading them needs access to `hr.employee`; `work_location_id` is `related_sudo=True` | `addons/hr/models/res_users.py` |
| F34 | A user may read own `SELF_READABLE_FIELDS` without model access (`_has_field_access`) | `odoo/addons/base/models/res_users.py:577-582` |
| F35 | `res.users.employee_id` is computed by a search as the calling user (`('user_id', 'in', ids), ('company_id', '=', env.company.id)`) | `addons/hr/models/res_users.py:264-270` |
| F36 | `res.partner.employee_ids` (`work_contact_id` inverse, `groups="hr.group_hr_user"`) and the computed stored `employee` flag | `addons/hr/models/res_partner.py:11-15` |
| F37 | `hr.employee._sync_user` sets `work_contact_id = user.partner_id`, so the user's partner is the employee's work contact | `hr_employee.py:1360-1364` |
| F38 | `work_phone` and `work_email` are computed from the work contact (`phone`, `email`) when the contact has at most one employee, and written back by the inverse | `hr_employee.py:831-850` |

### Portal controller facts (decision G-L1-023)

| # | Fact | Source |
|---|---|---|
| F40 | `/my/account` (GET, `auth='user'`) renders `portal.portal_my_details` for `request.env.user.partner_id` | `addons/portal/controllers/portal.py:190-217` |
| F41 | The account form posts to `/my/address/submit` (`type='http'`, POST, `auth='user'`); the method resolves `partner_id` under `sudo()`, checks `_can_be_edited_by_current_customer()` and returns `json.dumps(feedback_dict)` | `portal.py:465-493`; `addons/portal/views/address_templates.xml:407-430` |
| F42 | Allowed fields of the frontend form: `name, phone, email, street, street2, city, state_id, country_id, zip, zipcode, vat, company_name` | `addons/portal/models/res_partner.py:11-21` |
| F43 | A partner may be edited by its own user, or children of the commercial partner | `addons/portal/models/res_partner.py:32-44` |
| F44 | Name or email changes are refused only when the partner's users are **not all portal** (`share`); a portal employee may therefore change name, email and phone of her work contact, which changes `work_email`/`work_phone` (F38) | `portal.py:667-676` |
| F45 | The JSON feedback format `{invalid_fields: [...], messages: [...]}` is consumed by the address interaction (`result.messages.map(...)`) | `addons/portal/static/src/interactions/address.js:137-172`; `portal.py:482-493` |
| F46 | `/my/deactivate_account` (POST) calls `request.env.user.sudo()._deactivate_portal_user(**post)` and logs out; base implementation archives the portal user | `portal.py:914-937`; `odoo/addons/base/models/res_users.py:940-` |
| F47 | The home page links to `/my/account` ("Edit information") and `/my/addresses` | `addons/portal/views/portal_templates.xml:732`; `address_templates.xml:78` |

### HTTP framework facts

| # | Fact | Source |
|---|---|---|
| F50 | `route()` options include `type`, `auth`, `methods`, `readonly`, `website` | `odoo/http.py:754-830` |
| F51 | **A controller method that is overridden must be re-decorated** (`@route()` without arguments is enough); an undecorated override logs a WARNING ("is not decorated by @route(), decorating it myself") which breaks the log checker | `odoo/http.py:757-760`, `:924-929` |
| F52 | An override that changes `readonly` against its parent logs a warning; a bare `@route()` inherits the parent routing | `odoo/http.py:953-983` |
| F53 | Several leaf controllers extending the same top controller are merged into one class (`type(name, tuple(reversed(leaf_controllers)), {})`), so `super()` chains across addons | `odoo/http.py:874-902` |
| F54 | `request.not_found()` returns a werkzeug `NotFound`; `request.redirect(location, code=303, local=True)` forces a local path | `odoo/http.py:2169-2185` |
| F55 | `CustomerPortal` (`portal.py:142`), `home` (`:184-188`), `_prepare_home_portal_values` (`:166`) | `addons/portal/controllers/portal.py` |
| F56 | `image_data_uri(base64_bytes)` builds a data URI and is also exposed to QWeb | `odoo/tools/image.py:563-570`; `odoo/addons/base/models/ir_qweb.py:1319` |
| F57 | Formatting helpers: `format_date(env, value)` `odoo/tools/misc.py:1417`; `format_amount(env, amount, currency)` `:1640` (uses the env language and the currency position and symbol) | `odoo/tools/misc.py` |

### Test framework facts

| # | Fact | Source |
|---|---|---|
| F60 | `make_jsonrpc_request(route, params)` posts a JSON-RPC call with the logged-in session and raises `JsonRpcException` on an error response | `odoo/tests/common.py:2643-2660` |
| F61 | `assertQueryCount` is an exact-count context manager (not used for upper bounds) | `odoo/tests/common.py:604` |
| F62 | `cr.sql_log_count` counts executed queries (read before and after a request for an upper bound) | `odoo/sql_db.py:347,356,451` |
| F63 | `BaseModel.__getitem__(key: str)` is the field-read entry point (used by the wage-not-read spy) | `odoo/orm/models.py:6693` |

### Facts inherited from specs 001 and 002 (not re-verified, cited)

`HrPortal`, `_hpe_employee_or_redirect()` (returns the employee **or** a redirect response), `_hpe_render()`, `_hpe_redirect()`,
`_hpe_notice_messages()` and `hr.employee._hpe_get_portal_employee()`, `_hpe_today()`, `_hpe_service_tiles()` (spec 001
`contracts/methods.md`); `hpe_show_wage`, `_hpe_dashboard_items`, `portal_hpe_layout` + navigation, `HpeAccessMixin`, `_hpe_grant`,
`action_hpe_revoke_portal_access` (spec 002).

## Decisions

### D1. Three read-only pages, three model methods, plain values
- **Decision**: routes `/my/ess/profile`, `/my/ess/contract`, `/my/ess/department`; each page is fed by one model method
  on `hr.employee` returning plain dicts; the template never gets a record. **Rationale**: brief section 6 rules 3 and 7;
  a template that receives a sudo record can read any field by mistake. **Alternatives**: pass the employee under sudo
  to QWeb (rejected, leaks by typo); one big method (rejected, the wage rule is easier to prove in its own method).

### D2. The current version is `current_version_id`
- **Decision**: read `employee.sudo().current_version_id` (F3, F4) and assert `version.employee_id == employee`; never
  read `version_id` (F5). **Rationale**: the context key `version_id` can select another version; `current_version_id`
  cannot be influenced. Past and future versions are never loaded into a template. **Alternatives**: `employee._get_version(date)`
  (a default argument evaluated at import, `hr_employee.py:566`) rejected; searching `hr.version` by date: duplicates F4.

### D3. Contract status computed here
- **Decision**: `contract_status(today, start, end)` in `tools/profile.py` (F10, F11): none/upcoming/ended/active with the
  employee's own today (`_hpe_today()`, spec 001). **Rationale**: the native helpers are wrong or describe a version span.

### D4. Wage rule
- **Decision**: the wage is read only inside `if employee.company_id.hpe_show_wage:` (the employee is the sudo
  recordset) and only the field `wage`
  (F9), formatted with `format_amount(env, wage, version.currency_id)`; key absent otherwise; row hidden for 0.
  **Rationale**: brief section 6 rule 11; absent key and unread field make "never in a JSON payload" provable by a test on
  the dict. `contract_wage` is computed from `wage` (`hr_version.py:461-471`) and gives no extra information.
  **Alternatives**: show a placeholder "Hidden" (rejected: reveals the feature and invites questions); a second
  confirmation (G-GEN-008 option C, not planned).

### D5. Employees change nothing (G-L1-031, answers G-L1-023 together with D6)
- **Decision**: all three pages are read-only; no POST route. **Rationale**: spec 002 forbids writes of these fields
  through `res.users.write`; any edit path would need HR validation (a workflow); the catalog of level 3 will host
  "change my details" requests. Allowing a phone number edit would also change `work_phone` of the employee through the
  work contact (F38) without validation. **Alternatives**: employee edits work phone and photo (rejected for level 1);
  a request that creates an HR activity (level 3).

### D6. G-L1-023 decision: option B, targeted at the three native paths
- **Decision**: override, in `HrPortalAccountGuard(HrPortal)`: `account` (redirect, F40), `portal_address_submit`
  (fixed JSON refusal when the partner is an employee's work contact, F41, F45, F36) and `deactivate_account` (refusal when
  an active employee is linked, F46). Each override is re-decorated with a bare `@route()` (F51). **Rationale**: F44 proves
  the hole; option A leaves HR data editable by employees; option C (hide the link) is cosmetic only. The guard runs before
  `super()` and writes nothing. It keys on the **partner being an employee's work contact** (not on the flag) so that Omar
  (group yes, flag off) and a revoked employee are covered too. Sara and other customers are untouched.
  **Alternatives**: override `res.partner._get_frontend_writable_fields` (F42) to drop `name`, `email`, `phone`: rejected,
  `address_values['name']` is read unconditionally later (`portal.py:558`) and would raise a `KeyError`; global
  `res.partner.write` override: rejected, it would break backend flows.

### D7. Private data is not shown (G-L1-032)
- **Decision**: the profile shows only work identity and work contact details. **Rationale**: data minimisation; phone
  screens are shared; the security model says private data appears only if a spec lists it (`docs/security-model.md`
  section 6) and this one does not.

### D8. Department page: names and job titles only (G-GEN-015 default A)
- **Decision**: members searched with `('current_version_id.department_id', '=', department.id)` and the employee's
  company, limit 100 (F3 stored field, F6); display name and `job_title` of the current version only. **Rationale**: F32
  and F30 prove the portal user cannot read these records, so sudo is needed; minimal columns; the stored
  `current_version_id` makes the search a plain join.

### D9. Working schedule display (G-L1-038)
- **Decision**: `hours_per_week` and, for fixed one-week calendars, one row per day joining the non-lunch periods
  as `HH:MM - HH:MM`; flexible and two-week calendars show no rows. **Rationale**: F24; keeps the page short and avoids a
  misleading flattening of alternating weeks. The name is shown only when there are no rows (design review of
  2026-12-17): with rows it repeats them. The float to `HH:MM` conversion is a small pure function (`float_to_hhmm`).

### D10. No ACL, no rule, one new field
- **Decision**: nothing is added to `ir.model.access.csv` or `ir_rules.xml`; the only new field is the second schedule (D17). **Rationale**: brief
  section 6 rules 2 and 3; spec 002's scan test (one row, two rules) must keep passing.

### D11. Server-side formatting
- **Decision**: dates with `format_date`, amounts with `format_amount`, hours with `float_to_hhmm`; templates print
  strings. **Rationale**: F57; no JavaScript; language and currency position follow the user (RTL ready).

### D12. Controller layout
- **Decision**: `controllers/profile.py` holds `HrPortalProfile(HrPortal)` (three routes); `controllers/account_guard.py`
  holds `HrPortalAccountGuard(HrPortal)` (three overrides and the two notice codes). **Rationale**: F53 merges leaves;
  one purpose per file; the guard can be reviewed alone.

### D13. Tiles
- **Decision**: override `hr.employee._hpe_service_tiles` in `models/hr_employee_profile.py` with the three tiles of the
  architecture table (`docs/architecture.md` section 4.3, spec 006 `data-model.md` 1.2). The icons exist in Font Awesome 4
  shipped with Odoo (verified: `web/static/src/libs/fontawesome/css/font-awesome.css:2,161,786,826`, Font Awesome 4.7.0
  defines `fa-user`, `fa-sitemap` and `fa-file-text-o`; spec 006 asserts the dashboard renders them).

### D14. Demo data
- **Decision**: `data/hpe_demo_contracts.xml` adds `contract_type_id` through the employee records of spec 001, a
  `contract_date_end` for Youssef (fixed term) and an older version of Mona via `hr.version` records (F7, F18).
  **Rationale**: the quickstart needs a visible contract type and a version that must not appear. Dates relative to today
  with the XML `eval` helpers so the file never goes stale.

### D15. Documents and attachments are out of scope (G-L1-033)
- **Decision**: no attachment of the employee or version is listed or downloadable. **Rationale**: the native documents
  and signed contracts need Enterprise apps (brief section 1 non-goals); attachments of the employee chatter may hold HR
  internal files (`message_main_attachment_id` has `groups="hr.group_hr_user"`, `hr_employee.py:213`).

### D16. Sentinel tests prove the never-exposed list
- **Decision**: every field of `data-model.md` section 6 gets a unique marker in a fixture and the four pages are searched
  for each marker. **Rationale**: it proves absence without relying on reading the templates.

### D17. Second allowed time of a day
- **Decision**: one optional Many2one on `resource.calendar`, `hpe_second_calendar_id` ("Second Schedule"), pointing to a
  normal schedule that holds only the days with a second time. Used for display only until spec 018; since then check-in counts it, too
  (D22 there). **Rationale**: no new model or
  access row; HR edits it with the native form. Odoo computes attendance, leave and overtime from one schedule per
  employee, so a second schedule cannot change those numbers (decided with the maintainer on 2026-12-17, gap G-L1-114).
- **Alternatives**: the employee chooses the time in advance (much larger: stored choices and changes to the native
  hour computation); a native flexible schedule (loses the fixed day hours the page shows).

## UNVERIFIED summary

All rows were verified by 2026-12-22; no row is open.

| Item | Verification | Gap | Fallback |
|---|---|---|---|
| Reading `res.users` own sensitive fields by RPC returns nothing sensitive (F33-F35) | verified at runtime by `TestRpcSelfRead` (`hr_portal_eg/tests/test_profile_security.py:556-769`, 6 tests green; T037, 2026-12-22) | G-L1-036 resolved | `_self_accessible_fields` hides group-limited fields for `share` users (FR-053) |
| `employee.create_version` and `hr.version.create` with explicit dates in fixtures (F17, F18) | verified in the fixtures: `create_version` with explicit dates (`hr_portal_eg/tests/common_profile.py:265,277`) and tests pass | none | T002 adjusts the fixture; the test only needs three versions with distinct data |
| Bytes versus str of `avatar_128` passed to `image_data_uri` (F15, F56) | verified: `avatar_128` bytes handled at `hr_portal_eg/models/hr_employee_profile.py:50-53`; `TestProfileValues.test_avatar_is_data_uri` (`hr_portal_eg/tests/test_profile_values.py:44`) passes | none | task T006 converts with `.decode()` if the field returns bytes; test `test_avatar_is_data_uri` |
| Font Awesome class files (D13) | verified in the source: `web/static/src/libs/fontawesome/css/font-awesome.css:2,161,786,826` (4.7.0, `fa-user`, `fa-sitemap`, `fa-file-text-o`) | none | spec 006 test renders the dashboard |
| `search` on `current_version_id.department_id` as a related path under sudo (D8) | verified at runtime: `hr_portal_eg/models/hr_employee_profile.py:147-158`; `TestDepartmentValues.test_members_of_own_department` (`hr_portal_eg/tests/test_department_values.py:18`) passes | none | fallback domain `[('department_id', '=', id)]` (inherited field) |
| Behaviour of bare `@route()` on `portal_address_submit` (F51) | verified: bare decorators at `hr_portal_eg/controllers/account_guard.py:49-68`; `TestAccountGuard.test_overrides_are_decorated` (`hr_portal_eg/tests/test_account_guard.py:320`) passes and the log has no warning | none | the log checker would show a warning at install; fix by copying the parent arguments |
