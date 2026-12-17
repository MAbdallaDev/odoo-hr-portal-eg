# Tasks: Employee profile, job and contract summary

**Input**: `specs/003-profile-contract/` (spec, plan, research, data-model, contracts, quickstart)
**Addon**: `addons/hr_portal_eg` (all paths below are relative to the repository root)
**Prerequisites**: specs 001 and 002 are implemented (skeleton, groups, `hpe_portal_enabled`, `HrPortal` base and helpers, layout
`portal_hpe_layout` with the navigation, `/my/ess`, `res.company.hpe_show_wage`, grant and revoke methods, `HpeTestCommon`,
`HpeHttpCommon`, `HpeAccessMixin`, demo personas).

Format: `- [ ] T001 [P] [US1] Description with exact file path`. `[P]` = can run in parallel with other `[P]` tasks (different
files). `[STRONG]` = touches `sudo()`, security exposure, record access or the wage: implement or review with a strong model.
Every task: write the test first, see it fail for the right reason, implement, run the `Test:` command, then
`make test ADDON=hr_portal_eg` and `make lint`. Test command pattern:
`make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:<Class>[.<method>]`. Test classes are
`@tagged("post_install", "-at_install")`; security classes add `"hpe_security"`. Names, messages and signatures come from
`contracts/methods.md`, `contracts/routes.md` and `data-model.md`; do not invent others. Every `sudo()` carries a `# sudo:` comment.
Fixture names come from spec 001: `company_a/b`, `employee_a/b` (company A), `employee_c` (company B), users `hpe_emp_a/b/c`
(`user_a/b/c`), `user_customer` (`hpe_customer`), `user_officer`, `user_manager`, `user_internal_plain`; helpers `_hpe_login`,
`_hpe_post`, `_hpe_csrf`, `assertHpeNotFound`, `assertRedirectsToLogin`, `assertCallKwDenied(login, model, method, args)`,
`_hpe_env_as`. Spec 002 adds `_hpe_grant(officer, employee, **kw)`. Never claim a test passed without running it.

## Phase 1: Setup

- [ ] T001 Update `addons/hr_portal_eg/__manifest__.py`: append `views/portal_profile_templates.xml` to `data` (after
  `views/portal_templates.xml`) and `data/hpe_demo_contracts.xml` to `demo` (after the three spec 001 demo files). Create empty
  valid files: `views/portal_profile_templates.xml` (`<odoo/>`), `data/hpe_demo_contracts.xml` (`<odoo/>`),
  `models/hr_employee_profile.py` (imports and `class HrEmployee(models.Model): _inherit = "hr.employee"`),
  `tools/profile.py` (docstring only), `controllers/profile.py` (`class HrPortalProfile(HrPortal): pass`),
  `controllers/account_guard.py` (`class HrPortalAccountGuard(HrPortal): pass`); import `hr_employee_profile` in
  `models/__init__.py` and `profile`, `account_guard` in `controllers/__init__.py` (after `portal`). `controllers/profile.py`
  and `account_guard.py` import `HrPortal` with `from .portal import HrPortal`.
  Test: `make test ADDON=hr_portal_eg` installs, the log checker prints OK (no "is not decorated by @route()" warning), and the
  tests of specs 001 and 002 still pass.
- [ ] T002 [P] Create `addons/hr_portal_eg/tests/common_profile.py` and `tests/test_profile_fixtures.py` (import both in
  `tests/__init__.py`). `HpeProfileMixin._hpe_profile_setup(cls)` (idempotent through `cls._hpe_profile_ready`, calls
  `cls._hpe_setup_base()` first) builds, in company A: departments `dept_sales` ("HPE Sales", `note` = marker `MARK-DEPTNOTE-34`),
  `dept_other` ("HPE Other Dept"), `dept_old` ("HPE Marker Old Dept"); job `job_sales` ("HPE Sales Rep"); work locations `location`
  ("HPE Cairo HQ", `address_id` = company partner, `location_type` "office") and `location_old` ("HPE Marker Old Loc"); calendar
  `calendar` ("HPE 40h", tz `Africa/Cairo`, attendance lines for `dayofweek` `'6'`, `'0'`, `'1'`, `'2'`, `'3'` each with
  `day_period` `morning` 8.0-12.0 and `afternoon` 13.0-17.0); employees `manager` ("HPE Manager Mia" with the manager markers),
  `colleague` ("HPE Colleague Col", `dept_sales`, job title "Account Manager", colleague markers), `employee_d` ("HPE Marker Dan",
  `dept_other`); renames `employee_b` to "HPE Marker Bea" (`dept_other`, `work_email` `b.marker@example.test`) and `employee_c` to
  "HPE Marker Cyd". Employee A (`today = cls.employee_a._hpe_today()`) is written with `department_id` `dept_sales`, `job_id`,
  `job_title` "HPE Sales Rep", `parent_id` `manager`, `work_location_id`, `resource_calendar_id`, `contract_type_id`
  `env.ref("hr.contract_type_permanent")`, `contract_date_start` today - 400 days, `contract_date_end` False, `trial_date_end`
  today - 300 days, `wage` 5233.0, `work_email` "emp.a@example.test", `work_phone` "+20 100 000 0001", `mobile_phone`
  "+20 100 000 0002", `hr_responsible_id` `user_officer`, and every marker field of `data-model.md` section 6.3 with the marker
  value; `partner_bank` (`res.partner.bank`, `acc_number` `MARK-IBAN-27`, `partner_id` `employee_a.work_contact_id`) in
  `bank_account_ids`; tag `MARK-TAG-33` in `category_ids`; `employee_a.message_post(body="MARK-CHATTER-35")`. Versions:
  `old_version = employee_a.create_version({"date_version": today - 730 days, "job_title": "MARK-OLDTITLE-06", "department_id":
  dept_old.id, "work_location_id": location_old.id, "wage": 7311.0, "contract_date_start": False, "contract_date_end": False})`;
  `future_version = employee_a.create_version({"date_version": today + 60 days, "job_title": "MARK-FUTURETITLE-07", "wage":
  9477.0})`; `current_version = employee_a.current_version_id` read before creating the future version. Constant `HPE_MARKERS`
  (dict label -> string) holds every string marker of `data-model.md` section 6, `HPE_DATE_MARKERS` (label -> `datetime.date`)
  the date markers. Helpers `_hpe_set_show_wage`, `_hpe_get_page` (contracts/methods.md section 4); classes `HpeProfileCommon`,
  `HpeProfileHttpCommon`. If `create_version` refuses an explicit False date, create the version with
  `env["hr.version"].create({...})` and explicit dates (research UNVERIFIED row 2).
  Test: `tests/test_profile_fixtures.py` class `TestProfileFixtures(HpeProfileCommon)`: `test_three_versions` (`employee_a.version_ids`
  has 3 records), `test_current_version_is_middle` (`employee_a.current_version_id == cls.current_version`, job title "HPE Sales Rep"),
  `test_markers_stored` (each string marker is readable on its field as `sudo()`), `test_other_employees_exist`. Command:
  `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfileFixtures`.

