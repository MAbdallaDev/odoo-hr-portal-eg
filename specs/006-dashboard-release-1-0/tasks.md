# Tasks: Dashboard, translations, demo data and release 1.0

**Input**: `specs/006-dashboard-release-1-0/` (spec, plan, research, data-model, contracts, quickstart)
**Addons**: `hr_portal_eg`, `hr_portal_eg_attendance`, `hr_portal_eg_leave` (all paths below are relative to the repository root)
**Prerequisites**: specs 001 to 005 are implemented and merged (they are on `main` since 2026-12-24).

Format: `- [ ] T001 [P] [US1] Description with exact file path`. `[P]` = can run in parallel with other `[P]` tasks (different
files). `[STRONG]` = security, `sudo()`, access or the release script: needs a careful second review. `[MANUAL]` = needs
a person. Every task: write the test first, see it fail for the right reason, implement, run the `Test:` command, then
`make test ADDON=<addon>` and `make lint`. Test command pattern:
`make test ADDON=<addon> TEST_TAGS=/<addon>:<Class>[.<method>]`. Test classes are `@tagged("post_install", "-at_install")`;
security classes add `"hpe_security"`. Names, messages and signatures come from `contracts/methods.md`, `contracts/routes.md` and
`data-model.md`; do not invent others.

Fixture names: `company_a/b`, `employee_a/b` (company A), `employee_c` (company B), logins `hpe_emp_a/b/c`, `hpe_customer`,
`hpe_officer`; helpers `_hpe_login`, `_hpe_post`, `_hpe_text`, `assertHpeNotFound`, `assertRedirectsToLogin`,
`assertCallKwDenied(login, model, method, args)` from `hr_portal_eg/tests/common.py`; `HpeAttendanceCommon` and `HpeLeaveCommon`
from `tests/common.py` of the two addons. Tests never use demo data, except the classes that say so.

## Rules for this file (read before T001)

- **Paths.** `addons/<addon>/x` in the other documents means `<addon>/x` at the repository root (G-L1-020).
- **Preflight (no tick).** Every name must print one file. If one prints nothing, stop and report.

  ```bash
  for n in _hpe_dashboard_items _hpe_clean_tiles _hpe_sort_items _hpe_render portal_hpe_dashboard portal_hpe_empty_state o_hpe_card_success \
    HPE_SHELL_MAX_QUERIES _hpe_attendance_status_card _hpe_annual_leave_balance _hpe_pending_leave_count _hpe_amount_text \
    hpe_annual_leave_type_id _hpe_setup_base assertCallKwDenied assertRedirectsToLogin loaded_demo_data HpeAttendanceCommon HpeLeaveCommon \
    TestDemoData TestProfileDemo TestTimeOffDemo; do printf "%s: " "$n"; \
    grep -rl "$n" hr_portal_eg* --include=*.py --include=*.xml --include=*.scss | head -1; echo; done
  ```

- **Evidence.** Before a task is ticked, replace its `Evidence:` line with the exact command, the real result and the date. If a
  command was not run, write `NOT RUN` and leave the task unticked. For a `[STRONG]` task the evidence also names the guard that was
  broken once and the test that failed.
- **MANUAL.** An automated run never ticks a `[MANUAL]` task or line and writes no evidence for it. The report says "not run (MANUAL)".
  Exception, asked for by the maintainer on 2027-01-01: T034 and T035 were run by the agent and closed; each says what no person did.
- **Coverage table, numbers, design rules.** When a test is added, renamed or dropped, or a number changes, update the tables below in
  the same commit. Measured numbers go into "Measured numbers".
- **Documents in the same commit.** A changed name, number, message or behaviour is also changed in `spec.md`, `plan.md`,
  `data-model.md`, `contracts/*` and `quickstart.md`. T033 checks what was missed; it does not replace this rule.
- **Order of the file.** The phases are in working order and the task numbers are the old ones, because other documents name them: the
  demo data (T017, T018) comes before the Arabic texts, so that the catalogs are exported once, when every text is final.
- **What already exists** (found on 2026-12-24 by reading `main`). Each task below asks only for the part that is missing.

  | Task | On `main` | Missing |
  |---|---|---|
  | T001, T002 | sorting, cleaned tiles, card and tile markup, the two empty states (`TestDashboardItems`, `TestPortalShell`, spec 002) | failure isolation, tone list, cleaned cards |
  | T003 | anonymous, customer, revoked, company isolation of `/my/ess` (`TestPortalShellSecurity`) | cards of another company, RPC on the hooks, access rows of the three addons |
  | T004 | the attendance card, `_hpe_attendance_status_card` and `TestStatusCardAndTile` (spec 004) | isolation, the subtitle "Tap to check in" |
  | T008 | tones, last odd card, one row from 992 px (spec 002) | long words in a card |
  | T010, T011 | not needed: no script uses `_t()` | nothing |
  | T017 | `TestDemoData` (8 tests), `TestProfileDemo`, `TestTimeOffDemo` | attendance demo, the dashboards of the personas, a run without Docker |
  | T021 to T024 | icon of the core addon, a `README.rst` in each addon | two icons, three covers, the longer texts |
  | T030 | `.coveragerc`, `make coverage ADDON=<addon>` with the 90 % limit | the run, tests for uncovered lines |
  | T032 | `scripts/release_apps.sh` with the three addons | the dry run |

- **Read before the code** (found on 2026-12-24 by reading `main` and the Odoo source; the contracts were written earlier):
  1. The attendance card is `hr.employee._hpe_attendance_status_card()` in `hr_portal_eg_attendance/models/hr_employee.py`, and
     `_hpe_dashboard_cards` there already appends it. A second card method or a second override would show the card twice.
  2. The tiles hook runs **twice** on the dashboard and once on every other page: `_hpe_render` calls it again for the navigation
     (`hr_portal_eg/controllers/portal.py`, `hpe_nav_items`). Isolation in `_hpe_dashboard_items` alone leaves every page at HTTP 500
     when a tile contributor fails.
  3. Never swallow a database error. After one, the transaction is aborted and every later query fails; `/my/ess` is `readonly=True`,
     and Odoo repeats the request with a read/write cursor only when `ReadOnlySqlTransaction` reaches it
     (`odoo/odoo/http.py:2378-2385`). That class is a `psycopg2.InternalError`, not an `OperationalError`: write
     `except psycopg2.Error: raise` before every `except Exception`.
  4. `_logger.exception` writes an `ERROR` line, and the log check fails on it: every isolation test needs `assertLogs`.
  5. Spec 006 adds no `sudo()`. `TestSudoInventory` of the leave addon compares the exact list of methods and fails on a new one.
  6. `make test ADDON=hr_portal_eg_attendance` does not install the leave addon, so the `hpe_release` tests are **skipped** there. The
     command that runs them is `make test TEST_TAGS=hpe_release CHECK_ARGS=hr_portal_eg_attendance`: without `CHECK_ARGS` the log check
     asks for a test from each of the three addons. Read the number of tests: 0 or "skipped" is not green.
  7. Do not import `odoo.addons.hr_portal_eg_leave.tests.common` at the top of a file of another addon: it loads the models of an addon
     that may not be installed. Import it inside `setUpClass`, after the check that the addon is installed.
  8. `odoo-bin i18n export` takes the module names **before** `-l`: `-l` takes every word after it, and `export -l ar hr_portal_eg` stops
     with "the following arguments are required: MODULE" (run on 2026-12-24).
  9. The exporter leaves `msgstr` empty when the translation equals the English text, and writes no `Language` header
     (`odoo/odoo/tools/translate.py`, `PoFileWriter`).
  10. An employee cannot change the language on `/my/account`: spec 003 sends that page to the profile. The footer of the portal has
      Odoo's own language list when two languages are active (`portal.footer_language_selector`).
  11. `en_US` has a 12-hour clock: a test that expects "08:57" sets the time format first, as `TestStatusCardAndTile.setUpClass` does.
  12. The demo has three closed attendances each for Mona and Youssef and none for Ahmed (spec 004 T030), not five and two.
  13. Odoo runs an inherited test method only when the class has `allow_inherited_tests_method = True`
      (`odoo/odoo/tests/loader.py:30`): without it the tests of a mixin are silently not run. Read the number of tests.
  14. `odoo-bin i18n export` over a translated `ar.po` empties the Arabic of the Python texts (T013): use `make i18n` only.
  15. Practical rules of `specs/005-time-off/tasks.md` that stay valid: 7 (`git add` before `make lint`), 11 (patch a controller hook with a
      function, not a mock), 19 and 27 (fast runs on a cloned database), 24 (three test runs at once), 28 (name `TEST_DB` and
      `DEMO_DB` in every `make` call).
  16. For T020 onwards: with Docker, `make test-ci` and `make demo-ci` can be run (T031). All tests of the
      three addons take about 6 minutes, `make demo-test` about 2.
  17. T021: the test `test_template_is_current` reads the manifests and the code: after a new or changed text of an
      addon run `make i18n` and translate it, or `TestTranslations` fails.
      The commit hook checks the changed files only: `make lint` on all files found one more warning (T005, fixed on 2026-12-25).
  18. T029 and T033: `AGENTS.md` §5 has `make demo-test` and `make i18n`; add `make reinstall-check` there (T020), and all three to
      "Planned commands" of `README.md`. G-L1-083, G-L1-089 and G-L1-005 are resolved in `docs/gaps/L1.md`; G-L1-005 has no row in
      the index of `docs/gaps/README.md`, and G-L1-101 and G-L1-109 can be closed from what now exists.
  19. For the maintainer in T035: "Check in" is one text for the button and the column, so both say "تسجيل الحضور" and not the
      imperative "سجّل حضورك" of the mockup (`docs/translation-glossary.md`).
  20. For T029 onwards (found in T020 to T028): `AGENTS.md` §5 already has `make reinstall-check`; `README.md` still needs it, with
      `make demo-test` and `make i18n`. The profile page is read-only: do not write that employees change their data. Read a text about
      a page against its controller before you publish it.
  21. T037: the store pages had no picture until 2027-01-01. `test_readme_and_index` limits the page to 15 KB
      (the largest has 7.3 KB) and forbids any `src` with `http` or `//`.
  22. T031: the three addons in parallel take 4.5 minutes for all tests: `make test TEST_TAGS=/<addon> CHECK_ARGS=<addon>
      TEST_DB=hrp_test006_<n> TEST_LOG=odoo-test006_<n>.log ARGS=--http-port=803<n>`. Use an own `DEMO_DB`, such as `hrp_demo006`, for
      `make demo`: `hrp_demo` is for trying by hand. `make coverage` writes one `.coverage` file in the repository root: two
      coverage runs at the same time need their own `COVERAGE_FILE`.
  23. For T030 onwards: the last run of all tests (1015) was before T029. T029 added one test and texts, so 1016 are expected; T030 runs
      all of them on the final code.

