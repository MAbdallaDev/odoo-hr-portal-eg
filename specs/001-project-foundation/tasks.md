# Tasks: Project foundation

Input: `specs/001-project-foundation/` (spec.md, plan.md, research.md, data-model.md, contracts/).
Format: `- [ ] Txxx [P] [US#] Description with exact file path`. `[P]` = can run in parallel (other file, no dependency).
`[STRONG]` = security or concurrency work: review twice, run `hpe_security` tests. Tests come before implementation.

## Phase 1: Tooling

- [X] T001 [P] [US1] Create `Makefile`, `odoo.conf.example`, `requirements-dev.txt`, `.coveragerc` adapted from an earlier project of the author (plan table; port 8020, `venv`, three addons).
  Test: run `make help` and `make -n test ADDON=hr_portal_eg TEST_TAGS=hpe_security`; the printed command contains `-i hr_portal_eg` and `--test-tags hpe_security`.
- [X] T002 [P] [US1] Create `scripts/check_odoo_log.sh` with fixtures `scripts/tests/log_clean.txt`, `log_warning.txt`, `log_no_tests.txt` with a shell test `scripts/tests/test_check_odoo_log.sh`.
  Test: `bash scripts/tests/test_check_odoo_log.sh` exits 0 (clean log passes, warning log fails with the line, `no hr_portal_eg test ran` fails).
- [X] T003 [P] [US1] Create `.ruff.toml`, `.pylintrc`, `prettier.config.cjs`, `.pre-commit-config.yaml`, `.gitignore` (extend the existing one; keep `docs/private/`), `.gitattributes`, `CHANGELOG.md`, `LICENSE`.
  Test: `make lint` passes on the empty skeleton after T006-T008.
- [X] T004 [P] [US4] Create `docker/Dockerfile.ci`, `docker/docker-compose.ci.yml`, `.github/workflows/ci.yml` (job `test`, Postgres 16, three addons, runs `check_odoo_log.sh`).
  Test: `python -c "import yaml,sys; yaml.safe_load(open('.github/workflows/ci.yml'))"` inside `venv` exits 0; first real run recorded in G-L1-004.
- [X] T005 [P] [US6] Create `scripts/release_apps.sh` listing the three addons.
  Test: `DRY_RUN=1 bash scripts/release_apps.sh | grep -c hr_portal_eg` prints 3 or more lines and exits 0.

## Phase 2: Skeleton addons (blocking)

- [X] T006 [US1] Create `hr_portal_eg/__init__.py`, `__manifest__.py` (plan manifest), `README.rst`, empty packages `models/`, `controllers/`, `tools/`, `tests/` with `__init__.py`.
  Test: `make test ADDON=hr_portal_eg` installs without warning and the checker passes with `--no-tests`.
- [X] T007 [P] [US1] Create `hr_portal_eg_attendance/` skeleton (manifest depends `hr_portal_eg`, `hr_attendance`; `controllers/ models/ tools/ tests/` empty packages; `README.rst`).
  Test: `make test ADDON=hr_portal_eg_attendance TEST_TAGS=/hr_portal_eg_attendance` installs; the checker is called with `--no-tests` for this addon until spec 004.
- [X] T008 [P] [US1] Create `hr_portal_eg_leave/` skeleton (depends `hr_portal_eg`, `hr_holidays`).
  Test: same as T007 for `hr_portal_eg_leave`.

## Phase 3: US2 Groups (P1)

- [X] T009 [US2] [STRONG] Write failing tests `hr_portal_eg/tests/test_groups.py` class `TestGroups` (`@tagged("post_install", "-at_install", "hpe_security")`): `test_implied_groups` (exact implied sets), `test_employee_group_implies_nothing`, `test_no_access_rows_for_portal_or_employee_group` (scan `ir.model.access` and `ir.rule` records whose `ir.model.data` module is `hr_portal_eg*`), `test_flag_default_false_and_hr_only`.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestGroups` (fails before T010).
- [X] T010 [US2] [STRONG] Create `hr_portal_eg/security/hr_portal_eg_security.xml` (privilege, three groups per data-model §2) and register it in the manifest; no `ir.model.access.csv`.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestGroups`: all pass except `test_flag_default_false_and_hr_only` (needs T011); D4 form-rendering check recorded in research.
- [X] T011 [US2] Create `hr_portal_eg/models/hr_employee.py` with field `hpe_portal_enabled` (data-model §1) and import it in `models/__init__.py`.
  Test: `TestGroups.test_flag_default_false_and_hr_only` passes.

