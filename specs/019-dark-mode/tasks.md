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

## Phase 4: After 018

Only after `018-level-1-changes` has been merged into this branch.

- [ ] T007 [US1] Attendance pages and the check-out dialog of 018 in dark: pictures and contrast as in T004; fix what they show (colours to
  variables only).
  Test: `node .tools/dark-preview/shoot.js`
  Covers: FR-011, SC-003.
  Evidence: (fill)
- [ ] T008 [US2] The name of the button becomes a translatable text: remove the choice by language from `portal_theme_templates.xml`, then
  `make i18n ADDON=hr_portal_eg`; glossary row "Dark mode / الوضع الداكن".
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestThemeButton,/hr_portal_eg:TestTranslations`
  Covers: FR-004.
  Evidence: (fill)
- [ ] T009 `CHANGELOG.md`, `docs/level-1-changes.md` (C-02), the READMEs, D-13 of spec 006 and `docs/README.md` where they say "not in 1.0".
  Covers: FR-001.
  Evidence: (fill)
- [ ] T010 Final gate: `make test` of the three addons, `make demo-test`, `make coverage`, `make lint`, `make reinstall-check`.
  Covers: SC-001, SC-002.
  Evidence: (fill)

## Dependencies

T001 → T002 → T003 → T004 → T005. T006 after T005. Phase 4 after the merge of 018, in order.

## Requirement coverage

| Requirement | Tasks | Tests |
|---|---|---|
| FR-001 scope | T002 | `TestThemeScope.test_pages_of_the_employee_are_marked` |
| FR-002 nobody else | T002 | `TestThemeScope.test_other_persons_have_no_marker`, `test_other_pages_have_no_marker`, `test_page_of_website_has_no_marker` |
| FR-003 follows the device | T001, T002 | `TestThemeColours.test_dark_blocks_are_the_same`; the marker is drawn by the server |
| FR-004 button | T003, T008 | `TestThemeButton.*` |
| FR-005 remembered | T003 | `TestThemeScript.test_press_stores_the_choice`, `test_other_values_are_ignored`, `test_storage_blocked` |
| FR-006 no flash | T003 | `TestThemeScript.test_stored_choice_applied_at_once`, `TestThemeButton.test_script_comes_before_the_content` |
| FR-007 one set of colours | T001 | `TestThemeColours.*` |
| FR-008 contrast | T001, T004 | `TestThemeContrast.*` |
| FR-009 not by colour alone | T001, T003 | `TestThemeScript.test_state_is_more_than_colour`; badges and cards keep their words (specs 002 to 005) |
| FR-010 PDF and print light | T001, T002 | `TestThemeColours.test_dark_only_on_screens`, `TestThemeScope.test_pdf_has_no_theme` |
| FR-011 attendance | T007 | pictures and measurement |
| SC-001 | T001 | `TestThemeContrast.*` |
| SC-002 | T002 | `TestThemeScope.*` |
| SC-003 | T004, T006, T007 | by eye |
| SC-004 | T002 | `TestThemeScope.test_theme_adds_no_query` |

## Design rules checklist

| # | Rule (design-guide.md) | Checked by |
|---|---|---|
| D-01 | Variables only; hex values in the theme file only (§1) | `TestThemeColours` |
| D-04 | The button is at least 44 px (§4) | `TestThemeButton.test_button_size`; MANUAL T006 |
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
| Tests of `hr_portal_eg` | 595, 0 failed | `make test ADDON=hr_portal_eg`, 2026-12-27 |
| Tests of `hr_portal_eg_leave` | 367, 0 failed | `make test ADDON=hr_portal_eg_leave`, 2026-12-27 |
| Lowest measured contrast on the pages | 4.53 in light and in dark | `sh .tools/dark-preview/run.sh`, 2026-12-27 |

## Definition of done

- [X] T001 to T005 ticked with evidence.
- [X] Tests of the core and leave addons pass; `make lint` passes.
- [X] Pictures made; the databases `hrp_dark_*` dropped.
- [ ] After 018: T007 to T010.
- [ ] [MANUAL] The maintainer approves the look (T006) and the pull request.