## Phase 1: US1 - the dashboard at a glance (P1)

- [X] T001 [US1] Write failing tests in the new file `hr_portal_eg/tests/test_dashboard.py` (import it in `tests/__init__.py`), with the
  module constant `HPE_DASHBOARD_MAX_QUERIES = 80` (used by T007). Class `TestDashboardCards(HpeAccessCommon)` calls
  `HrPortal()._hpe_dashboard_items(employee)` with patched hooks, as `TestDashboardItems` in `tests/test_portal_shell.py` does:
  `test_unknown_tone_becomes_neutral` (`"good"`, `None`, `'x" onclick="'`, a list), `test_known_tones_kept` (the four values),
  `test_card_with_bad_url_dropped` (the list of `test_external_url_dropped`, and no `url` key), `test_card_values_are_text` (`title`,
  `value`, `subtitle` as `None`, `0` and `3` become `""`, `"0"`, `"3"`), `test_not_a_dict_dropped`, `test_input_not_changed` (the dicts of
  the hook are copied). Class `TestDashboardFailures(HpeAccessHttpCommon)` opens pages as `hpe_emp_a`; the patched hook raises
  `ValueError("secret detail")`: `test_card_failure_isolated` (200, tiles shown, no `o_hpe_cards`), `test_tile_failure_shows_empty_state`
  (200, the cards stay, the text "No services are available for you yet. Please contact HR."), `test_tile_failure_on_other_page`
  (`/my/ess/profile` answers 200 without `o_hpe_nav`), `test_failure_log_has_id_only` (`assertLogs` on
  `odoo.addons.hr_portal_eg.controllers.portal`: the message holds the employee id, not the employee name; "secret detail" is in no
  response), `test_database_error_is_not_swallowed` (the hook raises `psycopg2.errors.ReadOnlySqlTransaction`:
  `_hpe_dashboard_items` raises it, for the cards and for the tiles). Class `TestDashboardHostileValues(HpeAccessHttpCommon)`:
  `test_card_values_are_escaped` (`<script>alert("x")</script>` and `"><img src=x>` in `title`, `value`, `subtitle`, `tone`, `key`: never
  raw in the page), `test_card_text_in_bdi` (value and subtitle sit in `<bdi>`). Do not repeat the tests of sorting, columns, badge and
  empty texts: they are in `tests/test_portal_shell.py`.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestDashboardCards,/hr_portal_eg:TestDashboardFailures,/hr_portal_eg:TestDashboardHostileValues`
  (fails until T002).
  Covers: FR-001, FR-002, FR-007, FR-009, FR-012, US1 scenarios 5 and 6.
  Evidence: `make test` (all addons, start of the branch plus these tests) -> 17 failed, 1 error(s) of 942 tests; every failure
  is in `test_dashboard.py` (no isolation: HTTP 500; no `url`, `tone` or text check; no `<bdi>`), the 929 older tests are green.
  Green from the start, as guards for T002: `test_known_tones_kept`, `test_database_error_is_not_swallowed` (2026-12-24).
- [X] T002 [US1] Implement in `hr_portal_eg/controllers/portal.py` as in `contracts/methods.md` §6: constant `HPE_CARD_TONES`, a module
  `_logger`, `_hpe_safe_hook(employee, name)` (calls one hook; `except psycopg2.Error: raise`; then `except Exception` with
  `_logger.exception("Dashboard hook %s failed for employee %s", name, employee.id)`, the comment
  `# deliberate: a contributor must never break the portal`, and `[]`), `_hpe_is_own_url(url)` (the rule now written inside
  `_hpe_clean_tiles`, used by both cleaners), `_hpe_clean_cards(cards)`. `_hpe_dashboard_items` **and** the navigation of `_hpe_render`
  use `_hpe_safe_hook`. In `views/portal_templates.xml` put the card value and subtitle in `<bdi>`; change no class and no id. Three
  tests of `TestDashboardItems` and the query test of `TestPortalShellSecurity` use cards without `url`: give those cards a URL under
  `/my/ess/`, change nothing else in them.
  Test: the command of T001, then `make test ADDON=hr_portal_eg`.
  Covers: FR-001, FR-002, FR-007, FR-009, FR-010, FR-012.
  Evidence: the three classes of T001 with `TestDashboardItems`, `TestPortalShell`, `TestPortalNav` and
  `TestPortalShellSecurity` on a clone of the installed test database, `odoo-bin -u <addon> --test-tags <the classes>
  --stop-after-init` (rules 19 and 27) -> 0 failed, 0 error(s) of 47 tests; `make test ADDON=hr_portal_eg` -> 0 failed, 0
  error(s) of 410 tests, clean log (2026-12-24).
