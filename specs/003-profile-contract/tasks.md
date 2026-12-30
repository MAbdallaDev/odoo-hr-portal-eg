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

## Rules for this file (read before T001)

- **Paths.** Task paths say `addons/hr_portal_eg/...`. In this checkout the addon folder is `hr_portal_eg/` at the repository root: read
  `addons/hr_portal_eg/x` as `hr_portal_eg/x` (G-L1-020). Check with `ls` before you create a file.
- **Preflight (no tick).** Before T001 run the command below. It must print one file name per line for every name. If any name prints
  nothing, stop and report: spec 002 is not merged or a name changed.

  ```bash
  for n in _hpe_get_portal_employee _hpe_employee_or_redirect _hpe_render _hpe_service_tiles _hpe_notice_messages _hpe_clean_tiles \
    _hpe_today portal_hpe_layout portal_hpe_empty_state hpe_show_wage assertCallKwDenied assertHpeNotFound assertRedirectsToLogin \
    _hpe_setup_base _hpe_grant loaded_demo_data; do printf "%s: " "$n"; grep -rl "$n" hr_portal_eg --include=*.py --include=*.xml | head -1; echo; done
  ```

- **Evidence.** Every task has an `Evidence:` line. Before you tick a task, replace its placeholder with the exact command, its real
  result (for example `Ran 14 tests ... OK`, `log clean`) and the date. No evidence means no tick. Copy the output; never write "should
  pass". If a command was not run, write `NOT RUN` and leave the task unticked.
- **MANUAL.** A task marked `[MANUAL]` needs a person (browser, phone width, Arabic, quickstart). An automated run never ticks it, never writes
  evidence for it and never ticks a Definition of done line marked MANUAL. The report says "not run (MANUAL)". The maintainer ticks it
  with the date.
- **Every requirement has a test.** "Requirement coverage" below maps each FR and SC to tasks and tests. When you add, rename or drop a
  test, update that table in the same commit.
- **Numbers.** A number that appears in more than one file is listed in "Numbers register". When you change one, run its grep, fix every
  copy and say so in the report. Measured numbers (query counts, coverage, test counts) go into "Measured numbers" in this file, not only
  into the pull request description.
- **Design rules.** "Design rules checklist" lists what `docs/design/design-guide.md` requires of this spec and how each rule is checked.
  Read it before T008, T014, T018 and T033.
- **Documents in the same commit.** If a task changes a name, number, message or behaviour written in `spec.md`, `plan.md`,
  `data-model.md`, `contracts/*` or `quickstart.md`, fix those files in the same commit. T034 checks what was missed; it does not
  replace this rule.
- **Hostile values.** Every text a page shows comes from a field that a person typed. T032 proves each one is escaped; if you add a value
  to a page, add it to T032.
- **Order.** T031 to T036 are listed at the end but have their own dependencies: follow "Dependencies and order", not the file order.
  T002 is long: build it block by block (lists in the text) and run its test after each block.

## Phase 1: Setup

- [X] T001 Update `addons/hr_portal_eg/__manifest__.py`: append `views/portal_profile_templates.xml` to `data` (after
  `views/portal_templates.xml`) and `data/hpe_demo_contracts.xml` to `demo` (after the three spec 001 demo files). Create empty
  valid files: `views/portal_profile_templates.xml` (`<odoo/>`), `data/hpe_demo_contracts.xml` (`<odoo/>`),
  `models/hr_employee_profile.py` (imports and `class HrEmployee(models.Model): _inherit = "hr.employee"`),
  `tools/profile.py` (docstring only), `controllers/profile.py` (`class HrPortalProfile(HrPortal): pass`),
  `controllers/account_guard.py` (`class HrPortalAccountGuard(HrPortal): pass`); import `hr_employee_profile` in
  `models/__init__.py` and `profile`, `account_guard` in `controllers/__init__.py` (after `portal`). `controllers/profile.py`
  and `account_guard.py` import `HrPortal` with `from .portal import HrPortal`.
  Test: `make test ADDON=hr_portal_eg` installs, the log checker prints OK (no "is not decorated by @route()" warning), and the
  tests of specs 001 and 002 still pass.
  Covers: setup (manifest, imports, install log).
  Evidence: `make test ADDON=hr_portal_eg TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 189 tests, check_odoo_log: OK - clean log, no "is not decorated by @route()" warning (grep count 0); `make lint` passed (2026-12-21).
- [X] T002 [P] Create `addons/hr_portal_eg/tests/common_profile.py` and `tests/test_profile_fixtures.py` (import both in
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
  Covers: fixtures for SC-002 and FR-050 (markers), FR-021 (three versions).
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfileFixtures TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 4 tests, clean log; whole addon: 193 tests, 0 failed, clean log; `make lint` passed (2026-12-21). `len(HPE_MARKERS) == 42`, `len(HPE_DATE_MARKERS) == 6`; no marker field skipped. `create_version` accepted explicit False dates. PIN marker is digits-only `290029` (G-L1-116).

## Phase 2: Pure helpers (US1)

- [X] T003 [P] [US1] Write failing tests `addons/hr_portal_eg/tests/test_profile_helpers.py` class `TestProfileHelpers(BaseCase)` (tags
  `post_install`, `-at_install`): `test_status_none` (`contract_status(d, False, False) == "none"`), `test_status_upcoming`,
  `test_status_active_open_ended`, `test_status_active_until_today` (end == today is active), `test_status_ended` (end yesterday),
  `test_status_start_today_is_active`, `test_hhmm` (`8.0 -> "08:00"`, `16.5 -> "16:30"`, `13.25 -> "13:15"`, `24.0 -> "24:00"`,
  `0.0 -> "00:00"`, `None -> "00:00"`, `25 -> "24:00"`, `-1 -> "00:00"`), `test_hhmm_rounds_minutes` (`7.999 -> "08:00"`), `test_format_hours`
  (`40.0 -> "40"`, `37.5 -> "37.5"`, `38.25 -> "38.25"`, `0 -> ""`, `None -> ""`, `-3 -> ""`), `test_limit_constant` (`== 100`).
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfileHelpers` (fails until T004).
  Covers: FR-022, FR-023, FR-040 (limit constant).
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfileHelpers TEST_DB=hrp_test003 ARGS="--http-port=8021"` before T004 -> 10 errors, AttributeError: module `tools.profile` has no attribute `contract_status` / `float_to_hhmm` / `format_hours` / `HPE_DEPARTMENT_MEMBERS_LIMIT` (2026-12-21).
- [X] T004 [US1] Implement `addons/hr_portal_eg/tools/profile.py`: `HPE_DEPARTMENT_MEMBERS_LIMIT = 100`, `contract_status`,
  `float_to_hhmm`, `format_hours` exactly as `contracts/methods.md` section 2 (only `datetime` imported, no Odoo import).
  Test: `TestProfileHelpers` passes.
  Covers: FR-022, FR-023, FR-040.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfileHelpers TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 10 tests, clean log; whole addon: 0 failed, 0 error(s) of 203 tests, clean log; `make lint` passed (2026-12-21).

## Phase 3: US2 My Profile (P1)

- [X] T005 [US2] Write failing tests `addons/hr_portal_eg/tests/test_profile_values.py` class `TestProfileValues(HpeProfileCommon)`:
  `test_keys` (`set(values) == {"name", "avatar", "job_title", "company", "department", "work_email", "work_phone", "mobile_phone"}`),
  `test_values_of_employee_a` (name equals `employee_a.name`, job title "HPE Sales Rep", company name, department "HPE Sales", work email
  "emp.a@example.test", phones as in T002), `test_plain_values_only` (every value is `str`), `test_called_with_portal_env`
  (`employee_a.with_user(user_a)._hpe_profile_values()` works: the method elevates itself), `test_avatar_is_data_uri` (starts with
  `data:image/`; also for an employee without image), `test_empty_values_are_empty_strings` (employee without phones and department:
  `""`), `test_job_title_falls_back_to_job_position` (version with empty `job_title` and `job_id` set), `test_no_sensitive_key`
  (the keys of `HPE_MARKERS` values never appear in `repr(values)`), `test_ensure_one` (two employees raise `ValueError`).
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfileValues` (fails until T006).
  Covers: FR-004, FR-010.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfileValues TEST_DB=hrp_test003 ARGS="--http-port=8021"` before T006 -> 9 errors, AttributeError: 'hr.employee' object has no attribute '_hpe_profile_values' (2026-12-21).
- [X] T006 [US2] [STRONG] Implement `_hpe_profile_values` in `addons/hr_portal_eg/models/hr_employee_profile.py` per
  `contracts/methods.md` section 1.2 (`employee = self.sudo()  # sudo: ...`, `current_version_id`, avatar to data URI with the bytes/str
  guard). Read only the eight listed values. Test: `TestProfileValues` passes.
  Covers: FR-004, FR-010, FR-052.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfileValues TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 9 tests, clean log; whole addon: 0 failed, 0 error(s) of 212 tests, clean log; `make lint` passed (2026-12-22). Guard red: replaced `self.sudo()` with `self`, `TestProfileValues.test_called_with_portal_env` failed with AccessError (Access Denied on hr.employee.public), guard restored.
