# Tasks: Level 1 changes after the first use

**Input**: `specs/018-level-1-changes/` (spec, plan, research, data-model, contracts, quickstart)
**Addons**: `hr_portal_eg`, `hr_portal_eg_attendance` (all paths below are relative to the repository root); `hr_portal_eg_leave` only runs its tests
in the first round and changes in the second (phase 6). The fourth round (phase 8) changes the attendance addon and one model of the core
**Prerequisites**: specs 001 to 006 are merged into `main` (`9a51caf`).

Format: `- [ ] T001 [P] [US1] Description with exact file path`. `[P]` = can run in parallel with other `[P]` tasks (different
files). `[STRONG]` = login, `sudo()`, access or a security rule: implement or review with a strong model. `[MANUAL]` = needs a
person. Every task: write the test first, see it fail for the right reason, implement, run the `Test:` command, then
`make test ADDON=<addon>` and `make lint`. Test command pattern:
`make test ADDON=<addon> TEST_TAGS=/<addon>:<Class>[.<method>]`. Test classes are `@tagged("post_install", "-at_install")`;
security classes add `"hpe_security"`. Names, messages and signatures come from `contracts/methods.md`, `contracts/routes.md` and
`data-model.md`; do not invent others.

Fixture names: `company_a/b`, `employee_a/b` (company A), `employee_c` (company B), logins `hpe_emp_a/b/c`, `hpe_customer`, `hpe_officer`;
helpers `_hpe_login`, `_hpe_post`, `_hpe_text`, `assertHpeNotFound`, `assertRedirectsToLogin`, `assertCallKwDenied` from
`hr_portal_eg/tests/common.py`; `HpeArabicMixin` from `tests/translation_helpers.py`; `HpeAttendanceCommon` from the attendance addon.
Tests never use demo data, except the classes that say so. "T019 of spec 006" always means the other file; a bare number means this file.

## Rules for this file (read before T001)

- **Paths.** `addons/<addon>/x` in older documents means `<addon>/x` at the repository root (G-L1-020).
- **Preflight (no tick).** Every name must print one file. If one prints nothing, stop and report.

  ```bash
  for n in _hpe_get_portal_employee _hpe_portal_header_values _hpe_user_has_employee _hpe_profile_values _hpe_contract_values \
    _hpe_department_values _hpe_safe_hook _hpe_is_own_url _LOCAL_PATH_RE hpe_has_access portal_hpe_header_avatar portal_hpe_my_home_entry \
    HPE_SHELL_MAX_QUERIES HPE_PROFILE_MAX_QUERIES HPE_DASHBOARD_MAX_QUERIES BIDI_VALUES HpeArabicMixin HpeAccessHttpCommon \
    HpeProfileHttpCommon HpeAttendanceCommon _hpe_allowed_work_locations _hpe_attendance_status_card TestSudoInventory TestAccountGuard \
    TestDemoData TestPersonaDashboards TestReleaseDashboardQueries; do printf "%s: " "$n"; \
    grep -rl "$n" hr_portal_eg* --include=*.py --include=*.xml --include=*.scss | head -1; echo; done
  ```

- **Evidence.** Before a task is ticked, replace its `Evidence:` line with the exact command, the real result and the date. If a command was
  not run, write `NOT RUN` and leave the task without a tick. For a `[STRONG]` task the evidence also names the guard that was broken once
  and the test that failed.
- **MANUAL.** An agent never ticks a `[MANUAL]` task or line and writes no evidence for it. The report says "not run (MANUAL)".
- **Tables.** When a test is added, renamed or dropped, or a number changes, update the tables below in the same commit.
- **Documents in the same commit.** A changed name, number, message or behaviour is also changed in `spec.md`, `plan.md`, `data-model.md`,
  `contracts/*` and `quickstart.md`. T027 checks what was missed; it does not replace this rule.
- **An old test that turns red** is a defect of the new code, unless `research.md` §2 lists it. Do not change another old test to make it green.
- **What already exists** (read on 2026-12-25):

  | Task | On `main` | Missing |
  |---|---|---|
  | T001 | the same search in `HrPortalAccountGuard._hpe_user_has_employee` | the model method |
  | T006 | `portal_hpe_header_avatar`, SCSS of the header for our pages | logo and name, on every page |
  | T008 | `hpe_has_access` for `/my` | `hpe_own_menu` |
  | T010 | `TestAccountGuard.*`, with `test_password_change_still_works` | the pages opened from the menu |
  | T016 | `TestHostileValues`, `TestProfileQueries` | the Arabic name in them |
  | T021, T022 | `_LOCAL_PATH_RE`, `_hpe_safe_hook`, `TestDashboardFailures` | the stricter rules |
  | T025 | `make i18n`, `TestTranslations` | the new texts |

- **Read before the code** (each point was tried or read for this plan, see `research.md`):
  1. `_login_redirect` alone is not enough: the login form often holds `redirect=/odoo?` (D1). Test the way a person goes: open the page
     while logged out, post the form with its hidden fields, follow every redirect.
  2. In step 1 of the second factor `request.env` has no user: use `request.env(user=uid)` (D3).
  3. A test of `/web/login/totp` must not send `remember`: Odoo then reads the browser of the request, and the test client has none (F6).
  4. Import `Home` from `odoo.addons.web.controllers.home`, not from `portal` (D2).
  5. The brand template needs `priority="5"`; with 16 or more, `website` cannot be installed (D5).
  6. `hasclass()` does not find the menu of `portal.user_dropdown`, because its class is `t-attf-class`: use `//div[@role='menu']` (F7).
  7. The content of a page is drawn before the layout: `hpe_header` does not exist in `/my` (contracts/methods.md §7).
  8. `hpe_name_ar` of the employee has a group. A read without `sudo()` as a portal user raises `AccessError`: in the tests too.
  9. `self.env.lang` is `None` in many tests and `ar_001` on Arabic pages. Set the language with `with_context(lang="ar_001")`, or in a
     page test as `HpeArabicMixin` does; Arabic must be active first.
  10. `is_custom_job_title` is computed when `job_title` is written: to test a custom title, write the title, not the flag.
  11. The stored text `geo_information["location"]` stays the normal name (D7). Do not replace every `matched.name`.
  12. `--load-language` does not load the Arabic of departments, jobs and contract types (D9).
  13. `_logger.error` fails the log check: every test of T022 needs `assertLogs`.
  14. The leave addon and the attendance addon have their own `TestSudoInventory`; the one of the core addon scans only the files it lists.
  15. Rules of older files that stay valid: `git add` before `make lint`; `make i18n` only, never the plain export; `make test
      TEST_TAGS=hpe_release CHECK_ARGS=hr_portal_eg_attendance` for the tests of all addons together; read the number of tests, because 0 or
      "skipped" is not green; name `TEST_DB` and `DEMO_DB` in every `make` call, `hrp_demo` belongs to the maintainer; three test runs at
      once with own databases, logs and ports (`specs/006-dashboard-release-1-0/tasks.md`, "Read before the code", 6, 13, 14, 22).

## Phase 1: US1 - land on my page after login (P1)

- [X] T001 [US1] [STRONG] Add `_hpe_user_is_employee()` to `hr_portal_eg/models/hr_employee.py` (contracts/methods.md §2.1) and let
  `_hpe_user_has_employee` in `hr_portal_eg/controllers/account_guard.py` call it, without its own `sudo()`. Tests in
  `hr_portal_eg/tests/test_portal_employee.py`: `test_user_is_employee` (access, no flag, no group: `True`), `test_user_is_not_employee`
  (customer, public user, archived employee: `False`), `test_user_is_employee_of_another_company` (`True`: a bool only). Update
  `TestSudoInventory` in `tests/test_profile_security.py`: remove `("controllers/account_guard.py", "_hpe_user_has_employee")`, add
  `models/hr_employee.py` to `SOURCE_FILES` with its methods.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestPortalEmployee,/hr_portal_eg:TestAccountGuard,/hr_portal_eg:TestSudoInventory`
  Covers: FR-005, FR-011.
  Evidence: the `Test:` command -> 0 failed of 41 tests, clean log; before the code 10 failures (`_hpe_user_is_employee` missing, the
  inventory of `models/hr_employee.py`). Whole addon, all test classes in three parallel `make test` runs with own databases -> 0 failed of
  432 tests; `make lint` passed. Guards broken once, in a copy of the addon: no check of the public user, archived employees counted, no
  `user_id` in the search -> `test_user_is_not_employee` failed each time. 2026-12-25
- [X] T002 [US1] [STRONG] New file `hr_portal_eg/controllers/web.py` with `HpeHome` (contracts/methods.md §4), imported in
  `controllers/__init__.py`. New file `hr_portal_eg/tests/test_login_landing.py`, class `TestLoginLanding(HpeAccessHttpCommon)`, which posts the
  real login form (rule 1): `test_employee_lands_on_dashboard` (from `/web/login`, `/` and `/odoo`), `test_target_is_kept` (`/my/ess/profile`
  and `/my`), `test_employee_without_access_sees_message` (the text on the page, from the same three addresses),
  `test_customer_lands_on_my_without_message`, `test_internal_user_lands_in_backend`, `test_open_session_on_root_and_odoo` (already logged in),
  `test_path_below_odoo_has_no_effect`, `test_my_never_redirects`. `TestIsolation` allows the two native rules below `/odoo` (research §2).
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestLoginLanding`
  Covers: FR-001, FR-002, FR-003, FR-004, SC-001, US1 scenarios 1 to 5.
  Evidence: the `Test:` command -> 0 failed of 8 tests; with `TestIsolation` 0 failed of 15, clean log; before the code 12 failures (`/my`
  instead of `/my/ess` or `/my?hpe_notice=no_access`, from all addresses). Whole addon, all test classes in four parallel `make test` runs
  with own databases -> 0 failed of 440 tests; `make lint` passed. Guards broken once, in a copy of the addon: access not asked in
  `_hpe_landing` -> `test_employee_without_access_sees_message` failed; `is_user_internal` removed -> `test_internal_user_lands_in_backend`
  failed; target of the browser ignored -> `test_target_is_kept` failed. Changed old test
  `TestIsolation.test_employee_cannot_use_other_employee_ids` (research §2; decided by the main session, for the review T031): it still
  failed with a temporary route `/my/ess/x/<int:employee_id>` and with `/odoo/x/<path:subpath>`; both removed. 2026-12-25
- [X] T003 [US1] [STRONG] Tests only, unless one finds a defect: class `TestLoginLandingSecurity(HpeAccessHttpCommon)` (`hpe_security`) in
  `hr_portal_eg/tests/test_login_landing.py`: `test_revoked_employee_sees_message`, `test_employee_of_other_company_sees_message`,
  `test_archived_employee_like_customer`, `test_request_values_do_not_choose` (`employee_id`, `uid`, `company_id`, `login_success`,
  `hpe_notice` in the address and the form), `test_target_outside_the_site` (`https://example.com/x`, `//example.com/x`: the same answer as
  Odoo's own class gives), `test_second_factor` (step 2 opens the landing page; no code: no page), `test_invitation` (`/web/signup` with a
  token), `test_wrong_password_no_landing`, `test_expired_session_goes_to_login`, `test_landing_needs_a_valid_session` (the second check of
  the session, asked of the method: Odoo logs an invalid session out before any route runs), `test_no_redirect_loop` (at most 5 redirects for each user).
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestLoginLandingSecurity`
  Covers: FR-002, FR-003, FR-005, SC-005, US1 scenario 6.
  Evidence: the `Test:` command -> 0 failed of 11 tests, clean log; tests only, no defect found. Whole addon, all test classes in four
  parallel `make test` runs with own databases -> 0 failed of 450 tests (`test_landing_needs_a_valid_session` was added after it); `make
  lint` passed. Guards broken once, in a copy of the addon, and the test that failed: `request.env(user=uid)` -> `test_second_factor` and
  the landings from the login form; `check_session` -> `test_landing_needs_a_valid_session`; `employee_id` or `uid` of the request used ->
  `test_request_values_do_not_choose`; a target with `//` ignored -> `test_target_outside_the_site`; company not asked ->
  `test_employee_of_other_company_sees_message`; archived employees counted -> `test_archived_employee_like_customer`; `/my/ess` for
  everyone -> `test_revoked_employee_sees_message`. 2026-12-25

**Checkpoint**: Mona needs one step to her dashboard; Omar reads the message; Sara and Karim see no change.

## Phase 2: US2 - header and account menu (P1)

- [X] T004 [P] [US2] Add `company_initials` to `hr_portal_eg/tools/profile.py` with tests in `hr_portal_eg/tests/test_profile_helpers.py`:
  `test_company_initials` (the rows of contracts/methods.md §1, one word, `None`, `False`, `""`, `"---"`).
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfileHelpers`
  Covers: FR-007.
  Evidence: the `Test:` command -> 0 failed of 11 tests, clean log; before the code 9 errors (`company_initials` missing). Whole addon, all
  test classes in four parallel `make test` runs with own databases -> 0 failed of 452 tests; `make lint` passed. 2026-12-25
- [X] T005 [US2] [STRONG] Add `_hpe_account_header_values()` to `hr_portal_eg/models/hr_employee.py` (contracts/methods.md §2.2; the name is the
  normal one until T014). New file `hr_portal_eg/tests/test_header.py`, class `TestHeaderValues(HpeAccessCommon)` (`hpe_security`):
  `test_keys_and_plain_values`, `test_employee_with_access`, `test_employee_without_access`, `test_internal_employee` (with and without the
  flag: `is_employee`, no `has_menu`), `test_customer_and_public_user_empty`, `test_name_is_own_name_only` (two employees),
  `test_company_of_the_session`, `test_not_callable_by_rpc`, `test_query_count` (at most 2 for an employee, 0 for the public user).
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestHeaderValues,/hr_portal_eg:TestSudoInventory`
  Covers: FR-005, FR-006, FR-007, FR-008.
  Evidence: the `Test:` command -> 0 failed of 12 tests, clean log; before the code 1 failure and 17 errors (`_hpe_account_header_values`
  missing). Queries: 2 for an employee with access, 1 without access, 1 for a customer, 0 for the public user. Whole addon, all test classes
  in four parallel `make test` runs with own databases -> 0 failed of 461 tests; `make lint` passed. Guards broken once, in a copy of the
  addon: `_is_internal` removed -> `test_internal_employee` failed; the name read from the calling record -> `test_name_is_own_name_only`
  failed; the question "is this an employee" removed -> `test_customer_and_public_user_empty` failed; the company of the user instead of the
  session -> `test_company_of_the_session` failed. 2026-12-25