- [X] T003 [US1] [STRONG] Add class `TestDashboardSecurity(HpeAccessHttpCommon)` with the tag `hpe_security` to
  `hr_portal_eg/tests/test_dashboard.py`: `test_other_company_sees_only_own_cards` (the patched cards hook returns one card with
  `value = "employee-%s-end" % self.id`: `hpe_emp_a` and `hpe_emp_c` each see only their own text), `test_employee_parameter_ignored`
  (`/my/ess?employee_id=<B>&id=<B>` shows A's text), `test_dashboard_hooks_not_callable_by_rpc` (`assertCallKwDenied` for
  `_hpe_dashboard_cards` and `_hpe_service_tiles` as `hpe_emp_a` with the id of A and of B, and as `hpe_customer`),
  `test_no_access_for_employee_group` (no `ir.model.access` row and no `ir.rule` whose XML id belongs to one of the three addons names
  `base.group_portal` or `hr_portal_eg.group_hpe_employee`), `test_dashboard_get_creates_no_records` (`mail.message`, `hr.employee` and
  `hr.version` counts are the same after three requests). Anonymous, customer, revoked and archived users are already in
  `TestPortalShellSecurity`: list them in the coverage table, do not copy them. Break each guard once: the owner of the card (return
  the text of a fixed employee), the underscore of the hook name (a public alias called by RPC), the access row (create one in the test).
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestDashboardSecurity`
  Covers: FR-008, FR-024.
  Evidence: `TestDashboardSecurity` on a clone of the installed test database, `odoo-bin -u <addon> --test-tags <the classes>
  --stop-after-init` (rules 19 and 27) -> 0 failed of 5 tests; `make test ADDON=hr_portal_eg` -> 0 failed, 0 error(s) of 410
  tests, clean log. Guards broken once, on a copy of the addons: cards of a fixed employee (`hpe_dashboard`) ->
  `test_other_company_sees_only_own_cards` failed; employee taken from `employee_id` of the URL ->
  `test_employee_parameter_ignored` failed; a public alias of the hook, called by RPC ->
  `test_dashboard_hooks_not_callable_by_rpc` failed for the three logins; an access row on `hr.employee` for
  `group_hpe_employee` -> `test_no_access_for_employee_group` failed. That test also refuses an access row without a group
  (2026-12-24).
- [X] T004 [P] [US1] Attendance card: the card exists; add what is missing. Tests first, in
  `hr_portal_eg_attendance/tests/test_status_card.py`, class `TestStatusCardAndTile`: change `test_card_not_checked_in` to expect the
  subtitle "Tap to check in" (approved mockup, `data-model.md` §1.1, G-L1-083); new `test_card_failure_is_isolated` (patch
  `_hpe_attendance_since` to raise `ValueError` with an open attendance: `_hpe_dashboard_cards()` returns the cards of `super()`, one
  `ERROR` log line with the employee id), `test_card_database_error_is_raised` (`psycopg2.errors.SerializationFailure` passes through),
  `test_card_keeps_other_cards` (a card of the core hook stays first), `test_card_without_timezone` (no calendar timezone and no employee
  timezone: a card, no exception), `test_card_has_no_position` (coordinates, IP address and distance of the attendance are not in
  `repr(card)`). Implement in `hr_portal_eg_attendance/models/hr_employee.py`: the subtitle, and the `try` around
  `self._hpe_attendance_status_card()` in `_hpe_dashboard_cards` (`contracts/methods.md` §1). Create no `hr_employee_dashboard.py` in this
  addon and rename nothing. Same commit: `specs/004-geofenced-attendance/contracts/methods.md` §3.4 (subtitle, "never raises" is now the
  hook) and G-L1-083.
  Test: `make test ADDON=hr_portal_eg_attendance TEST_TAGS=/hr_portal_eg_attendance:TestStatusCardAndTile`
  Covers: FR-005, FR-007, FR-008, FR-009, US1 scenarios 1 and 2.
  Evidence: `TestStatusCardAndTile` on a clone of the installed test database, `odoo-bin -u <addon> --test-tags <the classes>
  --stop-after-init` (rules 19 and 27): before the code 2 red (`test_card_not_checked_in`, `test_card_failure_is_isolated`),
  after -> 0 failed; `make test ADDON=hr_portal_eg_attendance` -> 0 failed, 0 error(s) of 216 tests, clean log (2026-12-24).
- [X] T005 [P] [US1] Leave cards. Tests first, in the new file `hr_portal_eg_leave/tests/test_dashboard_card.py` (import it), class
  `TestLeaveCards(HpeLeaveCommon)`; `setUpClass` sets `company_a.hpe_annual_leave_type_id = type_paid` (10 days for A, from the shared
  fixtures); the cards are read as `employee_a.with_user(user_a)`. `test_balance_card_positive` (3 approved days: "7 days", `neutral`,
  subtitle "Available"), `test_balance_card_without_allocation_is_zero` ("0 days", `warning`), `test_balance_card_negative_is_danger`
  (patch `_hpe_annual_leave_balance` to return `{"remaining": -1.0, "unit": "days"}`), `test_balance_card_rounding` (`0.001` is zero:
  `warning`), `test_hours_type_shows_hours` (`{"remaining": 12.0, "unit": "hours"}`: "12 hours"),
  `test_no_balance_card_when_none` (no type, an archived type, a type of company B: no `leave_balance`, `pending_requests` stays),
  `test_pending_card_counts` (`confirm` and `validate1` count, `validate`, `refuse`, `cancel` and a request of B do not: "2"),
  `test_pending_card_tones` ("0" `neutral`, "1" `warning`), `test_cards_shape` (the exact keys of `data-model.md` §1.1, sequences 10 and
  20, url `/my/ess/time-off`), `test_cards_after_super` (a card of the core hook stays), `test_each_card_is_isolated` (one helper raises
  `ValueError`: the other card stays, one `ERROR` line; both ways), `test_database_error_is_raised`. Implement
  `hr_portal_eg_leave/models/hr_employee_dashboard.py` (import it in `models/__init__.py`) per `contracts/methods.md` §3 to §5. Use
  `_hpe_amount_text` of spec 005 for "7 days" and "12 hours": no second text, no new `sudo()`, no second counting method.
  Test: `make test ADDON=hr_portal_eg_leave TEST_TAGS=/hr_portal_eg_leave:TestLeaveCards`, then `/hr_portal_eg_leave:TestSudoInventory`
  Covers: FR-003, FR-004, FR-006, FR-007, FR-008, FR-009, US1 scenarios 1, 3 and 4.
  Evidence: `TestLeaveCards` on a clone of the installed test database, `odoo-bin -u <addon> --test-tags <the classes>
  --stop-after-init` (rules 19 and 27): before the code all 12 red, after -> 0 failed, with `TestSudoInventory` green (no new
  `sudo()`); `make test ADDON=hr_portal_eg_leave` -> 0 failed, 0 error(s) of 341 tests, clean log. A first run of the addon
  failed in `TestTimeOffTile.test_dashboard_page_links_to_time_off`: it took the first link to the page, now a card; it looks at
  the tile only (2026-12-24).
- [X] T006 [US1] The three addons together. New file `hr_portal_eg_attendance/tests/test_release_dashboard.py` (import it), class
  `TestReleaseDashboard(HpeAttendanceHttpCommon)` (or `HpeAttendanceMixin` with `HpeHttpCommon`: see `tests/common.py`), extra tag
  `hpe_release`. `setUpClass` raises `SkipTest("needs hr_portal_eg_leave: run make test without ADDON")` when that addon is not
  installed (test-only check, research D9), then creates an annual type with an allocation of 21 days for `employee_a` (rule 7 above).
  Tests: `test_cards_order` (`_hpe_dashboard_items` gives `leave_balance`, `pending_requests`, `attendance_status`), `test_tiles_order`
  (`contract`, `department`, `profile`, `attendance`, `time_off`), `test_every_dashboard_link_returns_200` (every `href` of the cards and
  tiles in the page of `/my/ess`, `allow_redirects=False`), `test_without_annual_type` (two cards, page 200),
  `test_one_failing_card_keeps_the_others` (patch `_hpe_leave_balance_card`, then `_hpe_attendance_status_card`),
  `test_wage_never_on_dashboard` (tag `hpe_security` on its own class `TestReleaseDashboardWage`: `hpe_show_wage` on, wage `98765.0`: neither
  `98765` nor `98,765` in `_hpe_text(response)`, the currency symbol is not in the cards). That the
  core alone has no card is proven by `test_hooks_return_empty_lists` in `hr_portal_eg/tests/test_portal_employee.py`.
  Test: `make test TEST_TAGS=hpe_release CHECK_ARGS=hr_portal_eg_attendance` (no `ADDON`; the result line must not say 0 tests)
  Covers: FR-001, FR-007, FR-008, FR-010, FR-011, SC-008, US1 scenarios 1 and 4 to 7.
  Evidence: `make test TEST_TAGS=hpe_release CHECK_ARGS=hr_portal_eg_attendance` -> 0 failed, 0 error(s) of 8 tests (6 of this
  task, 2 of T007), clean log. The code existed, so each test was seen red on a copy of the addons with a wrong sequence, url,
  tile order, wage in a subtitle and a narrower `except`: 6 of 6 failed (2026-12-24).
- [X] T007 [US1] Query budget. In `tests/test_release_dashboard.py` add class `TestReleaseDashboardQueries` (same base, same skip, tag
  `hpe_release`): count the queries of the whole page as `TestQueryCount._page_queries` in
  `hr_portal_eg_leave/tests/test_query_count.py` does (one warm-up request, `flush_all`, `invalidate_all`, `sql_log_count` before and
  after). `test_query_count_does_not_grow` (1 closed attendance and 1 request, then 25 of each: equal counts), `test_query_count_within_bound`
  (at most `HPE_DASHBOARD_MAX_QUERIES`, imported from `odoo.addons.hr_portal_eg.tests.test_dashboard`). Log both counts and write them in
  "Measured numbers" and in G-L1-089. Prove the bound: set it to 1 for one run, see the test fail, restore 80. If the count is above 80,
  fix the code, never the bound.
  Test: `make test TEST_TAGS=/hr_portal_eg_attendance:TestReleaseDashboardQueries CHECK_ARGS=hr_portal_eg_attendance`
  Covers: SC-002 (queries).
  Evidence: the command of T006 -> 0 failed of 8 tests; log line `HPE_DASHBOARD_QUERY_COUNT 1 row: 27, 25 rows: 27`. With the
  bound set to 1 on a copy: `test_query_count_within_bound` failed with "27 not less than or equal to 1" (2026-12-24).
- [X] T008 [P] [US1] Long words in a card. The tones, the odd card and the 992 px row exist in
  `hr_portal_eg/static/src/scss/hpe_portal.scss`; compare them once with `docs/design/design-guide.md` §1 to §3 and with the mockup, and
  add only `overflow-wrap: anywhere` to the card title, value and subtitle and to the tile label. Test first, in
  `tests/test_dashboard.py` class `TestDashboardDesign(HpeAccessCommon)`: `test_card_and_tile_text_can_wrap` (the four rules in the SCSS),
  `test_every_tone_has_a_style` (each value of `HPE_CARD_TONES` except `neutral` has `o_hpe_card_<tone>` in the SCSS),
  `test_no_coloured_side_border` (no `border-inline-start` or `border-inline-end` in an `o_hpe_card` rule).
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestDashboardDesign`
  Covers: FR-016 (part), design rules D-01 to D-04.
  Evidence: `TestDashboardDesign` on a clone of the installed test database, `odoo-bin -u <addon> --test-tags <the classes>
  --stop-after-init` (rules 19 and 27): before the SCSS `test_card_and_tile_text_can_wrap` failed for the four selectors, after
  -> 0 failed of 3 tests; `make test ADDON=hr_portal_eg` -> 0 failed, 0 error(s) of 410 tests, clean log. Tones, odd card, 992
  px row and sizes compared with `design-guide.md` §1 to §3: no difference (2026-12-24).

**Checkpoint US1**: `/my/ess` shows the three cards and five tiles; security, isolation and query tests are green.

## Phase 2: US3 - demo data for every persona (P2)

- [X] T017 [US3] Demo tests that are missing. `hr_portal_eg/tests/test_demo_data.py` exists and stays as it is (ids, companies, groups,
  flags, managers, locations; it covers the core only). Add: (1) `hr_portal_eg_attendance/tests/test_attendance_demo.py`, class
  `TestAttendanceDemo` (skip unless `loaded_demo_data`): `test_geofences` (the coordinates and radius of brief §13; Home has no geofence),
  `test_closed_attendances` (three closed attendances each for Mona and Youssef in the last 7 days, mode `hpe_portal`, none open; none for
  Ahmed), `test_allowed_locations` (Ahmed: Riyadh Office only; Mona: Cairo HQ), `test_hala_is_attendance_officer`. (2) In the same file
  class `TestPersonaDashboards(HpeHttpCommon)`, skip also without `hr_portal_eg_leave`: `test_cards_of_each_persona` (log in with password
  `demo`; Mona "17 days", "1", "Not checked in"; Youssef and Ahmed "21 days", "0", "Not checked in"; five tiles each),
  `test_no_access_personas` (`sara.customer` and `omar` are redirected to `/my?hpe_notice=no_access`; `/my` has no
  `portal_hpe_category`), `test_every_login_works` (the eight logins of brief §13). (3) `Makefile`: add both classes to `DEMO_TEST`, add
  `hr_portal_eg_attendance` to the log check of `demo-ci`, and add the target `demo-test`: the same install and tests on a fresh
  `$(TEST_DB)` without Docker (not `$(DEMO_DB)`: that one keeps the Arabic language for the quickstart).
  Test: `make demo-test`; `make demo-ci` when Docker is running
  Covers: FR-017, FR-018, SC-005, US3 scenarios 1 to 3.
  Evidence: `make demo-test` -> 0 failed, 0 error(s) of 24 tests (17 existed, 7 new), clean log, tests of the three addons ran;
  `make demo-ci` in Docker -> the same check is OK. The demo data was already right, so the tests were seen red on a clone of
  the demo database with wrong rows (radius, open attendance, 20 days, no work location, Hala without the group, Sara as an
  employee, another login): 7 of 7 failed. The method is `_hpe_allowed_work_locations`. Without demo data the classes are
  skipped (2026-12-24).
