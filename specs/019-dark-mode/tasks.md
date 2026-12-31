# Tasks: dark mode

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md). Branch `019-dark-mode`.

Format: `- [X] T001 [US1] Description with exact file path`. `[MANUAL]` = needs a person. Write the test first, see it fail, implement, run
the `Test:` command, then `make test ADDON=hr_portal_eg` and `make lint`. Commands run from the root of the worktree with their own database
(`TEST_DB=hrp_dark_test`) and ports (`--http-port=8161 --gevent-port=8171`). No task here is `[STRONG]`: no access rule, `sudo()`, lock or
download is touched.

- **Preflight (no tick).** Each name must print one file:

  ```bash
  for n in _hpe_account_header_values portal_hpe_header_brand HpeAccessHttpCommon o_hpe_brand_logo; do grep -rlw "$n" hr_portal_eg | head -1; done
  ```

## Phase 1: the colours (US1, US3)

- [X] T001 [US3] `hr_portal_eg/static/src/scss/hpe_theme.scss` in `web.assets_frontend` (plan.md, Design): the dark variables and the
  overrides of research.md §3, the field edges and the focus outline. Tests in `hr_portal_eg/tests/test_theme.py`: `TestThemeColours`
  (no colour outside the theme file in the styles, templates and scripts of the three addons, the PDF template excepted; the two dark
  blocks of the compiled stylesheet are the same) and `TestThemeContrast` (research.md §4, light and dark).
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestThemeColours,/hr_portal_eg:TestThemeContrast`
  Covers: FR-007, FR-008, FR-009, SC-001.
  Evidence: the `Test:` command on `hrp_dark_test` -> before the theme file 5 failed and 3 errors of 10 tests (no file, white page);
  after it 0 failed of 10 tests, clean log; `make lint` passed. The whole addon: see T003. 2026-12-26

## Phase 2: where it applies, and the button (US1, US2, US3)

- [X] T002 [US1] [US3] `hr_portal_eg/views/portal_theme_templates.xml`: the marker on the pages of the scope table and for those persons
  only. Tests `TestThemeScope`: marker on `/my/ess`, its pages, `/my`, `/my/security` for an employee with access; none for a customer, an
  employee without access, an internal user, the login page, `/my/account`, a page drawn by `website`, the PDF; no added query.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestThemeScope`
  Covers: FR-001, FR-002, FR-003, FR-010, SC-002, SC-004.
  Evidence: the `Test:` command on `hrp_dark_test` -> 0 failed of 7 tests, clean log. Template and tests were written together, so
  the tests were shown to bite afterwards: with the condition forced to `False` the employee's pages failed (7 pages and the revoke test),
  forced to `True` customer, no access, internal user, login, `/my/addresses`, 404 and `website` failed; then restored. `website` is
  simulated (`website` in the rendering context); the app itself was not installed. `make lint` passed. 2026-12-26