- [X] T006 [US2] Add `portal_hpe_header_brand` (priority 5) to `hr_portal_eg/views/portal_templates.xml` (contracts/routes.md §3). Class
  `TestHeaderBrand(HpeAccessHttpCommon)` in `tests/test_header.py`: `test_company_with_logo`, `test_company_without_logo` (initials, name, no
  "Your logo", no `/logo.png`), `test_brand_on_every_page` (`/my`, `/my/security`, `/my/ess`, `/my/ess/profile`, a page that does not exist),
  `test_brand_for_employee_without_access`, `test_brand_for_internal_employee`, `test_customer_header_native`, `test_company_name_escaped`
  (a hostile name). Add the name to `BIDI_VALUES` in `tests/test_logical_properties.py`.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestHeaderBrand,/hr_portal_eg:TestPortalNav,/hr_portal_eg:TestLogicalProperties`
  Covers: FR-006, FR-007, SC-002, US2 scenarios 1 and 2.
  Evidence: the `Test:` command -> 0 failed of 16 tests, clean log; before the code 9 failures and 3 errors (Odoo's placeholder logo in the
  header, no company name). Whole addon, all test classes in four parallel `make test` runs with own databases -> 0 failed of 468 tests;
  `make lint` passed. 2026-12-25
- [X] T007 [US2] Add `portal_hpe_user_menu` to `hr_portal_eg/views/portal_templates.xml`. Class `TestHeaderMenu(HpeAccessHttpCommon)` in
  `tests/test_header.py`: `test_three_items_in_order` (texts and addresses, one menu only), `test_every_link_opens` (the first two answer 200 with
  the same header, "Log out" ends the session), `test_native_menu_without_access`, `test_native_menu_for_customer`,
  `test_native_menu_for_internal_user` (the way to the backend stays), `test_menu_gone_after_revoke`, `test_name_escaped`.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestHeaderMenu,/hr_portal_eg:TestLogicalProperties`
  Covers: FR-008, FR-009, US2 scenarios 3 and 4.
  Evidence: the `Test:` command -> 0 failed of 10 tests, clean log; before the code 13 failures and 1 error (Odoo's menu). `make i18n
  ADDON=hr_portal_eg` -> two new texts, both translated; `TestTranslations` green. Whole addon, all test classes in parallel `make test`
  runs with own databases -> 0 failed of 475 tests; `make lint` passed. Changed old test
  `TestProfileTiles.test_dashboard_shows_tiles_in_order` (research §2; decided by the main session): with the order of the tiles reversed in
  a copy of the addon it failed. 2026-12-25
- [X] T008 [US2] Set `hpe_own_menu` in `_prepare_home_portal_values` (`hr_portal_eg/controllers/portal.py`) and add `portal_hpe_my_home_cards` to
  `hr_portal_eg/views/portal_templates.xml`. Tests in class `TestMyHomeEntry` (`tests/test_portal_shell.py`): `test_account_cards_hidden_with_access`,
  `test_account_cards_for_customer`, `test_account_cards_without_access`, `test_account_cards_for_internal_user`,
  `test_account_cards_back_after_revoke`.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestMyHomeEntry`
  Covers: FR-010, US2 scenarios 5 and 6.
  Evidence: the `Test:` command -> 0 failed of 12 tests, clean log; before the code 2 failures (both cards on `/my` of an employee with
  access). Whole addon, all test classes in four parallel `make test` runs with own databases -> 0 failed of 480 tests; `make lint` passed.
  Conditions broken once, in a copy of the addon: internal users not asked -> `test_account_cards_for_internal_user` failed; access not
  asked -> `test_account_cards_for_customer`, `test_account_cards_without_access` and `test_account_cards_back_after_revoke` failed.
  2026-12-25
- [X] T009 [US2] SCSS in `hr_portal_eg/static/src/scss/hpe_portal.scss`: the header rules apply to every page with `.o_hpe_brand_name`, not only
  to `.o_hpe_page`; the grey page background and the width of the content stay for `.o_hpe_page`; `.o_hpe_brand_mark` (32 px, colours from
  Bootstrap variables), `.o_hpe_brand_name` (cut with an ellipsis, `min-inline-size: 0`; Odoo gives `.navbar-brand` `flex: 0 0 auto`), menu
  items at least 44 px high; the user name stays hidden on phones for the eye, not for a screen reader. Class `TestHeaderDesign(HpeAccessCommon)`
  in `tests/test_header.py`: `test_brand_styles_exist`, `test_grey_page_and_width_stay_ours`, `test_long_name_is_cut`,
  `test_variables_defined_for_the_header`. Phones hide the name, so `portal_hpe_header_avatar` shows the photo on our pages and an icon on every other page
  of an employee (G-L1-137): `TestHeaderBrand.test_photo_or_icon_on_every_page`.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestHeaderDesign,/hr_portal_eg:TestPortalShell,/hr_portal_eg:TestProfileDesign,/hr_portal_eg:TestLogicalProperties`
  Covers: FR-006, US2 scenario 7 (the look is MANUAL T030).
  Evidence: the `Test:` command, with `TestHeaderBrand` and `TestPortalNav` -> 0 failed of 39 tests, clean log; before the code 24 failures
  (no rule for the brand, no photo on `/my`). Whole addon, all test classes in four parallel `make test` runs with own databases -> 0 failed
  of 485 tests; `make lint` passed after the formatter. Also looked at in Chrome from saved pages without scripts, at 360 px (English and
  Arabic, long company name, open menu) and 1280 px: the name is cut and nothing scrolls sideways; this does not replace T030. `website`
  installs over the addon: exit code 0, no `ERROR`. 2026-12-25
- [X] T010 [US2] [STRONG] Tests only, unless one finds a defect: class `TestHeaderSecurity(HpeAccessHttpCommon)` (`hpe_security`) in
  `tests/test_header.py`: `test_password_page_works` (page, wrong old password refused, new password logs in), `test_account_page_still_guarded`,
  `test_own_address_still_refused`, `test_addresses_page_still_opens`, `test_no_foreign_name_in_header` (two employees and two companies),
  `test_header_adds_few_queries` (warm request of `/my/security`, with and without our header values: at most 3 more). Run the test of
  `HPE_SHELL_MAX_QUERIES` (20) again. If it is red, find the reason first; the bound changes only with the measured number in "Measured numbers".
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestHeaderSecurity,/hr_portal_eg:TestAccountGuard,/hr_portal_eg:TestPortalShellSecurity`
  Covers: FR-009, FR-011, SC-004, SC-005.
  Evidence: the `Test:` command, with the classes of T006 and T009 -> 0 failed of 67 tests, clean log. One defect found: the photo that T009
  put on every page made the header cost 7 queries more than Odoo's (limit 3), `test_header_adds_few_queries` failed; now an icon outside
  our pages (G-L1-137): 2 more (14 to 12). The test of `HPE_SHELL_MAX_QUERIES` (20) is green, bound not changed. Whole addon, all test
  classes in four parallel `make test` runs with own databases -> 0 failed of 491 tests; attendance 0 failed of 227, leave 0 failed of 352;
  `make demo-test` 0 failed of 24; `make lint` passed. Guards broken once, in a copy of the addon: the contact guard of `account_guard.py`
  -> `test_account_page_still_guarded` and `test_own_address_still_refused` failed; the name of another employee ->
  `test_no_foreign_name_in_header` failed; the old password not checked -> `test_password_page_works` failed.
  `test_addresses_page_still_opens` proves no guard: the page has no new rule. 2026-12-25

**Checkpoint**: "Your logo" is on no page of an employee; everything she needs is in the menu; customers see no change.

## Phase 3: US3 - my data in Arabic (P2)

- [X] T011 [P] [US3] Add `local_name` and `job_title_text` to `hr_portal_eg/tools/profile.py`, tests in `hr_portal_eg/tests/test_profile_helpers.py`:
  `test_local_name` and `test_job_title_text` with every row of contracts/methods.md §1, and `None`, `False` for each argument.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfileHelpers`
  Covers: FR-013, FR-014.
  Evidence: the `Test:` command -> 0 failed of 13 tests, clean log; before the code 32 errors (the two functions did not exist). Whole addon,
  all test classes in parallel runs with own databases -> 0 failed of 493 tests; `make lint` passed after the formatter. 2026-12-26
- [X] T012 [US3] [STRONG] Add `hpe_name_ar` to `hr.employee` in `hr_portal_eg/models/hr_employee.py` (data-model §1) and to the form in
  `hr_portal_eg/views/hr_employee_views.xml`. New file `hr_portal_eg/tests/test_arabic_names.py`, class `TestArabicNameAccess(HpeAccessHttpCommon)`
  (`hpe_security`): `test_officer_reads_and_writes`, `test_internal_user_refused` (read and write), `test_portal_user_refused` (own record, read
  and write by `call_kw`), `test_not_on_public_employee_nor_user` (`hr.employee.public`, `res.users`), `test_not_copied`,
  `test_field_in_form_for_officer_only`.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestArabicNameAccess,/hr_portal_eg:TestBackendViews,/hr_portal_eg:TestResUsersProtection`
  Covers: FR-012, SC-005.
  Evidence: the `Test:` command -> 0 failed of 18 tests, clean log; before the code `setUpClass` failed (`hr.employee` has no attribute
  `hpe_name_ar`). `make i18n ADDON=hr_portal_eg` -> two new texts, both translated; `TestTranslations` green. Whole addon, all test classes in
  parallel runs with own databases -> 0 failed of 499 tests; `make lint` passed. Guards broken once, in copies of the addon: `groups` of the
  field removed -> `test_internal_user_refused` failed; also an access row for `group_hpe_employee`, no `copy=False` and the field on
  `res.users` -> `test_portal_user_refused`, `test_not_copied` and `test_not_on_public_employee_nor_user` failed. 2026-12-26
- [X] T013 [P] [US3] Add `hpe_name_ar` to `hr.work.location` in the new file `hr_portal_eg/models/hr_work_location.py`, and the new file
  `hr_portal_eg/views/hr_work_location_views.xml` (manifest). Class `TestArabicLocationField(HpeAccessHttpCommon)` in `tests/test_arabic_names.py`:
  `test_field_in_form`, `test_hr_manager_writes`, `test_portal_user_refused`. In `hr_portal_eg_attendance/tests/test_work_location.py`:
  `test_officer_writes_arabic_name`.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestArabicLocationField`, then
  `make test ADDON=hr_portal_eg_attendance TEST_TAGS=/hr_portal_eg_attendance:TestWorkLocationFields,/hr_portal_eg_attendance:TestWorkLocationViews`
  Covers: FR-012.
  Evidence: the `Test:` commands -> 0 failed of 3 and of 13 tests, clean logs; before the code `setUpClass` failed ("Invalid field
  'hpe_name_ar'") and `test_officer_writes_arabic_name` gave a `KeyError`. `make i18n ADDON=hr_portal_eg` -> one new text (the name of the
  model), translated. All test classes in parallel runs with own databases -> core 0 failed of 502 tests, attendance 0 failed of 228; `make
  lint` passed. Guard broken once, in a copy of the addon: an access row for `group_hpe_employee` -> `test_portal_user_refused` failed.
  2026-12-26
- [X] T014 [US3] Add `_hpe_local_name()` to both models and `_hpe_job_title_text()` to `hr.employee` (not to `hr.version`: G-L1-139)
  (contracts/methods.md §2.3, §3). Use them in `_hpe_account_header_values`, `_hpe_portal_header_values` (`models/hr_employee.py`) and in the
  three methods of `models/hr_employee_profile.py`, for the keys of data-model §3.2. Class `TestArabicValues(HpeProfileCommon)` in
  `tests/test_arabic_names.py`: `test_welcome_and_header`, `test_profile`, `test_contract` (manager, location, job), `test_department` (manager and
  colleagues), `test_empty_arabic_name_shows_normal_name` (empty and spaces), `test_english_page_shows_normal_name`,
  `test_job_and_department_translated_by_odoo`, `test_custom_job_title_in_both_languages`, `test_empty_records_give_empty_text`,
  `test_colleagues_sorted_by_normal_name`.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestArabicValues,/hr_portal_eg:TestProfileValues,/hr_portal_eg:TestContractValues,/hr_portal_eg:TestDepartmentValues,/hr_portal_eg:TestPortalEmployee`
  Covers: FR-013, FR-014, FR-015, FR-016, US3 scenarios 1 to 4.
  Evidence: the `Test:` command -> 0 failed of 68 tests, clean log; before the code 5 failures and 1 error (normal names on Arabic pages, no
  `_hpe_local_name`). All test classes in parallel runs with own databases -> core 0 failed of 512 tests, attendance 0 failed of 228; `make
  lint` passed. First written on `hr.version`: `test_template_is_current` failed, so the method moved to `hr.employee` (G-L1-139);
  `TestTranslations` of the core addon is green alone and with the three addons installed. 2026-12-26
- [X] T015 [US3] Use `_hpe_local_name()` for every shown location in `hr_portal_eg_attendance/models/hr_employee.py` (contracts/methods.md §6). New
  file `hr_portal_eg_attendance/tests/test_arabic_locations.py`, class `TestArabicLocations(HpeAttendanceCommon)`: `test_page_values`
  (`since_location`, `location_names`, rows), `test_card_subtitle`, `test_messages` (check in, check out, outside the area),
  `test_stored_location_keeps_normal_name`, `test_empty_arabic_name_shows_normal_name`, `test_english_page_shows_normal_name`; one page test
  posts a check with an Arabic page and reads the message (`TestArabicLocationPage.test_check_from_an_arabic_page`).
  Test: `make test ADDON=hr_portal_eg_attendance TEST_TAGS=/hr_portal_eg_attendance:TestArabicLocations,/hr_portal_eg_attendance:TestArabicLocationPage,/hr_portal_eg_attendance:TestCheckDecision,/hr_portal_eg_attendance:TestPageValues,/hr_portal_eg_attendance:TestStatusCardAndTile`
  Covers: FR-013, FR-016, US3 scenario 5.
  Evidence: the `Test:` command -> 0 failed of 63 tests, clean log; before the code 8 failures (normal names on the page, the card and in the
  messages). Whole addon, all test classes in parallel runs with own databases -> 0 failed of 235 tests; `make lint` passed. 2026-12-26
- [X] T016 [US3] [STRONG] Tests only, unless one finds a defect. In `hr_portal_eg/tests/test_arabic_names.py`, class
  `TestArabicPagesSecurity(HpeProfileHttpCommon)` (`hpe_security`): `test_hostile_arabic_names_escaped` (person, manager, colleague and location on
  dashboard, header, profile, contract, department), `test_other_company_not_listed`, `test_queries_do_not_grow_with_colleagues` (department page in
  Arabic with 1 and 25 colleagues: the same count, at most `HPE_PROFILE_MAX_QUERIES`). In
  `hr_portal_eg_attendance/tests/test_arabic_locations.py`: `test_hostile_location_escaped` (page, card, message).
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestArabicPagesSecurity,/hr_portal_eg:TestHostileValues,/hr_portal_eg:TestProfileQueries`, then
  `make test ADDON=hr_portal_eg_attendance TEST_TAGS=/hr_portal_eg_attendance:TestArabicLocationSecurity`
  Covers: FR-016, SC-004, SC-005.
  Evidence: the `Test:` commands -> 0 failed of 7 and of 1 tests, clean logs; no defect found. Department page in Arabic: 21 queries with 1 and
  with 25 colleagues (bound 40). All test classes in parallel runs with own databases -> core 0 failed of 515 tests, attendance 0 failed of
  236; `make lint` passed. Guards broken once, in copies of the addons: the Arabic name trusted as HTML -> `test_hostile_arabic_names_escaped`
  and `test_hostile_location_escaped` (page) failed; the company taken out of the search of colleagues -> `test_other_company_not_listed`
  failed; one more search for each colleague -> `test_queries_do_not_grow_with_colleagues` failed. The card stayed safe even with a trusted
  name, because the dashboard turns every value into plain text. 2026-12-26
- [X] T017 [P] [US3] Arabic texts of data-model §5 in `hr_portal_eg/data/hpe_demo_companies.xml` (`name@ar` for departments and jobs, `hpe_name_ar` for
  work locations) and `hr_portal_eg/data/hpe_demo_employees.xml`. Tests in class `TestDemoData` (`tests/test_demo_data.py`):
  `test_every_person_and_location_has_an_arabic_name` (every record of the two files, found by its XML id).
  Test: `make demo-test`
  Covers: FR-017.
  Evidence: `make demo-test` -> 0 failed of 25 tests, clean log; before the texts 11 failures, one for each person and work location. 18 Arabic
  texts in the two files. Whole core addon, all test classes in parallel runs with own databases -> 0 failed of 515 tests; `make lint` passed
  after the formatter. 2026-12-26
- [X] T018 [US3] In the `demo` target of the `Makefile` replace `--load-language=ar_001` with `$(ODOO_BIN) i18n loadlang -c odoo.conf -d
  $(DEMO_DB) -l ar`, as the target `i18n` does; correct `docs/dev-environment.md`. New file `hr_portal_eg/tests/test_arabic_demo.py`, class
  `TestArabicDemo(TransactionCase)` (needs demo data; add it to `DEMO_TEST`), which activates Arabic and loads the translations of the addons:
  `test_departments_and_jobs_in_arabic`, `test_contract_type_in_arabic`, `test_english_unchanged`.
  Test: `make demo-test`, then `make demo DEMO_DB=hrp_demo018` and in that database
  `select name->>'ar_001' from hr_contract_type` and the same for `hr_department`: no value is empty for the records of the demo personas.
  Covers: FR-015, FR-017, US3 scenario 6.
  Evidence: `make demo-test` -> 0 failed of 28 tests, clean log. `make demo DEMO_DB=hrp_demo018`: before the change every `ar_001` name of
  `hr_contract_type`, `hr_department` and `hr_job` was empty (seen in the database); after it none is empty ("دائم", "المبيعات", "مندوب
  مبيعات"), clean log. `test_departments_and_jobs_in_arabic` failed in a copy of the addon without the `name@ar` texts. Whole core addon, all
  test classes in parallel runs with own databases -> 0 failed of 515 tests (the demo classes are skipped there); `make lint` passed.
  2026-12-26
- [X] T019 [US3] Class `TestArabicPersonaPages` in `hr_portal_eg_attendance/tests/test_attendance_demo.py` (needs demo data; add it to `DEMO_TEST`): open
  the dashboard, profile, contract, department and attendance pages as `mona` in Arabic, `test_no_english_left` (every word with Latin letters in the
  text of the page is in a short list in the test: the company name and its initials, "HTTPS", "GPS", codes, e-mail addresses, and the language list of the
  footer, G-L1-133), `test_english_pages_unchanged` (no Arabic letter outside the language list).
  Test: `make demo-test`
  Covers: SC-003, FR-016.
  Evidence: `make demo-test` -> 0 failed of 30 tests, clean log. `test_no_english_left` first failed on all five pages with one word, "NH": the
  initials of the company in the header, now in the list. In a copy of the addons where the Arabic name is never chosen it failed on all five
  pages ("Mona Adel"). Whole attendance addon, all test classes in parallel runs with own databases -> 0 failed of 236 tests (the demo classes
  are skipped there); `make lint` passed after the formatter. 2026-12-26
- [X] T020 [P] [US3] `docs/translation-glossary.md`: replace "Names of people, departments, work locations and companies (they are data)" under "Not
  translated" with a section "Translated data": who writes the Arabic of the person and the work location (HR, "Arabic Name"), of the job and the
  department (HR, Odoo's translation button), of a custom job title (nobody: it is shown as written), and that company names stay. Add the terms of
  contracts/methods.md §9.
  Test: `grep -n "Translated data" docs/translation-glossary.md`, and `grep -rn "are not translated" docs` finds no old rule.
  Covers: FR-018.
  Evidence: `grep -n "Translated data" docs/translation-glossary.md` -> one heading; `grep -rn "are not translated" docs` -> nothing (the
  sentence in `docs/level-1-changes.md` was the last one and is corrected). The five texts of contracts/methods.md §9 are in the glossary, with
  the same Arabic as `hr_portal_eg/i18n/ar.po`. `make lint` passed; no code changed. 2026-12-26

**Checkpoint**: the five pages of Mona are Arabic; an empty Arabic name never leaves an empty place.

## Phase 4: US4 - findings of the review (P3)

- [X] T021 [P] [US4] [STRONG] Stricter `_hpe_is_own_url` in `hr_portal_eg/controllers/portal.py` (contracts/methods.md §5). Add these links to the lists
  of `TestDashboardItems.test_external_url_dropped` and `TestDashboardCards.test_card_with_bad_url_dropped`: `/my/ess/..`, `/my/ess/..?x=1`,
  `/my/ess/..#x`, `/my/ess/%2e%2e/web`, `/my/ess/%2E%2E`, `/my/ess/.%2e`, `/my/ess\\..`, `/my/ess/a\tb`, `/my/ess/x\n`. New
  `TestDashboardCards.test_good_links_kept`: `/my/ess`, `/my/ess/time-off/7`, `/my/ess/x?next=..`, `/my/ess/a..b`.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestDashboardItems,/hr_portal_eg:TestDashboardCards`
  Covers: FR-019, US4 scenario 1.
  Evidence: the `Test:` command -> 0 failed of 14 tests, clean log; before the rule both `*_dropped` tests failed with nine links that were kept.
  One more link than the task names, `/my/ess/x\..\web`, because `/my/ess\..` was already refused by the prefix. Guards broken one by one, both
  `*_dropped` tests red each time: `_LOCAL_PATH_RE.fullmatch`, the `%2e` test, and the search for a part `..` (put back to `"/../" not in url`).
  `make test ADDON=hr_portal_eg` in three parallel parts -> 0 failed of 516 tests (159 + 180 + 177), clean logs; `make lint` clean, 2026-12-26.
- [X] T022 [US4] [STRONG] `_hpe_safe_hook` in `hr_portal_eg/controllers/portal.py` accepts only a list. Tests in `TestDashboardFailures`
  (`hr_portal_eg/tests/test_dashboard.py`): `test_result_that_is_not_a_list` (`None`, `5`, `"text"`, a dict, a tuple, a generator that would fail; for
  cards and tiles: 200, the rest of the page is there), `test_not_a_list_is_logged_without_content` (hook, type and id; not the content, not a name),
  `test_database_error_is_not_swallowed` (exists, stays green).
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestDashboardFailures`
  Covers: FR-020, US4 scenario 2.
  Evidence: the `Test:` command -> 0 failed of 7 tests, clean log; before the rule `test_result_that_is_not_a_list` failed for all six kinds and
  both hooks, and the log test failed: no `ERROR` line. That run was the guard `isinstance(result, list)` missing. Second guard broken once:
  without `except psycopg2.Error: raise`, `test_database_error_is_not_swallowed` failed for both hooks. `make test ADDON=hr_portal_eg` in three
  parallel parts -> 0 failed of 518 tests (175 + 158 + 185), clean logs; `make lint` clean, 2026-12-26.
- [X] T023 [P] [US4] `_hpe_attendance_status_card` in `hr_portal_eg_attendance/models/hr_employee.py`: empty second line without an allowed work location.
  Tests in `TestStatusCardAndTile`: `test_card_without_allowed_location`, `test_card_with_extra_location_only` ("Tap to check in"),
  `test_checked_in_does_not_read_allowed_locations`.
  Test: `make test ADDON=hr_portal_eg_attendance TEST_TAGS=/hr_portal_eg_attendance:TestStatusCardAndTile`
  Covers: FR-021, US4 scenario 3.
  Evidence: the `Test:` command, with all addons and `CHECK_ARGS=hr_portal_eg_attendance` -> 0 failed of 18 tests, clean log; before the change
  `test_card_without_allowed_location` failed ("Tap to check in"). The other two were green from the start, so each was seen red once: with only
  `work_location_id` read, `test_card_with_extra_location_only` failed; with the locations read before the state,
  `test_checked_in_does_not_read_allowed_locations` failed. `make test ADDON=hr_portal_eg_attendance` in two parallel parts -> 0 failed of 239
  tests (112 + 127), clean logs; `make lint` clean, 2026-12-26.
- [X] T024 [P] [US4] `specs/004-geofenced-attendance/quickstart.md` (section 1, step 1) and `specs/006-dashboard-release-1-0/quickstart.md` (section 2.4,
  step 1) name the backend menu "Employees > Employee Portal > Work Locations". "Settings > Employee Portal" is the settings app and stays.
  Test: `grep -n "Employee Portal" specs/004-geofenced-attendance/quickstart.md specs/006-dashboard-release-1-0/quickstart.md`
  Covers: FR-022.
  Evidence: the `Test:` command -> both steps name "Employees > Employee Portal > Work Locations" (`menu_hpe_root` has the parent
  `hr.menu_hr_root`); the other hits are the settings app and the mode of an attendance, and stay, 2026-12-26.

**Checkpoint**: G-L1-128, G-L1-129 and G-L1-130 can be resolved.

## Phase 5: close-out

- [X] T025 Run `make i18n` for `hr_portal_eg` and `hr_portal_eg_attendance` after the last text is final, and translate the new entries in
  `hr_portal_eg/i18n/ar.po` (contracts/methods.md §9, glossary first). No demo name may enter a catalog.
  Test: `make test TEST_TAGS=/hr_portal_eg:TestTranslations,/hr_portal_eg_attendance:TestTranslations,/hr_portal_eg_leave:TestTranslations`
  Covers: FR-023 (catalogs).
  Evidence: `make i18n` for the core and the attendance addon (`I18N_DB=hrp_i18n018a` and `b`) -> 123 and 78 entries, 0 without Arabic; only the
  two date headers changed, so the files of the earlier tasks were already complete and stay as they are. No demo name in a catalog. The `Test:`
  command -> 0 failed of 24 tests, clean log, 2026-12-26.
- [X] T026 In `TestReleaseDashboardQueries` (`hr_portal_eg_attendance/tests/test_release_dashboard.py`) add `test_query_count_does_not_grow_with_colleagues` (1
  and 25 colleagues in the department, page in Arabic). Measure the dashboard, profile, contract, department and attendance pages (warm request) and
  fill "Measured numbers".
  Test: `make test TEST_TAGS=hpe_release CHECK_ARGS=hr_portal_eg_attendance`
  Covers: SC-004.
  Evidence: the `Test:` command -> 0 failed of 9 tests, clean log. Five pages in Arabic, warm, 1 and 25 colleagues: dashboard 31 / 31, profile 17 /
  17, contract 20 / 20, department 20 / 20, attendance 21 / 21; dashboard in English with 1 and 25 records 32 / 32 (27 before this spec: 2 for the
  header, the rest for the allowed work locations of the card). The test was green from the start, so it was seen red twice: one query per
  colleague on the department page gave 22 / 46, on the attendance card 35 / 59. `make test ADDON=hr_portal_eg_attendance` in two parallel parts ->
  0 failed of 239 tests (133 + 106), clean logs; `make lint` clean, 2026-12-26.
- [X] T027 Documents: `CHANGELOG.md` under `[1.0.0]` (login, header and menu, Arabic names, the three rules, `make demo`; correct the lines on "Tap to check
  in" and on the links); `docs/security-model.md` §3.1 (the new field on both models); `docs/architecture.md` (login, header);
  `docs/design/design-guide.md` §4 (company logo **and** name, initials, menu; still no user name on phones); `docs/odoo19-reference.md` (research §1 to
  §3: login, `priority`, `name@ar`, `--load-language`); `docs/level-1-changes.md` (C-01, C-03 to C-13: done); `docs/gaps/L1-part2.md` and its index
  (G-L1-128 to G-L1-130 resolved, G-L1-131 to G-L1-139 checked again); `docs/README.md`, `docs/roadmap.md`, `README.md` (row 018); sudo inventory of
  `plan.md` against the code; every other file of this folder against the code.
  Test: `make lint`, and `grep -rn "Tap to check in\|Your logo" docs CHANGELOG.md README.md` shows no wrong sentence.
  Covers: FR-018, FR-023.
  Evidence: `make lint` -> clean. The `grep` of the `Test:` line -> no wrong sentence: the changelog and the architecture name the condition; the
  other hits are the glossary, the mockup, the column "Today" of the change list and the titles and history of G-L1-083 and G-L1-130.
  `TestReleaseFiles` -> 0 failed, clean log. The sudo inventory of `plan.md` equals `grep -rn "sudo("` in the two addons; `spec.md`, `contracts/`,
  `data-model.md`, `research.md` and `quickstart.md` read against the code: no difference. G-L1-131 to G-L1-139 read again: all still true. Not
  named in the task but wrong before: `hr_portal_eg/README.rst` (first page, Arabic names, menu path) and `hr_portal_eg_attendance/README.rst`
  (menu path), 2026-12-26.
- [X] T028 [STRONG] Security pass over the whole diff with `docs/implementation-guide.md` §4.2 and `docs/security-model.md` §7. Add to
  `TestSudoInventory` (core) the files `controllers/web.py`, `controllers/portal.py`, `models/hr_work_location.py`. Run every
  `hpe_security` test. Break each of these guards once, see a red test, and restore it: `is_user_internal` in `_hpe_landing`; `active` and `user_id` in
  `_hpe_user_is_employee`; `groups` of `hpe_name_ar`; `has_menu` in the cards of `/my`.
  Test: `make test TEST_TAGS=hpe_security`
  Covers: SC-005, FR-005, FR-011.
  Evidence: `make test TEST_TAGS=hpe_security` in four parallel parts -> 0 failed of 495 tests (core 74 + 188, attendance 37, leave 196), clean
  logs. The diff was read against implementation-guide §4.2 and security-model §7: no new `auth`, access row, record rule or form; the one new
  `**kw` goes to `super()` only. One defect found and fixed: `_hpe_is_own_url` kept `/my/ess/.. ` with a space at the end, which browsers remove;
  the link was added to both `*_dropped` tests, which failed before the rule `url == url.strip()`. Guards broken one by one: `is_user_internal` ->
  `TestLoginLanding.test_internal_user_lands_in_backend`; `active` -> `TestLoginLandingSecurity.test_archived_employee_like_customer`,
  `TestPortalEmployee.test_user_is_not_employee`; `user_id` -> 11 failures, also `test_request_values_do_not_choose` and two of `TestAccountGuard`;
  `groups` of `hpe_name_ar` -> `TestArabicNameAccess.test_internal_user_refused`; the cards of `/my` without `hpe_has_access` ->
  `TestMyHomeEntry.test_account_cards_for_customer`, `_without_access`, `_back_after_revoke`, and without the test of the internal user ->
  `_for_internal_user`; a `sudo()` in `controllers/web.py` -> both tests of `TestSudoInventory`. Tried by hand in a shell: an internal user cannot
  search `hpe_name_ar` through `res.users`, `hr.employee.public` or `hr.department`. `make coverage ADDON=hr_portal_eg` in three parts -> 0 failed
  of 518 tests; `make lint` clean, 2026-12-26.
- [X] T029 Final gate on the last code: all tests of the three addons, coverage of each addon, `make demo-test`, `make reinstall-check`, `make lint`; and the
  installation of `website` over our addons on a throw-away database: exit code 0, no `ERROR` line, and the login of an employee still opens `/my/ess`.
  Fill "Measured numbers".
  Test: `make coverage ADDON=<addon>` for each addon, and the commands above
  Covers: SC-005, SC-006.
  Evidence: on the code of the T028 commit: `make test` with the three addons together, in five parallel parts -> 0 failed of 1118 tests (246 + 184
  + 195 + 270 + 223), clean logs. `make coverage ADDON=<addon>`, the core addon in three parts and the leave addon in two, joined with `coverage
  combine` -> core 99 % (518 tests), attendance 100 % (239), leave 100 % (352), clean logs. `make demo-test` -> 0 failed of 30 tests, clean log.
  `make reinstall-check` -> OK, three clean logs. `make lint` -> clean. `website` installed over the three addons with demo data in a throw-away
  database -> exit code 0, no `WARNING` or `ERROR` line; then the login over HTTP from `/web/login` and from `/odoo`: Mona `/my/ess`, Omar
  `/my?hpe_notice=no_access`, Sara `/my`, Karim `/odoo`, 2026-12-26.
- [ ] T030 [MANUAL] The quickstart of this folder on a fresh `make demo`, in English and Arabic, at 360 px and from 1200 px, with and without a company
  logo; a person who speaks Arabic reads the texts of data-model §5 and contracts/methods.md §9.
  Test: `quickstart.md` §7
  Covers: SC-001, SC-002, SC-003, US2 scenario 7.
  Evidence: _(maintainer: date, result)_
- [x] T031 [STRONG] Final independent review in a fresh session that wrote none of the code (`docs/implementation-guide.md` §7: a native login route, a
  controller and `sudo()` change). It re-measures "Measured numbers" and tries the login by hand as four users. The session that implemented this spec
  does not tick it.
  Test: the report of the review; every finding is fixed or is a gap
  Covers: SC-005.
  Evidence: review in a fresh session on 8b6dd4a: no blocker, no major, 8 minor findings (one code, two missing tests, five texts). It
  measured the numbers again and tried the login as Mona, Omar, Sara and Karim. All 8 are fixed in the commit of this line. The reviewer
  wrote the fixes, so two other sessions read them, `web.py` included, and found nothing. On the fixed code, `make test` in four parallel
  parts with own databases -> 0 failed of 1122 tests (521 + 240 + 352 + 9 `hpe_release`), clean logs; `make lint` passed. 2026-12-26

## Phase 6: second round of 2026-12-26 (C-14, C-15, C-17 to C-23)

Decisions: research D12 to D17. The old tests that change are listed in research §2. Texts: run `make i18n ADDON=<addon>` in the task that adds them.

- [X] T032 [US2] [STRONG] `_hpe_account_header_values` (contracts/methods.md §2.2, data-model §3.1): `has_brand` for everyone who is logged in, the name of
  the own employee record also without access. `portal_hpe_header_brand`, `portal_hpe_header_avatar` and `portal_hpe_user_menu` use them. Tests in
  `hr_portal_eg/tests/test_header.py`: the classes of T005 and T006 changed to the new rule, `test_customer_and_public_user`,
  `test_name_without_access_in_arabic`, `test_name_of_the_session_company_only`, `test_brand_for_customer`, `test_customer_of_two_companies`.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestHeaderValues,/hr_portal_eg:TestHeaderBrand,/hr_portal_eg:TestHeaderMenu,/hr_portal_eg:TestSudoInventory`
  Covers: FR-006, FR-007, FR-025, SC-002.
  Evidence: the `Test:` command -> 0 failed of 31 tests, clean log; before the code 16 failures and 2 errors (no `has_brand`, Odoo's logo for
  customers, no name without access). The rest of the addon in a second parallel `make test` -> 0 failed of 494 tests; `make lint` passed. Guards
  broken once, in a copy of the addon: the company removed from the search of the name -> `test_name_of_the_session_company_only` and
  `test_company_of_the_session` failed; the user removed from it -> `test_customer_and_public_user`, `test_employee_without_access` and 6 more
  failed; the company of the user instead of the session -> `test_company_of_the_session` failed. 2026-12-26
- [X] T033 [US2] "Addresses" and "Connection & Security" in Odoo's menu for portal users without our menu; both cards of `/my` for internal users only;
  `hpe_own_menu` leaves the controller. Tests: `TestHeaderMenu.test_account_links_without_access`, `test_account_links_for_customer`,
  `test_entry_of_another_addon_stays`, `TestMyHomeEntry.test_account_cards_*`.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestHeaderMenu,/hr_portal_eg:TestMyHomeEntry,/hr_portal_eg:TestHeaderDesign`
  Covers: FR-009, FR-010, FR-024.
  Evidence: the `Test:` command, with `TestTranslations` and `TestLogicalProperties` -> 0 failed of 37 tests, clean log; before the code 14
  failures (no entry in the menu, both cards on `/my`). The rest of the addon in a second parallel `make test` -> 0 failed of 491 tests; `make
  lint` passed. `make i18n ADDON=hr_portal_eg` -> two new texts, both translated. With Odoo's menu taken from everyone, in a copy of the addon,
  `test_entry_of_another_addon_stays`, `test_account_links_*` and 4 more failed. `test_account_cards_back_after_revoke` is now
  `test_account_cards_gone_after_revoke`. 2026-12-26
- [X] T034 [US2] [STRONG] Tests only, unless one finds a defect: what a person without access reaches from the new menu. In `TestHeaderSecurity`:
  `test_edit_information_without_access`, `test_addresses_without_access` (page, own contact refused, own extra address allowed, a colleague's contact
  refused), `test_password_page_without_access`, `test_no_access_message_only_for_employees`, `test_header_adds_few_queries` for a customer too.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestHeaderSecurity,/hr_portal_eg:TestAccountGuard`
  Covers: FR-009, FR-011, SC-004, SC-005.
  Evidence: the `Test:` command -> green in the run below; the code of T032 and T033 has no defect. `/my/security` costs 14 queries for an
  employee with or without access and 13 for a customer, Odoo's own header 12. The whole addon in two parallel `make test` runs, with the code of
  T034 to T036 -> 0 failed of 535 tests (97 + 438), clean logs; `make lint` passed. Guards broken once, in a copy of the addon: the contact guard
  of `account_guard.py` -> `test_edit_information_without_access`, `test_addresses_without_access` and the older guard tests failed; the message
  for everybody -> `test_no_access_message_only_for_employees` failed for the customer. 2026-12-26
- [X] T035 [US6] The company in a line of its own (`o_hpe_welcome_company`) in `portal_hpe_dashboard`. Test:
  `TestPortalShell.test_company_in_its_own_line` in `hr_portal_eg/tests/test_portal_shell.py`.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestPortalShell,/hr_portal_eg:TestLogicalProperties`
  Covers: FR-026.
  Evidence: the `Test:` command -> green in the run below; before the code 4 failures (the company in the line of job and department). The whole
  addon in two parallel `make test` runs, with the code of T034 to T036 -> 0 failed of 535 tests (97 + 438), clean logs; `make lint` passed.
  2026-12-26
- [X] T036 [US6] `day_position` in `hr_portal_eg/tools/profile.py`, used by `_hpe_schedule_rows`. Tests: `TestProfileHelpers.test_day_position`,
  `TestContractValues.test_first_day_of_the_week` (Sunday to Thursday in English and Arabic, a week that starts on Monday, a Saturday row).
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfileHelpers,/hr_portal_eg:TestContractValues,/hr_portal_eg:TestSecondSchedule`
  Covers: FR-027.
  Evidence: the `Test:` command -> green in the run below; before the code 2 failures and 3 errors (Monday first, `day_position` missing). The
  whole addon in two parallel `make test` runs, with the code of T034 to T036 -> 0 failed of 535 tests (97 + 438), clean logs; `make lint` passed.
  2026-12-26
- [X] T037 [US5] `amount_form` in the new file `hr_portal_eg_leave/tools/duration.py`; `_hpe_amount_text` and `_hpe_leave_duration_text` in
  `hr_portal_eg_leave/models/hr_employee.py`, used by the list, the detail page, the preview, the balances and the card. New file
  `hr_portal_eg_leave/tests/test_durations.py`, class `TestDurations`: `test_amount_form`, `test_english_texts`, `test_arabic_texts`,
  `test_language_of_the_page_not_of_the_request`, `test_list_detail_and_preview_agree`.
  Test: `make test ADDON=hr_portal_eg_leave TEST_TAGS=/hr_portal_eg_leave:TestDurations`
  Covers: FR-028.
  Evidence: 2026-12-26. Red first: 26 failures. Then the whole leave addon on clones of an installed test database, in four parallel runs: 367
  tests, 0 errors, 3 failed, all three only because the Arabic of T038 was not written yet; after it `TestDurations`, `TestTranslations`,
  `TestAuthorization` and `TestOverlapMessage` ran again: 0 failed of 48. `make i18n`: 116 entries, none without Arabic. Old tests that held the
  old texts ("2.50 hours", "2.0 hours", "3.0 hours") were changed: listed in research.md §2. `make test` of everything: T043.
- [X] T038 [US5] [STRONG] `_hpe_leave_conflicts`, `_hpe_leave_conflict_text`, `_hpe_leave_check_overlap` (contracts/methods.md §10). New file
  `hr_portal_eg_leave/tests/test_overlap_message.py`, class `TestOverlapMessage` (`hpe_security`): `test_authorization_named`, `test_time_off_named`,
  `test_status_named`, `test_first_of_several`, `test_colleague_never_named`, `test_not_counted_by_odoo`, `test_unknown_reason_keeps_general_text`,
  `test_arabic_message`, `test_page_and_preview`.
  Test: `make test ADDON=hr_portal_eg_leave TEST_TAGS=/hr_portal_eg_leave:TestOverlapMessage`
  Covers: FR-029, SC-005.
  Evidence: 2026-12-26. Red first: 9 failures and 1 error of the fixture. Then 0 failed of 48 with `TestDurations`, `TestTranslations` and
  `TestAuthorization` (quick run on a clone); the other tests of the leave addon passed in the run of T037. `[STRONG]`, the guard broken three
  times in a copy: without the employee in the search `test_colleague_never_named` fails (it shows the type of the colleague), without the states
  `test_not_counted_by_odoo` fails, without Odoo's own warning as the gate both fail. No new `sudo()`. `make i18n`: 120 entries, none without
  Arabic. The refusal tests that held the general text now hold the exact one (research.md §2).
- [X] T039 [US7] The wave logo: `scripts/make_addon_images.py` writes `hr_portal_eg/static/img/hpe_demo_logo.png`; both demo companies use it. Test:
  `TestDemoData.test_companies_have_the_demo_logo`; `TestHeaderBrand.test_company_without_logo` keeps the initials tested.
  Test: `make demo-test`
  Covers: FR-031, FR-007.
  Evidence: 2026-12-26. Red first in one run for T039 to T041 (`make demo-test` with own `TEST_DB`: 5 failed, 5 errors of 29): no picture. Then
  `make demo-test TEST_DB=hrp_demo018a`: 0 failed of 35, clean log. The picture (512 px) was looked at: two white waves on the purple round square
  of the mockup. `TestHeaderBrand.test_company_without_logo` was not changed (T032).
  The commit of this task holds the script and the picture; the two demo records that use it and its test went into the commit of T040 by mistake.
- [X] T040 [US7] "Minya Branch" in `hr_portal_eg/data/hpe_demo_companies.xml`, its geofence and the extra location of Mostafa in
  `hr_portal_eg_attendance/demo/hr_portal_eg_attendance_demo.xml`. Tests: `TestAttendanceDemo.test_geofences`, `test_allowed_locations`.
  Test: `make demo-test`
  Covers: FR-032, FR-017.
  Evidence: 2026-12-26. Red first in one run for T039 to T041 (`make demo-test` with own `TEST_DB`: 5 failed, 5 errors of 29): no Minya Branch.
  Then `make demo-test TEST_DB=hrp_demo018a`: 0 failed of 35, clean log. Mostafa is allowed Cairo HQ and Minya Branch, Mona, Youssef and Ahmed
  only their own location. `docs/dev-environment.md` §6, `docs/project-brief.md` §13 and the quickstart of spec 004 name the location.
- [X] T041 [US7] The eight types, the switch and the allocations in `hr_portal_eg_leave/demo/hr_portal_eg_leave_demo.xml` (data-model §5, research D16); the glossary
  and the README of the leave addon; the quickstarts of specs 005 and 006. Tests in `TestTimeOffDemo`: `test_only_the_short_list_is_offered`,
  `test_types_in_arabic`, `test_native_types_are_kept`, `test_demo_allocations_and_requests`.
  Test: `make demo-test`
  Covers: FR-030.
  Evidence: 2026-12-26. Red first in one run for T039 to T041 (`make demo-test` with own `TEST_DB`: 5 failed, 5 errors of 29): the types did not
  exist, the cards showed 17 and 21 days. Then `make demo-test TEST_DB=hrp_demo018a`: 0 failed of 35, clean log. Each of the four employees with
  access is offered exactly the seven types of the list, plus the authorization; Mona has 10 days left, the other three 14. The native types stay
  active and unchanged, only their portal switch is off. The other 367 tests of the leave addon: 0 failed after "الاعتيادية" became "السنوية" in
  its catalog. Corrected: glossary, README of the addon, quickstarts of specs 005 and 006, FR-021 of spec 005, data-model §4 of spec 006.
- [X] T042 Documents: `CHANGELOG.md`, `docs/level-1-changes.md`, `docs/security-model.md`, gaps (G-L1-110, G-L1-113, G-L1-136, G-L1-137 and new ones), quickstarts of
  specs 002 to 006, and a `grep` for every changed number and name.
  Test: the `grep` commands of "Numbers register"
  Covers: FR-018, FR-023.
  Evidence: 2026-12-26. Changed: `CHANGELOG.md` (header, menu, week, durations, refusal text, demo), `docs/level-1-changes.md` (C-14, C-15, C-17
  to C-23 done; C-16 open, C-02 later), `docs/security-model.md`, `docs/architecture.md` §3, `docs/translation-glossary.md`, contracts of spec
  005, quickstart of spec 002 (those of 004, 005 and 006 in T040 and T041). Gaps: G-L1-110 resolved; G-L1-107, G-L1-113, G-L1-136 and G-L1-137
  updated; new G-L1-140 (no shared balance) and G-L1-141 (types that appear later). The greps of the register for 19 and 8, 14 and 7 (and 10, 17,
  21 days), Minya and "three items": no old number left outside the history of finished tasks and the example stories of specs 005 and 006.
- [X] T043 Final gate of the second round: `make test` with the three addons, coverage of each addon, `make demo-test`, `make lint`, the sudo inventories, and `website`
  installed over the addons. Fill "Measured numbers".
  Test: `make coverage ADDON=<addon>` for each addon, and the commands above
  Covers: SC-005, SC-006.
  Evidence: 2026-12-26, on the code of the T041 commit (T042 changed documents only). `make coverage ADDON=<addon>`, each on its own fresh
  database: core 0 failed of 535 tests, 99 %; attendance 0 of 240, 100 %; leave 0 of 367, 100 %; clean logs. The three addons together: one fresh
  installation (clean log), then all test classes in four parallel runs on clones of it, instead of one long `make test`: 0 failed of 1151 (311 +
  287 + 289 + 264), no other warning or error. `hpe_security`: 0 failed of 513; `hpe_release`: 0 of 9. `make demo-test`: 0 of 35 (T041).
  `scripts/check_reinstall.sh hrp_reinstall018`: OK, three clean logs. `make lint`: clean. The three `TestSudoInventory` pass; the round adds no
  `sudo()` call, one moved inside `_hpe_account_header_values`. `website` installed over the demo database: exit code 0, no `WARNING` or `ERROR`;
  then the login from `/web/login` and `/odoo`: Mona `/my/ess`, Omar `/my?hpe_notice=no_access`, Sara `/my`, Karim `/odoo`; "Your logo" on none of
  their `/my`, the two cards only for Karim. The logo of `website` replaces ours there (G-L1-131). Not looked at in a browser: T030.
- [X] T044 [STRONG] Independent review of T032 to T043, T045 to T049 and T050 to T068 (fourth and fifth round) in a fresh session (`docs/implementation-guide.md` §7: templates of the native menu, a controller and
  `sudo()` changed). The session that implemented them does not tick it.
  Test: the report of the review; every finding is fixed or is a gap
  Covers: SC-005.
  Evidence: 2026-12-27, fresh session, `git diff dcc1204..ca51122`: report in `review.md`. No blocker, 2 Major (F-01, F-02), 9 Minor; decision "merge after these fixes".
  All tests of the three addons on fresh databases: 0 failed of 1314, clean logs. The review is done; the findings are still open and are fixed or become gaps in
  another session.
  They were closed on 2026-12-27 (T069 to T071).

## Phase 7: third round of 2026-12-26 (C-16)

- [X] T045 [US8] The sheet: `_hpe_contract_sheet_values`, `portal_hpe_contract_sheet`, `portal_hpe_contract` and the styles. New file
  `hr_portal_eg/tests/test_contract_sheet.py`, class `TestContractSheet`: `test_parts_in_order`, `test_wage_part_only_when_shown`, `test_week_is_a_table`,
  `test_logo_or_initials`, `test_empty_state_has_no_button`, `test_arabic_page`.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestContractSheet`
  Covers: FR-033.
  Evidence: 2026-12-26, `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestContractSheet`: 0 failed of 7. Red before the code (all three
  classes: 18 failed, 10 errors of 27). Old tests of the three cards changed as listed in `research.md` §2. Seen in headless pictures of the
  Arabic page at desktop width and in a 360 px frame. One commit with T046: both share the template, the catalog and the test file, and the button
  needs the route.
- [X] T046 [US8] [STRONG] The PDF: `_hpe_contract_logo`, `_hpe_contract_document`, `_hpe_contract_pdf`, `report_hpe_contract`, the route and the notice. Class
  `TestContractPdf`: `test_same_values_as_the_page`, `test_wage_follows_the_setting`, `test_languages`, `test_headers_and_file_name`,
  `test_real_pdf`, `test_failure_shows_message`, `test_without_version`, `test_logo_formats`.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestContractPdf`
  Covers: FR-034, FR-036.
  Evidence: 2026-12-26, `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestContractPdf`: 0 failed of 9 (`test_document_loads_nothing` was
  added). Red before the code. The real PDF was downloaded from an own demo database in Arabic and English and looked at: one page,
  `application/pdf`, 24 and 41 kB, about 1.2 s each. The guard was broken once in a copy (the text of the error in the log instead of its kind):
  `test_nothing_in_logs` failed.
- [X] T047 [US8] [STRONG] Who gets what. Class `TestContractPdfSecurity` (`hpe_security`): `test_other_people`, `test_values_of_the_request_ignored`,
  `test_second_company`, `test_model_refuses_other_employees`, `test_generic_report_routes`, `test_no_report_record`, `test_hostile_values_escaped`,
  `test_nothing_in_logs`, `test_private_methods_not_callable`. Break the owner check once.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestContractPdfSecurity`
  Covers: FR-035, FR-036, SC-005.
  Evidence: 2026-12-26, `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestContractPdfSecurity`: 0 failed of 11
  (`test_failure_is_our_own_error` and `test_old_and_future_versions_absent` were added). Guards broken in copies: without the owner check in the
  model 11 failures (`test_model_refuses_other_employees`); with an employee id taken from the address `test_values_of_the_request_ignored`
  failed, because the model refused the other employee (403).
- [X] T048 [US8] Documents: `CHANGELOG.md`, `docs/level-1-changes.md`, security model, glossary, README of the core addon, contracts and quickstart of spec 003, gaps;
  `make i18n`.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestTranslations`
  Covers: FR-018, FR-023.
  Evidence: 2026-12-26, `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestTranslations`: 0 failed of 8. `make i18n`: 137 entries, none
  without Arabic; the catalog is in the commit of T046. Changed: `CHANGELOG.md`, `docs/level-1-changes.md` (C-16 done), `docs/security-model.md`
  (T5, T15, `hr.version`), `docs/translation-glossary.md`, `docs/design/design-guide.md`, README of the core addon, contracts and quickstart of
  spec 003. New gaps: G-L1-142 (no limit on downloads) and G-L1-143 (SVG and WebP logos).
- [X] T049 Final gate of the third round: the checks of T043 again. Fill "Measured numbers".
  Test: `make coverage ADDON=<addon>` for each addon, and the commands of T043
  Covers: SC-005, SC-006.
  Evidence: 2026-12-26. `make coverage ADDON=<addon>`, each on its own fresh database: core 0 failed of 562 tests, 99 %; attendance 0 of 240, 100
  %; leave 0 of 367, 100 %; clean logs. The three addons together, installed once with a clean log, then all test classes in four parallel runs on
  clones: 0 failed of 1178 (296 + 273 + 300 + 309). `hpe_security`: 0 of 524; `hpe_release`: 0 of 9. `make demo-test`: first 1 failed of 35,
  `TestArabicPersonaPages.test_no_english_left`, because the approved label "تحميل PDF" holds a Latin word; "PDF" is now one of its allowed words,
  then 0 failed of 35, clean log. `scripts/check_reinstall.sh hrp_reinstall018`: in the first run all three logs were clean but the last `dropdb`
  was refused by PostgreSQL ("permission denied to terminate process"); the second run: OK. `make lint`: clean. The sudo inventory has three new
  entries, all in `hr_employee_profile.py`. The style commit after T048 came while the coverage ran: `TestProfileDesign`, `TestLogicalProperties`,
  `TestContractSheet`, `TestHeaderDesign` and `TestSudoInventory` ran again on it, 0 failed of 26. `website` installed over the demo database:
  clean log; Mona gets the page and the PDF, Omar, Sara and Karim `/my?hpe_notice=no_access`, a visitor the login page. Not checked by hand in a
  live browser: T030.

## Phase 8: fourth round of 2026-12-26 (attendance rules, C-24 to C-28)

Read first: research D21 to D27 and contracts/methods.md §12. Tests of this phase set the clock with `freeze_time` (as `test_page_values.py`) and never use demo data. Shared
fixture `HpeShiftCommon(HpeAttendanceCommon)` in `tests/common.py`: schedule Sunday to Thursday 08:00-12:00, 12:00-16:00, Africa/Cairo; helper `_hpe_at(local_text)`, which gives
UTC; `self._hpe_check` with a position of the frozen moment. Reference day: Wednesday 16 December 2026.

- [X] T050 [US9] The two settings: fields and constraint in `hr_portal_eg_attendance/models/res_company.py`, related fields, view (data-model §6, contracts §12.6). New file
  `tests/test_attendance_settings.py`, class `TestAttendanceSettings`: `test_defaults`, `test_minutes_range` (-1 and 721 refused, 0 and 720 accepted),
  `test_settings_write_own_company_only`, `test_view_shows_both`.
  Test: `make test ADDON=hr_portal_eg_attendance TEST_TAGS=/hr_portal_eg_attendance:TestAttendanceSettings`
  Covers: FR-038, FR-039.
  Evidence: 2026-12-26. Red first: 1 failed, 3 errors of 4 (the fields did not exist). `make test ADDON=hr_portal_eg_attendance
  TEST_TAGS=/hr_portal_eg_attendance:TestAttendanceSettings`: 0 failed of 4, clean log.
- [X] T051 [US9] [STRONG] Shifts without time off: `tools/shifts.py` (`group_shifts`, `work_days`), `_hpe_valid_second_calendar` in the core with `_hpe_schedule_rows` on it, and
  `_hpe_attendance_shifts` in the new `models/hr_employee_shifts.py`. New file `tests/test_shifts.py`, class `TestShifts(HpeShiftCommon)`: `test_window_of_a_normal_day`,
  `test_gap_inside_a_schedule_stays_open`, `test_second_schedule_counts`, `test_second_schedule_apart`, `test_second_schedule_of_a_free_day_ignored`,
  `test_second_schedule_not_valid`, `test_two_week_schedule`, `test_night_shift_is_one`, `test_round_the_clock_schedule`, `test_start_at_midnight_opens_the_day_before`,
  `test_daylight_saving_start_and_end` (Cairo 2027), `test_timezone_of_the_schedule` (Riyadh, and a schedule and an employee with different timezones),
  `test_version_of_today`, `test_flexible_and_none`, `test_work_days`.
  Test: `make test ADDON=hr_portal_eg_attendance TEST_TAGS=/hr_portal_eg_attendance:TestShifts`; then `/hr_portal_eg:TestSecondSchedule,/hr_portal_eg:TestContractValues`
  Covers: FR-037, FR-039, FR-043, FR-044.
  Evidence: 2026-12-26. Red first: 21 errors in 16 tests (no `_hpe_attendance_shifts`). `make test ADDON=hr_portal_eg_attendance
  TEST_TAGS=/hr_portal_eg_attendance:TestShifts`: 0 failed of 16, clean log (one test more than planned, `test_group_shifts`). `make test
  ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestSecondSchedule,/hr_portal_eg:TestContractValues,/hr_portal_eg:TestContractSheet`: 0 failed of 37. D22
  made exact: "together" are the two pieces that touch, and a second record in the same shift stays on the day of the shift.
- [X] T052 [US9] [STRONG] Time off and holidays: `cut`, `extend_absences`, the reasons. Class `TestShiftAbsences(HpeShiftCommon)` in the same file: `test_full_day`,
  `test_full_day_with_second_schedule`, `test_morning_off`, `test_afternoon_off_with_second_schedule`, `test_authorization_inside_the_day_changes_nothing`,
  `test_authorization_at_the_start`, `test_public_holiday`, `test_holiday_until_23_59_59`, `test_holiday_of_another_schedule_or_company_ignored`,
  `test_time_off_of_a_colleague_ignored`, `test_training_is_work`, `test_flexible_full_day_and_two_hours`. With real requests of `hr_holidays`: class `TestTimeOffAndCheckIn` in
  `tests/test_release_dashboard.py` (skipped without the leave addon): approved, pending, cancelled, half a day, authorization, flexible employee.
  Test: `make test TEST_TAGS=/hr_portal_eg_attendance:TestShiftAbsences,/hr_portal_eg_attendance:TestTimeOffAndCheckIn`
  Covers: FR-041, FR-042, FR-043.
  Evidence: 2026-12-26. Red with the absences ignored (`absences = []`): 19 failed, 3 errors in the 18 tests; restored. `make test
  CHECK_ARGS=hr_portal_eg_attendance TEST_TAGS=/hr_portal_eg_attendance:TestShiftAbsences,/hr_portal_eg_attendance:TestTimeOffAndCheckIn`: 0 failed of
  18, clean log, with real requests of `hr_holidays` (approved, pending, refused, cancelled, half a day, authorization, flexible). `make test
  ADDON=hr_portal_eg_attendance TEST_TAGS=/hr_portal_eg_attendance:TestShiftAbsences,/hr_portal_eg_attendance:TestShifts`: 0 failed of 29. One test
  more than planned: `test_cut_and_extend`.
- [X] T053 [US9] [STRONG] The check: `_hpe_attendance_status` (without `left_open` and `missed`) and step 5 of `_hpe_attendance_check`; the fixture of the old tests (research §2). New file
  `tests/test_check_window.py`, class `TestCheckWindow(HpeShiftCommon)`: `test_edges_to_the_second` (06:59:59, 07:00:00, 16:00:00, 16:00:01), `test_minutes_of_the_setting` (0, 60, 90),
  `test_late_check_in`, `test_reasons_and_messages`, `test_second_check_in_refused`, `test_check_in_of_hr_counts`, `test_several_a_day`, `test_several_keeps_the_window`,
  `test_day_in_the_timezone_of_the_employee`, `test_late_for_the_night_shift_then_next_evening`, `test_check_out_after_work`, `test_ten_requests_one_attendance`,
  `test_refusal_writes_nothing`. Break the once-a-day check and the window once.
  Test: `make test ADDON=hr_portal_eg_attendance TEST_TAGS=/hr_portal_eg_attendance:TestCheckWindow`, then the whole addon
  Covers: FR-037 to FR-039, FR-041 to FR-045, SC-007.
  Evidence: 2026-12-26. Red with a guard broken, each restored: the once-a-day rule off: 6 failed of 15; the window off: 26 failures in the 15 tests.
  `make test ADDON=hr_portal_eg_attendance TEST_TAGS=/hr_portal_eg_attendance:TestCheckWindow`: 0 failed of 15, clean log (two more than planned:
  `test_absence_record_of_odoo_does_not_count`, `test_between_two_windows`). The whole addon in six parallel parts on clones of one installed
  database: 302 tests, 1 failed, `TestTranslations.test_template_is_current`: the new texts enter the catalogs in T061. Only
  `test_check_in_after_check_out_creates_second_attendance` and the inventory of `TestSudoInventory` had to change.
- [X] T054 [US11] [STRONG] The forgotten check-out (D24): `left_open`, `missed`, `_hpe_attendance_end_left_open`, step 8. New file `tests/test_left_open.py`, class
  `TestLeftOpen(HpeShiftCommon)`: `test_new_day_can_start`, `test_old_day_has_no_hours_and_a_mark`, `test_note_for_hr` (language of the company, no coordinates),
  `test_hr_enters_the_time` (mode back to manual, message gone), `test_not_touched_before_an_accepted_check_in` (page, refused position, day off), `test_check_out_refused`,
  `test_overtime_after_midnight`, `test_border_next_check_in`, `test_border_16_hours`, `test_night_shift_is_not_forgotten`, `test_later_record_of_hr`,
  `test_automatic_check_out_of_odoo_first`, `test_failure_undoes_both`, `test_never_two_open`, `test_message_shows_three_days`. Break the savepoint once.
  Test: `make test ADDON=hr_portal_eg_attendance TEST_TAGS=/hr_portal_eg_attendance:TestLeftOpen`
  Covers: FR-045, FR-046, SC-007.
  Evidence: 2026-12-26. Red first: 11 failed, 9 errors in the 19 tests. Red with a guard broken, each restored: the old attendance ended before the
  savepoint: `test_failure_undoes_both`; the mode in the same `write` as the check-out: 4 failed. `make test ADDON=hr_portal_eg_attendance
  TEST_TAGS=/hr_portal_eg_attendance:TestLeftOpen`: 0 failed of 19, clean log (four more than planned: the same day has no limit, a flexible schedule,
  a start at midnight, Odoo's absence records). Whole addon in six parallel parts: 321 tests, red were only the catalogs (T061) and the place of two
  `# sudo:` comments, corrected and green after. The facts of D24 are right: Odoo accepts the second, sets the mode back to `manual`, and its own
  automatic check-out comes first without a mark.
- [X] T055 [US9] The page and the question (D26): `can_check_in`, `refusal`, `missed`, `confirm_check_out`; template, script, styles. `TestPageValues`, `TestAttendanceTemplate`:
  `test_reason_instead_of_the_button`, `test_missed_day_is_shown`, `test_dialog_only_with_one_a_day`, `test_dialog_markup` (`<dialog>`, `aria-labelledby`, focus on Cancel, 44 px).
  `TestPunchScript`: `test_confirmed_check_out`, `test_cancel_and_escape_send_nothing`, `test_no_question_without_dialog`, `test_no_question_for_check_in`.
  Test: `make test ADDON=hr_portal_eg_attendance TEST_TAGS=/hr_portal_eg_attendance:TestPageValues,/hr_portal_eg_attendance:TestAttendanceTemplate,/hr_portal_eg_attendance:TestPunchScript`
  Covers: FR-040, FR-046, FR-049.
  Evidence: 2026-12-27. Red first: 9 failed, 10 errors of 48. `TestPageValues`, the new `TestPageStates(HpeShiftCommon)` in the same file,
  `TestAttendanceTemplate`, `TestAttendanceAssets` and `TestPunchScript` on a clone of an installed database, updated: 0 failed of 45, clean log;
  `TestLeftOpen` 0 failed of 19. Six tests more than planned, for the values. The button is disabled while the script waits, so after "Cancel" the
  script gives the focus back. `test_query_count_independent_of_rows` got one older row: the status reads the last days first, so the page needs one
  more read as soon as an older row exists, and then no more. Not looked at in a browser: T030.
- [X] T056 [US10] The month (D27): `month` in the controller and in `_hpe_attendance_page_values`, weeks, total, buttons. `TestPageValues`: `test_weeks_of_the_month`,
  `test_first_day_of_a_month`, `test_month_of_six_weeks`, `test_previous_month_in_january`, `test_weeks_add_up_to_the_month`, `test_week_start_of_the_language`,
  `test_missed_day_has_no_hours`, `test_other_values_of_month` (list, date, "next", 5000 characters, HTML).
  Test: `make test ADDON=hr_portal_eg_attendance TEST_TAGS=/hr_portal_eg_attendance:TestPageValues`
  Covers: FR-048.
  Evidence: 2026-12-27. Red with the new tests on the old four weeks: 3 failed, 9 errors of 27. `TestPageValues` and `TestPageStates`: 0 failed of 27;
  `TestAttendanceTemplate`, `TestAttendanceAssets` and `TestAttendanceController`: 0 failed of 34; clean logs. Added to the plan: `has_history`, so
  that the first of a month does not say "no attendance yet" to somebody with older rows; `test_previous_month`, `test_value_of_month_is_not_shown`;
  `test_rows_and_four_week_tabs` is now `test_rows_and_week_tabs`. `test_missed_day_has_no_hours` stands in `TestPageStates`.
- [X] T057 [US9] The card in every state (contracts §12.5). `TestStatusCardAndTile`: `test_card_in_every_state` (one subtest per row), `test_card_and_server_agree`.
  Test: `make test ADDON=hr_portal_eg_attendance TEST_TAGS=/hr_portal_eg_attendance:TestStatusCardAndTile`
  Covers: FR-049.
  Evidence: 2026-12-27. Red on the old card: 30 failed (subtests) of 22 tests. `TestStatusCardAndTile` and the new `TestCardStates(HpeShiftCommon)` in
  the same file, which holds `test_card_in_every_state`, `test_card_with_a_forgotten_day` and `test_card_and_server_agree` (30 moments of five days:
  card, page and server say the same): 0 failed of 22; `TestSudoInventory` 0 failed, one method less in the inventory, because the card has no
  `sudo()` of its own any more; `TestLeftOpen`, `TestCheckWindow`: 0 failed of 34; clean logs.
- [X] T058 [US11] Backend: filter, warning on the form (contracts §12.6), help of "Second Schedule". Class `TestLeftOpenBackend` in `tests/test_left_open.py`:
  `test_filter_finds_old_open_and_marked`, `test_filter_leaves_absence_records_out`, `test_form_warning`.
  Test: `make test ADDON=hr_portal_eg_attendance TEST_TAGS=/hr_portal_eg_attendance:TestLeftOpenBackend`
  Covers: FR-047.
  Evidence: 2026-12-27. Red first: 3 errors of 3 (no filter, no warning). `TestLeftOpenBackend`, `TestLeftOpen` and `/hr_portal_eg:TestSecondSchedule`
  on a clone with both addons updated: 0 failed of 32, clean log. The help of "Second Schedule" names check-in; time off and overtime keep the main
  schedule.
- [X] T059 [US9] [STRONG] Security. New file `tests/test_attendance_rules_security.py`, class `TestAttendanceRulesSecurity` (`hpe_security`): `test_data_of_a_colleague_has_no_effect`
  (attendance, time off, schedule), `test_settings_of_another_company_have_no_effect`, `test_values_of_the_request_ignored` (`employee_id`, `company_id`, `date`, `several`, `now`),
  `test_customer_visitor_and_revoked`, `test_private_methods_not_callable`, `test_settings_not_readable_or_writable_by_rpc`, `test_opening_the_page_writes_nothing`,
  `test_nothing_personal_in_logs`; `TestSudoInventory`; the query bound of the dashboard. Break three guards. Then the real race: a server of its own on a
  free port with a throw-away database, two check-ins at once, 20 times, by a script in the scratch folder: always one attendance (G-L1-046).
  Test: `make test ADDON=hr_portal_eg_attendance TEST_TAGS=hpe_security`
  Covers: FR-050, SC-004, SC-005, SC-007.
  Evidence: 2026-12-27. `TestAttendanceRulesOwner` (frozen clock) and `TestAttendanceRulesSecurity` (HTTP): 0 failed of 8; `hpe_security` of the addon
  with `TestAttendanceSettings`: 0 failed of 49, clean logs; `TestSudoInventory` green. Found by the new test: every portal user could read the two
  settings of the own company by RPC (8 red subtests); both fields now need `base.group_user`. Red with a guard broken on a copy: absences of every
  resource: `test_data_of_a_colleague_has_no_effect`; attendances of every employee: the same; the company of the session:
  `test_settings_of_another_company_have_no_effect`; the forgotten attendance ended by opening the page: `test_opening_the_page_writes_nothing`. Real
  race, own server on port 8046 and a database made for it, two check-ins at once, 20 times: 0 rounds without exactly one attendance; every time one
  `checked_in` and one `already_checked_in`, after Odoo repeated the request. The query bound is measured in T062.
- [X] T060 [US9] Demo data: `hpe_calendar_any_time` (data-model §6) and the demo tests with a frozen working hour. `TestAttendanceDemo.test_any_time_schedule` (a check-in on a Friday at 23:00 for
  Mostafa after HR sets it).
  Test: `make demo-test TEST_DB=<own database>`
  Covers: the quickstart §7.
  Evidence: 2026-12-27. Red first: `test_any_time_schedule` (no such record). `TestAttendanceDemo` and `TestPersonaDashboards` on a clone of a
  database with demo data, updated: 0 failed of 8, clean log. The cards of the personas are read at 10:00 of the next working day, so the test passes
  on Fridays and at night. `make demo-test` itself runs in the final gate (T062).
- [X] T061 [US9] Documents: `make i18n` with the Arabic of contracts §12, `CHANGELOG.md` under `[1.0.0]`, `docs/level-1-changes.md` (done), `docs/security-model.md`, `docs/architecture.md` if
  it lists the methods, `docs/translation-glossary.md`, `docs/design/design-guide.md` (row 004), README of the addon and `static/description/index.html`, G-L1-046, G-L1-114. Attendance is spec
  **004**: spec, contracts, data model, quickstart and numbers register there; spec 003 FR-024, D17 and data model: the second schedule is no longer information only.
  Test: `make test TEST_TAGS=/hr_portal_eg:TestTranslations,/hr_portal_eg_attendance:TestTranslations`
  Covers: FR-018, FR-023.
  Evidence: 2026-12-27, for the fourth and the fifth round. `make i18n I18N_DB=<own database>`: 137, 102 and 128 entries, 0 without Arabic; compared with the catalogs before: no text lost its
  Arabic, five old texts of the four weeks are gone. By hand: 29 texts of the attendance, and the help of "Second Schedule", where the export had kept the Arabic of the old sentence.
  `TestTranslations` of the three addons on a clone of an installed database: 0 failed of 24, clean log. `make lint`: clean. Documents: those named above, the README of the core
  addon, `docs/gaps/L1.md` and `L1-part2.md` (G-L1-046, G-L1-114: check-in counts the second schedule), specs 003, 004 and 005. The quickstart of spec 004 now says how to repeat its steps
  on one day.
- [X] T062 Final gate of the fourth and the fifth round: the checks of T049 again. Fill "Measured numbers"; drop every test database of this round.
  Test: `make coverage ADDON=<addon>` for each addon, and the commands of T043
  Covers: SC-004, SC-005, SC-006.
  Evidence: 2026-12-27, on the commit of T061. Each addon installed alone with a clean log, its tests in five parts on clones under `coverage run`, the parts combined (in place of `make coverage
  ADDON=<addon>`, which does the same in one process): core 0 failed of 567, 99 %; attendance 0 of 341, 100 %; leave 0 of 392, 100 %; clean logs. The three addons together, installed once with a
  clean log, all test classes in nine parts on clones: 0 failed of 1314. `hpe_security`: 0 of 551 (282 + 45 + 224); `hpe_release`: 0 of 14. `make demo-test`: 0 failed of 37, clean log.
  `scripts/check_reinstall.sh hrp_reinstall018c`: OK, three clean logs. `make lint`: clean. `website` installed over a fresh demo database: clean log; Mona gets her pages and the PDF, Omar, Sara
  and Karim `/my?hpe_notice=no_access`, a visitor the login page; "Edit information" is on `/my` of Karim only.
  Any hour and weekday: the runs above were on a Sunday between 01:55 and 02:22 in Cairo. Again with the clock of the whole server moved (`freeze_time` with `tick`, before Odoo starts): from Thursday
  2026-12-31 23:55 over midnight, the three addons, 0 failed of 1314; Wednesday 2026-12-30 10:00 and Friday 2027-01-01 15:00, attendance and leave, 0 failed of 747 each; clean logs.
  The attendance addon on the older commit `1d9c6e7`: 3 failed of 273, `TestSudoInventory.test_sudo_calls_are_documented`, `test_sudo_only_in_inventory_methods` and
  `TestTranslations.test_template_is_current`: inventory and catalog came after the code (T053, T061), not a matter of the clock; all three are green now. The dashboard needs 4 queries more than in
  the third round (schedule and absences for the card), the same at every moment tried and with 25 rows, under the bound of 80. No check was red, so no code was changed. The databases of this
  gate are dropped. Not looked at in a live browser: T030.

## Phase 9: fifth round of 2026-12-26 (C-29 to C-33)

Read first: research D28 to D30. Tests freeze the clock where a month matters. T061 and T062 come after this phase and cover rounds four and five. What the tests of the fourth round
showed: portal users may read their own `res.company` by RPC, so a new company field needs a group.

- [X] T063 [US12] Write C-29 to C-33 into `docs/level-1-changes.md`, `spec.md` (US12, FR-051 to FR-055), `research.md` (D28 to D30, with the plan tried) and this file; G-L1-146.
  Test: none (documents)
  Covers: C-31, which needs no code.
  Evidence: 2026-12-27. The five settings of D28 were tried in an Odoo shell on a database with demo data, everything rolled back; the results are the table of D28.
- [X] T064 [US12] The block on `/my` (D30): template on `portal.side_content`, `HrPortal.home`. `tests/test_header.py`: `test_no_edit_link_for_portal_users` (Omar's and Sara's case, both
  copies of the block), `test_edit_link_for_internal_user`, `test_block_shows_the_arabic_name`, `test_hostile_name_in_the_block`, `test_customer_still_edits_an_address`.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestAccountBlock`
  Covers: FR-051.
  Evidence: 2026-12-27. Class `TestAccountBlock`. Red first: 3 of its 5 tests failed (the link for three logins, the login name in place of the employee's name, the hostile name). Then
  0 failed of 5; the whole core addon (567 tests, in three parts at once on copies of one database): only `TestTranslations.test_template_is_current`, red until T061 (a text of T058).
  Choice: `HrPortal.home` gives `hpe_header`, and the layout sets it again after the content.
- [X] T065 [US12] The messages of an authorization (D30) in `hr_portal_eg_leave/controllers/portal.py` and the fixed text of a refused create. `TestAuthorizationMessages`: `test_submitted`, `test_withdrawn`,
  `test_cancelled`, `test_refused_create`, `test_time_off_texts_unchanged`, in English and Arabic.
  Test: `make test ADDON=hr_portal_eg_leave TEST_TAGS=/hr_portal_eg_leave:TestAuthorizationMessages`
  Covers: FR-052.
  Evidence: 2026-12-27. Red first: `test_submitted`, `test_withdrawn`, `test_cancelled` and both languages of `test_refused_create` failed. Then 0 failed of 5; the whole leave addon with T066.
  New: `_hpe_leave_is_authorization`, asked before the change, because a withdrawn request is gone.
- [X] T066 [US12] [STRONG] What is left in a month (D29): one method in `models/hr_employee.py`, used by the check, the form, the preview, the balances, the page of the request and the message. New file
  `tests/test_authorization_quota.py`, class `TestAuthorizationQuota`: `test_pending_counts`, `test_later_request_of_the_month_counts`, `test_refused_with_the_amount`, `test_used_up`, `test_exactly_the_rest`,
  `test_later_month_is_named`, `test_past_month_shows_nothing`, `test_no_allocation_shows_nothing`, `test_allocation_without_a_plan`, `test_last_day_and_december`, `test_withdrawn_comes_back`; with HTTP
  `test_message_after_sending`, `test_number_in_the_address_ignored`, `test_same_number_everywhere`, `test_colleague_has_no_effect`. Sudo inventory of spec 005. Break two guards.
  Test: `make test ADDON=hr_portal_eg_leave TEST_TAGS=/hr_portal_eg_leave:TestAuthorizationQuota`, then the whole addon
  Covers: FR-054, FR-055.
  Evidence: 2026-12-27. `TestAuthorizationQuota` and, for the tests with HTTP, `TestAuthorizationQuotaPages`: written before the code but first run after it, so each guard was broken in a
  copy of the addon: (1) the day of the request in place of the last day of its month: 8 failed (`test_later_request_of_the_month_counts`, `test_pending_counts` ...); (2) the new check
  left out: 7 failed (`test_refused_with_the_amount`, `test_used_up` ...); (3) no limit for past months, the text taken from the address, and the script keeping the old text:
  `test_past_month_shows_nothing`, `test_number_in_the_address_ignored`, `TestPreviewScript.test_authorization_balance_follows_the_month` failed. Then the whole addon: 0 failed of 392 (three parts at once), clean logs.
  More tests than planned: `test_new_month_is_full_again`, `test_type_that_allows_a_negative_balance`, `test_time_off_request_has_no_number`. Choice: a type that HR lets go below zero
  (Odoo's own setting) is refused only below that limit.
- [X] T067 [US12] Demo data (D28): the type with an allocation, the plan, one allocation for Mona, Youssef, Mostafa and Ahmed. `TestTimeOffDemo.test_authorization_quota` (8 hours this month, 8 next month
  after 5 used, at most 3 each, annual balances unchanged).
  Test: `make demo-test TEST_DB=<own database>`
  Covers: FR-053.
  Evidence: 2026-12-27. Red first on the old demo data: `test_authorization_quota` (four employees) and `test_types_of_the_demo`. Then a fresh database with demo data:
  `TestTimeOffDemo` and `TestPersonaDashboards`, 0 failed of 10, clean log. `make demo-test` runs in the final gate (T062).
- [X] T068 [US12] The setup for HR: quickstart part 8 and the README of the leave addon: type, plan, "at the end", the cap, the start one month earlier, Odoo's form for many employees, new employees, other
  numbers, answer requests before the month ends. Every step tried in the backend form by a test or a shell, not from memory.
  Test: `TestAuthorizationQuota.test_setup_of_the_quickstart` (with `Form`, as HR does it)
  Covers: FR-053.
  Evidence: 2026-12-27. The test does steps 1 to 4 and 6 with the forms of Odoo as a Time Off administrator, and shows the mistake of a start in the same month (0 hours): 0 failed of 1. It was
  red until the steps were those of the screen: a milestone is created with the button "Create a milestone", not in the list of the plan. Found: Odoo does not let HR refuse an
  allocation whose hours are already used.

## Phase 10: findings of the review T044

- [X] T069 [STRONG] F-01, F-02, F-11: an attendance stays current until its own shift has ended; the opening of the next shift counts only after that (FR-045, D24).
  Test: `TestLeftOpen`
  Covers: FR-045, FR-046.
  Evidence: 2026-12-27. Red first: five of the new tests failed for the reasons of the review. Now 0 failed. Without the rule for an opening before the end,
  `test_duty_of_24_hours` and `test_next_check_in_opens_before_the_end` are red.
- [X] T070 F-03, F-05, F-10: a record of HR outside the hours of a shift does not use it up; the opening is a full minute; a test for each of the five rules without one.
  Test: `TestCheckWindow`, `TestShiftAbsences`, `TestContractPdf.test_logo_formats`, `TestHeaderMenu`, `TestAuthorizationQuota`, `TestAuthorizationQuotaPages`
  Covers: FR-037, FR-041, FR-054.
  Evidence: 2026-12-27. Red first: the two tests of F-03 and `test_opening_is_a_full_minute`. Each of the five guards of F-10 was broken once: its test was red.
- [X] T071 F-04, F-06 to F-09: G-L1-147 to G-L1-150, G-L1-146, both README files, `CHANGELOG.md`. Then the checks of all findings.
  Test: `make lint`; all tests of the three addons; `make coverage ADDON=hr_portal_eg_attendance`; `make demo-test`
  Covers: SC-005.
  Evidence: 2026-12-27. 0 failed of 1329 (core 567, attendance 354, leave 394, release 14), clean logs; attendance 100 %; `make demo-test` 37; lint clean. Attendance and the release
  tests again with the clock of the server moved: Friday 2027-01-01 13:00 in Cairo, and from Thursday 2026-12-31 23:58 over midnight, 0 failed of 368 each. `make reinstall-check`
  was not run again here: the joined branch of spec 019 runs it.

## Dependencies and order

- T001 -> T002 -> T003. T004 -> T005 (after T001) -> T006 -> T007 -> T008 -> T009 -> T010.
- T011 -> T014. T012 and T013 -> T014 (after T005) -> T015, T016. T013 -> T017 -> T018 -> T019 (after T014, T015). T020 any time.
- T021 -> T022 (same file). T023 after T015 (same file). T024 any time.
- T025 after every text is final -> T026 -> T027 -> T028 -> T029. T030 and T031 after T029, in any order.
- Second round: T032 -> T033 -> T034 -> T035; T036; T037 -> T038; T039 -> T040 -> T041 (after T037); T042 -> T043.
- Third round: T045 -> T046 -> T047 -> T048 -> T049.
- Fourth round: T050 -> T051 -> T052 -> T053 -> T054 -> T055 -> T056 (same files), T057 and T058 after T054, T059 after T058, then T060.
- Fifth round: T063 -> T064, T065 -> T066 -> T067 -> T068, then T061 -> T062 once for both rounds -> T044 (the review of rounds two to five). T030 after T044.
- Then, in `specs/006-dashboard-release-1-0/tasks.md`: T019, T037, T031, T034, T035 and, last, T036.

**Expected work sessions of the first round: 4.** (1) T001 to T010; (2) T011 to T020; (3) T021 to T029; (4) T031, a fresh session. A session that reaches its context
limit stops after a ticked task, never inside one.

## Requirement coverage (keep in step with the tests)

Names without a class in a row belong to the class before them. "exists" = already on `main`.

| Requirement | Tasks | Tests (class.method) |
|---|---|---|
| FR-001 landing on `/my/ess` | T002 | `TestLoginLanding.test_employee_lands_on_dashboard`, `test_open_session_on_root_and_odoo` |
| FR-002 target kept | T002, T003 | `TestLoginLanding.test_target_is_kept`, `TestLoginLandingSecurity.test_target_outside_the_site` |
| FR-003 message without access | T002, T003 | `TestLoginLanding.test_employee_without_access_sees_message`, `TestLoginLandingSecurity.test_revoked_employee_sees_message` |
| FR-004 others unchanged | T002 | `TestLoginLanding.test_customer_lands_on_my_without_message`, `test_internal_user_lands_in_backend` |
| FR-005 same check, nothing from the request | T001, T002, T003, T005, T028 | `TestPortalEmployee.test_user_is_employee`, `test_user_is_not_employee`, `TestLoginLanding.test_path_below_odoo_has_no_effect`, `TestLoginLandingSecurity.test_request_values_do_not_choose`, `TestHeaderValues.test_name_is_own_name_only` |
| FR-006 logo and name | T005, T006, T009, T032 | `TestHeaderBrand.test_company_with_logo`, `test_brand_on_every_page`, `test_brand_for_customer`, `test_photo_or_icon_on_every_page`, `TestHeaderDesign.*` |
| FR-007 initials without a logo | T004, T005, T006 | `TestProfileHelpers.test_company_initials`, `TestHeaderBrand.test_company_without_logo` |
| FR-008 menu | T005, T007 | `TestHeaderMenu.test_three_items_in_order`, `test_menu_gone_after_revoke` |
| FR-009 password | T007, T010, T033, T034 | `TestHeaderMenu.test_every_link_opens`, `TestHeaderSecurity.test_password_page_works`, `TestAccountGuard.test_password_change_still_works` (exists) |
| FR-010 two cards | T008, T033 | `TestMyHomeEntry.test_account_cards_*`, `TestHeaderMenu.test_account_links_*` |
| FR-011 guard of the contact data | T001, T010, T028 | `TestAccountGuard.*` (exist), `TestHeaderSecurity.test_account_page_still_guarded`, `test_own_address_still_refused` |
| FR-012 HR types the names | T012, T013 | `TestArabicNameAccess.*`, `TestArabicLocationField.*`, `TestWorkLocationFields.test_officer_writes_arabic_name` |
| FR-013 Arabic or normal name | T011, T014, T015 | `TestProfileHelpers.test_local_name`, `TestArabicValues.test_empty_arabic_name_shows_normal_name`, `TestArabicLocations.*`, `TestArabicLocationPage.*` |
| FR-014 job title | T011, T014 | `TestProfileHelpers.test_job_title_text`, `TestArabicValues.test_custom_job_title_in_both_languages` |
| FR-015 Odoo's translation | T014, T018 | `TestArabicValues.test_job_and_department_translated_by_odoo`, `TestArabicDemo.test_departments_and_jobs_in_arabic` |
| FR-016 the same everywhere | T014, T015, T016, T019 | `TestArabicValues.*`, `TestArabicLocations.*`, `TestArabicPagesSecurity.*`, `TestArabicLocationSecurity.*`, `TestArabicPersonaPages.test_no_english_left` |
| FR-017 demo data | T017, T018 | `TestDemoData.test_every_person_and_location_has_an_arabic_name`, `TestArabicDemo.*` (need demo data: `make demo-test`) |
| FR-018 glossary | T020, T027 | a document: `grep` in T020 |
| FR-019 link rule | T021 | `TestDashboardItems.test_external_url_dropped`, `TestDashboardCards.test_card_with_bad_url_dropped`, `test_good_links_kept` |
| FR-020 hook rule | T022 | `TestDashboardFailures.test_result_that_is_not_a_list`, `test_not_a_list_is_logged_without_content`, `test_database_error_is_not_swallowed` (exists) |
| FR-021 card without a location | T023 | `TestStatusCardAndTile.test_card_without_allowed_location`, `test_card_with_extra_location_only`, `test_checked_in_does_not_read_allowed_locations` |
| FR-022 quickstarts | T024 | a document: `grep` in T024 |
| FR-023 catalogs, changelog | T025, T027 | `TestTranslations.*` in the three addons, `TestReleaseFiles.test_changelog_has_1_0_0` (exist) |
| FR-024 entries of other addons | T033 | `TestHeaderMenu.test_entry_of_another_addon_stays` |
| FR-025 name without access | T032 | `TestHeaderValues.test_name_without_access_in_arabic`, `test_name_of_the_session_company_only` |
| FR-026 company line | T035 | `TestPortalShell.test_company_in_its_own_line` |
| FR-027 first day of the week | T036 | `TestProfileHelpers.test_day_position`, `TestContractValues.test_first_day_of_the_week` |
| FR-028 durations | T037 | `TestDurations.*` |
| FR-029 what is in the way | T038 | `TestOverlapMessage.*` |
| FR-030 types of the demo | T041 | `TestTimeOffDemo.*` (need demo data) |
| FR-031 demo logo | T039 | `TestDemoData.test_companies_have_the_demo_logo` (needs demo data) |
| FR-032 Minya | T040 | `TestAttendanceDemo.test_geofences`, `test_allowed_locations` (need demo data) |
| FR-033 one sheet | T045 | `TestContractSheet.*` |
| FR-034 the same as PDF | T046 | `TestContractPdf.test_same_values_as_the_page`, `test_wage_follows_the_setting`, `test_languages`, `test_real_pdf` |
| FR-035 own contract only | T046, T047 | `TestContractPdfSecurity.*`, `TestContractPdf.test_headers_and_file_name` |
| FR-036 clear message | T046, T047 | `TestContractPdf.test_failure_shows_message`, `TestContractPdfSecurity.test_nothing_in_logs` |
| FR-037 one a day | T051, T053 | `TestShifts.test_work_days`, `TestCheckWindow.test_second_check_in_refused`, `test_day_in_the_timezone_of_the_employee`, `test_ten_requests_one_attendance` |
| FR-038 several a day | T050, T053 | `TestAttendanceSettings.*`, `TestCheckWindow.test_several_a_day`, `test_several_keeps_the_window` |
| FR-039 window | T050, T051, T053 | `TestShifts.test_window_of_a_normal_day`, `test_second_schedule_*`, `TestCheckWindow.test_edges_to_the_second`, `test_minutes_of_the_setting` |
| FR-040 question | T055 | `TestPunchScript.test_confirmed_check_out`, `test_cancel_and_escape_send_nothing`; the look by hand T030 |
| FR-041 day off, holiday, time off | T052, T053 | `TestShiftAbsences.test_full_day*`, `test_public_holiday`, `TestCheckWindow.test_reasons_and_messages` |
| FR-042 part of a day | T052 | `TestShiftAbsences.test_morning_off`, `test_authorization_*`, `TestTimeOffAndCheckIn.*` |
| FR-043 flexible or no schedule | T051, T052 | `TestShifts.test_flexible_and_none`, `TestShiftAbsences.test_flexible_full_day_and_two_hours` |
| FR-044 midnight, daylight saving | T051, T053 | `TestShifts.test_night_shift_is_one`, `test_daylight_saving_start_and_end`, `TestCheckWindow.test_late_for_the_night_shift_then_next_evening` |
| FR-045 check-out | T053, T054 | `TestCheckWindow.test_check_out_after_work`, `TestLeftOpen.test_overtime_after_midnight`, `test_border_*` |
| FR-046 forgotten check-out | T054, T055 | `TestLeftOpen.*`, `TestAttendanceTemplate.test_missed_day_is_shown` |
| FR-047 HR finds it | T054, T058 | `TestLeftOpen.test_hr_enters_the_time`, `TestLeftOpenBackend.*` |
| FR-048 month | T056 | `TestPageValues.test_weeks_of_the_month`, `test_other_values_of_month` |
| FR-049 one answer | T055, T057 | `TestStatusCardAndTile.test_card_and_server_agree`, `TestAttendanceTemplate.test_reason_instead_of_the_button` |
| FR-050 own company | T050, T059 | `TestAttendanceRulesSecurity.test_settings_of_another_company_have_no_effect` |
| SC-001 one step | T002, T030 | `TestLoginLanding.test_employee_lands_on_dashboard`; by hand T030 |
| SC-002 no "Your logo" | T006, T030 | `TestHeaderBrand.test_company_without_logo`, `test_brand_on_every_page` |
| SC-003 no English on five pages | T019, T030 | `TestArabicPersonaPages.test_no_english_left` (needs demo data) |
| SC-004 80 queries, no growth | T010, T016, T026 | `TestReleaseDashboardQueries.*`, `TestArabicPagesSecurity.test_queries_do_not_grow_with_colleagues`, `TestHeaderSecurity.test_header_adds_few_queries` |
| SC-005 nobody sees more | T003, T010, T012, T016, T028, T029, T031 | every `hpe_security` test |
| SC-006 coverage 90 % | T029 | the numbers in "Measured numbers" (not a test) |
| FR-051 account block | T064 | `TestAccountBlock.test_no_edit_link_for_portal_users`, `test_block_shows_the_arabic_name` |
| FR-052 messages | T065 | `TestAuthorizationMessages.*` |
| FR-053 quota of the demo | T067, T068 | `TestTimeOffDemo.test_authorization_quota`, `TestAuthorizationQuota.test_setup_of_the_quickstart` |
| FR-054, FR-055 what is left | T066 | `TestAuthorizationQuota.*`, `TestAuthorizationQuotaPages.*`, `TestPreviewScript.test_authorization_balance_follows_the_month` |
| FR-045 long and touching shifts | T069 | `TestLeftOpen.test_shift_of_16_hours_can_check_out`, `test_duty_of_24_hours`, `test_schedule_around_the_clock`, `test_start_at_midnight_forgotten` |
| SC-007 never two, never invented | T053, T054, T059 | `TestLeftOpen.test_never_two_open`, `TestCheckWindow.test_ten_requests_one_attendance`; the real race in T059 |

## Design rules checklist

Source: `docs/design/design-guide.md` (sections 1 to 8) and the approved mockup `docs/design/portal-level-1.html`.

| # | Rule | Checked by |
|---|---|---|
| D-01 | Bootstrap variables only: no hex colour, no `--bs-` prefix (section 1) | `TestProfileDesign.test_scss_rules` (exists), T009 |
| D-02 | Header white with a bottom border; logo, initials and photo 32 px; no user name on phones (section 4) | T009; MANUAL T030 |
| D-03 | Logo **and** company name on every portal page (mockup, C-01, C-14) | T006 `test_brand_on_every_page`, T032 `test_brand_for_customer` |
| D-04 | Every navigation link and menu item at least 44 px high (section 4) | T009; MANUAL T030 |
| D-05 | Focus ring of 2 px on links (section 4) | MANUAL T030 |
| D-06 | Logical classes and properties only (section 6) | `TestLogicalProperties.*` (exists) |
| D-07 | Names and data in `<bdi>` (section 6) | T006, T007 (`BIDI_VALUES`) |
| D-08 | No sideways scroll at 360 px, English and Arabic (sections 6, 7) | T009 `test_long_name_is_cut`; MANUAL T030 |
| D-09 | A card is clear without its second line (section 2) | T023 `test_card_without_allowed_location` |
| D-10 | Dark mode is not in 1.0 | nothing to build: own spec later |

## Numbers register

A number written in more than one place. Change it only after its grep; fix every hit. "Places" means `specs/018-level-1-changes docs CHANGELOG.md
README.md` and the three addons.

| Number | Meaning | Authoritative place | Copies (grep) |
|---|---|---|---|
| 80 | query bound of the dashboard | `HPE_DASHBOARD_MAX_QUERIES` | `grep -rn "DASHBOARD_MAX_QUERIES\|80 queries"` in the places |
| 40 | query bound of a profile page | `HPE_PROFILE_MAX_QUERIES` | `grep -rn "PROFILE_MAX_QUERIES"` in the places |
| 20 | query guard of the shell | `HPE_SHELL_MAX_QUERIES` | `grep -rn "SHELL_MAX_QUERIES"` in the places |
| 2 and 3 | queries of the header values, and what the header may add to a page | T005, T010 | `grep -rn "at most [23]"` in this folder |
| 3 | items of the account menu | contracts/routes.md §3 | `grep -rniE "three items\|3 items"` in the places |
| 5 and 40 | priorities of the new templates | contracts/methods.md §7 | `grep -rn "priority"` in this folder and `portal_templates.xml` |
| 19 and 8 | Arabic texts of the demo: 7 people, 3 departments, 4 jobs, 5 locations; and 8 time off types | data-model §5 | `grep -rnE "1[89] Arabic"` in this folder |
| 14 and 7 | example days of annual and casual leave in the demo | data-model §5 | `grep -rnE "(14\|10\|17\|21) days"` in the places |
| 5000 m and 500 m | largest radius and accuracy, used for Minya | `hr_work_location.py` of the attendance addon | `grep -rn "Minya"` in the places |
| 32 px, 44 px, 360 px | logo, touch height, phone width | `docs/design/design-guide.md` | `grep -rnE "(32\|44\|360) px"` in the places |
| 60, 0 and 720 | minutes before work: default, lowest, highest | `res_company.py` of the attendance addon | `grep -rnE "(60\|720) minutes\|0 to 720"` in the places |
| 4 hours | overtime after the end of a long shift | `HPE_OVERTIME_HOURS` | `grep -rn "4 hours after"` in the places |
| 16 hours, 3 days | border of a forgotten check-out; forgotten days shown | `HPE_OPEN_HOURS`, `HPE_MISSED_LIMIT` | `grep -rnE "16 hours\|MISSED_LIMIT"` in the places |
| 8 hours a month | quota of authorizations in the demo and in the setup for HR | `hr_portal_eg_leave_demo.xml` | `grep -rniE "8 (paid )?hours( of [a-z]+)?( in every| in each| a)? month"` in the places |
| 90 % | lowest coverage | `fail_under` in `.coveragerc` | `grep -rn "90 \?%"` in the places |
| `19.0.1.0.0`, `1.0.0` | versions; not changed here | the three manifests, `CHANGELOG.md` | `grep -rn "19\.0\.1\.0\.0"` in the places |

## Measured numbers (fill from real output; the reviewer re-measures)

| Number | Value | Command | Date |
|---|---|---|---|
| Before this spec: tests of all addons / `hpe_security` / `hpe_release` / `make demo-test` | 1016 / 451 / 8 / 24 | `specs/006-dashboard-release-1-0/tasks.md` | 2026-12-25 |
| Before this spec: dashboard, 1 and 25 records | 27 / 27 (warm request) | the same | 2026-12-24 |
| Tests of all addons / `hpe_security` / `hpe_release` / `make demo-test` | 1122 / 498 / 9 / 30 (1118 / 495 / 9 / 30 before the fixes of the T031 review) | T029 (`hpe_security` T028, `hpe_release` T026), then the T031 fixes | 2026-12-26 |
| Dashboard, warm, 1 and 25 records / 1 and 25 colleagues | 32 / 32 (English) and 31 / 31 (Arabic) | T026, log lines `HPE_DASHBOARD_QUERY_COUNT`, `HPE_PAGE_QUERY_COUNT` | 2026-12-26 |
| Profile / contract / department / attendance, warm | 17 / 20 / 20 / 21 (Arabic; the same with 1 and 25 colleagues; the department has no manager here, a manager adds one query: 21 as in T016) | T026, `HPE_PAGE_QUERY_COUNT` | 2026-12-26 |
| Department page, 1 and 25 colleagues | 21 / 21 (Arabic, warm request) | T016 `test_queries_do_not_grow_with_colleagues` | 2026-12-26 |
| Queries that the header adds to `/my/security` | 2 (14, Odoo's own header 12; warm request) | T010 `test_header_adds_few_queries` | 2026-12-25 |
| Entries of `ar.po`: core / attendance / leave (before: 118 / 78 / 106) | 123 / 78 / 106 | T025 `make i18n`, `TestTranslations` | 2026-12-26 |
| Coverage: core / attendance / leave (before: 99 % / 100 % / 100 %) | 99 % / 100 % / 100 % (521, 240 and 352 tests; 518, 239 and 352 before the fixes of the T031 review) | T029, then the T031 fixes | 2026-12-26 |
| Second round: tests of all addons / `hpe_security` / `hpe_release` / `make demo-test` | 1151 / 513 / 9 / 35 | T043 (demo: T041) | 2026-12-26 |
| Second round: dashboard, warm, 1 and 25 records / 1 and 25 colleagues; profile / contract / department / attendance | 32 / 32 and 31 / 31; 17 / 20 / 20 / 21: unchanged | T043, the same log lines | 2026-12-26 |
| Second round: queries that the header adds to `/my/security` | 2 (14, Odoo's own header 12); a customer 1 (13) | T034 | 2026-12-26 |
| Second round: entries of `ar.po`, core / attendance / leave | 125 / 78 / 120 | T043 | 2026-12-26 |
| Second round: coverage, core / attendance / leave | 99 % / 100 % / 100 % (535, 240 and 367 tests) | T043 | 2026-12-26 |
| Third round: tests of all addons / `hpe_security` / `hpe_release` / `make demo-test` | 1178 / 524 / 9 / 35 | T049 | 2026-12-26 |
| Third round: dashboard; profile / contract / department / attendance, warm | 32 / 32 and 31 / 31; 17 / 20 / 20 / 21: unchanged | T049, the same log lines | 2026-12-26 |
| Third round: entries of `ar.po`, core / attendance / leave | 137 / 78 / 120 | T048 | 2026-12-26 |
| Third round: coverage, core / attendance / leave | 99 % / 100 % / 100 % (562, 240 and 367 tests) | T049 | 2026-12-26 |
| Third round: the contract PDF of Mona, English / Arabic, without the wage | 24 / 41 kB, one page, about 1.2 s | download from an own demo database | 2026-12-26 |
| Fourth and fifth round: tests of all addons / `hpe_security` / `hpe_release` / `make demo-test` | 1314 / 551 / 14 / 37 | T062 | 2026-12-27 |
| Fourth and fifth round: dashboard, warm, 1 and 25 records / 1 and 25 colleagues | 36 / 36 (English) and 35 / 35 (Arabic); bound 80 | T062, the same log lines | 2026-12-27 |
| Fourth and fifth round: profile / contract / department / attendance, warm | 17 / 18 / 20 / 25 | T062, the same log lines | 2026-12-27 |
| Fourth and fifth round: entries of `ar.po`, core / attendance / leave | 137 / 102 / 128 | T061 | 2026-12-27 |
| Fourth and fifth round: coverage, core / attendance / leave | 99 % / 100 % / 100 % (567, 341 and 392 tests) | T062 | 2026-12-27 |
| After the review: tests of all addons / `hpe_release` / `make demo-test`; coverage of attendance | 1329 / 14 / 37; 100 % (354 tests) | T071 | 2026-12-27 |

## Definition of done (spec 018)

- [ ] Every task above that is not `[MANUAL]` is ticked with evidence and its `Test:` command passed.
- [ ] Mona, Omar, Sara and Karim land where contracts/routes.md §1 says, from `/web/login`, `/` and `/odoo`; the second factor and the invitation too.
- [ ] "Your logo" is on no portal page of a logged-in user; the menu of an employee with access has three items; both cards are gone for every portal user, and
  whoever has Odoo's menu finds both pages there.
- [ ] Second round: T032 to T043, third round: T045 to T049, fourth round: T050 to T062, and fifth round: T063 to T068, are ticked with evidence, and the independent review T044
  is done.
- [ ] The five pages of Mona are Arabic with the demo data; an empty Arabic name shows the normal name.
- [ ] Only HR reads and writes the Arabic name of an employee; the stored location of an attendance is the normal name.
- [ ] G-L1-128, G-L1-129 and G-L1-130 are resolved; G-L1-131 to G-L1-139 were reviewed; G-L1-140 and G-L1-141 are new; the index is current.
- [ ] No old test was changed except those of `research.md` §2.
- [ ] The sudo inventories match the code; no access row, no record rule, no version change.
- [ ] The three catalogs are complete; `CHANGELOG.md` lists the changes under `[1.0.0]`.
- [ ] Coverage is at least 90 % per addon; `make lint`, `make test`, `make demo-test` and `make reinstall-check` are clean.
- [ ] `website` can be installed over the addons.
- [x] The final independent review is done (T031) and its findings are closed.
- [ ] Nothing was pushed, merged, tagged or published without the maintainer's approval.
- [ ] [MANUAL] The quickstart passed in English and Arabic, at 360 px and from 1200 px, and a person who speaks Arabic read the texts (T030).