- [X] T018 [US3] For every failing assertion of T017 fix the demo file of the **owning** addon: `hr_portal_eg/data/hpe_demo_*.xml` (specs 001
  and 003), `hr_portal_eg_attendance/demo/hr_portal_eg_attendance_demo.xml` (004), `hr_portal_eg_leave/demo/hr_portal_eg_leave_demo.xml`
  (005). No new demo file, no renamed id (FR-018), `noupdate="1"` stays, dates stay relative. If nothing fails, write that and change
  nothing. Then compare `data-model.md` §4 and `quickstart.md` §2 with the database.
  Test: `make demo` (clean log), then `make demo-test`
  Covers: FR-017, FR-018.
  Evidence: nothing failed, so no demo file was changed. `make demo DEMO_DB=hrp_test006_demo2` -> clean log, English and Arabic
  active; `make demo-test` -> 0 failed of 24 tests. Compared with the database: every id of `data-model.md` §4 exists, 3 closed
  attendances each for Mona and Youssef and none for the others, Mona 1 approved and 1 pending request of 2 days, both companies
  with the two time off types and the wage switch off; `quickstart.md` §2 agrees (2026-12-24).

**Checkpoint US3**: every persona works on a fresh demo database with no manual setup.

## Phase 3: US2 - Arabic (P2)

- [X] T009 [US2] `Makefile`: target `i18n` (`## Export the .pot and ar.po of ADDON (default: all three)`), with `I18N_DB ?= hrp_i18n`. It
  installs `$(ALL_MODULES)` **without demo data** in a fresh `$(I18N_DB)` (demo names must not enter the catalogs), checks the log, runs
  `i18n loadlang -l ar` and `i18n export $(SELECTED) -l pot ar` (module names first, rule 8; both take `-c odoo.conf -d $(I18N_DB)` after the
  sub-command), sets the headers `Language: ar` and the six Arabic plural forms in each `ar.po` with `polib` (rule 9), fails when
  `<addon>/i18n/<addon>.pot` or `ar.po` is missing, and drops the database. The pattern of `make help` is `[a-z-]+`: change it to
  `[a-z0-9-]+`, or `i18n` is not listed. Correct the commands of `docs/conventions.md` §9 if they differ from what ran, and close the
  UNVERIFIED row of `research.md` and the file-name half of G-L1-085.
  Test: `make i18n ADDON=hr_portal_eg` writes both files; run twice, the second run changes only the dates
  Covers: FR-013 (tooling).
  Evidence: `make i18n ADDON=hr_portal_eg I18N_DB=hrp_test006_i18n` -> clean log, writes `hr_portal_eg.pot` and `ar.po` (118
  entries); a second run changes only the two date headers of each file (`diff`). `make i18n` without `ADDON` writes the three
  addons (118, 78 and 106 entries). `make help` lists the target. The headers are set by the new `scripts/finish_po.py`
  (`polib`), which also keeps a text that is the same in Arabic: without that the check (8) of T033 could never pass
  (2026-12-25). Corrected in T013: this run had no Arabic yet, so it did not show that the export empties the Python texts of
  a translated `ar.po`; the script now takes them back from the copy made before the export (`research.md`, Notes).
- **T010 and T011 are dropped** (2026-12-24, research D6). Both asked for an `ir.http` override so that `_t()` texts of the scripts reach the
  browser. No script uses `_t()`: the texts are rendered by QWeb in `.o_hpe_msg` elements and are translated with the page (spec 004 D13,
  spec 005 plan). FR-014 is proven by T014 and T015 instead. The numbers are not used again.