- [X] T007 [US2] Write failing tests in `addons/hr_portal_eg/tests/test_profile_pages.py` (import in `tests/__init__.py`) class
  `TestProfilePages(HpeProfileHttpCommon)`: `test_profile_200` (login `hpe_emp_a`, GET `/my/ess/profile`, 200), `test_shows_own_values`
  (name, "HPE Sales Rep", "emp.a@example.test", "+20 100 000 0001"), `test_no_cache_header` (`Cache-Control` contains `no-store`),
  `test_breadcrumb_and_title` ("My Profile", "Employee Self-Service"), `test_managed_by_hr_note` ("These details are managed by HR. To change
  them, please contact HR."), `test_no_form_controls` (the section `id="hpe_profile"` contains none of `<form`, `<input`, `<textarea`,
  `<select`, `<button`), `test_empty_value_shows_not_set` (clear `mobile_phone` as superuser: "Not set" appears), `test_html_is_escaped`
  (name `<b>x</b>` renders as `&lt;b&gt;x&lt;/b&gt;`), `test_post_not_200` (`_hpe_post("/my/ess/profile", data={"name": "X"})` status in
  (400, 404, 405) and the employee name unchanged), `test_navigation_highlights_profile` (the nav of spec 002 marks key `profile` active:
  skip with `unittest.SkipTest` if spec 002 nav is not installed, UNVERIFIED markup). Test:
  `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfilePages` (fails until T008).
  Covers: FR-001, FR-003, FR-010, FR-011.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfilePages TEST_DB=hrp_test003 ARGS="--http-port=8021"` before T008 -> 7 failed, 1 error, 2 skipped of 10 tests (route missing: 404 / no `hpe_profile` section) (2026-12-22).
- [X] T008 [US2] Create the profile page. (1) In `addons/hr_portal_eg/views/portal_profile_templates.xml` add helper `portal_hpe_info_row`
  (`<dt class="col-sm-4 text-muted"><t t-out="label"/></dt><dd class="col-sm-8"><t t-if="value"><bdi t-att-dir="'ltr' if ltr else None"><t t-out="value"/></bdi></t><span t-else=""
  class="text-muted">Not set</span></dd>`; the helper takes an optional `ltr` argument, true for dates, hours and phone numbers: rule D-10) and template `portal_hpe_profile` per `data-model.md` section 9 and `routes.md` 1.1 (calls
  `hr_portal_eg.portal_hpe_layout`; first read the real `portal_hpe_layout` of spec 001/002 to see how content is inserted; avatar `<img
  t-if="profile['avatar']" class="o_hpe_avatar rounded-circle" t-att-src="profile['avatar']" alt=""/>`; name and job title beside the
  photo in `.o_hpe_identity`; rows Company, Department, Work email, Work phone, Work mobile; the note). (2) In `controllers/profile.py` add `hpe_profile` exactly as
  `routes.md` section 1 (decorator with `readonly=True`, `isinstance(employee, models.BaseModel)` guard). (3) Add to
  `static/src/scss/hpe_portal.scss`: `.o_hpe_avatar`, `.o_hpe_identity`, `.o_hpe_info`, `.o_hpe_profile_body` and `.o_hpe_week` copied from `docs/design/portal-level-1.html`. Logical Bootstrap classes only; follow the design rules checklist (D-01 to D-04, D-10, D-11). Test: `TestProfilePages` passes; `make lint` passes.
  Covers: FR-001, FR-010, FR-072; design rules D-01 to D-04, D-10, D-11.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfilePages TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 10 tests (navigation test skipped: spec 002 nav has no tiles yet), clean log; whole addon: 0 failed, 0 error(s) of 222 tests, clean log; `make lint` passed (2026-12-22).

## Phase 4: US1 and US3 My Contract and the wage (P1)

- [X] T009 [US1] Write failing tests `addons/hr_portal_eg/tests/test_contract_values.py` class `TestContractValues(HpeProfileCommon)`:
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
  Covers: FR-020, FR-021, FR-022, FR-023.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestContractValues TEST_DB=hrp_test003 ARGS="--http-port=8021"` before T010 -> 0 failed, 19 error(s) of 19 tests (AttributeError: `_hpe_contract_values` missing), check_odoo_log FAIL (2026-12-22).
- [X] T010 [US1] [STRONG] Implement in `addons/hr_portal_eg/models/hr_employee_profile.py`: `_hpe_contract_values` (steps 1-5 of
  `contracts/methods.md` 1.3, **without** the wage step), `_hpe_schedule_rows` (1.4) and `_hpe_empty_contract_values` (1.6). Use
  `employee.current_version_id` only; check `version.employee_id == employee`; status labels with `self.env._`; dates with `format_date`.
  Test: `TestContractValues` passes (the wage tests of T011 still fail).
  Covers: FR-020, FR-021, FR-022, FR-052.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestContractValues TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 19 tests, clean log (2026-12-22). Guard broken: removed `self.sudo()` in `_hpe_contract_values`; `TestContractValues.test_called_with_portal_env` -> 0 failed, 1 error(s) (AccessError reading `contract_date_start` on `hr.version`); restored, passed.
- [X] T011 [US3] [STRONG] Write failing tests in `addons/hr_portal_eg/tests/test_contract_values.py` class `TestWageRule(HpeProfileCommon)`:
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
  Covers: FR-030, FR-031, FR-032, SC-003.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestWageRule TEST_DB=hrp_test003 ARGS="--http-port=8021"` before T012 -> 4 failed, 2 error(s) of 11 tests, check_odoo_log FAIL; `test_wage_formatted_with_language` skipped (`ar_001` not installed) (2026-12-22). Guard proof in T012: removing the `hpe_show_wage` switch made `test_wage_field_not_read_when_off` fail (`'wage' unexpectedly found`); restored, passed.
- [X] T012 [US3] [STRONG] Add the wage step (step 6 of `contracts/methods.md` 1.3) as the **last** statements of `_hpe_contract_values`:
  `if employee.company_id.hpe_show_wage:` then, only inside it, read `version.wage`; `if wage > 0: values["wage"] = format_amount(self.env,
  wage, version.currency_id)`. No other statement may read `wage` or `contract_wage`. Test: `TestWageRule` and `TestContractValues` pass.
  Covers: FR-030, FR-031.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestWageRule TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 11 tests, clean log; `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestContractValues TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 19 tests, clean log (2026-12-22). Guard broken: removed `if employee.company_id.hpe_show_wage:` and read `version["wage"]` unconditionally; `TestWageRule.test_wage_field_not_read_when_off` FAIL `'wage' unexpectedly found in {...}`; restored, passed. Gap G-L1-117: `version["wage"]` is read so the `BaseModel.__getitem__` spy sees it.
- [X] T013 [US1] Write failing tests in `addons/hr_portal_eg/tests/test_profile_pages.py` class `TestContractPage(HpeProfileHttpCommon)`:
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
  Covers: FR-003, FR-020, FR-024, FR-030, FR-050.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestContractPage TEST_DB=hrp_test003 ARGS="--http-port=8021"` before T014 -> 8 failed, 5 error(s) of 16 tests, check_odoo_log FAIL (three negative tests passed on the 404 page and were tightened with a 200 check) (2026-12-22).
- [X] T014 [US1] Add template `portal_hpe_contract` to `addons/hr_portal_eg/views/portal_profile_templates.xml` (structure of `routes.md` 1.1: three
  `card` blocks with ids `hpe_contract_job`, `hpe_contract_schedule`, `hpe_contract_contract`; status badge classes `text-bg-success`
  (active), `text-bg-warning` (upcoming), `text-bg-secondary` (ended, none); "Open-ended" when `contract_end` is empty and `contract_start` is
  set; the wage row `<div id="hpe_contract_wage" t-if="contract.get('wage')">` using `portal_hpe_info_row` with label "Monthly gross wage";
  empty state `hr_portal_eg.portal_hpe_empty_state` with title "No contract information" and text "HR has not recorded your job and contract
  details yet." when `not contract['has_version']`) and the route `hpe_contract` in `controllers/profile.py`. Add to the SCSS the day boxes of `.o_hpe_week` and
  `#hpe_contract_wage { display: contents }` (from 576 px, with `#hpe_contract_wage > *`) copied from `docs/design/portal-level-1.html` (design decision 11).
  Follow the design rules checklist (D-02 to D-09). Test: `TestContractPage` passes.
  Covers: FR-001, FR-020, FR-030, FR-072; design rules D-02 to D-09.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestContractPage TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 16 tests, clean log (`test_shows_second_time` skipped until T030); whole addon 0 failed, 0 error(s) of 268 tests, clean log; all-addons `make test TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 268 tests, clean log; `make lint` passed (2026-12-22). `.o_hpe_columns`, `#hpe_contract_schedule`, day boxes of `.o_hpe_week.o_hpe_rows` and `.o_hpe_section` added; `#hpe_contract_wage` display contents was already present from T008. Checked D-02 to D-09; visual MANUAL checks left to T036.

## Phase 5: US5 My Department (P2)