- [X] T003 [US2] The button and the inline script in the same template, `static/src/interactions/theme_toggle.js`. Tests `TestThemeButton`
  (name in English and Arabic, `aria-pressed`, a real `<button>`, hidden without JavaScript, script before the content, 44 px in the
  stylesheet) and `tests/test_theme_script.py::TestThemeScript`, which runs both scripts in Node.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestThemeButton,/hr_portal_eg:TestThemeScript`
  Covers: FR-004, FR-005, FR-006.
  Evidence: the `Test:` command with the other theme classes on `hrp_dark_test` -> 0 failed of 30 tests, clean log;
  `make test ADDON=hr_portal_eg` -> 0 failed of 592 tests, clean log; `make lint` passed. Also tried on a throw-away database with
  `website` installed (dropped after): install and upgrade exit 0 with no warning, and `/my/ess`, `/my`, `/my/security` of a portal employee
  had no marker, script or button. 2026-12-27

## Phase 3: look at it (US1, US3)

- [X] T004 [US3] Pictures of the pages in light and dark, English and Arabic, desktop and 360 px, in `.tools/dark-preview/` (not in git),
  from a demo database `hrp_dark_demo`; a script measures the contrast of every visible text and field edge on those pages in dark and
  light. Fix what it finds.
  Test: `sh .tools/dark-preview/run.sh` with the demo server on port 8160 (the script is not part of the repository)
  Covers: SC-003.
  Evidence: the last run on `hrp_dark_demo` -> 94 views, 3414 texts, field edges and icons measured, 0 views below AA, lowest text contrast
  4.53 in light and in dark, no view wider than the screen; keyboard reaches the button (2 px ring), Enter changes and stores the choice,
  44 by 44 px; without JavaScript the device decides; print stays light; the login page has no marker. It found white card bodies, the
  footer language button at 2.24:1, the button wrapping under the photo at 360 px and light surfaces on `/my` and the password page; the
  new tests in `test_theme.py` failed first and pass after the fix. `make test ADDON=hr_portal_eg` afterwards -> 0 failed of 595 tests,
  clean log. 2026-12-27
- [X] T005 [US1] `docs/design/design-guide.md` §1 and §7 (the theme file; dark mode is built), `specs/019-dark-mode/quickstart.md`.
  Covers: FR-007.
  Evidence: design guide §1 and §7 edited (§8 lists the maintainer's accepted conflicts, nothing to add); `quickstart.md` has 10 steps;
  `make lint` passed. 2026-12-27
- [ ] T006 [MANUAL] [US1] [US2] The maintainer walks `quickstart.md` on a computer and a phone.
  Covers: SC-003.
  Evidence: (fill)

## Phase 3b: the header menu and the footer (design A, US2, US4)

The maintainer chose design A on 2026-12-27. It replaces the button of T003; the boot script and the stored value stay. New texts take
their English or Arabic form from the language of the page until T008. Tests are in `hr_portal_eg/tests/test_account_menu.py`,
`test_theme.py` and `test_theme_script.py`; old tests of spec 018 change only where the design changes them (research.md §8).

- [X] T011 [US4] One round button and the employee's menu: `hr_portal_eg/views/portal_templates.xml`, `models/hr_employee.py` (job title),
  `static/src/scss/hpe_portal.scss`.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestAccountButton,/hr_portal_eg:TestAccountMenu`
  Covers: FR-012, FR-013.
  Evidence: before the code, the new classes of T011 to T014 gave 19 failures and 27 errors of 34 tests. After it,
  `make test` of the three addons on `hrp_dark_test` -> no failure in `hr_portal_eg` (616 tests), these classes included. `make lint` passed. 2026-12-27
- [X] T012 [US4] Language in both menus, from Odoo's list and links.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestAccountLanguage`
  Covers: FR-014.
  Evidence: as T011: `make test` of the three addons on `hrp_dark_test` -> no failure in `hr_portal_eg` (616 tests), these classes included.
  In the browser the Arabic link opened the same page right to left. 2026-12-27
- [X] T013 [US2] Appearance (Light, Dark, Auto) in the menu in place of the button of T003: `views/portal_theme_templates.xml`,
  `static/src/interactions/theme_choice.js`.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestThemeChoice,/hr_portal_eg:TestThemeScript`
  Covers: FR-002, FR-004, FR-005, FR-006.
  Evidence: as T011: `make test` of the three addons on `hrp_dark_test` -> no failure in `hr_portal_eg` (616 tests), these classes included.
  In the browser, by keyboard only: Light (Enter), Dark (Space) and Auto set, stored and removed the choice; Escape closed the menu and the
  focus came back to the button. 2026-12-27
- [X] T014 [US4] The one-line footer of a portal user.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestAccountFooter`
  Covers: FR-015.
  Evidence: as T011: `make test` of the three addons on `hrp_dark_test` -> no failure in `hr_portal_eg` (616 tests), these classes included.
  The login page of Odoo 19 has no footer (research.md §8). 2026-12-27