## Phase 2: Pure helpers (US1)

- [ ] T003 [P] [US1] Write failing tests `addons/hr_portal_eg/tests/test_profile_helpers.py` class `TestProfileHelpers(BaseCase)` (tags
  `post_install`, `-at_install`): `test_status_none` (`contract_status(d, False, False) == "none"`), `test_status_upcoming`,
  `test_status_active_open_ended`, `test_status_active_until_today` (end == today is active), `test_status_ended` (end yesterday),
  `test_status_start_today_is_active`, `test_hhmm` (`8.0 -> "08:00"`, `16.5 -> "16:30"`, `13.25 -> "13:15"`, `24.0 -> "24:00"`,
  `0.0 -> "00:00"`, `None -> "00:00"`, `25 -> "24:00"`, `-1 -> "00:00"`), `test_hhmm_rounds_minutes` (`7.999 -> "08:00"`), `test_format_hours`
  (`40.0 -> "40"`, `37.5 -> "37.5"`, `38.25 -> "38.25"`, `0 -> ""`, `None -> ""`, `-3 -> ""`), `test_limit_constant` (`== 100`).
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfileHelpers` (fails until T004).
- [ ] T004 [US1] Implement `addons/hr_portal_eg/tools/profile.py`: `HPE_DEPARTMENT_MEMBERS_LIMIT = 100`, `contract_status`,
  `float_to_hhmm`, `format_hours` exactly as `contracts/methods.md` section 2 (only `datetime` imported, no Odoo import).
  Test: `TestProfileHelpers` passes.

## Phase 3: US2 My Profile (P1)

- [ ] T005 [US2] Write failing tests `addons/hr_portal_eg/tests/test_profile_values.py` class `TestProfileValues(HpeProfileCommon)`:
  `test_keys` (`set(values) == {"name", "avatar", "job_title", "company", "department", "work_email", "work_phone", "mobile_phone"}`),
  `test_values_of_employee_a` (name equals `employee_a.name`, job title "HPE Sales Rep", company name, department "HPE Sales", work email
  "emp.a@example.test", phones as in T002), `test_plain_values_only` (every value is `str`), `test_called_with_portal_env`
  (`employee_a.with_user(user_a)._hpe_profile_values()` works: the method elevates itself), `test_avatar_is_data_uri` (starts with
  `data:image/`; also for an employee without image), `test_empty_values_are_empty_strings` (employee without phones and department:
  `""`), `test_job_title_falls_back_to_job_position` (version with empty `job_title` and `job_id` set), `test_no_sensitive_key`
  (the keys of `HPE_MARKERS` values never appear in `repr(values)`), `test_ensure_one` (two employees raise `ValueError`).
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfileValues` (fails until T006).
- [ ] T006 [US2] [STRONG] Implement `_hpe_profile_values` in `addons/hr_portal_eg/models/hr_employee_profile.py` per
  `contracts/methods.md` section 1.2 (`employee = self.sudo()  # sudo: ...`, `current_version_id`, avatar to data URI with the bytes/str
  guard). Read only the eight listed values. Test: `TestProfileValues` passes.