## Phase 4: US3 Extension points (P1)

- [X] T012 [US3] [STRONG] Write failing tests `tests/test_portal_employee.py` class `TestPortalEmployee` (`hpe_security`): `test_resolves_own_employee`, `test_result_not_sudo` (`not record.env.su`), `test_customer_gets_empty`, `test_without_group_empty`, `test_flag_off_empty`, `test_archived_employee_empty`, `test_other_company_empty`, `test_public_user_empty`, `test_never_raises`, `test_today_uses_employee_tz` (employee tz `Pacific/Kiritimati` at 23:30 UTC gives next date), `test_today_empty_tz`, `test_header_values_plain`, `test_hooks_return_empty_lists`.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestPortalEmployee`.
- [X] T013 [US3] [STRONG] Implement `_hpe_get_portal_employee`, `_hpe_today`, `_hpe_portal_header_values`, `_hpe_service_tiles`, `_hpe_dashboard_cards` in `hr_portal_eg/models/hr_employee.py` exactly as `plan.md` / `contracts/methods.md` (sudo comment `# sudo: portal users have no read access on hr.employee`).
  Test: `TestPortalEmployee` all pass.
- [X] T014 [P] [US3] Write failing tests `tests/test_validation.py` class `TestValidation`: `test_parse_float_ok_comma_dot`, `test_parse_float_rejects_nan_inf_empty`, `test_parse_float_range_message`, `test_parse_int_rejects_float_text`, `test_parse_date_rejects_feb_30`, `test_parse_datetime_local_tz`, `test_clean_text_limits`, `test_upload_empty`, `test_upload_too_large`, `test_upload_html_named_pdf_rejected`, `test_upload_svg_rejected`, `test_upload_pdf_png_jpeg_webp_ok` (small valid byte headers), `test_upload_filename_basename`.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestValidation`.
- [X] T015 [US3] Implement `hr_portal_eg/tools/validation.py` and `tools/__init__.py` (messages exactly as `contracts/methods.md` §3; MIME via `guess_mimetype`).
  Test: `TestValidation` passes.
- [X] T016 [US3] [STRONG] Write failing HTTP tests `tests/test_portal_controller.py` class `TestPortalController(HpeHttpCommon)`: `test_dashboard_ok_for_employee`, `test_dashboard_redirects_customer_with_notice`, `test_dashboard_redirects_user_without_flag`, `test_anonymous_goes_to_login`, `test_home_shows_known_notice`, `test_home_ignores_unknown_notice` (script text not echoed), `test_no_store_header`, `test_breadcrumb_items`, `test_redirect_rejects_external_path` (`//evil.com`), `test_sort_items_stable`, `test_error_message_generic_for_access_error`.
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestPortalController`.
- [X] T017 [US3] Create `hr_portal_eg/controllers/portal.py` (`HrPortal`, route `/my/ess`, `home` override) and `controllers/__init__.py` per `contracts/methods.md` §2.
  Test: `TestPortalController` controller-method tests pass.
- [X] T018 [US3] Create `hr_portal_eg/views/portal_templates.xml` (`portal_hpe_layout`, `portal_hpe_breadcrumbs`, `portal_hpe_notice`, `portal_hpe_empty_state`, `portal_hpe_dashboard`, inherit of `portal.portal_my_home`) and `static/src/scss/hpe_portal.scss` (class `o_hpe_page`, logical properties only); register in the manifest.
  Test: `TestPortalController.test_breadcrumb_items`, `test_home_shows_known_notice` pass; `grep -nE "(margin|padding)-(left|right)|text-(left|right)|\b(ml|mr|pl|pr)-" hr_portal_eg/views hr_portal_eg/static` finds nothing.

## Phase 5: US4 Test base (P2)

- [X] T019 [US4] Write failing tests `tests/test_common_base.py` class `TestCommonBase`: `test_fixtures_exist` (logins, companies, flags), `test_setup_idempotent`, `test_login_helper_roundtrip` (HttpCase subclass: `_hpe_login("hpe_emp_a")` then GET `/my/ess` 200), `test_assert_not_found_helper`, `test_assert_call_kw_denied_helper` (customer on `hr.employee` `search_read`).
  Test: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestCommonBase`.
- [X] T020 [US4] Create `hr_portal_eg/tests/common.py` per `contracts/methods.md` §4 and `tests/__init__.py` imports.
  Test: `TestCommonBase` passes.