- [X] T015 [US5] Write failing tests `addons/hr_portal_eg/tests/test_department_values.py` class `TestDepartmentValues(HpeProfileCommon)`:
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
  Covers: FR-040, FR-050.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestDepartmentValues TEST_DB=hrp_test003 ARGS="--http-port=8021"` before T016 -> 0 failed, 13 error(s) of 13 tests (AttributeError: `_hpe_department_values` missing), check_odoo_log FAIL (2026-12-22).
- [X] T016 [US5] [STRONG] Implement `_hpe_department_values` in `addons/hr_portal_eg/models/hr_employee_profile.py` per `contracts/methods.md` 1.5
  (`from ..tools import profile as hpe_profile`; read the limit as `hpe_profile.HPE_DEPARTMENT_MEMBERS_LIMIT` at call time so that the test patch works;
  `# sudo:` on the two sudo uses; members searched with the stored `current_version_id.department_id` path). Test: `TestDepartmentValues` passes.
  Covers: FR-040, FR-052.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestDepartmentValues TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 13 tests, clean log (2026-12-22). Guard broken: removed `self.sudo()`, `TestDepartmentPage.test_lists_members` failed with 403 != 200 (Access Denied on hr.employee.public); restored, then removed `.sudo()` on the `hr.employee` search, the same test failed 403 != 200; restored, passed.