- [X] T015 [US4] Pictures of the open menu and the footer (light and dark, English and Arabic, desktop and 360 px; Mona, Omar, Sara) with
  the measurement of T004; `quickstart.md`, `plan.md`, design guide.
  Test: `sh .tools/dark-preview/run.sh menu <database> <address>` with a demo server on a port of its own
  Covers: FR-016, SC-003.
  Evidence: `sh .tools/dark-preview/run.sh menu hrp_dark_menu http://localhost:8162` -> 24 open menus (Mona, Omar, Sara),
  744 values, 0 failures, lowest text contrast 6.24, rows at least 44 px, button 44 by 44 px, footer on one line, nothing wider than the
  screen. The page run again -> 94 views, 3304 values, 0 failures, 4.53. They found the stylesheet not compiling (`min()` in SCSS; the
  contrast tests now fail on that) and the Arabic footer on two lines, both fixed. 2026-12-27
- [X] T016 [US4] The welcome line of the dashboard names the job only (spec.md, decision 12): `hr_portal_eg/views/portal_templates.xml`.
  `_hpe_portal_header_values` keeps its four values: they are a contract of spec 001.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg.test_welcome_values,/hr_portal_eg.test_company_in_its_own_line`
  Covers: the maintainer's note of 2026-12-27; replaces a part of FR-026 of spec 018.
  Evidence: before the change 3 failed of 2 tests (with subtests); after it the whole core addon in three parallel parts, 616 tests, 0 failed
  (the 12 tests of the theme colours and contrast ran on the installed database: a copy has no files of the assets). `make lint` passed. 2026-12-27

- [X] T017 [US4] The welcome box without the company (spec.md, decision 13): `hr_portal_eg/views/portal_templates.xml`, `hpe_portal.scss`.
  Test: `test_welcome_values`, `test_job_in_its_own_line`, `test_company_b_header`, `TestLogicalProperties`
  Covers: the maintainer's note C-38 of 2026-12-27.
  Evidence: 2026-12-27. All tests of the core addon with the gate below; on the demo the box says "بوابة الموظف", the greeting and the job.
- [X] T018 The demo location "Minya" (C-37): `hr_portal_eg/data/hpe_demo_companies.xml`. The record is `noupdate`: an older demo database keeps the old name.
  Test: `make demo-test`
  Covers: the maintainer's note C-37 of 2026-12-27.
  Evidence: 2026-12-27. `make demo-test`: 0 failed of 37.
- [X] T019 A balance goes down with the approval (spec.md, decision 14): `hr_portal_eg_leave/models/hr_employee.py`, `hr_employee_dashboard.py`, `views/portal_templates.xml`.
  Test: `TestBalances`, `TestAnnualBalance`, `TestDashboardCard`, `test_pending_days_on_the_page_and_the_form`, `test_pending_days_cannot_be_asked_for_twice`
  Covers: the maintainer's note C-39 of 2026-12-27; resolves G-L1-081.
  Evidence: 2026-12-27. Gate of T017 to T019 on clones of one fresh database: 1389 tests of the three addons (623, 398, 368), clean logs, coverage 99 / 100 / 100 %. Two old tests had the
  old number (`test_same_number_everywhere`, `test_cards_of_each_persona` of the demo): changed, then 0 failed of 21 and of 37. `make lint` clean.
- [X] T020 Time off cannot cover worked time, with a warning for HR (spec.md, decision 15): `hr_portal_eg_leave/models/hr_leave.py`, `hr_employee.py`, `views/hr_leave_views.xml`.
  Test: `TestAttendedDays`
  Covers: the maintainer's note C-40; FR-027 of spec 005.
  Evidence: 2026-12-27. Gate on clones of one fresh database: leave 413 tests, attendance 368, 0 failed, clean logs; `make lint` clean. The core addon was not changed, so its tests did not run again.
  On the demo as Mona, undone afterwards: a full day after a check-in at 08:00 refused; the afternoon asked for at 11:00 accepted, approved with 0.5 day, check-out still possible; the same at 13:30 refused.
- [X] T021 An authorization is asked for ahead (spec.md, decision 16): `hr_portal_eg_leave/models/res_company.py`, `res_config_settings.py`, `hr_employee.py`, `views/`.
  Test: `TestAuthorizationNotice`
  Covers: the maintainer's note C-41; FR-026 of spec 005.
  Evidence: 2026-12-27. The gate of T020. Six tests failed first, because the hours were compared in the timezone of the schedule: now the moment that Odoo stores is compared. On the demo at 11:00: 11:30 refused
  ("The first one can start at 12:00."), 13:00 accepted, yesterday refused.
- [X] T022 Casual and sick leave in half days (spec.md, decision 17): `hr_portal_eg_leave/demo/hr_portal_eg_leave_demo.xml` (`noupdate`: an older demo database keeps full days).
  Test: `make demo-test`
  Covers: the maintainer's note C-42.
  Evidence: 2026-12-27. `make demo-test`: 0 failed of 37. The demo database of the hand check was changed by hand.
- [X] T023 Closed days in the calendar (spec.md, decision 18): `hr_portal_eg_leave/models/hr_employee.py`, `res_company.py`, `views/`, `static/src/interactions/time_off_preview.js`.
  Test: `TestOpenDays`, `test_hidden_dates_do_not_stop_the_form`, `test_first_days_of_the_calendars`
  Covers: the maintainer's note C-43; FR-028 of spec 005; resolves G-L1-064.
  Evidence: 2026-12-27. Gate on clones of one fresh database: leave 425 tests, attendance 368; two translation tests failed first (the new line had no Arabic), after it was filled their class and the
  new tests passed again (18). `make demo-test`: 0 failed of 37. Coverage 100 / 100 %, `make lint` clean, clean logs. The core addon was not changed, so its tests did not run again. On the demo at
  18:15 the calendar of the three dates begins tomorrow, in English and Arabic; with the clock on the next working day, undone afterwards: the second half accepted at 12:00 after a check-in, refused at 13:15.
- [X] T024 Past days for a type, and no line about today on the form (spec.md, decisions 18 and 19): `hr_portal_eg_leave/models/hr_leave_type.py`, `hr_employee.py`, `views/`, `demo/`, `time_off_preview.js`.
  Test: `TestOpenDays`, `test_first_days_of_the_calendars` of `TestPreviewScript`, `make demo-test`
  Covers: the maintainer's note C-44; FR-028 of spec 005.
  Evidence: 2026-12-27. Gate on clones of one fresh database: leave 426 tests, attendance 368, `make demo-test` 37, 0 failed, clean logs; coverage 100 / 100 %, `make lint` clean. The core addon was not
  changed, so its tests did not run again. The demo database of the hand check was updated, with 7 days for sick leave set by hand (`noupdate`).
- [X] T025 [STRONG] The own document opens from the page of the request (spec.md, decision 20): `hr_portal_eg_leave/controllers/portal.py`, `models/hr_employee.py`, `views/portal_templates.xml`.
  Test: `test_own_document_opens`, `test_other_types_are_saved_not_shown`, `test_document_only_of_its_own_request` and the loops over all routes of `TestTimeOffSecurity`
  Covers: the maintainer's note C-45; resolves G-L1-066 for time off.
  Evidence: 2026-12-27. Gate on clones of one fresh database: leave 433 tests, attendance 368, `make demo-test` 37; coverage 100 / 100 %, `make lint` clean, clean logs. The core addon was not changed, so its tests did not run again.
  On the demo the picture of a real request opened for its employee (200, `image/png`), another employee got 404.
- [X] T026 The label "Past days" for who approves (spec.md, decision 21): `hr_portal_eg_leave/models/hr_leave.py`, `views/hr_leave_views.xml`.
  Test: `TestPastLabel`
  Covers: the maintainer's note C-46.
  Evidence: 2026-12-27. The gate of T025: `test_form_list_and_cards` failed first, because the user of the test had no right on time off; it is now the approver of the employee, and that part of the tests
  ran again with 0 failed. Pictures of the cards, the list and the form as Hala, in Arabic: the label moved from the type to the name of the employee, because the dates left the card.

- [X] T027 The app `hr_portal_eg_suite` (spec.md, decision 22): the addon, Makefile, `docker/docker-compose.ci.yml`, the release, reinstall and image scripts.
  Test: `TestReleaseFiles`, `make reinstall-check`, `make demo-test`, `DRY_RUN=1 scripts/release_apps.sh`
  Covers: the maintainer's note C-47.
  Evidence: 2026-12-30. `make test ADDON=hr_portal_eg` 624 tests, `make demo-test` 37, 0 failed, clean logs; `make reinstall-check` OK with the four addons; `make lint` clean; the dry run
  of the release script holds the four folders, LICENSE and README. Tried in a throw-away database: an installed app without the time off addon, updated to a version that needs it, installed it. The code of
  the attendance and leave addons was not changed, so their tests did not run again. Not tried: Docker, and hiding the other addons on the store.

- [X] T028 One week at a time on the attendance page, and "Back" above the forms (spec.md, decisions 23 and 24): `hr_employee.py`, `hr_employee_shifts.py`, `attendance_weeks.js`, the templates.
  Test: `TestPageValues`, `TestWeeksScript`, `TestAttendancePage`, `make test` of the three addons, `make demo-test`
  Covers: the maintainer's notes C-49 and C-50.
  Evidence: 2026-12-30. Core 624 tests, attendance 375 and time off 433 in parallel parts; the 5 failures of the first runs (glossary, a word in two style files, the sudo
  inventory, one query too many) were fixed and their parts ran again: attendance 222 and core 173 tests, then 0 failed. `make demo-test` 37, `make lint` clean. Pictures of the page
  and the form in Arabic at 390 and 1280 px, light and dark: nothing scrolls sideways. A swipe was tried only by the script test, not on a phone.

- [X] T029 No days off in the weeks, the round arrow, the font Cairo (spec.md, decisions 23 to 25): `hr_employee.py`, `hpe_portal.scss`, `static/fonts/cairo/`, the templates.
  Test: `TestPageValues`, `TestArabicFont`, all tests of the attendance addon, the style, page and text tests of the other two
  Covers: the maintainer's notes C-49 to C-51.
  Evidence: 2026-12-30. Attendance 377 tests (all), core 191 and time off 166 (style, page and text tests), 0 failed; `make lint` clean. The other tests of core and time off did not run again:
  their Python code was not changed. Pictures at 390 and 1280 px, Arabic in Cairo, English as before, dark too: nothing scrolls sideways.
- [X] T030 Two test passes on the demo at the same time, one as employees and one as HR; the small findings are fixed.
  Covers: C-52 to C-54. The findings that change a rule wait for the maintainer (C-55).
  Evidence: 2026-12-30. All 1,427 tests of the three addons in six parts: 2 failed (the shape of a row, one Arabic term), corrected, their classes ran again with 0 failed. Pager,
  double click, console, labels of HR tried in Chrome; seven number settings refuse values out of range. Not tried: real phones, password change, public holidays, flexible schedules.
- [X] T031 The maintainer's answers to the findings: work locations by company, coordinates for HR, withdrawing sick leave for past days, two texts gone.
  Covers: C-56, decisions 26 to 28. F-6 and F-9 stay open (C-55).
  Evidence: 2026-12-30. All 1,430 tests of the three addons in six parts: 1 failed (it looked for the removed line), corrected, its class ran again with 0 failed. The rights and the
  withdrawal tried on the demo database as hala, karim and mostafa.
- [X] T032 Authorizations for this month only, and closed one hour after their start when nobody approved them.
  Covers: C-57, decisions 29 and 30.
  Evidence: 2026-12-30. All 1,438 tests of the three addons in six parts: 1 failed (a comment that the sudo inventory asks for), corrected, its class ran again with 0 failed;
  37 tests on the demo data, 0 failed. The job tried on the demo database with a waiting authorization, then rolled back.
- [X] T033 Authorizations for today and the next working day; requests of the days after a new working schedule are refused or say their new hours.
  Covers: C-55, C-57, C-58, decisions 30 to 33.
  Evidence: 2026-12-30. The core addon 628 tests and attendance 375 tests, 0 failed. Time off: 450 tests, 4 failures in 3 new or changed tests, corrected, all 450 ran again with
  0 failed; 37 tests on the demo data, 0 failed. Tried in Odoo with a schedule for March made and given to an employee by hand: half a day moved from 12:00-16:00 to 14:00-18:00,
  an authorization 08:00-10:00 was refused, one from 14:00 to 16:00 stayed.
- [X] T034 The review of the business rules: one authorization a day, requests that nobody answered are closed, "Off-site check-out", one window for new
  working hours of many employees, time off over the first day of new hours.
  Covers: C-59, C-60, decisions 29 and 34 to 43.
  Evidence: 2026-12-30. Core 639, attendance 380 and time off 457 tests in seven parts, 0 failed; 37 tests on the demo data, 0 failed. The first full run had 6
  failures: five old tests of rules that changed, and time off over the first day of new hours, where Odoo stops with an error (decision 43). The window was tried on
  the demo: 5 of 6 employees changed for March 2027, one had the hours already, the old hours are back after the last day. Not tried by hand: the split of decision
  43 and a check-out away from the work location; both have tests.
- [X] T035 The days are on the attendance page before the first check-in; "No attendance yet" only without a day to show.
  Covers: C-61, decision 23.
  Evidence: 2026-12-30. Attendance and time off in eight parts and 37 tests on the demo data: 1 failed (a new test with a schedule without fixed hours), corrected, its
  class ran again with 0 failed.
- [X] T036 Notes of the check by hand of the attendance page: the words before a check-out, for an old and for a weak location reading, "Off-site check-out", no
  cards with hours, the distance for somebody who is surely outside.
  Covers: C-62 to C-66, decisions 41, 44 and 45.
  Evidence: 2026-12-31. All 384 attendance tests in six parts and 37 tests on the demo data, 0 failed. Tried on the demo as mona and rolled back: 21 km away with a
  weak reading gives the distance, at the location with a weak reading the new words, with a good one a check-in.
- [X] T037 Notes of the check by hand of all of release 1.0 (decisions 46 to 48, C-67 to C-71): a withdrawn request stays as "Withdrawn" and loses its files, the
  words of the authorization form, the work location in My Profile, maternity and Hajj leave in the demo, the Arabic of the window for working hours.
  Evidence: 2026-12-31, time off and attendance tests in six parts and 37 demo tests, 0 failed; the two pages seen in Arabic at 360 px; a withdrawal
  tried on the demo database with a rollback.
- [X] T038 Documents outside the specs, read line by line: wrong and old statements corrected, "level 1, 2, 3" is now "release 1.0, 2.0, 3.0", a new README
  with the installation, the setup guide for any Linux computer and an index of all open questions.
  Evidence: 2026-12-31, all tests of the three addons in six parts and 37 demo tests: 1 failed of 1520 (the changelog wanted a date for 1.0.0; the test now
  also takes "not released yet"), its class ran again with 0 failed; every link and path in the documents exists; lint clean.
- [X] T039 The setting "Location retention" is not readable by portal users by RPC (left open in the review of spec 018); all specs read once more as an outside
  reader; the large steps of the product are releases 1.0, 2.0 and 3.0. Test: `TestAttendanceRulesSecurity.test_settings_not_readable_or_writable_by_rpc`.
  Evidence: 2026-12-31, the test failed 4 times without the group on the field and passes with it. All tests of the three addons in six parts, 0 failed of 1483;
  37 demo tests, 0 failed.

## Phase 4: After 018

Only after `018-level-1-changes` has been merged into this branch.

- [X] T007 [US1] Attendance pages and the check-out dialog of 018 in dark, with the other new parts of 018 (reasons, weeks of the
  month, forgotten check-out, hours left of an authorization, `/my`): pictures and contrast as in T004; fix what they show (colours in
  the theme file only).
  Test: `sh .tools/dark-preview/run.sh new <database> <address>` with a demo server on a port of its own, after
  `.tools/dark-preview/seed.py` in an Odoo shell (both outside the repository)
  Covers: FR-011, SC-003.
  Evidence: after the merge of 018 (7db163f) `make test` -> `hr_portal_eg` 621 tests and the attendance and leave addons 747 tests,
  0 failed. On `hrp_dark_pics` -> 105 views (English and Arabic, light and dark, desktop and 360 px), 3817 values, 0 failures, lowest text
  contrast 6.24 light and 4.7 dark, nothing wider than the screen. By eye: the browser's dimming behind the check-out question did not
  show in dark; `test_dark_dims_behind_a_question` failed first (2 subtests) and passes after the rule (13 theme tests, 0 failed).
  2026-12-27
- [X] T008 [US2] The texts chosen by language become translatable texts ("My account", "Language", "Appearance", "Light", "Dark",
  "Auto"): remove every `hpe_arabic` choice from the templates, then `make i18n ADDON=hr_portal_eg`; glossary rows for them.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestThemeChoice,/hr_portal_eg:TestTranslations`
  Covers: FR-004.
  Evidence: `test_no_view_chooses_a_text_by_language` failed first (two views) and passes after the change; `make i18n` found the six new
  texts and they have their Arabic. `make test ADDON=hr_portal_eg` on `hrp_dark_test` -> 623 tests, 0 failed, clean log. The menu run on
  an upgraded database -> 24 views, 712 values, 0 failures, keyboard and language switch as in T013; the Arabic words on screen come from
  the catalog. `make lint` passed. 2026-12-27