## Phase 6: US5 Demo data (P2)

- [X] T021 [US5] Write `tests/test_demo_data.py` class `TestDemoData` (skip unless `loaded_demo_data(self.env)`): `test_companies_and_currencies`, `test_personas_groups` (Karim `base.group_user` only and not HR manager, Hala officer), `test_portal_flags`, `test_manager_links`, `test_work_locations`, `test_sara_has_no_employee`, `test_xml_ids_stable` (list from data-model §4).
  Test: `make demo-ci` runs this class (`TEST_TAGS=/hr_portal_eg:TestDemoData`).
  Note (2026-12-17): `make demo-ci` run by the maintainer in Docker: 7 of 7 tests pass, clean log ("check_odoo_log: OK"). This is the first real use of the Docker stack.
- [X] T022 [US5] Create `data/hpe_demo_companies.xml` (companies, currency activation, calendars, work locations, departments, jobs).
  Test: `TestDemoData.test_companies_and_currencies`.
- [X] T023 [US5] [STRONG] Create `data/hpe_demo_users.xml` (explicit `group_ids`, password `demo`, portal users, `hpe_user_sara_customer`) and `data/hpe_demo_employees.xml` (version fields, flags, managers); register in manifest `demo`.
  Test: `TestDemoData.test_personas_groups`, `test_portal_flags`, `test_manager_links`.

## Phase 7: Polish

- [X] T024 [P] Create `README.rst` of the three addons (what, install, groups) and `hr_portal_eg/static/description/icon.png`.
  Test: `make lint` (rst check hook) passes.
- [X] T025 [P] Add `.github/workflows/ci.yml` step that runs `scripts/tests/test_check_odoo_log.sh` and `make coverage`; fail below 90 %.
  Test: `make coverage` prints total >= 90 % for `hr_portal_eg`.
- [X] T026 Walk through `quickstart.md` on `hrp_demo`; fix any wording mismatch.
  Test: manual; note results in the PR description.
  Note (2026-12-17): run for real from the command line: steps 2, 3, 4, 5, 12 (commands), 7-10 (HTTP with curl as mona, sara.customer, omar) and 11 (groups read from the database). Run by the maintainer: `make demo-ci` and `make test-ci` in Docker (both pass), and the portal pages in the browser as mona and sara.customer (layout judged good). NOT checked: the Arabic/RTL look of the pages and step 1 (`make setup` not rerun); do them when spec 002 or the Arabic pass needs them.

## Dependencies and order

- T001-T005 are independent of each other; T003 needs T006-T008 to pass lint.
- T006 blocks everything in `hr_portal_eg`; T007/T008 only block specs 004/005.
- Tests before code: T009 -> T010 -> T011; T012 -> T013; T014 -> T015; T016 -> T017 -> T018; T019 -> T020; T021 -> T022 -> T023.
- T016 needs T020 (the HTTP base): do T019/T020 before T016 if the order is strict. T021-T023 need T020.
- Spec 002 starts after T018 and T020.

## Task summary

26 tasks; `[STRONG]`: T009, T010, T012, T013, T016, T023 (6).

## Definition of done

- [X] `make lint` passes
- [X] `make test` passes with a clean log (checker "OK")
- [X] `make test ADDON=hr_portal_eg TEST_TAGS=hpe_security` passes
- [X] `make demo` creates the eight personas with a clean log
- [X] No `ir.model.access.csv` and no `ir.rule` row names `base.group_portal` or `group_hpe_employee`
- [X] Every `sudo()` has a `# sudo:` comment and is listed in the plan inventory
- [X] No TODO, no template placeholder left in this folder
- [X] Coverage of `hr_portal_eg` is at least 90 %
- [X] Quickstart steps 1-13 were run
- [X] CHANGELOG entry added; gaps G-L1-001..009 reviewed

Note (2026-12-18, after the review): the maintainer ran `make demo`, `make test-ci` (53 of 53) and `make demo-ci` (8 of 8) on
commit `cffd8e8`, all with a clean log, and checked `/my/ess` and the `/my` notice in Arabic (right to left, desktop and 360 px):
fine. The texts of this addon are still English until spec 006. First GitHub CI run on pull request #1 (2026-12-18): pre-commit,
test, demo and coverage all pass; the `coverage` job ran `make setup` from zero (quickstart step 1), 53 of 53 tests, coverage
100 %. G-L1-004 is resolved.