- [X] T017 [US5] Write failing tests in `addons/hr_portal_eg/tests/test_profile_pages.py` class `TestDepartmentPage(HpeProfileHttpCommon)`: `test_department_200`,
  `test_lists_members` (A's name with the "You" marker, "HPE Colleague Col", "Account Manager", department name, manager name), `test_other_department_absent`
  ("HPE Marker Bea", "HPE Marker Dan", "HPE Marker Cyd"), `test_colleague_contact_absent`, `test_truncated_line` (patched limit 1: "Showing 1 of 2 colleagues."),
  `test_empty_state_without_department` ("No department", "You are not assigned to a department yet."), `test_no_form_controls`. Test:
  `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestDepartmentPage` (fails until T018).
  Covers: FR-003, FR-040.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestDepartmentPage TEST_DB=hrp_test003 ARGS="--http-port=8021"` before T018 -> 6 failed, 1 error(s) of 7 tests, check_odoo_log FAIL (2026-12-22).
- [X] T018 [US5] Add template `portal_hpe_department` to `views/portal_profile_templates.xml` (`id="hpe_department"`, `id="hpe_department_members"`, `list-group`,
  "You" badge `badge text-bg-primary ms-2`, truncated line "Showing %(shown)s of %(total)s colleagues." built with `t-out` and `request.env._` formatting in the template or by
  passing the text from the method: use QWeb `<t t-translation="on">` free text with `<t t-out="..."/>` placeholders so that translation works; empty state `portal_hpe_empty_state`
  "No department") and the route `hpe_department` in `controllers/profile.py`. Follow the design rules checklist (D-02, D-05, D-09, D-10): names and job
  titles in `<bdi>`. Test: `TestDepartmentPage` passes.
  Covers: FR-001, FR-040, FR-072; design rules D-02, D-05, D-09, D-10.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestDepartmentPage TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 7 tests, clean log; whole addon -> 0 failed, 0 error(s) of 288 tests, clean log; all-addons `make test TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 288 tests, clean log; `make lint` passed (2026-12-22). Truncated line uses `<t t-translation="on">` with `<t t-out>` placeholders; `request.env._("Showing %(shown)s ...")` in an XML attribute fails at load (`External ID not found: hr_portal_eg.shown`).

## Phase 6: US7 Tiles (P2)

- [X] T019 [US7] Write failing tests in `addons/hr_portal_eg/tests/test_profile_tiles.py` class `TestProfileTiles(HpeProfileHttpCommon)` then implement the override
  `_hpe_service_tiles` in `models/hr_employee_profile.py` (`contracts/methods.md` 1.1). Tests: `test_three_tiles` (`employee_a._hpe_service_tiles()` keys `contract`, `department`,
  `profile`, sequences 10/20/30, exact urls, icons `fa-file-text-o`, `fa-sitemap`, `fa-user`, titles "My Contract", "My Department", "My Profile", `badge` False),
  `test_appends_to_super` (patch the core hook to return one extra tile: it stays first and the three follow), `test_dashboard_shows_tiles_in_order` (GET `/my/ess`: the three titles
  in order, three `col-4` tiles when only core is installed), `test_every_tile_url_returns_200` (for each tile url `url_open(url, allow_redirects=False).status_code == 200`),
  `test_tiles_have_no_badge_or_money`, `test_tile_urls_pass_spec_002_filter` (each url starts with `/my/ess`). Test:
  `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfileTiles`.
  Covers: FR-070.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfileTiles TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 6 tests, check_odoo_log: OK - clean log; `make test ADDON=hr_portal_eg TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 294 tests, check_odoo_log: OK - clean log; `make lint` passed (2026-12-22).

## Phase 7: US4 Security proof (P1)

- [X] T020 [US4] [STRONG] Create `addons/hr_portal_eg/tests/test_profile_security.py` class `TestProfileAccess(HpeProfileHttpCommon)` tagged `hpe_security`; a class constant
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
  Covers: FR-001, FR-002, FR-051, SC-004, SC-005, SC-006.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfileAccess TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 17 tests, check_odoo_log: OK - clean log. Guard: `_hpe_get_portal_employee` in `models/hr_employee.py` requires `("hpe_portal_enabled", "=", True)`; removing that domain leaf -> 3 failed, 0 error(s) of 17 tests (`TestProfileAccess.test_flag_off_redirected` on `/my/ess/profile`, `/my/ess/contract`, `/my/ess/department`), restoring it -> 0 failed, 0 error(s) of 17 tests, check_odoo_log: OK - clean log (2026-12-22).
- [X] T021 [US4] [STRONG] In the same file add class `TestNeverExposed(HpeProfileHttpCommon)` tagged `hpe_security`: `test_string_markers_absent` (fetch the four pages `/my/ess`,
  `/my/ess/profile`, `/my/ess/contract`, `/my/ess/department` as `hpe_emp_a` with the switch on **and** off; for every value of `HPE_MARKERS` `assertNotIn(marker, html)` with
  `subTest(marker)`; the allowed exceptions are only the values listed as shown in `data-model.md` sections 1 and 2), `test_date_markers_absent` (each `HPE_DATE_MARKERS` date
  in `format_date(env, d)`, ISO form and `%d/%m/%Y` absent), `test_label_markers_absent` (the labels "Passport", "Identification", "Bank", "Emergency", "Birthday", "Marital", "Nationality",
  "Badge", "PIN", "Spouse", "Visa", "Permit", "Private" absent from the page content), `test_other_people_absent` (B, C and Dan names, B's email absent on profile and contract pages),
  `test_manager_only_name_shown` (contract page contains "HPE Manager Mia" and none of the manager markers), `test_no_database_ids_in_html` (regex: no `employee_id=`, `version_id=`,
  `/web/image/hr.employee`, `/hr.version/`, `data-employee-id`, `data-res-id`; the login `hpe_emp_a` absent from the content), `test_dashboard_shows_nothing_sensitive` (`/my/ess` HTML has
  no marker and no money). Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestNeverExposed`.
  Covers: FR-050, SC-002.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestNeverExposed TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 7 tests, check_odoo_log: OK - clean log. Guard: `_hpe_profile_values` returns only the listed profile fields; replacing `work_email` with `employee.private_email` leaked marker `mark-private-23@example.test` on `/my/ess/profile` -> 2 failed, 0 error(s) of 7 tests (`TestNeverExposed.test_string_markers_absent`, `show=True` and `show=False`, key `private_email`), restoring it -> 0 failed, 0 error(s) of 7 tests, check_odoo_log: OK - clean log (2026-12-22).
- [X] T022 [US3] [STRONG] In the same file add class `TestWageExposure(HpeProfileHttpCommon)` tagged `hpe_security`: `test_wage_absent_everywhere_by_default` (4 pages x headers
  `Accept: text/html` and `Accept: application/json`: neither `5,233`, `5233`, `7,311`, `9,477` nor the lower-case word "wage" in the response body, status 200 and HTML content type),
  `test_wage_only_on_contract_page_when_on` (setting on: contract page has exactly one `5,233.00`; `/my/ess`, profile, department have none), `test_company_b_unaffected` (on for A: `hpe_emp_c`
  contract page has no wage; on for B only: A's page has none), `test_wage_not_in_my_home_or_counters` (`/my` HTML and a POST of `/my/counters` JSON-RPC contain no amount), `test_rpc_wage_read_denied`
  (`assertCallKwDenied("hpe_emp_a", "hr.version", "read", [[version.id], ["wage"]])` and the same on `hr.employee` with `contract_wage`, and `search_read` with `wage` domain),
  `test_wage_not_in_logs` (`self.assertLogs` or `mute_logger`-free check: capture log records during the page requests with the setting on: no record contains `5,233`),
  `test_setting_change_takes_effect_without_login` (on then off in one session: second GET has no wage). Test:
  `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestWageExposure`.
  Covers: FR-031, FR-032, SC-003.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestWageExposure TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 7 tests, check_odoo_log: OK - clean log. Guard: `_hpe_contract_values` adds `wage` only when `employee.company_id.hpe_show_wage` is true; replacing that condition with `if True:` -> 4 failed, 0 error(s) of 7 tests (`test_wage_absent_everywhere_by_default` on `/my/ess/contract` for `text/html` and `application/json`, `test_company_b_unaffected`, `test_setting_change_takes_effect_without_login`), restoring it -> 0 failed, 0 error(s) of 7 tests, check_odoo_log: OK - clean log (2026-12-22).
- [X] T037 [US4] [STRONG] Close gap G-L1-036 (FR-053): a portal user must not read own fields of `res.users` that Odoo limits to a group. Extend `TestRpcSelfRead` in
  `addons/hr_portal_eg/tests/test_profile_security.py` first and see it fail: also check `private_street2`, `private_city`, `private_zip`, `private_state_id`,
  `private_country_id`, `km_home_work`, `visa_expire`, `bank_account_ids`, `employee_bank_account_ids` and `category_ids`; for every field of `res.users` in
  `SELF_READABLE_FIELDS` that has `groups` (list built from the model, not by hand) a portal read must raise `AccessError`; cover `read`, `search_read`, `web_read`
  and a search domain on `pin`; keep a test that an internal user still reads their own private fields. Implement in `addons/hr_portal_eg/models/res_users.py`
  (owner decision; spec 002's `write()` protection unchanged): override `_self_accessible_fields` with `@api.model`, call `super()`, and when `self.env.user.share`
  return `readable` without the fields that have `groups` in `self._fields`; do not cache the override, do not use `sudo()`. Run
  `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestRpcSelfRead` and `make test TEST_DB=hrp_test003 ARGS="--http-port=8021"` (spec 001 and 002 tests,
  `/my`, `/my/account` and `/my/security` must still work); remove the override to see `TestRpcSelfRead` fail, restore it. Same commit: `spec.md` FR-053,
  Requirement coverage row, `data-model.md` section 5, `plan.md`, `CHANGELOG.md` under Security, `docs/gaps/L1.md` G-L1-036 resolved and its index row.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestRpcSelfRead`.
  Covers: FR-053, US4 scenario 6 (G-L1-036).
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestRpcSelfRead TEST_DB=hrp_test003 ARGS="--http-port=8021"` before the override -> 36 failed, 0 error(s) of the T037 tests (6 tests were present at that moment); after the override -> 0 failed, 0 error(s) of 4 tests, check_odoo_log: OK - clean log; override removed (guard broken) -> 36 failed, 0 error(s) of 4 tests (`private_city`, `private_country_id`, `private_email`, `private_phone`, `private_state_id`, `private_street`, `private_street2`, `private_zip`, `pin`, `barcode`, `additional_note`, `emergency_contact`, `emergency_phone`, `km_home_work`, `visa_expire`, `web_read` and `read` on `pin`); override restored -> 0 failed, 0 error(s) of 4 tests, check_odoo_log: OK - clean log; `make test TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 331 tests, check_odoo_log: OK - clean log; `/my`, `/my/account` and `/my/security` returned 200 for `hpe_emp_a` (temporary targeted test); `make lint` passed (2026-12-22).
- [X] T023 [US4] [STRONG] In the same file add class `TestRpcSelfRead(HpeProfileHttpCommon)` tagged `hpe_security` (gap G-L1-036): for each field of `["pin", "barcode", "additional_note",
  "private_street", "private_phone", "private_email", "emergency_contact", "emergency_phone", "km_home_work", "visa_expire", "work_email", "job_title", "work_location_id"]` call
  `res.users` `read` for the user's own id as `hpe_emp_a` (`subTest(field)`) with `self.make_jsonrpc_request("/web/dataset/call_kw/res.users/read", {"model": "res.users",
  "method": "read", "args": [[user_a.id], [field]], "kwargs": {}})` after `_hpe_login`, catching `odoo.tests.common.JsonRpcException`: the test passes when the call is refused (JSON-RPC error with `AccessError`)
  **or** the returned value does not contain the marker of that field (`290029`, `MARK-BADGE-28`, `MARK-NOTE-32`, `MARK-STREET-18`, `MARK-PHONE-22`, `mark-private-23@example.test`,
  `MARK-EMERG-25`, `MARK-EPHONE-26`). Also `test_no_other_user_read` (reading `user_b` is refused or returns nothing) and `test_employee_ids_not_followed` (reading `employee_id` fields yields no
  employee data). If any marker is returned, the test fails: do NOT weaken it; record the finding in `docs/gaps/L1.md` under G-L1-036 and raise it to the project owner before merging.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestRpcSelfRead`.
  Covers: US4 scenario 6 (G-L1-036).
  Evidence: initial failure (2026-12-22, before T037): `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestRpcSelfRead TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 8 failed, 0 error(s) of 3 tests (markers returned for `pin`, `barcode`, `additional_note`, `private_street`, `private_phone`, `private_email`, `emergency_contact`, `emergency_phone`), recorded under G-L1-036; strict marker test left unchanged. After T037: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestRpcSelfRead TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 6 tests, check_odoo_log: OK - clean log. Guard: `res.users._self_accessible_fields` override; removing it (T037 mutation) made 36 failed, 0 error(s) of 4 tests (including `TestRpcSelfRead.test_sensitive_fields_not_returned` for the group-limited markers), and restoring it made the class green again (2026-12-22).
- [X] T024 [P] [US4] Add to `addons/hr_portal_eg/tests/test_profile_pages.py` class `TestProfileTemplates(HpeProfileCommon)`: `test_templates_exist` (XML ids `hr_portal_eg.portal_hpe_profile`,
  `portal_hpe_contract`, `portal_hpe_department`, `portal_hpe_info_row`), `test_no_physical_direction_classes` (regex over the `arch_db` of the four views finds none of `\b(ml|mr|pl|pr)-[0-9]`,
  `text-left`, `text-right`, `float-left`, `float-right`, `border-left`, `border-right`, `rounded-left`, `rounded-right`), `test_no_inline_style_or_script` (no `style=`, no `<script`), `test_output_is_escaped`
  (no `t-raw` and no `t-out` with `Markup` or `|safe`: scan `arch_db` for `t-raw` and `t-esc` absent, `t-out` only), `test_no_form_in_arch` (no `<form`, `<input`, `<button` tag), `test_values_not_records`
  (the controller passes only dict values: patch `HrPortal._hpe_render` to capture `values` and assert no value is a `models.BaseModel` except the popped `employee`). Test:
  `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfileTemplates`.
  Covers: FR-003, FR-004, FR-072.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfileTemplates TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 6 tests, check_odoo_log: OK - clean log; `make lint` passed (2026-12-22).

## Phase 8: US6 Account guard (P2)

- [X] T025 [US6] [STRONG] Write failing tests `addons/hr_portal_eg/tests/test_account_guard.py` class `TestAccountGuard(HpeProfileHttpCommon)` tagged `hpe_security`: `test_account_page_redirects_employee`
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
  user still active), `test_password_change_still_works` (employee POST `/my/security` with the right old password changes it: the new password authenticates), `test_notice_codes` (`HrPortalAccountGuard()._hpe_notice_messages()`
  contains `contact_managed` and `account_managed` plus `no_access`), `test_overrides_are_decorated` (`hasattr(HrPortalAccountGuard.<name>, "original_routing")` for `account`, `portal_address_submit`, `deactivate_account`:
  the missing-decorator warning is also caught by the install log check of T001). Test:
  `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestAccountGuard` (fails until T026).
  Covers: FR-060, FR-061, FR-062, FR-063, SC-007.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestAccountGuard TEST_DB=hrp_test003 ARGS="--http-port=8021"` before T026 -> 10 failed, 1 error(s) of 17 tests, check_odoo_log: FAIL (account redirects missing, address submit not refused, deactivate not refused for the employee, `test_notice_codes` KeyError `contact_managed`, and the three overrides missing from `HrPortalAccountGuard`; the customer, CSRF, non-numeric, child, new-address and password tests already passed). (2026-12-22)
- [X] T026 [US6] [STRONG] Implement `addons/hr_portal_eg/controllers/account_guard.py` exactly as `contracts/methods.md` section 3.2 and `routes.md` section 2: `_hpe_user_has_employee`,
  `_hpe_partner_is_employee_contact`, `_hpe_contact_managed_message`, `_hpe_notice_messages` (calls `super()` first), and the three overrides each decorated with a bare `@route()` imported from `odoo.http`;
  `partner_id` parsed with `int()` inside `try/except (TypeError, ValueError)`; refusals never call `super()` and never write; `# sudo:` comments on the two sudo uses; JSON built with `json.dumps`. Check the
  Odoo log of `make test` has no "is not decorated by @route()" warning. Test: `TestAccountGuard` passes.
  Covers: FR-060, FR-061, FR-062, FR-063, SC-007.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestAccountGuard TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 17 tests, check_odoo_log: OK (no "is not decorated by @route()" warning); whole addon -> 0 failed, 0 error(s) of 354 tests, clean log. Guards seen red then restored: `account` employee-contact check disabled -> 3 failed (`test_account_page_redirects_employee`, `test_account_redirect_with_query`, `test_account_flag_off_goes_home`); `portal_address_submit` guard disabled -> 2 failed (`test_address_submit_refused_for_own_contact`, `test_address_submit_refused_for_other_employee_contact`); `deactivate_account` guard disabled -> 2 failed (`test_deactivate_refused_for_employee`, `test_deactivate_wrong_password_still_refused`). (2026-12-22)

## Phase 9: Demo data and polish

- [X] T027 [P] [US7] Create `addons/hr_portal_eg/data/hpe_demo_contracts.xml` (`<odoo><data noupdate="1">`): update records `hpe_employee_mona` (`contract_type_id` ref `hr.contract_type_permanent`), `hpe_employee_youssef`
  (`contract_type_id` ref `hr.contract_type_temporary`, `contract_date_end` `eval="(DateTime.today() + relativedelta(months=6)).strftime('%Y-%m-%d')"`, `trial_date_end` `eval="(DateTime.today() + relativedelta(months=1)).strftime('%Y-%m-%d')"`),
  `hpe_employee_ahmed` (`contract_type_id` ref `hr.contract_type_full_time`) and create `hr.version` record `hpe_version_mona_old` (`data-model.md` section 10). Write the test first in
  `tests/test_profile_demo.py` class `TestProfileDemo(HpeProfileCommon)` (skip unless `loaded_demo_data(self.env)`): `test_contract_types`, `test_youssef_fixed_term_dates`, `test_mona_old_version_exists_and_is_not_current`
  (`current_version_id` is not `hpe_version_mona_old`), `test_mona_contract_values_ignore_old_version` ("Junior Sales Representative" and `7,311` not in the values), `test_demo_pages_200` (HttpCase subclass: login `mona`/`demo`,
  the three pages 200). Test: `make demo-ci` (runs `TEST_TAGS=/hr_portal_eg:TestProfileDemo`) passes with a clean log; `make test ADDON=hr_portal_eg` without demo still passes.
  Covers: FR-071.
  Evidence: local run `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfileDemo TEST_DB=hrp_test003 ARGS="--with-demo --http-port=8021"` before the data -> 2 failed, 1 error(s) of 5 tests (contract types, Youssef dates, missing `hpe_version_mona_old`), check_odoo_log: FAIL; after the data -> 0 failed, 0 error(s) of 5 tests, check_odoo_log: OK (2026-12-22). `make demo-ci` NOT RUN: Docker unavailable (`docker ps` failed: cannot connect to the docker API); task left unticked. Later run (2026-12-22, after `DEMO_TEST` in the `Makefile` was extended): `make demo-ci DEMO_DB=hrp_demo003` -> 0 failed, 0 error(s) of 14 tests (`TestDemoData` 8, `TestProfileDemo` 6), check_odoo_log: OK. Independent review (2026-12-22): added `test_sales_department_manager` (before the data: 1 failed of 7 tests; after: 0 failed); `make demo-ci` -> 0 failed, 0 error(s) of 15 tests (`TestDemoData` 8, `TestProfileDemo` 7), check_odoo_log: OK.
- [X] T028 [P] Add to `addons/hr_portal_eg/tests/test_profile_pages.py` the constant `HPE_PROFILE_MAX_QUERIES = 40` and class `TestProfileQueries(HpeProfileHttpCommon)`: for each of the three pages
  (and the contract page again with `hpe_show_wage` on) send one warm-up request, then run the second request inside `with self.assertQueryCount(HPE_PROFILE_MAX_QUERIES):`, as spec 002 does
  with `HPE_SHELL_MAX_QUERIES` in `tests/test_portal_shell.py`. `assertQueryCount` (`odoo-src/odoo/odoo/tests/common.py:604-643`) fails only when the count is **above** the bound; a lower
  count is only logged. Also log the real counts once (for example `self.cr.sql_log_count` before and after the request, `_logger.info`) and write them in "Measured numbers" below.
  If a page needs more than 40, optimise (prefetch, fewer sudo records) before you raise the constant; if you must raise it, change the constant and every copy listed in the
  "Numbers register" and note it for G-L1-089. Prove the guard works: set the bound to 1 for one run, see the test fail, put 40 back (say so in Evidence).
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfileQueries`.
  Covers: SC-001.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfileQueries TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 1 tests, check_odoo_log: OK; logged warm counts: profile 15, contract 20 (wage off) / 21 (wage on), department 19, all below 40. Guard proof: set `HPE_PROFILE_MAX_QUERIES = 1` -> 4 failed, 0 error(s) of 1 tests (all four subtests `15 > 1`, `20 > 1`, `21 > 1`, `19 > 1`); restored to 40 -> 0 failed, 0 error(s) of 1 tests, clean log (2026-12-22).
- [X] T029 Automated final gate. Run it last, after T031 to T034, and write every number in "Measured numbers": `make lint`; `make test ADDON=hr_portal_eg` (this includes the
  tests of specs 001 and 002); `make test ADDON=hr_portal_eg TEST_TAGS=hpe_security`; `make demo-ci`; `make coverage`. Coverage (SC-008) is the total of these five files:
  `models/hr_employee_profile.py`, `models/resource_calendar.py`, `tools/profile.py`, `controllers/profile.py`, `controllers/account_guard.py`; it must be at least 90%; write the total
  and each file in Evidence. When spec 006 is implemented, also run its `test_every_dashboard_link_returns_200`. If a step of `quickstart.md` does not match the code, fix the document now
  (the maintainer runs the quickstart in T035; this task does not). Test: the commands above all pass with a clean log.
  Covers: SC-008 and the automated Definition of done lines.
  Evidence: `make lint` -> all hooks passed (exit 0). `make test ADDON=hr_portal_eg TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 380 tests, check_odoo_log: OK - clean log; `make test TEST_DB=hrp_test003 ARGS="--http-port=8021"` (all 3 addons) -> 0 failed, 0 error(s) of 380 tests, check_odoo_log: OK - clean log. `make test ADDON=hr_portal_eg TEST_TAGS=hpe_security TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 206 tests, check_odoo_log: OK - clean log. `make coverage ADDON=hr_portal_eg TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 380 tests, check_odoo_log: OK - clean log; five files 182 statements, 0 miss, 100%: `controllers/account_guard.py` 37/0 100%, `controllers/profile.py` 25/0 100%, `models/hr_employee_profile.py` 83/0 100%, `models/resource_calendar.py` 15/0 100%, `tools/profile.py` 22/0 100%; whole module TOTAL 98%. `make demo-ci DEMO_DB=hrp_demo003` NOT RUN: exit 2, Docker unavailable (`odoo-ci-demo.log`: "failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine; ... The system cannot find the file specified", check_odoo_log: FAIL - no hr_portal_eg test ran); local equivalent `make demo DEMO_DB=hrp_demo003 ARGS="--http-port=8021"` -> check_odoo_log: OK - clean log, Arabic loaded. T029 left unticked because `make demo-ci` did not pass (Docker unavailable) (2026-12-22). Later run (2026-12-22, after the fixes of the final review): lint passed; 384 tests (209 `hpe_security` + 175), 0 failed, clean log; five files 190 statements, 0 miss, 100%; `make demo-ci` 14 tests and `make test-ci` 384 tests, 0 failed, check_odoo_log: OK. Final run on the final code (independent review, 2026-12-22): `make lint` passed; `make test` (all 3 addons) in two halves, `TEST_TAGS=hpe_security` 211 and `TEST_TAGS=/hr_portal_eg,-hpe_security` 175 -> 386 tests, 0 failed, 0 error(s), check_odoo_log: OK; `make coverage` -> 386 tests, five files 190 statements, 0 miss, 100%, TOTAL 99%; `make test-ci` 386 tests and `make demo-ci` 15 tests, 0 failed, check_odoo_log: OK.

- [X] T030 [US1] Second schedule (FR-024). Write failing tests `addons/hr_portal_eg/tests/test_second_schedule.py` class `TestSecondSchedule(HpeProfileCommon)`: `test_second_time_on_matching_day` (second
  schedule with Sunday 10:00 - 18:00: the Sunday row has `second_hours == "10:00 - 18:00"`, the others `""`), `test_day_only_in_second_schedule_ignored`, `test_no_second_schedule`, `test_archived_flexible_or_two_week_second_ignored`,
  `test_second_of_second_not_followed`, `test_cannot_be_itself`, `test_other_company_refused`, `test_shared_schedule_accepted`, `test_form_view_has_field`, `test_hours_per_week_from_main_schedule`. Then implement
  `models/resource_calendar.py`, `views/resource_calendar_views.xml` (`data-model.md`, "Field added to `resource.calendar`") and the `second_hours` part of `_hpe_schedule_rows` (`contracts/methods.md` 1.4).
  Demo, in `data/hpe_demo_contracts.xml`: schedule `hpe_calendar_cairo_second` "Cairo late start Sun, Thu 10:00-18:00" (company `hpe_company_nile_heights`, tz `Africa/Cairo`, only Sunday and Thursday 10:00 - 14:00 and
  14:00 - 18:00) set as second schedule of `hpe_calendar_cairo`; add `test_mona_second_time` to `TestProfileDemo`.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestSecondSchedule`.
  Covers: FR-024.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestSecondSchedule TEST_DB=hrp_test003 ARGS="--http-port=8021"` before the model -> 9 error(s) of 10 tests (`KeyError: hpe_second_calendar_id`, missing `resource_calendar_view_form_hpe`; `test_no_second_schedule` passed), clean log: FAIL; after implementation -> 0 failed, 0 error(s) of 10 tests, check_odoo_log: OK; `TestProfileDemo` with `--with-demo` -> 0 failed, 0 error(s) of 6 tests, clean log; `TestContractPage.test_shows_second_time` runs without its skip (2026-12-22).

## Phase 10: Checks added after the review of spec 002 (T031 to T036)

These close gaps that the first version of this file left open: a static proof of the sudo inventory, escaping of every displayed value,
design rules that tests can see, the documents that are always forgotten, and the steps only a person can do.

- [X] T031 [P] [STRONG] [US4] Add class `TestSudoInventory(HpeProfileCommon)` tagged `hpe_security` to `addons/hr_portal_eg/tests/test_profile_security.py` (FR-052, `data-model.md` 5.4). It reads the
  source of the five files `models/hr_employee_profile.py`, `models/resource_calendar.py`, `controllers/profile.py`, `controllers/account_guard.py`, `tools/profile.py` (use `ast` and
  `inspect`/`pathlib`, no regex on the whole file). Tests: `test_every_sudo_has_comment` (every line with `sudo(` has `# sudo:` followed by text, on the same line or the line above),
  `test_sudo_only_in_inventory_functions` (the set of `(file, enclosing function)` that contain `sudo(` equals the five rows of `data-model.md` 5.4: `_hpe_profile_values`,
  `_hpe_contract_values`, `_hpe_department_values`, `_hpe_partner_is_employee_contact`, `_hpe_user_has_employee`; the test holds this set as a constant, so a new `sudo()` fails it until
  `data-model.md` 5.4 and `plan.md` are updated), `test_no_sudo_in_templates` (no `sudo` in `views/portal_profile_templates.xml`). Mutation proof: add an uncommented `.sudo()` to a
  scratch copy or temporarily to `controllers/profile.py`, see the test fail, remove it (say so in Evidence). Test:
  `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestSudoInventory`. Depends on T006, T010, T012, T016, T026.
  Covers: FR-052.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestSudoInventory TEST_DB=hrp_test003 ARGS="--http-port=8021"` before the fix -> 2 failed, 0 error(s) of 3 tests (`test_sudo_only_in_inventory_functions` found `('controllers/account_guard.py', 'portal_address_submit')`; `test_every_sudo_has_comment` subtest `controllers/account_guard.py:13` lacked the adjacent comment); fixed by dropping the redundant `sudo()` on `browse(pid).exists()` (raw existence query) and putting the `# sudo:` comment directly above the `.sudo()` line, docs updated (T026 text, `contracts/methods.md` 3.2, `data-model.md` 5.4, FR-052) -> 0 failed, 0 error(s) of 3 tests, check_odoo_log: OK; `TestAccountGuard` still 0 failed, 0 error(s) of 17 tests. Mutation proof: added an uncommented `.sudo()` in `controllers/profile.py:hpe_profile` -> 2 failed, 0 error(s) of 3 tests (`test_every_sudo_has_comment` subtest profile.py:18; `test_sudo_only_in_inventory_functions` extra `('controllers/profile.py', 'hpe_profile')`); removed it -> 0 failed, 0 error(s) of 3 tests, clean log (2026-12-22).
- [X] T032 [P] [STRONG] [US4] Add class `TestHostileValues(HpeProfileHttpCommon)` tagged `hpe_security` to `tests/test_profile_security.py` (FR-072, FR-050). Constant
  `HOSTILE = '<script>alert(1)</script>"><img src=x onerror=alert(1)>'`. For each displayed value set it to `HOSTILE` (as superuser) and fetch the page that shows it, with `subTest(field=...)`:
  employee name, version job title, company name, department name, department manager name, colleague name, colleague job title, line manager name, work location name, schedule name
  (flexible schedule), contract type name. Assert the raw payload (`<script>alert(1)`, `onerror=`) is absent and its escaped form (`&lt;script&gt;`) is present on the page that shows that value.
  Add `test_unknown_notice_not_echoed` (`/my/ess/profile?hpe_notice=<script>x</script>` shows no part of the parameter) and `test_known_notice_is_fixed_text` (`contact_managed` shows exactly the text of
  `data-model.md` section 8). Mutation proof: change one `t-out` to `t-raw` in a copy, see the matching `subTest` fail, restore it (say so in Evidence). If you add a displayed value later, add it here.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestHostileValues`. Depends on T008, T014, T018.
  Covers: FR-050, FR-072.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestHostileValues TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 3 tests, check_odoo_log: OK (11 displayed-value subtests, unknown notice not echoed, known notice exact text). Mutation proof: changed `<bdi t-out="profile['name']">` to `t-raw` in `views/portal_profile_templates.xml` -> 1 failed, 0 error(s) of 3 tests, `FAIL: Subtest TestHostileValues.test_displayed_values_are_escaped (field='employee_name')`; restored -> 0 failed, 0 error(s) of 3 tests, clean log (2026-12-22).
- [X] T033 [P] [US2] Add class `TestProfileDesign(HpeProfileHttpCommon)` to `tests/test_profile_pages.py`: the checks of the "Design rules checklist" that a server test can see. `test_text_values_in_bdi` (name, job title,
  department, manager, work location, colleague names appear inside `<bdi>`: D-10), `test_dates_hours_phones_ltr` (contract start and trial end, schedule hours, work phone and mobile appear inside
  `<bdi dir="ltr">`: D-10), `test_decorative_icons_aria_hidden` (every element with class `fa` has `aria-hidden="true"`: D-11), `test_no_links_in_page_sections` (no `<a ` inside `id="hpe_profile"`, `hpe_contract`,
  `hpe_department`, also in the empty states: D-12), `test_blocks_are_cards` (`hpe_contract_job`, `hpe_contract_schedule`, `hpe_contract_contract`, `hpe_department_members` are inside a `.card`: D-02),
  `test_info_rows_stack_then_sit_beside` (label `col-sm-4`, value `col-sm-8`: D-03), `test_identity_labels_visually_hidden` (profile name and job title labels have `visually-hidden`: D-04),
  `test_week_boxes_markup` (class `o_hpe_week` present when rows exist: D-05), `test_scss_rules` (the file `static/src/scss/hpe_portal.scss` has no hex colour, no `--bs-` prefix, no `btn-secondary`,
  no `--secondary`, no `left`/`right` outside comments, and has `#hpe_contract_wage` with `display: contents`: D-01, D-06). Mutation proof: remove one `<bdi>` from a copy, see its test fail, restore it. Test:
  `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfileDesign`. Depends on T008, T014, T018 (it proves them, so it is written after them: say so in Evidence).
  Covers: design rules D-01 to D-06, D-10 to D-12 (FR-072).
  Evidence: written after T008, T014 and T018 (it proves their markup). `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfileDesign TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 9 tests, check_odoo_log: OK. Mutation proof: replaced `<dd><bdi t-out="profile['name']" /></dd>` with `<dd><t t-out="profile['name']" /></dd>` (removed one `<bdi>`) -> 1 failed, 0 error(s) of 9 tests, `FAIL: Subtest TestProfileDesign.test_text_values_in_bdi (page='/my/ess/profile', field='name')`; restored -> 0 failed, 0 error(s) of 9 tests, clean log (2026-12-22).
- [X] T034 Close-out of documents (no new code). Do each item, then paste the command output into Evidence. (1) `CHANGELOG.md` `[Unreleased]`: add lines under Added for the three pages, the second schedule, the
  demo contract data, and under Security for the account guard and the wage rule; run `git diff --stat CHANGELOG.md` to show it changed. (2) Sudo inventory: run `grep -rn "sudo(" hr_portal_eg/models/hr_employee_profile.py
  hr_portal_eg/controllers/profile.py hr_portal_eg/controllers/account_guard.py hr_portal_eg/models/resource_calendar.py`; the places must equal `data-model.md` 5.4 and the sentence in `plan.md` "Sudo inventory"
  (fix both, including the word "five", if the list changed). (3) Gaps: in `docs/gaps/L1.md` and the index of `docs/gaps/README.md` mark G-L1-023 `resolved`, review G-L1-030 to G-L1-039 (one line of result each),
  write the result of `TestRpcSelfRead` under G-L1-036, and add the measured query counts under G-L1-089. (4) `research.md`: every row of "UNVERIFIED summary" is either verified (path:line) or still open with its gap; add
  new facts to `docs/odoo19-reference.md` when other specs need them. (5) Translations: if `hr_portal_eg/i18n/hr_portal_eg.pot` exists, regenerate it with the command of `docs/conventions.md` section 9 and run
  `grep -c` for three messages of `data-model.md` section 8 to show they are in; if the file does not exist yet, spec 006 T013 creates it: write "pot: owned by spec 006" and check that no message is built with f-strings
  or `%` before translation. (6) Numbers: run every grep of the "Numbers register" and fix stale copies. (7) The "Requirement coverage" table still matches the test names (`grep -n "def test_" ...` of each class).
  (8) `spec.md` Status line: change `Draft` to `Implemented, quickstart pending (T035)`. Test: `git diff --stat` lists CHANGELOG, plan, data-model, gaps, research and this file.
  Covers: documents of the Definition of done.
  Evidence: (1) `git diff --stat CHANGELOG.md` -> `CHANGELOG.md | 8 ++++++++; 1 file changed, 8 insertions(+)` (Added: three pages + tiles, second schedule, demo contract data; Security: account guard, wage rule). (2) `grep -rn "sudo(" hr_portal_eg/models/hr_employee_profile.py hr_portal_eg/controllers/profile.py hr_portal_eg/controllers/account_guard.py hr_portal_eg/models/resource_calendar.py` -> 6 calls in 5 functions: `models/hr_employee_profile.py:48,91,137,152`; `controllers/account_guard.py:11,18`; none in `controllers/profile.py` or `models/resource_calendar.py`; `data-model.md` 5.4 and `plan.md` "Sudo inventory" updated to five entries / six calls and stale `company_id.sudo()` wording fixed. (3) Gaps: G-L1-023 reviewed and index row added in `docs/gaps/README.md:86`; G-L1-030 to G-L1-039 each has a `Review (2026-12-22, T034)` line in `docs/gaps/L1.md:254-356`; G-L1-036 records the `TestRpcSelfRead` result (0 failed, 0 error(s) of 6 tests, clean log); G-L1-089 records measured warm counts profile 15, contract 20/21, department 19 under the 40 guard (`docs/gaps/L1.md:600`). (4) `research.md`: all 6 rows of "UNVERIFIED summary" verified with source/test paths, none open; D13 cites `web/static/src/libs/fontawesome/css/font-awesome.css:2,161,786,826`; `docs/odoo19-reference.md` gains Font Awesome, `image_data_uri`/`avatar_128` and `res.users._self_accessible_fields` facts. (5) No `hr_portal_eg/i18n/hr_portal_eg.pot`: `pot: owned by spec 006`; translation-construction grep (`env._(f...`, `env._(... % ...`, `_lt(f...`, `_lt(... % ...`) -> `no f-string or % message before translation`. (6) All 8 "Numbers register" greps run; no stale copies; marker register row updated from about 40 to `48 (42 string + 6 date)`; sudo register row updated to five functions / six calls; 90% remains T029. (7) Requirement coverage checked by AST against all test classes: `test classes=47 test methods=382 refs=84 missing=[]`; status and wage wildcards expanded to real method names, SC-007 tasks `T025, T026`. (8) `spec.md` Status -> `Implemented, quickstart pending (T035)`. `git diff --stat` -> `CHANGELOG.md`, `docs/gaps/L1.md`, `docs/gaps/README.md`, `docs/odoo19-reference.md`, `specs/003-profile-contract/data-model.md`, `plan.md`, `research.md`, `spec.md`, `tasks.md` (9 files changed, 55 insertions(+), 25 deletions(-)) (2026-12-22).
- [ ] T035 [MANUAL] The maintainer runs the whole `quickstart.md` on `hrp_demo` as Mona, Youssef, Ahmed, Hala, Sara, Omar and an anonymous window, in English and then in Arabic, and writes the result here:
  "Quickstart run on <date>: all steps passed" or the failing step. No automated run ticks this task or writes its evidence. Test: the maintainer's note.
  Covers: User Stories 1 to 7 by hand; the Definition of done line marked MANUAL.
  Evidence: _(maintainer: date, result)_
- [ ] T036 [MANUAL] The maintainer checks the pages at 360 px and at 992 px or wider, in English and Arabic (right to left), with the "Design rules checklist" rows marked MANUAL: label above value on phones and beside
  from 576 px (D-03), Job beside Contract and the five day boxes from 992 px (D-05), no sideways scroll at 360 px (D-10), the navigation links of spec 002 are at least 44 px high (D-12), the wage row does not break the label
  column with the setting on (D-06), names with brackets show on the correct side in Arabic (D-10). Test: the maintainer's note. No automated run ticks this task.
  Covers: design rules marked MANUAL.
  Evidence: _(maintainer: date, result)_

## Dependencies and order

T001 first. T002 and T003 can run in parallel; T003 -> T004. T002 -> T005 -> T006 -> T007 -> T008. T002 -> T009 -> T010 -> T011 -> T012 -> T013 -> T014 (T013 needs T008 for the helper template and T012 for the wage row).
T002 -> T015 -> T016 -> T017 -> T018. T019 after T004 and T018. T020 to T023 after T008, T014, T018 (T020 may start earlier with skipped pages only if they do not exist; run it after Phase 5).
T037 before T023 after T002 (it fixes the `res.users` self-read leak of G-L1-036; T023 proves the fix). T024 after T018. T025 -> T026 after T001 (independent of the pages). T027 after T014. T028 after T008, T014, T018. T030 after T010, its page test after T014, its demo part after T027.
T031 after T006, T010, T012, T016, T026. T032 and T033 after T008, T014, T018. T034 after T028, T030, T031, T032, T033 and the code tasks it documents.
T029 after T034 (the final automated gate). T035 and T036 (MANUAL) after T029; only the maintainer ticks them.

## Requirement coverage (keep in step with the tests)

Every row needs at least one named test. A row with only a MANUAL task is not allowed for an FR; for an SC it must say why.

| Requirement | Tasks | Tests (class.method) |
|---|---|---|
| FR-001 routes, 303 when no employee | T007, T008, T014, T018, T020 | `TestProfilePages.test_profile_200`, `TestContractPage.test_contract_200_no_store`, `TestDepartmentPage.test_department_200`, `TestProfileAccess.test_customer_redirected` |
| FR-002 no selector read | T013, T020 | `TestContractPage.test_query_params_ignored`, `TestProfileAccess.test_query_selectors_ignored`, `test_id_paths_are_404` |
| FR-003 read-only pages | T007, T013, T017, T020, T024 | `test_no_form_controls` (three classes), `TestProfileAccess.test_post_not_served`, `TestProfileTemplates.test_no_form_in_arch` |
| FR-004 plain values only | T005, T009, T024 | `TestProfileValues.test_plain_values_only`, `TestContractValues.test_plain_values_only`, `TestProfileTemplates.test_values_not_records` |
| FR-010, FR-011 profile content, no change | T005, T007 | `TestProfileValues.test_keys`, `TestProfilePages.test_shows_own_values`, `test_managed_by_hr_note`, `test_no_form_controls` |
| FR-020 contract content | T009, T013 | `TestContractValues.test_current_version_values`, `TestContractPage.test_shows_job_values`, `test_shows_contract_values` |
| FR-021 current version only | T009, T013 | `TestContractValues.test_other_versions_not_used`, `test_version_context_key_ignored`, `test_future_only_version`, `TestContractPage.test_other_versions_absent` |
| FR-022 status | T003, T009, T013 | `TestProfileHelpers.test_status_none`, `test_status_upcoming`, `test_status_active_open_ended`, `test_status_active_until_today`, `test_status_ended`, `test_status_start_today_is_active`, `TestContractValues.test_status_active`, `test_status_ended`, `test_status_none`, `TestContractPage.test_ended_status_badge` |
| FR-023 formats | T003, T009 | `TestProfileHelpers.test_hhmm`, `test_format_hours`, `TestContractValues.test_dates_formatted` |
| FR-024 second schedule | T030 | `TestSecondSchedule.*`, `TestContractPage.test_shows_second_time`, `TestProfileDemo.test_mona_second_time` |
| FR-030 to FR-032 wage | T011, T012, T013, T022 | `TestWageRule.*`, `TestContractPage.test_wage_row_absent_by_default`, `test_wage_row_present_when_on`, `TestWageExposure.*` |
| FR-040 department | T015, T017 | `TestDepartmentValues.*`, `TestDepartmentPage.*` |
| FR-050 exposure | T013, T015, T021, T032 | `TestNeverExposed.*`, `TestHostileValues.*` |
| FR-051 no access row or rule | T020 | `TestProfileAccess.test_no_access_rows_added` |
| FR-052 sudo inventory | T006, T010, T016, T031 | `TestSudoInventory.*` |
| FR-053 own-user RPC hides grouped fields | T037, T023 | `TestRpcSelfRead.test_grouped_self_readable_fields_refused`, `test_pin_refused_by_rpc_reads_and_search`, `test_sensitive_fields_not_returned`, `test_internal_user_reads_own_private_fields`, `test_no_other_user_read`, `test_employee_ids_not_followed` |
| FR-060 to FR-063 account guard | T025, T026 | `TestAccountGuard.*` |
| FR-070 tiles | T019 | `TestProfileTiles.*` |
| FR-071 demo data | T027 | `TestProfileDemo.*` (needs demo data: `make demo-ci`) |
| FR-072 templates | T024, T032, T033 | `TestProfileTemplates.*`, `TestHostileValues.*`, `TestProfileDesign.*` |
| SC-001 query budget | T028 | `TestProfileQueries.*` |
| SC-002 markers absent | T021 | `TestNeverExposed.test_string_markers_absent` (and the other methods of the class) |
| SC-003 wage counts | T011, T022 | `TestWageRule.test_wage_key_absent_by_default`, `test_wage_shown_when_on`, `test_wage_uses_current_version`, `TestWageExposure.test_wage_absent_everywhere_by_default`, `test_wage_only_on_contract_page_when_on`, `test_company_b_unaffected` |
| SC-004 id guessing | T020 | `TestProfileAccess.test_id_paths_are_404`, `test_query_selectors_ignored` |
| SC-005 lock-out | T020 | `test_revoked_mid_session`, `test_archived_employee_redirected`, `test_user_without_group_redirected`, `test_flag_off_redirected`, `test_customer_redirected`, `test_internal_user_without_flag_redirected`, `test_anonymous_redirected_to_login` |
| SC-006 no new access | T020 | `TestProfileAccess.test_no_access_rows_added` |
| SC-007 account paths | T025, T026 | `TestAccountGuard.test_account_page_redirects_employee`, `test_address_submit_refused_for_own_contact`, `test_deactivate_refused_for_employee`, and the customer tests |
| SC-008 coverage | T029 | `make coverage` number in Measured numbers (not a test; the person reading it checks the five files) |

SC-005 note: "Omar" (group yes, flag off) is the state of `test_flag_off_redirected`; "Sara" is `hpe_customer`.

## Design rules checklist

Source: `docs/design/design-guide.md` (sections 1 to 8). "Test" rows are proven by T033 or another task; MANUAL rows are proven by the maintainer in T036. A rule that cannot be checked yet says so.

| # | Rule | Checked by |
|---|---|---|
| D-01 | Bootstrap variables only: no hex colour, no `--bs-` prefix, no `.btn-secondary` or `--secondary` (guide section 1) | T033 `test_scss_rules` |
| D-02 | Blocks are white `.card`s; no coloured side borders (section 7, row 003; decision 9) | T033 `test_blocks_are_cards` |
| D-03 | Label above value on phones, beside it from 576 px (`col-sm-4` / `col-sm-8`) | T033 `test_info_rows_stack_then_sit_beside`; MANUAL T036 |
| D-04 | Profile: photo beside name and job title, their labels only for screen readers; two `<dl>` (decision 10) | T033 `test_identity_labels_visually_hidden`; MANUAL T036 |
| D-05 | Contract from 992 px: Job beside Contract, schedule below as five day boxes (`o_hpe_week`), rows on phones; department beside colleagues | T033 `test_week_boxes_markup`; MANUAL T036 |
| D-06 | The wage row keeps `id="hpe_contract_wage"` with `display: contents` from 576 px (decision 11) | T033 `test_scss_rules`; MANUAL T036 (wage on) |
| D-07 | No schedule name when day rows show; a second time after "or" (decision 12) | T013 `test_shows_schedule`, T030 |
| D-08 | Status badges use the spec's `text-bg-*` classes; the SCSS gives the soft colours | T013 badge tests |
| D-09 | Empty state: `fa-info-circle`, bold title, one sentence, no button (the employee cannot act) | T013, T017 empty-state tests; T033 `test_no_links_in_page_sections` |
| D-10 | Arabic and RTL: logical classes only (T024); names in `<bdi>`, dates, hours and phones in `<bdi dir="ltr">`; no sideways scroll at 360 px | T024, T033 `test_text_values_in_bdi`, `test_dates_hours_phones_ltr`; MANUAL T036 |
| D-11 | Font Awesome 4 icons; decorative icons `aria-hidden="true"`; tile icons `fa-file-text-o`, `fa-sitemap`, `fa-user` | T019, T033 `test_decorative_icons_aria_hidden` |
| D-12 | Every button, field and navigation link at least 44 px high. This spec adds none (no `<a>`, `<button>`, `<input>` in the page sections); the navigation links belong to spec 002 | T007, T033 `test_no_links_in_page_sections`; MANUAL T036 for the nav |
| D-13 | Page title `h2.h4`, `mb-3` between blocks, page width from spec 002 | T014 markup of `routes.md` 1.1; MANUAL T036 |
| D-14 | A page notice sits under the breadcrumbs; `contact_managed` and `account_managed` use the default tone (warning) | T025 `test_account_page_redirects_employee`; MANUAL T036 |

## Numbers register

A number written in more than one place. Change it only after running its grep; fix every hit; mention it in the report.

| Number | Meaning | Authoritative place | Copies (grep) |
|---|---|---|---|
| 40 | query bound per page | `HPE_PROFILE_MAX_QUERIES` in `tests/test_profile_pages.py`; `data-model.md` section 7 | `grep -rn "40 SQL\|MAX_QUERIES\|at most 40\|<= 40" specs/003-profile-contract docs/gaps` |
| 100 | colleagues listed | `HPE_DEPARTMENT_MEMBERS_LIMIT` in `tools/profile.py`; `data-model.md` section 7 | `grep -rn "100" specs/003-profile-contract/*.md specs/003-profile-contract/contracts` (look for "100 members", "up to 100", "at most 100") |
| 48 (42 string + 6 date) | markers of the never-exposed list | `len(HPE_MARKERS)` = 42 and `len(HPE_DATE_MARKERS)` = 6 in `tests/common_profile.py`; `data-model.md` section 6 | `grep -rn "48 markers\|48 marker values\|42 string markers\|about 40" specs/003-profile-contract` |
| 90% | coverage of this spec's five files | T029 | `grep -rn "90%\|90 %" specs/003-profile-contract docs/implementation-guide.md` |
| 3 | pages and tiles (`profile`, `contract`, `department`) | `contracts/routes.md` section 1 | `grep -rn "three pages\|three tiles\|3 pages" specs/003-profile-contract` |
| 4 | ESS pages checked for markers and wage (`/my/ess` and the three pages) | T021, T022 | `grep -rn "four pages\|4 pages\|four ESS" specs/003-profile-contract` |
| 5 | sudo inventory entries (five functions, six calls) | `data-model.md` 5.4 and `TestSudoInventory` | `grep -rn "five entries\|five sudo\|5 sudo\|five functions\|six calls" specs/003-profile-contract` |
| 1 and 2 | access rows and record rules in the module (all from spec 002, none added here) | `TestAccessMatrix` of spec 002; T020 here | `grep -rn "one access row\|one row and two\|two record rules" specs/003-profile-contract docs` |

SC-004 counts: 3 path forms (`/my/ess/<page>/<id>`) + 4 query selectors (`employee_id`, `id`, `version_id`, `department_id`) = 7 attempts, as in T020.

## Measured numbers (fill from real output; the reviewer re-measures)

| What | Value | Command or test | Date |
|---|---|---|---|
| Queries, profile page (warm) | 15 | T028 `TestProfileQueries.test_query_budget_per_page` | 2026-12-22 |
| Queries, contract page (warm, wage off / on) | 20 / 21 | T028 `TestProfileQueries.test_query_budget_per_page` | 2026-12-22 |
| Queries, department page (warm) | 19 | T028 `TestProfileQueries.test_query_budget_per_page` | 2026-12-22 |
| Markers in `HPE_MARKERS` / `HPE_DATE_MARKERS` | 42 / 6 | T002 | 2026-12-21 |
| Tests run, `make test ADDON=hr_portal_eg` (full addon) | 386 (380 at T029, 4 added after the final review, 2 in the independent review) | `make test` in two halves, `TEST_TAGS=hpe_security` (211) and `TEST_TAGS=/hr_portal_eg,-hpe_security` (175) -> 0 failed, 0 error(s), clean log | 2026-12-22 |
| Tests run, all 3 addons | 386 (380 at T029) | the same two halves with all three addons installed -> 0 failed, 0 error(s), clean log | 2026-12-22 |
| Tests run, `TEST_TAGS=hpe_security` | 211 (206 at T029) | `make test TEST_TAGS=hpe_security` -> 0 failed, 0 error(s), clean log | 2026-12-22 |
| Coverage, total of the five files, and each file | 100% (190 statements, 0 miss); `controllers/account_guard.py` 45/100%, `controllers/profile.py` 25/100%, `models/hr_employee_profile.py` 83/100%, `models/resource_calendar.py` 15/100%, `tools/profile.py` 22/100% | T029 `make coverage ADDON=hr_portal_eg TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 0 failed, 0 error(s) of 380 tests, clean log; module TOTAL 98%; measured again after the independent review (386 tests): five files 190 statements, 0 miss; TOTAL 99% | 2026-12-22 |

## Definition of done

Lines marked **MANUAL** are ticked only by the maintainer. An automated run leaves them unticked and says "not run (MANUAL)".

- [X] Every task above except the MANUAL ones is checked, has real Evidence, and its `Test:` passes; `make test ADDON=hr_portal_eg` and `make lint` are clean; the install log has no warning (T029).
- [X] `make test ADDON=hr_portal_eg TEST_TAGS=hpe_security` passes (all `[STRONG]` security tests tagged).
- [X] The "Requirement coverage" table lists a passing test for every FR and every SC (T034 item 7).
- [X] The three pages answer 200 for Mona and carry the ids and classes of `contracts/routes.md` 1.1 (spec 006 relies on the tiles, urls and ids) (T013, T019, T027).
- [X] The wage appears only on the contract page and only when the company setting is on (T011, T012, T022); never in HTML, JSON, logs or dashboard.
- [X] No marker of the never-exposed list appears on any page (T021); no value of another version or another employee appears (T009, T013, T020); every displayed value is escaped (T032).
- [X] The module still has exactly one access row and two record rules, none for `base.group_portal` or `group_hpe_employee` (T020).
- [X] The three native account paths are guarded for employees and unchanged for customers (T025, T026); G-L1-023 is `resolved` in `docs/gaps/L1.md` and its index (T034).
- [X] No `sudo()` without a `# sudo:` comment, and the sudo places equal the inventory in `data-model.md` 5.4 and `plan.md` (T031, T034); no template placeholder or leftover marker in the spec files; templates use logical Bootstrap classes only (T024).
- [X] The findings of `TestRpcSelfRead` (G-L1-036) are recorded in the gap file (T034).
- [X] Specs 001, 002, 004, 005 and 006 tests still pass (no name they use was changed; `T030` keeps its number because spec 005 refers to it). Checked for 001 and 002; 004 to 006 have no tests yet.
- [X] `CHANGELOG.md`, `plan.md` sudo inventory, gaps, `research.md`, translations note and "Numbers register" are done (T034).
- [X] Coverage of this spec's five files is at least 90% and the number is in "Measured numbers" (T029).
- [ ] Design rules checklist: every row is satisfied or has its failure recorded (T033 and T036).
- [ ] **MANUAL** Quickstart executed once on `hrp_demo`, English and Arabic, by the maintainer (T035).
- [ ] **MANUAL** Visual check at 360 px and 992 px, English and Arabic, by the maintainer (T036).
- [X] Gaps G-L1-030 to G-L1-039 reviewed; answers that change behaviour are reflected in the code or the docs (T034).