- [ ] T007 [US2] Write failing tests in `addons/hr_portal_eg/tests/test_profile_pages.py` (import in `tests/__init__.py`) class
  `TestProfilePages(HpeProfileHttpCommon)`: `test_profile_200` (login `hpe_emp_a`, GET `/my/ess/profile`, 200), `test_shows_own_values`
  (name, "HPE Sales Rep", "emp.a@example.test", "+20 100 000 0001"), `test_no_cache_header` (`Cache-Control` contains `no-store`),
  `test_breadcrumb_and_title` ("My Profile", "Employee Self-Service"), `test_managed_by_hr_note` ("These details are managed by HR. To change
  them, please contact HR."), `test_no_form_controls` (the section `id="hpe_profile"` contains none of `<form`, `<input`, `<textarea`,
  `<select`, `<button`), `test_empty_value_shows_not_set` (clear `mobile_phone` as superuser: "Not set" appears), `test_html_is_escaped`
  (name `<b>x</b>` renders as `&lt;b&gt;x&lt;/b&gt;`), `test_post_not_200` (`_hpe_post("/my/ess/profile", data={"name": "X"})` status in
  (400, 404, 405) and the employee name unchanged), `test_navigation_highlights_profile` (the nav of spec 002 marks key `profile` active:
  skip with `unittest.SkipTest` if spec 002 nav is not installed, UNVERIFIED markup). Test:
  `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfilePages` (fails until T008).
- [ ] T008 [US2] Create the profile page. (1) In `addons/hr_portal_eg/views/portal_profile_templates.xml` add helper `portal_hpe_info_row`
  (`<dt class="col-sm-4 text-muted"><t t-out="label"/></dt><dd class="col-sm-8"><t t-if="value" t-out="value"/><span t-else=""
  class="text-muted">Not set</span></dd>`) and template `portal_hpe_profile` per `data-model.md` section 9 and `routes.md` 1.1 (calls
  `hr_portal_eg.portal_hpe_layout`; first read the real `portal_hpe_layout` of spec 001/002 to see how content is inserted; avatar `<img
  t-if="profile['avatar']" class="o_hpe_avatar rounded-circle" t-att-src="profile['avatar']" alt=""/>`; name and job title beside the
  photo in `.o_hpe_identity`; rows Company, Department, Work email, Work phone, Work mobile; the note). (2) In `controllers/profile.py` add `hpe_profile` exactly as
  `routes.md` section 1 (decorator with `readonly=True`, `isinstance(employee, models.BaseModel)` guard). (3) Add to
  `static/src/scss/hpe_portal.scss`: `.o_hpe_avatar`, `.o_hpe_identity`, `.o_hpe_info`, `.o_hpe_profile_body` and `.o_hpe_week` copied from `docs/design/portal-level-1.html`. Logical Bootstrap classes only. Test: `TestProfilePages` passes; `make lint` passes.

## Phase 4: US1 and US3 My Contract and the wage (P1)

- [ ] T009 [US1] Write failing tests `addons/hr_portal_eg/tests/test_contract_values.py` class `TestContractValues(HpeProfileCommon)`:
  `test_keys_without_wage` (exact key set of `data-model.md` 2.2 without `wage`), `test_current_version_values` (job title "HPE Sales Rep",
  department "HPE Sales", manager "HPE Manager Mia", work location "HPE Cairo HQ", schedule name "HPE 40h", `schedule_hours_per_week`
  `"40"`, contract type "Permanent"), `test_dates_formatted` (`contract_start == format_date(env, today - 400 days)`, `contract_end ==
  ""`, `trial_end == format_date(env, today - 300 days)`), `test_status_active`, `test_other_versions_not_used` (no marker `MARK-OLDTITLE-06`,
  `MARK-FUTURETITLE-07`, "HPE Marker Old Dept", "HPE Marker Old Loc" in `repr(values)`), `test_version_context_key_ignored`
  (`employee_a.with_context(version_id=cls.old_version.id)._hpe_contract_values()` equals the plain call), `test_future_only_version`
  (employee with only a future version: that version is shown, status `upcoming` when its contract starts later), `test_status_ended`
  and `test_status_none` (write dates / clear `contract_date_start` and `contract_date_end`), `test_schedule_rows` (rows Monday..Sunday
  order: Monday `"08:00 - 12:00, 13:00 - 17:00"` ... five rows with `second_hours == ""`; day labels `Monday`, `Tuesday`, `Wednesday`,
  `Thursday`, `Sunday`), `test_touching_periods_are_merged` (08-12 and 12-16 give `"08:00 - 16:00"`),
  `test_lunch_line_not_listed` (add a `lunch` line 12.0-13.0: rows unchanged), `test_flexible_calendar_has_no_rows` (`flexible_hours`
  True: `schedule_rows == []`, `schedule_flexible` True, hours per week still shown), `test_two_weeks_calendar_has_no_rows`,
  `test_no_calendar_no_manager_no_location` (all `""`, no exception), `test_employee_without_version` (`has_version` False,
  `contract_status == "none"`, label "No contract recorded"), `test_plain_values_only` (each value is `str`, `bool` or `list` of dicts of str),
  `test_job_title_from_version_not_employee_context`, `test_called_with_portal_env`. Test:
  `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestContractValues` (fails until T010).
- [ ] T010 [US1] [STRONG] Implement in `addons/hr_portal_eg/models/hr_employee_profile.py`: `_hpe_contract_values` (steps 1-5 of
  `contracts/methods.md` 1.3, **without** the wage step), `_hpe_schedule_rows` (1.4) and `_hpe_empty_contract_values` (1.6). Use
  `employee.current_version_id` only; check `version.employee_id == employee`; status labels with `self.env._`; dates with `format_date`.
  Test: `TestContractValues` passes (the wage tests of T011 still fail).