- [X] T012 [US2] Tests of the catalogs. `hr_portal_eg/tests/translation_helpers.py`: class `HpeTranslationMixin` with `ADDON`, reading
  `i18n/ar.po` and `i18n/<addon>.pot` with `polib` (not `PoFileReader`: it merges the `.pot` and hides a missing entry). Tests of the
  mixin: `test_files_exist`, `test_no_empty_translation` (the message lists the first 10), `test_same_entries_as_template` (the msgids of
  both files are equal), `test_placeholders_match` (`%(name)s`, `%s`, `%d`, `{name}`), `test_header_language`, `test_markup_matches` (the same
  HTML tags in msgid and msgstr), `test_terms_follow_glossary` (at least 8 pairs copied from `docs/translation-glossary.md`; when the
  msgid equals the English term, the msgstr contains the Arabic one). `hr_portal_eg/tests/test_translations.py`: class
  `TestTranslations(HpeTranslationMixin, TransactionCase)` with `ADDON = "hr_portal_eg"`. The mixin also has `test_template_is_current`
  (the terms that Odoo extracts from the addon now, of the code and of the records, are the terms of the `.pot`:
  `TranslationModuleReader` of `odoo/tools/translate.py`), so it guards the three addons. The tests fail until T013; do not skip them.
  Commit T012 together with T013, so that `main` and the branch stay green.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestTranslations`
  Covers: FR-013, FR-015, SC-003.
  Evidence: with the untranslated catalog of T009, on a copy: 4 of the 8 tests of `TestTranslations` failed (empty texts, tags,
  placeholders, glossary) and `TestArabicPages`; the other 4 were seen red on a changed copy of the attendance addon (header, a
  removed entry, a new text in the code). After T013 on a clone of the installed test database (`odoo-bin -u <addon> --test-tags
  ...`, rules 19 and 27) -> 0 failed of 9 tests. The first run was green with 1 test only: Odoo skips inherited test methods,
  rule 13 above (2026-12-25).
- [X] T013 [US2] `hr_portal_eg/i18n/hr_portal_eg.pot` and `ar.po` with `make i18n ADDON=hr_portal_eg`; translate every entry with
  `docs/translation-glossary.md` (Modern Standard Arabic, imperative buttons, placeholders unchanged). A new term goes into the glossary
  first. A text that stays the same in Arabic gets the English text as `msgstr` by hand after each export (rule 9). Also check G-L1-005:
  a refusal of `tools/validation.py` shown to an Arabic user is Arabic (`tests/test_translations.py`
  `test_validation_message_in_arabic`). The Arabic test in `tests/test_contract_values.py` skips when `ar_001` is not active: leave it.
  Test: `TestTranslations` of the core, then `make lint` (`oca-checks-po`)
  Covers: FR-013, FR-015, SC-003, US2 scenario 1.
  Evidence: 118 entries, all with Arabic (`make i18n`: "118 entries, 0 without Arabic"; a second export changes no text).
  `TestTranslations` and `TestArabicPages` -> 0 failed of 9 tests; `make test ADDON=hr_portal_eg` -> 0 failed, 0 error(s) of 422
  tests, clean log; `oca-checks-po` passed. New terms are in the glossary (2026-12-25).
- [X] T014 [P] [US2] The same for `hr_portal_eg_attendance`, with `tests/test_translations.py`: `TestTranslations` (the mixin) and class
  `TestBrowserMessages(HpeAttendanceHttpCommon)`: `test_messages_in_arabic` (Arabic active and set on the user: the seven `.o_hpe_msg` texts
  of `/my/ess/attendance` equal the `ar.po` entries), `test_script_holds_no_text` (no `_t(` and no text shown to the user in
  `static/src/**/*.js`), `test_check_answer_in_arabic` (a refused check returns its Arabic message). Odoo chooses the page language from
  the URL (`/ar/...`), a cookie or the user: find out which one a test needs in `addons/http_routing/models/ir_http.py`.
  Test: `make test ADDON=hr_portal_eg_attendance TEST_TAGS=/hr_portal_eg_attendance:TestTranslations,/hr_portal_eg_attendance:TestBrowserMessages`
  Covers: FR-013, FR-014, FR-015, SC-003, US2 scenarios 1 and 2.
  Evidence: 78 entries, all with Arabic. The two classes on a clone of the installed test database (`odoo-bin -u <addon>
  --test-tags ...`, rules 19 and 27) -> 0 failed of 11 tests; `make test ADDON=hr_portal_eg_attendance` -> 0 failed, 0 error(s)
  of 227 tests, clean log. Red on a copy: a wrong placeholder, another word for the geofence, a lost tag, a removed entry, a
  wrong header, a new text and a text in the script -> 7 failed. A test opens `/ar/my/ess/attendance`: without `/ar` Odoo
  redirects to it; a POST without a language uses the language of the user (2026-12-25).
- [X] T015 [P] [US2] The same for `hr_portal_eg_leave`, with `TestTranslations` and `TestBrowserMessages`: `test_messages_in_arabic` (the
  `expired` message, the option texts and "Not needed" of the request form), `test_script_holds_no_text`, `test_preview_answer_in_arabic`.
  The Arabic of "%(amount)s days" and "%(amount)s hours" follows G-L1-110. Remove the last line of `hr_portal_eg_leave/README.rst` ("Arabic
  comes with spec 006"); `test_tile_title_translated_string` in `tests/test_tiles.py` must stay green.
  Test: `make test ADDON=hr_portal_eg_leave TEST_TAGS=/hr_portal_eg_leave:TestTranslations,/hr_portal_eg_leave:TestBrowserMessages`
  Covers: FR-013, FR-014, FR-015, SC-003, US2 scenarios 1 and 2.
  Evidence: 106 entries, all with Arabic. The two classes on a clone of the installed test database (`odoo-bin -u <addon>
  --test-tags ...`, rules 19 and 27) -> 0 failed of 11 tests; `make test ADDON=hr_portal_eg_leave` -> 0 failed, 0 error(s) of
  352 tests, clean log (`test_tile_title_translated_string` included). Red on a copy with three changed texts:
  `test_template_is_current`, `test_messages_in_arabic` and `test_preview_answer_in_arabic` failed. The last line of
  `README.rst` is gone (2026-12-25).
- [X] T016 [US2] One scan for all addons: `hr_portal_eg/tests/test_logical_properties.py`, class `TestLogicalProperties(TransactionCase)`,
  over `views/*.xml`, `static/src/**/*.scss` and `static/src/**/*.js` of every `hr_portal_eg*` folder beside the core addon:
  `test_no_physical_classes_in_templates` (`ml-`, `mr-`, `pl-`, `pr-` with a number, `text-left`, `text-right`, `float-left`, `float-right`,
  `border-left`, `border-right`, `rounded-left`, `rounded-right`, `pull-left`, `pull-right`), `test_no_physical_properties_in_scss` (the words
  `left` and `right` outside comments), `test_dates_and_names_in_bdi` (the dashboard and the layout; the pages of 003 to 005 have their own
  tests). A search on 2026-12-24 found no hit, so prove each test with one wrong line, then remove it.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestLogicalProperties`
  Covers: FR-016 (part), SC-004 (part).
  Evidence: `TestLogicalProperties` on a clone of the installed test database (`odoo-bin -u <addon> --test-tags ...`, rules 19
  and 27) -> 0 failed of 3 tests; `make test ADDON=hr_portal_eg` -> 0 failed, 0 error(s) of 422 tests, clean log. Wrong lines
  tried on a copy: `ml-2 text-md-right` in a template of the leave addon, `margin-left` in the SCSS of the attendance addon, the
  company name in a `<span>` of the dashboard -> 3 of 3 failed (2026-12-25).

**Checkpoint US2**: the three catalogs are complete and their tests are green. The look in Arabic is T034 and T035 (MANUAL).

## Phase 4: US4 - release 1.0 (P3)

- [X] T020 [US4] `scripts/check_reinstall.sh` (POSIX sh, `set -eu`, executable) and the `Makefile` target `reinstall-check`: install the three
  addons in a throw-away database (`hrp_reinstall`; refuse `hrp_dev` and `hrp_demo`), uninstall them in an Odoo shell
  (`button_immediate_uninstall`, dependants first), install them again, `scripts/check_odoo_log.sh <log> --no-tests` on each of the three
  logs, drop the database, last line `check_reinstall: OK` or exit 1. Take the connection from `odoo.conf` as `DROPDB` in the `Makefile`
  does. After the uninstall also check in the shell that no `ir.model.data` row and no `hpe_` column of the three addons is left. The `*.log`
  names are already ignored by git.
  Test: `make reinstall-check`; and one run with a wrong addon name exits 1
  Covers: FR-022 (part), SC-007, US4 scenario 2.
  Evidence: `make reinstall-check` -> three clean logs, `check_reinstall: OK`, exit 0, 61 s, database dropped. Must fail, and
  did (exit 1): `ADDONS="hr_portal_eg hr_portal_xx" scripts/check_reinstall.sh hrp_reinstall_wrong` (invalid module name in the
  log); a copy that does not uninstall the core addon ("left after the uninstall: hr_portal_eg.model_res_company, ..."); the
  databases `hrp_dev`, `hrp_demo` and one with another name (refused before anything is dropped) (2026-12-25).
- [X] T021 [P] [US4] `scripts/make_addon_images.py` (Pillow is in `venv`): `static/description/icon.png` (128 x 128) for the attendance and
  leave addons in the style of the existing core icon (white symbol on the same purple; a pin and a calendar), and
  `static/description/cover.png` (1200 x 630, title and subtitle) for all three. The core icon exists: do not overwrite it. Run it once and
  commit the images. Add `"images": ["static/description/cover.png"]` to the three manifests.
  Test: `TestReleaseFiles.test_icon_and_cover` (T028)
  Covers: FR-019 (part).
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestReleaseFiles` -> `test_icon_and_cover` and `test_manifest`
  red before the images and the manifest key, green after them. `venv/bin/python scripts/make_addon_images.py` run twice: the
  same files; the core icon is unchanged. The images were looked at (2026-12-25).
- [X] T022 [P] [US4] Extend `hr_portal_eg/README.rst` (keep its sections Install and Groups): what the portal shows, Configuration (Settings >
  Employee Portal: wage switch, upload limit; granting and revoking access; the optional second schedule is information only and
  "Outside of a specific schedule" overtime would count the later hours, G-L1-114), Usage (`/my/ess`, the language list in the page
  footer), Known limits (native hr demo gives HR manager rights to demo users; no company switch, G-GEN-005), Credits, License.
  Test: `TestReleaseFiles.test_readme_and_index` (T028)
  Covers: FR-019 (part).
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestReleaseFiles` -> `test_readme_and_index` red before, green
  after (with T025); docutils reads the file without a warning. Checked against the code: wage off and 10 MB by default, the
  profile is read-only (2026-12-25).
- [X] T023 [P] [US4] Complete `hr_portal_eg_attendance/README.rst`: it already has the browser rules, the limits and the retention. Add the
  three sentences of FR-020 word for word: "Browser location can be faked (developer tools, fake GPS apps): the geofence is a deterrent
  with an audit trail, not proof of presence.", "Check-in needs HTTPS or localhost; browsers refuse location on plain HTTP.", "The
  location is read only when the employee presses the button.", replacing the lines that say the same; then the native automatic
  check-out (G-GEN-016), Credits and License.
  Test: `TestReleaseFiles.test_attendance_docs_are_honest` (T028)
  Covers: FR-019 (part), FR-020.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestReleaseFiles` -> `test_attendance_docs_are_honest` red
  before for the three sentences, green after (with T026); docutils reads the file without a warning (2026-12-25).
- [X] T024 [P] [US4] Complete `hr_portal_eg_leave/README.rst`: it already has the settings, the pages and the limits. Add the three steps of a
  monthly authorization balance (tick "Requires allocation", an accrual plan that adds 4 hours each month with a maximum of 4, allocate it),
  notification emails link to the backend (G-L1-068), no allocation requests (G-L1-067), documents only at submission (G-L1-066), the
  dashboard cards, Credits and License.
  Test: `TestReleaseFiles.test_readme_and_index` (T028)
  Covers: FR-019 (part).
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestReleaseFiles` -> `test_readme_and_index` red before, green
  after (with T027); docutils reads the file without a warning. The accrual steps were tried later the
  same day in the forms of Odoo on `hrp_test006_a`, with the date moved from March 2027 to February 2028: with "At the end of the
  accrual period" the portal shows 0 hours, then 4, 2 after an authorization of 2 hours, and 4 again on the next first of the month. The
  README was corrected: menu names, unit and frequency of the milestone, start date, and the warning about "At the start" (2026-12-25).
- [X] T025 [P] [US4] `hr_portal_eg/static/description/index.html`: one self-contained fragment under 15 KB (inline CSS, no external file, no
  script): headline, three benefits, how it works, works with, Arabic and phones, licence and author. No claim about Enterprise or payroll.
  The pictures come with T037.
  Test: `TestReleaseFiles.test_readme_and_index` (T028)
  Covers: FR-019 (part).
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestReleaseFiles` -> `test_readme_and_index` red before, green
  after; 2.3 KB, no picture until T037. Not looked at in a browser (2026-12-25).
- [X] T026 [P] [US4] `hr_portal_eg_attendance/static/description/index.html` (same rules) with the three sentences of T023.
  Test: `TestReleaseFiles.test_attendance_docs_are_honest` (T028)
  Covers: FR-019 (part), FR-020.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestReleaseFiles` -> `test_attendance_docs_are_honest` red
  before, green after; no picture until T037. Not looked at in a browser (2026-12-25).
- [X] T027 [P] [US4] `hr_portal_eg_leave/static/description/index.html` (same rules).
  Test: `TestReleaseFiles.test_readme_and_index` (T028)
  Covers: FR-019 (part).
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestReleaseFiles` -> `test_readme_and_index` red before, green
  after; no picture until T037. Not looked at in a browser (2026-12-25).
- [X] T028 [US4] `hr_portal_eg/tests/test_release_files.py`, class `TestReleaseFiles(TransactionCase)`, for each of the three addons (read the
  folders beside the core addon; a missing folder is skipped, because the store branch may hold one addon): `test_manifest` (version
  `19.0.1.0.0`, `LGPL-3`, author, website, `installable`, not `auto_install`, no `external_dependencies`, the files of `images` exist),
  `test_no_enterprise_dependency` (the list of `AGENTS.md` §3), `test_demo_files_only_under_demo` (nothing named `demo` in `data`),
  `test_readme_and_index` (both exist; the page has no `http` source, no `<script`, under 15 KB), `test_icon_and_cover` (sizes with
  `PIL.Image`), `test_attendance_docs_are_honest` (the three sentences in both files). The changelog test comes with T029, the screenshot
  tests with T037. Write the tests first; T021 to T027 make them pass one by one, so commit T028 last.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestReleaseFiles`
  Covers: FR-019, FR-020, FR-021.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestReleaseFiles` before T021 to T027 -> red: `test_manifest`,
  `test_readme_and_index`, `test_icon_and_cover`, `test_attendance_docs_are_honest` (and the changelog test, moved to T029).
  After them, on the installed test database with `-u hr_portal_eg --test-tags
  /hr_portal_eg:TestReleaseFiles,/hr_portal_eg:TestTranslations` -> 0 failed, 0 error(s) of 14 tests. All tests, one `make test
  TEST_TAGS=/<addon> CHECK_ARGS=<addon>` per addon at the same time -> 0 failed of 428 + 235 + 352 = 1015 tests, clean logs;
  `make lint` clean (2026-12-25).
- [X] T029 [US4] First add `test_changelog_has_1_0_0` to `TestReleaseFiles` (moved here from T028, so that no red test is committed): the
  first two `## [` titles are `[Unreleased]` and `[1.0.0] - <date>`; skipped when `CHANGELOG.md` is not beside the addons (the store branch
  and the Docker run of CI hold only the addons, so CI does not prove it). Then `CHANGELOG.md`: rename `[Unreleased]` to `## [1.0.0] - <date>` with an empty `## [Unreleased]` above it; add the three cards,
  the failure isolation, the Arabic texts and the release files; read every line once against the code. `README.md`: it still says
  "documentation and specifications only, no code yet", in English and in the Arabic summary: replace the status, link the three READMEs,
  correct "Planned commands" and the `addons/` row. `docs/README.md`: "Where work stands". The date is corrected (T036) if the merge
  is on another day.
  Test: `TestReleaseFiles.test_changelog_has_1_0_0`
  Covers: FR-021.
  Evidence: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestReleaseFiles` -> before the change 1 error of 7 tests
  (`test_changelog_has_1_0_0`: no second title), after it 0 failed, 0 error(s) of 7 tests, clean log. The lines of the changelog were
  read against the code: two were out of date (the cards of both addons) and "Unpaid" in half days was missing. Also corrected: the first
  line of `docs/README.md` and `AGENTS.md` §5, which still said that there was no code. `make lint` clean
  (2026-12-25). `make test ADDON=hr_portal_eg` -> 0 failed of 429 tests, `make test ADDON=hr_portal_eg_leave` -> 0 failed of 352, clean
  logs; the attendance addon was not run again (T030).
- [X] T030 [US4] Coverage. `make coverage` (all addons) and `make coverage ADDON=<addon>` for each of the three; list uncovered lines with
  `venv/bin/coverage report -m --include='<addon>/*'` and add tests for lines of this spec. An addon below 90 % blocks the release. Write
  the four numbers in "Measured numbers".
  Test: the four coverage reports
  Covers: FR-022 (part), SC-006 (part).
  Evidence: 2026-12-25, on b1370ec. First `make test`: 0 failed, 0 errors of 1016 tests, clean log. Then, each "0 failed" with a clean log:
  `make coverage` 1016 tests, 99 % (1601 lines, 4 not covered); `ADDON=hr_portal_eg` 429 tests, 99 % (644, 4);
  `ADDON=hr_portal_eg_attendance` 227 tests, 100 % (322; the 8 release tests need the leave addon); `ADDON=hr_portal_eg_leave` 352 tests,
  100 % (635). The 4 lines are in `hr_portal_eg/models/hr_employee_access.py` (223, 224, 229, 248, spec 002); every line of spec 006 is
  covered, so no test was added. Each run had its own `TEST_DB`, `TEST_LOG`, port and `COVERAGE_FILE`.
- [X] T033 [US4] Close-out of the documents (no new code). (1) Sudo inventory: `grep -rn "sudo(" hr_portal_eg*/models hr_portal_eg*/controllers`
  against `plan.md`: spec 006 adds none. (2) Gaps: review G-L1-080 to G-L1-089, G-L1-101, G-L1-107 to G-L1-110 and G-L1-005, G-L1-020,
  one line each, with the index in `docs/gaps/README.md`. (3) `research.md`: every UNVERIFIED row is closed or has a gap; shared facts go to
  `docs/odoo19-reference.md`. (4) Every grep of the "Numbers register". (5) The "Requirement coverage" table against
  `grep -rn "def test_"`. (6) `spec.md` status: "Implemented, manual checks pending (T034, T035)". (7) `docs/translation-glossary.md` holds
  every new term; `docs/conventions.md` §9 has the commands that run. (8) `make i18n` changes no entry (`git diff` shows only dates; then
  restore the files).
  Test: `git diff --stat` lists the documents that changed
  Covers: documents of the Definition of done.
  Evidence: 2026-12-25. (1) `git diff main...HEAD` over the code without tests: no added or removed line with `sudo(`, `ir.rule` or
  `ir.model.access`. (2) Resolved: G-L1-080, G-L1-101, G-L1-107, G-L1-109 (005, 020, 083, 089 were already); open with a review
  line: 081, 082, 084 to 088, 108, 110; all 17 are in the index. (3) The last UNVERIFIED row (language list in the footer) was run over HTTP on a
  demo database and closed; 8 shared facts went to `docs/odoo19-reference.md`. (4) Every grep of the register: no wrong copy; the
  row of the geofence defaults and the cover size in `data-model.md` were corrected. (5) A script compared every test name of the
  coverage and design tables with the classes: none is missing. (6) Status set. (7) 7 terms added to the glossary; `docs/conventions.md` §9 names
  `-l ar`. (8) `make i18n` in a separate clone: only the two date headers of the 6 files change. `git diff --stat`: 12 documents. No code.
- [X] T019 [US4] Screenshots and the check-in GIF, made by the agent (G-L1-086, decided by the maintainer), on a fresh `make demo`, in
  `static/description/` of each of the four addons. Phone pictures: 360 x 800 points, 720 x 1600 pixels. The list was written before the new
  design and the addon `hr_portal_eg_suite`; this one is current. Core: `screenshot_dashboard.png`, `screenshot_profile.png`,
  `screenshot_contract.png`, `screenshot_dashboard_dark.png`, `screenshot_dashboard_ar.png`, `screenshot_profile_ar.png`,
  `screenshot_grant_access.png`. Attendance: `checkin.gif` (under 3 MB, 10 to 15 s), `screenshot_checkin.png`,
  `screenshot_checkin_rejected.png`, `screenshot_checkout.png`, `screenshot_checkin_ar.png`, `screenshot_geofence_form.png`,
  `screenshot_attendance_hr.png`. Leave: `screenshot_time_off.png`, `screenshot_time_off_form.png`, `screenshot_authorization.png`,
  `screenshot_time_off_ar.png`, `screenshot_approval.png`. Suite, the only addon that the store lists as an app: `checkin.gif`, the best of
  the pictures above, `screenshot_dashboard_desktop.png` and `screenshot_attendances.png`. PNG width at most 1200. Demo personas only, no
  real data.
  Test: T037
  Covers: FR-019 (part).
  Evidence: 2027-01-01, headless Chrome on a fresh `make demo DEMO_DB=hrp_pics` (clean log) whose clock stood on Wednesday 2026-12-30,
  because check-in is closed on a Friday. Two requests, two check-ins and one check-out were made as Mona and Youssef for the pictures.
  32 PNG files, 20 of them different (720 or 1200 wide, 41 to 113 KB), and one GIF (540 x 1200, 14.2 s, 410 KB) in two addons. Every picture was looked at:
  only demo names, the demo points of the work locations, no photo.
  The pictures were made on e802301; `main` after it (af0d3b5) changed only tests and documents.
- [X] T037 [US4] After T019: put the pictures in the four `README.rst` (`.. image::` with a path under `static/description/`) and `index.html`
  files and in `README.md`, and add to `TestReleaseFiles`: `test_at_least_two_screenshots`, `test_screenshot_width` (at most 1200),
  `test_checkin_gif` (exists, under 3 MB, 10 to 15 s), `test_page_images_exist` (every `src` and `.. image::` points to a file; only png,
  gif or jpeg).
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestReleaseFiles`
  Covers: FR-019.
  Evidence: 2027-01-01. Before the pictures: 7 failed of 12 tests (`test_at_least_two_screenshots`, `test_checkin_gif`,
  `test_page_images_exist`; `test_screenshot_width` had only the covers to measure). With them: 0 failed, 0 error(s) of 12, clean log. The
  four pages were looked at in Chrome at 1000 and 390 px, and the page of the suite in the Apps menu of Odoo: nothing scrolls sideways, no
  picture is missing. Found there: a dash and a curly quote are shown wrongly where nobody says that the page is UTF-8, so the pages write
  `&ndash;` and `&rsquo;`, and `test_readme_and_index` wants ASCII (4 failed before, 0 after). Largest page: 7.3 KB.
- [X] T031 [US4] Automated final gate, after T033 and T037; every number goes into "Measured numbers": `make lint`; `make test`;
  `make test TEST_TAGS=hpe_security`; `make test TEST_TAGS=hpe_release CHECK_ARGS=hr_portal_eg_attendance`; each addon alone
  (`make test ADDON=<addon>`); `make coverage`; `make demo`; `make demo-test`; `make reinstall-check`; `make test-ci` and `make demo-ci` when
  Docker is running, otherwise `NOT RUN` here and the CI result of the pull request. Nothing was published:
  `git ls-remote origin refs/heads/19.0 'refs/tags/v*'` prints nothing. No new code.
  Test: the commands above
  Covers: FR-022, FR-023, SC-006, SC-007, the automated lines of the Definition of done.
  Evidence: 2027-01-01, on ae78845 (the pictures of T037 with `main` at af0d3b5), 0 failed and a clean log everywhere:
  `make lint` 16 hooks passed; `make test` 1503 tests; `TEST_TAGS=hpe_security` 603; `TEST_TAGS=hpe_release` 14; alone: core 643,
  attendance 378, leave 458, `hr_portal_eg_suite` installs cleanly (it has no tests); `make coverage` 1503 tests, 99 % (2697 lines, 14 not
  covered); `make demo DEMO_DB=hrp_final_demo` clean; `make demo-test` 37; `make reinstall-check` OK; `DRY_RUN=1 make release-apps` lists
  `LICENSE`, `README.md` and the four addon folders, "nothing pushed"; `git ls-remote origin refs/heads/19.0 'refs/tags/v*'` prints nothing.
  `make test-ci` and `make demo-ci`: NOT RUN here, Docker was off. CI of the pull request ran both on ae78845: `test` 1503 tests, 0 failed;
  `demo` passed; `coverage` 99 %; `pre-commit` passed. The commits after it change documents, the
  READMEs (pictures of the computer and of the HR screens) and two style rules, each with its test (T035).
  First run, before specs 018 and 019: 2026-12-25, addon code of b1370ec, 1016 tests (451 security, 8 release), 0 failed.
- [X] T032 [US4] [STRONG] Dry run of the store branch: read `scripts/release_apps.sh` line by line; `DRY_RUN=1 make release-apps` lists exactly the
  three addon folders, `LICENSE` and `README.md`, and prints "nothing pushed"; `git ls-remote origin` is the same before and after. Never run
  `make release-apps` without `DRY_RUN=1`, never push, create no tag: the script writes to the remote, and the tag belongs to T036.
  Test: `DRY_RUN=1 make release-apps`
  Covers: FR-023, US4 scenario 3.
  Evidence: 2026-12-25, on d17f0d3, before T031, because the dry run needs no picture; run again on 2027-01-01 with the four addons (T031). `DRY_RUN=1 make release-apps` lists
  `LICENSE`, `README.md` and the three addon folders, nothing else, and prints "nothing pushed"; the four trees are identical to HEAD.
  `git ls-remote origin` (14 refs) and the local refs are the same before and after; no `19.0`, no tag. The script was read line by
  line. Guard broken once: in a clone without a remote, on a copy whose `git push` only prints, the `exit 0` of the `DRY_RUN` block was
  removed: with `DRY_RUN=1` the copy reached the push line; with the block whole it stopped before it. Found: `DRY_RUN=true` was not a
  dry run (G-L1-127). Fixed the same day on the maintainer's decision: `bash scripts/tests/test_release_apps.sh` (a fake `git`) failed
  for 7 wrong values before the fix and passes for all 10 values after it; `DRY_RUN=1 make release-apps` still lists the same five.
- [X] T034 [US4] [MANUAL] The maintainer runs `quickstart.md` §1 to §4 on a fresh `make demo`, in English and Arabic, with a stopwatch for the two
  times: the three values are read within 3 seconds (SC-001), the page opens in under 2 seconds (SC-002).
  Test: the maintainer's note
  Covers: SC-001, SC-002 (time), SC-005, user stories 1 to 3 by hand.
  Evidence: closed on 2027-01-01 by decision of the maintainer. Run by the agent, not by a person: §2 to §4 in Chrome on a copy of a fresh demo
  database, its clock on a working day (2026-12-30), as Mona, Youssef, Karim, Hala, Ahmed, Sara, Omar, a visitor and the administrator. Every step
  gave the expected result; §4 step 4 and `make demo-test` ran in T031. SC-002: `/my/ess` opened in 151 to 163 ms, six times, browser and server on one
  computer. The steps of §2.6 used the RPC calls of the settings page, not its buttons. Two texts of the quickstart were old and are corrected: the card
  after a check-out (§2.1), and the administrator first needs the demo company (§2.6). NOT MEASURED: SC-001, the three seconds of a person who reads.
- [X] T035 [US2] [MANUAL] The maintainer looks at every page of release 1.0 at 360 px and from 992 px, in English and Arabic, with the MANUAL rows of
  the design checklist, and reads the Arabic texts as a native speaker (G-L1-085; the days and hours of G-L1-110).
  Test: the maintainer's note
  Covers: FR-016, SC-004, US2 scenarios 1 to 4 by hand.
  Evidence: closed on 2027-01-01 by decision of the maintainer, who had checked release 1.0 by hand before (notes: spec 019 T036 and T037, 2026-12-31). Run by
  the agent: 10 pages (`/my`, dashboard, profile, contract, department, attendance, time off list, form, authorization, detail) at 360, 992 and 1280 px in
  English and Arabic, 60 in all. Measured: no sideways scroll, nothing outside the page, no broken picture, right to left in Arabic, two cards per row on
  the phone and three from 992 px, three tiles per row, buttons, fields and links at least 44 px high on our pages (the avatar on `/my` is Odoo's, 26 px), no
  English word of ours in Arabic. The pictures at 360 px and six pages at 1280 px were looked at, and the Arabic was read: the forms of days and hours are right.
  Seen and fixed the same day, on the maintainer's word: "Choose a time" lost its last letter at 360 px in English (101 px of text in 97, now 105), and the
  last day of the week touched the line above "Total" (now 8 px, like the other days). Tests first, both failed without the rule:
  `TestTimeOffDesign.test_narrow_select_has_room_for_its_text`, `TestAttendanceAssets.test_last_day_keeps_its_space`. Measured and seen in English and
  Arabic at 360 and 1280 px, and dark in English at 360 px. The whole run after it: see the pull request.
  NOT DONE: a reading of every Arabic text by a native speaker for this task.
- [X] T036 [US4] [MANUAL] After the review and the merge into `main`, only on the author's written request: create the annotated tag `v1.0.0`
  on the release commit, and decide on publication. `CHANGELOG.md` has the date since the pull request of T037 (2027-01-01): when that pull request is
  merged on another day, correct the date in it before the merge. Push, `make release-apps` and "Scan" in the
  Apps dashboard are three separate approvals.
  Test: `git tag -l v1.0.0`
  Covers: FR-021 (tag), FR-023.
  Evidence: 2027-01-01, on the maintainer's request. `git tag -l v1.0.0` -> `v1.0.0`; it is an annotated tag ("Release 1.0.0") and
  `git rev-parse v1.0.0^{commit}` -> `f9aed33`, the merge of pull request 12 into `main`. `git ls-remote origin` shows the same tag and the store branch
  `19.0` (`02be15b`). The date in `CHANGELOG.md` is the day of the merge.

## Dependencies and order

- T001 -> T002 -> T003. T004 and T005 after T002, in parallel. T006 and T007 after T004 and T005. T008 after T002.
- T017 after T006 -> T018.
- T009 -> T012 -> T013 -> T014, T015 (in parallel). All of them after T018: every text is final. T016 any time after T008.
- T020 after the code. T021 to T027 in parallel, T028 committed after them, T029 after T028, T030 after T029, T033 after T030.
- T019 after T018, best after T015 for the Arabic pictures -> T037. T031 after T033 and T037. T032 after T031.
- T034 and T035 (MANUAL) after T015. T036 (MANUAL) is the last: after the review, the fixes and the merge.
- T019 and T037 came after specs 018 and 019, because those changed the pages.

## Requirement coverage (keep in step with the tests)

Names without a class in a row belong to the class before them. "exists" = already on `main`.

| Requirement | Tasks | Tests (class.method) |
|---|---|---|
| FR-001 cards, order, two per row | T001, T002, T006 | `TestDashboardItems.test_sorted_by_sequence_then_key`, `TestPortalShell.test_cards_two_per_row_and_tone_class` (exist), `TestDashboardCards.*`, `TestReleaseDashboard.test_cards_order` |
| FR-002 no empty card section | T001 | `TestPortalShell.test_no_card_container_without_cards` (exists), `TestDashboardFailures.test_card_failure_isolated` |
| FR-003 balance card or none | T005, T006 | `TestLeaveCards.test_balance_card_positive`, `test_no_balance_card_when_none`, `TestReleaseDashboard.test_without_annual_type`, `TestAnnualBalance.*` (exists) |
| FR-004 balance tones | T005 | `TestLeaveCards.test_balance_card_positive`, `test_balance_card_without_allocation_is_zero`, `test_balance_card_negative_is_danger`, `test_balance_card_rounding` |
| FR-005 attendance card | T004 | `TestStatusCardAndTile.test_card_not_checked_in`, `test_card_checked_in_today`, `test_card_checked_in_yesterday_has_date`, `test_card_after_check_out_is_not_checked_in` (exist), `test_card_without_timezone` |
| FR-006 pending card | T005 | `TestLeaveCards.test_pending_card_counts`, `test_pending_card_tones` |
| FR-007 links to existing pages | T002, T006 | `TestDashboardCards.test_card_with_bad_url_dropped`, `TestReleaseDashboard.test_every_dashboard_link_returns_200` |
| FR-008 no money, no other person | T003, T004, T006 | `TestReleaseDashboardWage.test_wage_never_on_dashboard`, `TestDashboardSecurity.test_other_company_sees_only_own_cards`, `TestStatusCardAndTile.test_card_shows_only_own_attendance` (exists), `test_card_has_no_position` |
| FR-009 cards never raise | T001, T004, T005 | `TestDashboardFailures.*`, `TestStatusCardAndTile.test_card_failure_is_isolated`, `test_card_never_raises_without_location` (exists), `TestLeaveCards.test_each_card_is_isolated` |
| FR-010 tiles, order, three per row | T002, T006 | `TestDashboardItems.*`, `TestPortalShell.test_tiles_order_and_links` (exist), `TestReleaseDashboard.test_tiles_order` |
| FR-011 only installed addons | T006 | `TestPortalEmployee.test_hooks_return_empty_lists` (exists); `make test ADDON=hr_portal_eg` runs without the other two addons |
| FR-012 empty state | T001 | `TestPortalShell.test_empty_state_texts` (exists), `TestDashboardFailures.test_tile_failure_shows_empty_state` |
| FR-013 catalogs complete | T009, T012 to T015 | `TestTranslations.*` in the three addons |
| FR-014 browser messages translated | T014, T015 | `TestBrowserMessages.*` in the two addons |
| FR-015 glossary | T012 to T015 | `TestTranslations.test_terms_follow_glossary` |
| FR-016 360 px and right to left | T008, T016, T035 | `TestDashboardDesign.*`, `TestLogicalProperties.*`, `TestPortalShell.test_assets_compile` (exists); the look is MANUAL T035 |
| FR-017 personas ready | T017, T018 | `TestDemoData.*`, `TestProfileDemo.*`, `TestTimeOffDemo.*` (exist), `TestAttendanceDemo.*`, `TestPersonaDashboards.*` (need demo data: `make demo-test`) |
| FR-018 stable ids | T018 | `TestDemoData.test_xml_ids_stable` (exists) |
| FR-019 README, page, icon, pictures | T021 to T028, T019, T037 | `TestReleaseFiles.*` |
| FR-020 honest about location | T023, T026, T028 | `TestReleaseFiles.test_attendance_docs_are_honest` |
| FR-021 changelog, version, tag | T028, T029, T036 | `TestReleaseFiles.test_manifest`, `test_changelog_has_the_version`; the tag is MANUAL T036 |
| FR-022 coverage, CI, reinstall | T020, T030, T031 | `make coverage ADDON=<addon>`, `make reinstall-check`, CI (commands, not test methods) |
| FR-023 no publication without approval | T031, T032, T036 | `git ls-remote` and `DRY_RUN=1 make release-apps` (a rule for people: no test method can prove it) |
| FR-024 hooks and page closed | T003 | `TestDashboardSecurity.*`, `TestPortalShellSecurity.test_anonymous_redirected_to_login`, `test_customer_redirected_with_notice`, `test_mid_session_revoke`, `test_dashboard_isolation` (exist) |
| SC-001 read within 3 seconds | T034 | MANUAL only: it needs a person and a phone |
| SC-002 under 2 seconds, queries do not grow | T007, T034 | `TestReleaseDashboardQueries.*`; the time is MANUAL T034 |
| SC-003 100 % translated | T012 to T015 | `TestTranslations.test_no_empty_translation`, `test_same_entries_as_template` |
| SC-004 no sideways scroll | T016, T035 | `TestLogicalProperties.*`; the look is MANUAL T035 |
| SC-005 no manual setup | T017, T034 | `TestPersonaDashboards.*`; the quickstart is MANUAL T034 |
| SC-006 coverage 90 %, no failure, CI | T030, T031 | the numbers in "Measured numbers" (not a test) |
| SC-007 reinstall is clean | T020, T031 | `make reinstall-check` (not a test method) |
| SC-008 no money on a card | T006 | `TestReleaseDashboardWage.test_wage_never_on_dashboard` |

## Design rules checklist

Source: `docs/design/design-guide.md` (sections 1 to 8). Tests marked "exists" are on `main`; the others come with the task named.

| # | Rule | Checked by |
|---|---|---|
| D-01 | Bootstrap variables only: no hex colour, no `--bs-` prefix, no `.btn-secondary` (section 1) | `TestProfileDesign.test_scss_rules` (exists) |
| D-02 | A card is white; the tone colours the dot and the subtitle, `danger` also the value; no coloured side border (section 2, decision 9) | T008 `test_every_tone_has_a_style`, `test_no_coloured_side_border`; MANUAL T035 |
| D-03 | Two cards per row on phones, a last odd card on the full row, one row from 992 px (section 2) | `test_cards_two_per_row_and_tone_class` (exists); MANUAL T035 |
| D-04 | Three tiles per row on every width, in one white panel (section 2) | `TestPortalShell` (exists); MANUAL T035 |
| D-05 | Card order: balance 10, pending 20, attendance 30 (section 8, decision 2) | T006 `test_cards_order` |
| D-06 | The text is clear without the colour (section 2) | T004, T005: every state has its own text |
| D-07 | Empty state: `fa-info-circle`, bold title, one sentence, no button (section 2) | `test_empty_state_texts` (exists) |
| D-08 | Icons of section 5, decorative ones with `aria-hidden` | T006 `test_tiles_order`, tile tests of 003 to 005 (exist) |
| D-09 | Logical classes and properties only (section 6) | T016 |
| D-10 | Names and data in `<bdi>` (section 6) | T001 `test_card_text_in_bdi`, T016 |
| D-11 | Every button, field and navigation link at least 44 px high (section 4) | MANUAL T035 |
| D-12 | No sideways scroll at 360 px, English and Arabic; mirrored layout (sections 6, 7) | MANUAL T035 |
| D-13 | Dark mode is not in 1.0 (section 7, row 006); changed later: spec 019 builds it | nothing to build |

## Numbers register

A number written in more than one place. Change it only after its grep; fix every hit. "Places" means
`specs/006-dashboard-release-1-0 docs CHANGELOG.md README.md` and the three addons.

| Number | Meaning | Authoritative place | Copies (grep) |
|---|---|---|---|
| 80 | query bound of the dashboard | `HPE_DASHBOARD_MAX_QUERIES` (T001) | `grep -rn "MAX_QUERIES\|80 SQL\|bound 80" ` in the places |
| 20 | query guard of the shell (spec 002) | `HPE_SHELL_MAX_QUERIES` in `test_portal_shell.py` | `grep -rn "HPE_SHELL_MAX_QUERIES"` in the places |
| 10, 20, 30 | sequences of the cards | `data-model.md` §1.1 | `grep -rn "sequence.*\(10\|20\|30\)"` in the places |
| 3 and 5 | cards and tiles of release 1.0 | `data-model.md` §1 | `grep -rniE "three cards\|3 cards\|five tiles\|5 tiles"` in the places |
| 21, 17 | allocated days in the demo, Mona's balance | `hr_portal_eg_leave_demo.xml`, `TestTimeOffDemo` | `grep -rnwE "21\|17" ` with "days" in the places |
| 3 | closed demo attendances of Mona and of Youssef | `hr_portal_eg_attendance_demo.xml` | `grep -rn "closed attendances"` in the places |
| 8 | persona logins | brief §13 | `grep -rniE "eight (logins\|people)"` in the places |
| 90 % | lowest coverage | `fail_under` in `.coveragerc` | `grep -rn "90 \?%"` in the places |
| `19.0.1.0.0`, `1.0.0` | versions | the three manifests, `CHANGELOG.md` | `grep -rn "19\.0\.1\.0\.0\|1\.0\.0"` in the places |
| 128 x 128, 1200 x 630 | icon and cover | `data-model.md` §5 | `grep -rn "128 x 128\|1200 x 630"` in the places |
| 150 m, 50 m, 120 s | geofence defaults; the README names only the 120 s | spec 004, `models/hr_work_location.py` | `grep -rnwE "150\|120" hr_portal_eg_attendance/README.rst hr_portal_eg_attendance/static/description` |

## Measured numbers (fill from real output; the reviewer re-measures)

| Number | Value | Command | Date |
|---|---|---|---|
| Before this spec: tests of all addons / `hpe_security` | 929 / 445 | `specs/005-time-off/tasks.md` | 2026-12-24 |
| Tests of all addons / `hpe_security` / `hpe_release` | 1503 / 603 / 14 (2026-12-25: 1016 / 451 / 8); T035 adds two tests | T031 | 2027-01-01 |
| Tests alone: core / attendance / leave; `make demo-test` | 643 / 378 / 458; 37; T035 adds one to attendance and one to leave | T031 | 2027-01-01 |
| Queries of `GET /my/ess`, 1 and 25 attendances and requests | 27 / 27 (warm request) | T007 | 2026-12-24 |
| Entries of `ar.po`: core / attendance / leave | 118 / 78 / 106 | T013, T014, T015 (`make i18n`) | 2026-12-25 |
| Coverage: core / attendance / leave / total | 99 % / 99 % / 99 % / 99 % | T031 | 2027-01-01 |
| Time to open the dashboard, demo database | 151 to 163 ms, browser and server on one computer | T034 | 2027-01-01 |

## Definition of done (spec 006 / release 1.0)

- [X] Every task above that is not `[MANUAL]` is ticked with evidence and its `Test:` command passed.
- [X] `/my/ess` shows 0 to 3 cards and the tiles of the installed addons; no empty section; no card with money; the hooks refuse RPC.
- [X] A failing contributor breaks no page (T001, T004, T005); a database error still reaches Odoo.
- [X] The Arabic catalogs of the three addons are complete, browser messages included; `TestTranslations` is green.
- [X] `make demo` is clean and `make demo-test` is green.
- [X] README, `index.html`, icon and cover exist for each addon; the attendance addon says that location can be faked and needs HTTPS or localhost.
- [X] `CHANGELOG.md` has `[1.0.0]`; the manifests are `19.0.1.0.0`; `README.md` no longer says that there is no code.
- [X] Coverage is at least 90 % per addon; `make lint`, `make test` and `make reinstall-check` are clean; CI is green on the pull request.
- [X] The sudo inventories match the code: spec 006 adds no `sudo()`, no access row and no record rule.
- [X] The gaps G-L1-080 to G-L1-089, G-L1-101, G-L1-107 to G-L1-110 and G-L1-127 were reviewed; the measured numbers are filled.
- [X] Nothing was pushed to `19.0`, no tag was created and nothing was published without the author's written approval.
- [X] [MANUAL] The quickstart passed on a fresh `make demo` database in English and Arabic (T034; run by the agent, SC-001 not measured).
- [X] [MANUAL] Every page was checked at 360 px and from 992 px in both languages (T035; run by the agent). The reading by a native speaker was closed by
  decision of the maintainer.
- [X] The screenshots and the GIF exist (T019, T037; 2027-01-01).
- [X] [MANUAL] The tag `v1.0.0` exists on `main` (T036; 2027-01-01, `f9aed33`).