- [X] T009 `CHANGELOG.md`, the maintainer's list of notes (C-02, and C-34 to C-36 for the notes of 2026-12-27), the READMEs, D-13 of spec 006
  and `docs/README.md` where they say "not in 1.0".
  Covers: FR-001.
  Evidence: the changelog has the menu, the footer, dark mode and the welcome line under 1.0.0 (not tagged yet); C-02 is done and C-34 to
  C-36 are new rows; root and core README and the store page name dark mode; `make lint` passed. 2026-12-27
- [X] T010 Final gate: `make test` of the three addons, `make demo-test`, `make coverage`, `make lint`, `make reinstall-check`.
  Covers: SC-001, SC-002.
  Evidence: 2026-12-27, after the merge of 018 with the fixes of its review (`ce99abe`). 0 failed of 1385 (core 623, attendance with the release tests 368, leave 394), clean logs, in
  seven parts on clones of one fresh database; coverage of the same runs 99 / 100 / 100 %; `make reinstall-check` OK; `make lint` clean. `make demo-test` first failed: 10 subtests of
  `TestArabicPersonaPages` read the names of the languages in the new menu ("English (US)", "العربية"). They are meant to stay as they are (G-L1-133), so the test leaves out
  these links instead of the old list of the footer; then 0 failed of 37.