- [ ] T011 [US3] [STRONG] Write failing tests in `addons/hr_portal_eg/tests/test_contract_values.py` class `TestWageRule(HpeProfileCommon)`:
  `test_wage_key_absent_by_default` (`"wage" not in values`), `test_wage_not_in_repr_when_off` (`"5233"` and `"5,233"` not in `repr(values)`),
  `test_wage_field_not_read_when_off` (wrap the record field access with
  `unittest.mock.patch("odoo.models.BaseModel.__getitem__", autospec=True, side_effect=spy)`, defined at `odoo/orm/models.py:6693`; `spy(record, key)`
  appends `key` to a list when `record._name == "hr.version"` and returns `original(record, key)`; assert `"wage"` and `"contract_wage"` are not in the list
  when the setting is off and `"wage"` is in it when on), `test_wage_shown_when_on` (setting on:
  `values["wage"]` contains `"5,233.00"` and the company currency symbol), `test_wage_uses_current_version` (not 7311 or 9477),
  `test_wage_zero_is_hidden` (wage 0 and setting on: key absent), `test_setting_is_per_company` (set on for company A only: `employee_c`
  `_hpe_contract_values()` has no `wage`), `test_setting_read_from_employee_company` (switching the company of the caller's env does not matter),
  `test_wage_formatted_with_language` (`with_context(lang="ar_001")` if the language is installed, else skip: the string is non-empty),
  `test_no_other_money_key` (no key other than `wage` contains digits of the wage), `test_contract_wage_never_returned`. Test:
  `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestWageRule` (fails until T012).
- [ ] T012 [US3] [STRONG] Add the wage step (step 6 of `contracts/methods.md` 1.3) as the **last** statements of `_hpe_contract_values`:
  `if employee.company_id.hpe_show_wage:` then, only inside it, read `version.wage`; `if wage > 0: values["wage"] = format_amount(self.env,
  wage, version.currency_id)`. No other statement may read `wage` or `contract_wage`. Test: `TestWageRule` and `TestContractValues` pass.
- [ ] T013 [US1] Write failing tests in `addons/hr_portal_eg/tests/test_profile_pages.py` class `TestContractPage(HpeProfileHttpCommon)`:
  `test_contract_200_no_store`, `test_shows_job_values` (job title, department, manager name "HPE Manager Mia", location "HPE Cairo HQ"),
  `test_shows_schedule` ("08:00 - 12:00, 13:00 - 17:00", "Sunday", and the name "HPE 40h" absent), `test_shows_schedule_name_without_rows` (flexible schedule),
  `test_shows_second_time` ("or" and "10:00 - 18:00" once, after T030), `test_shows_contract_values` ("Permanent", the formatted start
  date, "Open-ended", the formatted trial end, "Active" badge), `test_other_versions_absent` (no `MARK-OLDTITLE-06`, `MARK-FUTURETITLE-07`,
  `7,311`, `9,477`), `test_wage_row_absent_by_default` (no `id="hpe_contract_wage"`, no "Monthly gross wage", no "5,233"),
  `test_wage_row_present_when_on` (switch on, exactly one `id="hpe_contract_wage"` containing `5,233.00`, label "Monthly gross wage"),
  `test_empty_state_without_version` (patch `_hpe_contract_values` to return the empty dict: "No contract information" and the text),
  `test_ended_status_badge` (contract end yesterday: "Ended" with class `text-bg-secondary`), `test_upcoming_status_badge` (`text-bg-warning`),
  `test_no_form_controls`, `test_manager_contact_not_shown` (`mgr.marker@example.test`, `MARK-MGRPHONE-01` absent), `test_query_params_ignored`
  (`?employee_id=<B id>&version_id=<old id>` shows A's data), `test_ahmed_sees_own_contract` (login `hpe_emp_c`: his job values, none of A's).
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestContractPage` (fails until T014).
- [ ] T014 [US1] Add template `portal_hpe_contract` to `addons/hr_portal_eg/views/portal_profile_templates.xml` (structure of `routes.md` 1.1: three
  `card` blocks with ids `hpe_contract_job`, `hpe_contract_schedule`, `hpe_contract_contract`; status badge classes `text-bg-success`
  (active), `text-bg-warning` (upcoming), `text-bg-secondary` (ended, none); "Open-ended" when `contract_end` is empty and `contract_start` is
  set; the wage row `<div id="hpe_contract_wage" t-if="contract.get('wage')">` using `portal_hpe_info_row` with label "Monthly gross wage";
  empty state `hr_portal_eg.portal_hpe_empty_state` with title "No contract information" and text "HR has not recorded your job and contract
  details yet." when `not contract['has_version']`) and the route `hpe_contract` in `controllers/profile.py`. Test: `TestContractPage` passes.

## Phase 5: US5 My Department (P2)

- [ ] T015 [US5] Write failing tests `addons/hr_portal_eg/tests/test_department_values.py` class `TestDepartmentValues(HpeProfileCommon)`:
  `test_keys`, `test_members_of_own_department` (employee A and `colleague`, ordered by name, names and job titles "HPE Sales Rep" and
  "Account Manager", `is_me` True only for A), `test_total_and_not_truncated`, `test_other_department_not_listed` (B, Dan absent), `test_other_company_not_listed`
  (create a company B employee in a department with the same name: absent), `test_archived_colleague_not_listed`, `test_manager_name`
  (department manager set to `manager`: "HPE Manager Mia"; none: `""`), `test_no_department` (`{"department": "", "manager": "", "members": [],
  "total": 0, "truncated": False}`), `test_truncation` (patch `HPE_DEPARTMENT_MEMBERS_LIMIT` in `odoo.addons.hr_portal_eg.tools.profile` to 2 via
  `unittest.mock.patch`: three members, 2 rows, `total == 3`, `truncated` True), `test_member_keys_only` (each member dict has exactly the keys
  `name`, `job_title`, `is_me`), `test_colleague_private_data_absent` (`col.marker@example.test`, `MARK-COLPHONE-04`, `MARK-COLPRIV-05` not in
  `repr(values)`), `test_job_title_is_current_version_of_member` (give the colleague an old version with title "MARK-OLDCOL-36": not shown),
  `test_department_note_absent` (`MARK-DEPTNOTE-34`). Test:
  `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestDepartmentValues` (fails until T016).
- [ ] T016 [US5] [STRONG] Implement `_hpe_department_values` in `addons/hr_portal_eg/models/hr_employee_profile.py` per `contracts/methods.md` 1.5
  (`from ..tools import profile as hpe_profile`; read the limit as `hpe_profile.HPE_DEPARTMENT_MEMBERS_LIMIT` at call time so that the test patch works;
  `# sudo:` on the two sudo uses; members searched with the stored `current_version_id.department_id` path). Test: `TestDepartmentValues` passes.
- [ ] T017 [US5] Write failing tests in `addons/hr_portal_eg/tests/test_profile_pages.py` class `TestDepartmentPage(HpeProfileHttpCommon)`: `test_department_200`,
  `test_lists_members` (A's name with the "You" marker, "HPE Colleague Col", "Account Manager", department name, manager name), `test_other_department_absent`
  ("HPE Marker Bea", "HPE Marker Dan", "HPE Marker Cyd"), `test_colleague_contact_absent`, `test_truncated_line` (patched limit 1: "Showing 1 of 2 colleagues."),
  `test_empty_state_without_department` ("No department", "You are not assigned to a department yet."), `test_no_form_controls`. Test:
  `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestDepartmentPage` (fails until T018).
- [ ] T018 [US5] Add template `portal_hpe_department` to `views/portal_profile_templates.xml` (`id="hpe_department"`, `id="hpe_department_members"`, `list-group`,
  "You" badge `badge text-bg-primary ms-2`, truncated line "Showing %(shown)s of %(total)s colleagues." built with `t-out` and `request.env._` formatting in the template or by
  passing the text from the method: use QWeb `<t t-translation="on">` free text with `<t t-out="..."/>` placeholders so that translation works; empty state `portal_hpe_empty_state`
  "No department") and the route `hpe_department` in `controllers/profile.py`. Test: `TestDepartmentPage` passes.

## Phase 6: US7 Tiles (P2)

- [ ] T019 [US7] Write failing tests in `addons/hr_portal_eg/tests/test_profile_tiles.py` class `TestProfileTiles(HpeProfileHttpCommon)` then implement the override
  `_hpe_service_tiles` in `models/hr_employee_profile.py` (`contracts/methods.md` 1.1). Tests: `test_three_tiles` (`employee_a._hpe_service_tiles()` keys `contract`, `department`,
  `profile`, sequences 10/20/30, exact urls, icons `fa-file-text-o`, `fa-sitemap`, `fa-user`, titles "My Contract", "My Department", "My Profile", `badge` False),
  `test_appends_to_super` (patch the core hook to return one extra tile: it stays first and the three follow), `test_dashboard_shows_tiles_in_order` (GET `/my/ess`: the three titles
  in order, three `col-4` tiles when only core is installed), `test_every_tile_url_returns_200` (for each tile url `url_open(url, allow_redirects=False).status_code == 200`),
  `test_tiles_have_no_badge_or_money`, `test_tile_urls_pass_spec_002_filter` (each url starts with `/my/ess`). Test:
  `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfileTiles`.

## Phase 7: US4 Security proof (P1)

- [ ] T020 [US4] [STRONG] Create `addons/hr_portal_eg/tests/test_profile_security.py` class `TestProfileAccess(HpeProfileHttpCommon)` tagged `hpe_security`; a class constant
  `PAGES = ("/my/ess/profile", "/my/ess/contract", "/my/ess/department")` and loops with `subTest`: `test_anonymous_redirected_to_login` (`assertRedirectsToLogin`), `test_customer_redirected`
  (login `hpe_customer`: 303, `Location` ends with `/my?hpe_notice=no_access`), `test_flag_off_redirected` (employee A flag off by `sudo().write`), `test_internal_user_without_flag_redirected`
  (`user_internal_plain`), `test_user_without_group_redirected` (remove `group_hpe_employee` from `user_a`), `test_revoked_mid_session` (GET 200, officer revokes with
  `employee_a.with_user(self.user_officer).action_hpe_revoke_portal_access()`, GET 303 in the same session; then `_hpe_grant` again: 200), `test_archived_employee_redirected`,
  `test_id_paths_are_404` (`assertHpeNotFound(f"/my/ess/contract/{employee_b.id}")` and profile, department), `test_query_selectors_ignored` (`?employee_id=B`, `?id=B`, `?version_id=<old>`,
  `?department_id=<other>`: A's values, none of B's markers), `test_post_not_served` (POST with CSRF to each page: status in (400, 404, 405), data unchanged), `test_wrong_method_put_delete`,
  `test_other_company_user_sees_only_own` (login `hpe_emp_c`: "HPE Marker Cyd" present on his pages, A's name absent), `test_two_employees_one_user_uses_current_company`
  (give `user_a` a second employee in company B with flag: pages still show company A's data), `test_rpc_denied_for_employee` (`assertCallKwDenied("hpe_emp_a", model, "read"/"search_read"/"write", ...)` for
  `hr.employee`, `hr.version`, `hr.department`, `hr.job`, `hr.work.location`, `hr.contract.type`, `resource.calendar`), `test_rpc_denied_for_customer` (same as `hpe_customer`),
  `test_private_methods_not_callable` (`assertCallKwDenied("hpe_emp_a", "hr.employee", "_hpe_contract_values", [[id]])` and the two others), `test_no_access_rows_added` (the module
  has exactly the one row and two rules of spec 002: reuse its scan helper or count `ir.model.access`/`ir.rule` with `ir.model.data` module `hr_portal_eg`). Test:
  `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfileAccess`. (Passes only after T008, T014, T018; run it at the end of Phase 5.)
- [ ] T021 [US4] [STRONG] In the same file add class `TestNeverExposed(HpeProfileHttpCommon)` tagged `hpe_security`: `test_string_markers_absent` (fetch the four pages `/my/ess`,
  `/my/ess/profile`, `/my/ess/contract`, `/my/ess/department` as `hpe_emp_a` with the switch on **and** off; for every value of `HPE_MARKERS` `assertNotIn(marker, html)` with
  `subTest(marker)`; the allowed exceptions are only the values listed as shown in `data-model.md` sections 1 and 2), `test_date_markers_absent` (each `HPE_DATE_MARKERS` date
  in `format_date(env, d)`, ISO form and `%d/%m/%Y` absent), `test_label_markers_absent` (the labels "Passport", "Identification", "Bank", "Emergency", "Birthday", "Marital", "Nationality",
  "Badge", "PIN", "Spouse", "Visa", "Permit", "Private" absent from the page content), `test_other_people_absent` (B, C and Dan names, B's email absent on profile and contract pages),
  `test_manager_only_name_shown` (contract page contains "HPE Manager Mia" and none of the manager markers), `test_no_database_ids_in_html` (regex: no `employee_id=`, `version_id=`,
  `/web/image/hr.employee`, `/hr.version/`, `data-employee-id`, `data-res-id`; the login `hpe_emp_a` absent from the content), `test_dashboard_shows_nothing_sensitive` (`/my/ess` HTML has
  no marker and no money). Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestNeverExposed`.
- [ ] T022 [US3] [STRONG] In the same file add class `TestWageExposure(HpeProfileHttpCommon)` tagged `hpe_security`: `test_wage_absent_everywhere_by_default` (4 pages x headers
  `Accept: text/html` and `Accept: application/json`: neither `5,233`, `5233`, `7,311`, `9,477` nor the lower-case word "wage" in the response body, status 200 and HTML content type),
  `test_wage_only_on_contract_page_when_on` (setting on: contract page has exactly one `5,233.00`; `/my/ess`, profile, department have none), `test_company_b_unaffected` (on for A: `hpe_emp_c`
  contract page has no wage; on for B only: A's page has none), `test_wage_not_in_my_home_or_counters` (`/my` HTML and a POST of `/my/counters` JSON-RPC contain no amount), `test_rpc_wage_read_denied`
  (`assertCallKwDenied("hpe_emp_a", "hr.version", "read", [[version.id], ["wage"]])` and the same on `hr.employee` with `contract_wage`, and `search_read` with `wage` domain),
  `test_wage_not_in_logs` (`self.assertLogs` or `mute_logger`-free check: capture log records during the page requests with the setting on: no record contains `5,233`),
  `test_setting_change_takes_effect_without_login` (on then off in one session: second GET has no wage). Test:
  `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestWageExposure`.
- [ ] T023 [US4] [STRONG] In the same file add class `TestRpcSelfRead(HpeProfileHttpCommon)` tagged `hpe_security` (gap G-L1-036): for each field of `["pin", "barcode", "additional_note",
  "private_street", "private_phone", "private_email", "emergency_contact", "emergency_phone", "km_home_work", "visa_expire", "work_email", "job_title", "work_location_id"]` call
  `res.users` `read` for the user's own id as `hpe_emp_a` (`subTest(field)`) with `self.make_jsonrpc_request("/web/dataset/call_kw/res.users/read", {"model": "res.users",
  "method": "read", "args": [[user_a.id], [field]], "kwargs": {}})` after `_hpe_login`, catching `odoo.tests.common.JsonRpcException`: the test passes when the call is refused (JSON-RPC error with `AccessError`)
  **or** the returned value does not contain the marker of that field (`MARK-PIN-29`, `MARK-BADGE-28`, `MARK-NOTE-32`, `MARK-STREET-18`, `MARK-PHONE-22`, `mark-private-23@example.test`,
  `MARK-EMERG-25`, `MARK-EPHONE-26`). Also `test_no_other_user_read` (reading `user_b` is refused or returns nothing) and `test_employee_ids_not_followed` (reading `employee_id` fields yields no
  employee data). If any marker is returned, the test fails: do NOT weaken it; record the finding in `docs/gaps/L1.md` under G-L1-036 and raise it to the project owner before merging.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestRpcSelfRead`.
- [ ] T024 [P] [US4] Add to `addons/hr_portal_eg/tests/test_profile_pages.py` class `TestProfileTemplates(HpeProfileCommon)`: `test_templates_exist` (XML ids `hr_portal_eg.portal_hpe_profile`,
  `portal_hpe_contract`, `portal_hpe_department`, `portal_hpe_info_row`), `test_no_physical_direction_classes` (regex over the `arch_db` of the four views finds none of `\b(ml|mr|pl|pr)-[0-9]`,
  `text-left`, `text-right`, `float-left`, `float-right`, `border-left`, `border-right`, `rounded-left`, `rounded-right`), `test_no_inline_style_or_script` (no `style=`, no `<script`), `test_output_is_escaped`
  (no `t-raw` and no `t-out` with `Markup` or `|safe`: scan `arch_db` for `t-raw` and `t-esc` absent, `t-out` only), `test_no_form_in_arch` (no `<form`, `<input`, `<button` tag), `test_values_not_records`
  (the controller passes only dict values: patch `HrPortal._hpe_render` to capture `values` and assert no value is a `models.BaseModel` except the popped `employee`). Test:
  `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfileTemplates`.

## Phase 8: US6 Account guard (P2)

- [ ] T025 [US6] [STRONG] Write failing tests `addons/hr_portal_eg/tests/test_account_guard.py` class `TestAccountGuard(HpeProfileHttpCommon)` tagged `hpe_security`: `test_account_page_redirects_employee`
  (`hpe_emp_a` GET `/my/account`: 303 to `/my/ess/profile?hpe_notice=contact_managed`; following it shows "Your contact details are managed by HR. Please contact HR to change them."),
  `test_account_redirect_with_query` (`/my/account?redirect=/my/addresses` also redirects), `test_account_flag_off_goes_home` (flag off: 303 to `/my?hpe_notice=contact_managed`),
  `test_customer_account_page_native` (`hpe_customer` GET `/my/account`: 200), `test_address_submit_refused_for_own_contact` (POST `/my/address/submit` with CSRF, `partner_id` = `employee_a.work_contact_id.id`,
  `name`, `email`, `phone`, `street`, `city`, `country_id`, `address_type=billing`: 200, JSON `{"invalid_fields": [], "messages": [<text>]}`; afterwards the partner's `name`, `email`, `phone` and
  `employee_a.work_email`, `work_phone` are unchanged), `test_address_submit_refused_for_other_employee_contact` (partner of employee B), `test_address_submit_without_csrf_is_400`,
  `test_address_submit_non_numeric_partner_id` (`partner_id=abc`: not our JSON message; native behaviour, no 500 from our code: status 200 or 4xx/5xx equal to the native result for a customer),
  `test_customer_address_submit_native` (`hpe_customer` posts valid values for his own partner: partner updated), `test_child_address_of_employee_unaffected` (create a child `delivery` partner of
  A's work contact and post its id: not refused by the guard; skip with `unittest.SkipTest` if native refuses for another reason), `test_new_address_unaffected` (no `partner_id`), `test_deactivate_refused_for_employee`
  (POST `/my/deactivate_account` with `validation=hpe_emp_a`, `password=hpe_emp_ax...` per `_hpe_login` rule: 303 to `/my?hpe_notice=account_managed`; `user_a.active` still True; `employee_a.user_id == user_a`),
  `test_deactivate_wrong_password_still_refused` (the guard runs before the password check), `test_deactivate_native_for_customer` (`hpe_customer` with a wrong password: no `account_managed` in `Location`,
  user still active), `test_password_change_still_works` (employee POST `/my/security` with the right old password changes it: the new password authenticates), `test_notice_codes` (`HrPortal()._hpe_notice_messages()`
  contains `contact_managed` and `account_managed` plus `no_access`), `test_overrides_are_decorated` (`hasattr(HrPortalAccountGuard.<name>, "original_routing")` for `account`, `portal_address_submit`, `deactivate_account`:
  the missing-decorator warning is also caught by the install log check of T001). Test:
  `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestAccountGuard` (fails until T026).
- [ ] T026 [US6] [STRONG] Implement `addons/hr_portal_eg/controllers/account_guard.py` exactly as `contracts/methods.md` section 3.2 and `routes.md` section 2: `_hpe_user_has_employee`,
  `_hpe_partner_is_employee_contact`, `_hpe_contact_managed_message`, `_hpe_notice_messages` (calls `super()` first), and the three overrides each decorated with a bare `@route()` imported from `odoo.http`;
  `partner_id` parsed with `int()` inside `try/except (TypeError, ValueError)`; refusals never call `super()` and never write; `# sudo:` comments on the two sudo uses; JSON built with `json.dumps`. Check the
  Odoo log of `make test` has no "is not decorated by @route()" warning. Test: `TestAccountGuard` passes.

## Phase 9: Demo data and polish

- [ ] T027 [P] [US7] Create `addons/hr_portal_eg/data/hpe_demo_contracts.xml` (`<odoo><data noupdate="1">`): update records `hpe_employee_mona` (`contract_type_id` ref `hr.contract_type_permanent`), `hpe_employee_youssef`
  (`contract_type_id` ref `hr.contract_type_temporary`, `contract_date_end` `eval="(DateTime.today() + relativedelta(months=6)).strftime('%Y-%m-%d')"`, `trial_date_end` `eval="(DateTime.today() + relativedelta(months=1)).strftime('%Y-%m-%d')"`),
  `hpe_employee_ahmed` (`contract_type_id` ref `hr.contract_type_full_time`) and create `hr.version` record `hpe_version_mona_old` (`data-model.md` section 10). Write the test first in
  `tests/test_profile_demo.py` class `TestProfileDemo(HpeProfileCommon)` (skip unless `loaded_demo_data(self.env)`): `test_contract_types`, `test_youssef_fixed_term_dates`, `test_mona_old_version_exists_and_is_not_current`
  (`current_version_id` is not `hpe_version_mona_old`), `test_mona_contract_values_ignore_old_version` ("Junior Sales Representative" and `7,311` not in the values), `test_demo_pages_200` (HttpCase subclass: login `mona`/`demo`,
  the three pages 200). Test: `make demo-ci` (runs `TEST_TAGS=/hr_portal_eg:TestProfileDemo`) passes with a clean log; `make test ADDON=hr_portal_eg` without demo still passes.
- [ ] T028 [P] Add to `addons/hr_portal_eg/tests/test_profile_pages.py` the constant `HPE_PROFILE_MAX_QUERIES = 40` and class `TestProfileQueries(HpeProfileHttpCommon)`: for each of the three pages, warm up with one request, then
  count the SQL queries of the second request as a counter difference (`self.cr.sql_log_count` before and after, the same technique spec 002 uses for
  `HPE_SHELL_MAX_QUERIES`; `assertQueryCount` at `odoo/tests/common.py:604` is an exact-count helper and is not used) and assert it is at most 40. If a page needs more, optimise (prefetch, fewer sudo records) before raising the constant, and note it for G-L1-089. Test:
  `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfileQueries`.
- [ ] T029 Run the full quickstart (`specs/003-profile-contract/quickstart.md`) on `hrp_demo`, fix any step that does not match, then run `make lint`, `make test ADDON=hr_portal_eg`,
  `make test ADDON=hr_portal_eg TEST_TAGS=hpe_security` and `make coverage` (coverage of this spec's files at least 90%; record the number in the pull request description). Re-run spec 001 and 002 tests and,
  when spec 006 is implemented, its `test_every_dashboard_link_returns_200`. Test: the commands above all pass.

- [ ] T030 [US1] Second schedule (FR-024). Write failing tests `addons/hr_portal_eg/tests/test_second_schedule.py` class `TestSecondSchedule(HpeProfileCommon)`: `test_second_time_on_matching_day` (second
  schedule with Sunday 10:00 - 18:00: the Sunday row has `second_hours == "10:00 - 18:00"`, the others `""`), `test_day_only_in_second_schedule_ignored`, `test_no_second_schedule`, `test_archived_flexible_or_two_week_second_ignored`,
  `test_second_of_second_not_followed`, `test_cannot_be_itself`, `test_other_company_refused`, `test_shared_schedule_accepted`, `test_form_view_has_field`, `test_hours_per_week_from_main_schedule`. Then implement
  `models/resource_calendar.py`, `views/resource_calendar_views.xml` (`data-model.md`, "Field added to `resource.calendar`") and the `second_hours` part of `_hpe_schedule_rows` (`contracts/methods.md` 1.4).
  Demo, in `data/hpe_demo_contracts.xml`: schedule `hpe_calendar_cairo_second` "Cairo late start Sun, Thu 10:00-18:00" (company `hpe_company_nile_heights`, tz `Africa/Cairo`, only Sunday and Thursday 10:00 - 14:00 and
  14:00 - 18:00) set as second schedule of `hpe_calendar_cairo`; add `test_mona_second_time` to `TestProfileDemo`.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestSecondSchedule`.

## Dependencies and order

T001 first. T002 and T003 can run in parallel; T003 -> T004. T002 -> T005 -> T006 -> T007 -> T008. T002 -> T009 -> T010 -> T011 -> T012 -> T013 -> T014 (T013 needs T008 for the helper template and T012 for the wage row).
T002 -> T015 -> T016 -> T017 -> T018. T019 after T004 and T018. T020 to T023 after T008, T014, T018 (T020 may start earlier with skipped pages only if they do not exist; run it after Phase 5).
T024 after T018. T025 -> T026 after T001 (independent of the pages). T027 after T014. T028 after T018. T030 after T010, its page test after T014, its demo part after T027. T029 last.

## Definition of done

- [ ] Every task above is checked and its `Test:` passes; `make test ADDON=hr_portal_eg` and `make lint` are clean; the install log has no warning.
- [ ] `make test ADDON=hr_portal_eg TEST_TAGS=hpe_security` passes (all `[STRONG]` security tests tagged).
- [ ] The three pages answer 200 for Mona and carry the ids and classes of `contracts/routes.md` 1.1 (spec 006 relies on the tiles, urls and ids).
- [ ] The wage appears only on the contract page and only when the company setting is on (T011, T012, T022); never in HTML, JSON, logs or dashboard.
- [ ] No marker of the never-exposed list appears on any page (T021); no value of another version or another employee appears (T009, T013, T020).
- [ ] The module still has exactly one access row and two record rules, none for `base.group_portal` or `group_hpe_employee` (T020).
- [ ] The three native account paths are guarded for employees and unchanged for customers (T025, T026); G-L1-023 is `resolved` in `docs/gaps/L1.md`.
- [ ] No `sudo()` without a `# sudo:` comment; no template placeholder or leftover marker in the spec files; templates use logical Bootstrap classes only (T024).
- [ ] The findings of `TestRpcSelfRead` (G-L1-036) are recorded in the gap file.
- [ ] Specs 001, 002, 004, 005 and 006 tests still pass (no name they use was changed).
- [ ] Quickstart executed once on `hrp_demo` (T029); coverage of this spec's code is at least 90%.
- [ ] Gaps G-L1-030 to G-L1-039 reviewed; answers that change behaviour are reflected in the code or the docs.