## Dependencies

T001 → T002 → T003 → T004 → T005 → T011 → T012 → T013 → T014 → T015. T006 after T015. Phase 4 after the merge of 018, in order.

## Requirement coverage

| Requirement | Tasks | Tests |
|---|---|---|
| FR-001 scope | T002 | `TestThemeScope.test_pages_of_the_employee_are_marked` |
| FR-002 nobody else | T002 | `TestThemeScope.test_other_persons_have_no_marker`, `test_other_pages_have_no_marker`, `test_page_of_website_has_no_marker` |
| FR-003 follows the device | T001, T002 | `TestThemeColours.test_dark_blocks_are_the_same`; the marker is drawn by the server |
| FR-004 Appearance | T013, T008 | `TestThemeChoice.*` |
| FR-005 remembered | T003, T013 | `TestThemeScript.test_press_stores_the_choice`, `test_auto_forgets_the_choice`, `test_other_values_are_ignored`, `test_storage_blocked` |
| FR-006 no flash | T003 | `TestThemeScript.test_stored_choice_applied_at_once`, `TestThemeChoice.test_script_comes_before_the_content` |
| FR-007 one set of colours | T001 | `TestThemeColours.*` |
| FR-008 contrast | T001, T004 | `TestThemeContrast.*` |
| FR-009 not by colour alone | T001, T003 | `TestThemeScript.test_state_is_more_than_colour`; badges and cards keep their words (specs 002 to 005) |
| FR-010 PDF and print light | T001, T002 | `TestThemeColours.test_dark_only_on_screens`, `TestThemeScope.test_pdf_has_no_theme` |
| FR-011 attendance | T007 | pictures and measurement |
| FR-012 one button | T011 | `TestAccountButton.*` |
| FR-013 menu | T011 | `TestAccountMenu.*` |
| FR-014 language | T012 | `TestAccountLanguage.*` |
| FR-015 footer | T014 | `TestAccountFooter.*` |
| FR-016 360 px | T015 | pictures and measurement |
| SC-001 | T001 | `TestThemeContrast.*` |
| SC-002 | T002 | `TestThemeScope.*` |
| SC-003 | T004, T006, T007 | by eye |
| SC-004 | T002 | `TestThemeScope.test_theme_adds_no_query` |

## Design rules checklist

| # | Rule (design-guide.md) | Checked by |
|---|---|---|
| D-01 | Variables only; hex values in the theme file only (§1) | `TestThemeColours` |
| D-04 | The button and the rows of the menu are at least 44 px (§4) | `TestAccountButton.test_size`; MANUAL T006 |
| D-05 | Focus ring of 2 px (§4) | `TestThemeContrast`; MANUAL T006 |
| D-06 | Logical properties only (§6) | `TestLogicalProperties` (exists) |
| D-08 | No sideways scroll at 360 px, English and Arabic (§6) | T004; MANUAL T006 |

## Numbers register

| Number | Meaning | Place | Grep |
|---|---|---|---|
| `hpe_theme` | storage key | inline script | `grep -rn "hpe_theme" hr_portal_eg specs/019-dark-mode` |
| 4.5 / 3 | contrast ratios | `test_theme.py` | `grep -rn "4\.5" specs/019-dark-mode hr_portal_eg/tests` |

## Measured numbers

| Number | Value | Command, date |
|---|---|---|
| Tests of `hr_portal_eg` | 623, 0 failed | `make test ADDON=hr_portal_eg` after T008, 2026-12-27 |
| Tests of `hr_portal_eg_attendance` and `hr_portal_eg_leave` | 747, 0 failed | `make test` of both after the merge of 018, 2026-12-27 |
| Lowest measured contrast on the pages | 4.53 on the pages, 6.24 in the open menu, light and dark | `sh .tools/dark-preview/run.sh`, 2026-12-27 |

## Definition of done

- [X] T001 to T005 ticked with evidence.
- [X] Tests of the core and leave addons pass; `make lint` passes.
- [X] Pictures made; the databases `hrp_dark_*` dropped.
- [X] T011 to T015 ticked with evidence.
- [X] After 018: T007 to T009.
- [X] After the review of 018 is merged: T010.
- [ ] [MANUAL] The maintainer approves the look (T006) and the pull request.
