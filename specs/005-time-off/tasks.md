# Tasks: Time off

**Input**: `specs/005-time-off/` (spec, plan, research, data-model, contracts, quickstart)
**Addon**: `addons/hr_portal_eg_leave` (all paths below are relative to the repository root)
**Prerequisites**: specs 001 (skeleton, demo base data) and 002 (HrPortal, layout, validation helpers, settings app,
`HpeTestCommon` / `HpeHttpCommon`, `_hpe_today()`) are implemented.

Format: `- [ ] T001 [P] [US1] Description with exact file path`. `[P]` = can run in parallel with other `[P]` tasks (different
files). `[STRONG]` = security groups, ACL, rules, `sudo()`, concurrency, report access or chatter filtering: implement or
review with a strong model. Every task: write the test first, see it fail for the right reason, implement, run the `Test:`
command, then `make test ADDON=hr_portal_eg_leave` and `make lint`. Test command pattern:
`make test ADDON=hr_portal_eg_leave TEST_TAGS=/hr_portal_eg_leave:<Class>[.<method>]`. Test classes are
`@tagged("post_install", "-at_install")`; security classes add `"hpe_security"`. Names, messages and signatures come from
`contracts/methods.md`, `contracts/routes.md` and `data-model.md`; do not invent others. Dates in tests always come from the
date helpers of T001 (`_hpe_monday`, `_hpe_day`), never from literals. Every `sudo()` carries a `# sudo:` comment.

Fixture names used below (created by T001): `employee_a`, `employee_b` (company A), `employee_c` (company B), users
`hpe_emp_a`, `hpe_emp_b`, `hpe_emp_c`, `hpe_customer` (portal customer, not an employee) from `HpeTestCommon` (002);
types `type_paid` (allocation, 10 days for a and b), `type_noalloc`, `type_free`, `type_half`, `type_hours` (the authorization
type of company A), `type_hours_other`, `type_doc`, `type_hidden`, `type_other_company`, `type_auto`.

Evidence and MANUAL: before a task is ticked, replace its `Evidence:` line with the exact command, the real result and the date.
`NOT RUN` means unticked. A task or line marked `[MANUAL]` needs a person; an automated run never ticks it or writes evidence for it.
For a `[STRONG]` task the evidence also names the guard that was broken once and the test that failed.

## Rules for this file (read before T001)

- **Paths.** `addons/hr_portal_eg_leave/x` means `hr_portal_eg_leave/x` at the repository root (G-L1-020).
- **Preflight (no tick).** Every name must print one file. If one prints nothing, stop and report.

  ```bash
  for n in _hpe_get_portal_employee _hpe_employee_or_redirect _hpe_render _hpe_redirect _hpe_generic_error _hpe_error_message \
    _hpe_service_tiles _hpe_notice_messages _hpe_notice_tones _hpe_today portal_hpe_layout portal_hpe_empty_state HpeUserError \
    validate_upload hpe_max_upload_mb hpe_second_calendar_id _hpe_setup_base _hpe_post _hpe_csrf assertHpeNotFound \
    assertRedirectsToLogin assertCallKwDenied; do printf "%s: " "$n"; grep -rl "$n" hr_portal_eg --include=*.py --include=*.xml | head -1; echo; done
  ```

- **Coverage table, numbers, design rules.** When a test is added, renamed or dropped, or a number changes, update the tables below in
  the same commit. Measured numbers go into "Measured numbers".
- **Read before the code** (found on 2026-12-24 by reading `main` and the Odoo source; the contracts were written earlier):
  1. Raise `HpeUserError` (`hr_portal_eg/tools/validation.py`) for every fixed message, not a plain `UserError`, and show errors
     through `_hpe_error_message(exc)`. A native `UserError` may name employees (G-L1-115).
  2. Controllers re-raise `psycopg2.OperationalError` before `except Exception`, as `hr_portal_eg_attendance/controllers/portal.py`
     does (spec 004 D16). Otherwise Odoo cannot retry after the row lock. The preview method must do the same.
  3. `validate_upload` reads the stream: a second call on the same file sees an empty file. Validate once and reuse the result.
     Pass `max_bytes` from the company's `hpe_max_upload_mb`.
  4. `HpeHttpCommon` already has `_hpe_csrf` and `_hpe_post` with the behaviour T001 asks for: reuse them.
  5. Odoo replaces an hour of `0.0` by the schedule's hour (`hr_leave.py`, `_compute_date_from_to`): test a start at 00:00.
  6. `hr_holidays_attendance` is `auto_install` with `hr_attendance` and `hr_holidays`: it is present in `make test` without `ADDON`
     and absent with `ADDON=hr_portal_eg_leave`. Run both.
  7. `git add` new files before `make lint`: it checks tracked files only.
- **Found while building T001 to T017** (for the tasks still open):
  8. `_hpe_leave_check` returns four values; the fourth is the validated document. The text of an `HpeUserError` is `str(exception)`:
     `args[0]` may be a lazy translation, not a string.
  9. `assertRaises` of Odoo rolls back on its own, so it hides a missing savepoint. Where a controller catches an error and answers,
     prove with `try/except` that nothing stays behind.
  10. A row lock with `SELECT ... FOR UPDATE` does not show the second request what the first one wrote (research D9). Withdraw needs no
      lock: it deletes the leave row, so the later of two transactions gets a retry (proved in T018). Cancel writes `state` on the same
      row; T019 proves it the same way.
  11. Patch a hook of a controller with a function, never with a bare mock: Odoo's router takes a mock for a route and logs a warning.
  12. A dict literal inside `#{...}` of a `t-attf-` attribute breaks QWeb: put it in a `t-set` first.
  13. A posted value can also be a file object: `_hpe_posted_values(keys)` of the controller returns text only. T031 uses it too.
  14. T025 adds the `static/src/interactions/**/*` line to the manifest, together with the script.
- **Found while building T018, T022 and T023** (for the tasks still open):
  15. T019: `HpeLeaveTwoTransactionsMixin._committed_leave("validate")` in `tests/test_withdraw_cancel.py` gives a committed leave and
      cleans up; `TestWithdraw._race` can move to the mixin with the action as a parameter. The native cancel posts the reason before
      it writes `state`, so it needs a savepoint around it, and only `UserError` may be mapped.
  16. T024: the two forms, their CSRF field and the five notices exist already (`portal_hpe_time_off_detail`, `_hpe_notice_messages`).
      A double click on "Yes, withdraw" ends on a 404 for the second request, because the leave is gone (research D6).
  17. T025: the style sheet shows `.o_hpe_full` or `.o_hpe_half` by the checked `leave_length`. The script shows `.o_hpe_length` only for
      `data-unit="half_day"` and must check `full` when it hides it. It removes `d-none` from `.o_hpe_balance` and `.o_hpe_support`.
      `data-balance` already holds the text to show, "Not needed" included: static `data-` attributes are not translated by Odoo.
  18. T031: `HPE_LEAVE_PREVIEW_KEYS` in the controller lists the keys of the preview; the hours and `form` are added there.
  19. A quick way to break a guard: copy the addons to a temporary folder, clone the test database (`createdb -T`), and run with
      `--addons-path` on the copy. The working tree stays untouched, and up to three guards run at the same time.
- **Found while building T019 and T024** (for the tasks still open):
  20. T026: `TestWithdrawCancelRoutes` already covers a foreign id, CSRF, GET and extra parameters for the two routes. An unexpected
      error in them shows the "locked" notice, because `contracts/routes.md` has no notice for the generic text.
  21. To make Odoo run a request again in an HTTP test, raise a subclass of `SerializationFailure` with `pgcode = "40001"`: one made
      by hand has no code, and Odoo then answers 500 (`test_serialization_failure_is_retried`).
  22. After a cancellation the last message of a leave is the tracking of the state, with an empty body: search the reason by its text.
- **Found while building T020, T021, T025, T031 and T035** (for the tasks still open):
  23. T026: `TestSudoInventory` in `hr_portal_eg_attendance/tests/test_attendance_security.py` is stricter than the text check of the
      task: it compares the methods that call `sudo()` with the inventory. Copy it; `_hpe_authorization_limits` is new in the inventory.
  24. All tests in about 4 minutes: run `make test` three times at the same time, one per addon, each with its own `TEST_DB`, port and
      `TEST_LOG`, with `TEST_TAGS=/<addon> CHECK_ARGS=<addon>` and no `ADDON` (all addons are installed in each).
- **Found while building T032 and T034** (for the tasks still open):
  25. T026: `tests/test_time_off_security.py` exists with the route lists, `test_route_lists_are_complete`, `test_anonymous_redirected_to_login`,
      `test_customer_gets_nothing` (all GET and POST routes and the 403 of the preview) and `test_revoked_employee_redirected`. Still to
      write: the other names of the task. `TestNativeLeaveGuard` already covers the files of a colleague; T026 needs the **own** file.
  26. `models/native_guard.py` has no `sudo()`. `env.user.employee_id` depends on the company of the environment: in a test use
      `with_company(self.company_a)`. Odoo answers schedule questions only for an employee with `contract_date_start`: without it a
      test of a native method passes for the wrong reason.
  27. Tests in seconds: keep one database with the addon installed, clone it (`createdb -T`) with a hard-linked copy of its filestore
      (`cp -al`), and run `-u hr_portal_eg_leave --test-tags ...` on the clone. Only the addons named in `-u` run their tests. The phase
      end still needs `make test`.
- **Found while building T026, T027, T028 and T036** (for T030 and T033):
  28. Name `TEST_DB` and `DEMO_DB` in **every** `make` call: a variable exported in an earlier command is gone, and `make demo`
      then rebuilds `hrp_demo`.
  29. For the README and `CHANGELOG.md`: G-L1-124, G-L1-125 and the new G-L1-126 (a shared type of another country is not offered).
      `docs/design/design-guide.md` rules in the table below still say "plan": T030 updates the sentence above it.
  30. `TestTimeOffDemo` needs a demo database: clone the one of `make demo` and run it there (rule 27).

## Phase 1: Setup and shared test base

- [X] T001 Create `addons/hr_portal_eg_leave/tests/common.py` exactly as in plan.md "Test fixtures": `HpeLeaveMixin`
  (`_hpe_leave_setup`, `_hpe_monday`, `_hpe_day`, `_hpe_values`, `_hpe_make_leave`), `HpeLeaveCommon(HpeLeaveMixin,
  HpeTestCommon)`, `HpeLeaveHttpCommon(HpeLeaveMixin, HpeHttpCommon)` with extra helper `_hpe_csrf(self)` returning
  `odoo.http.Request.csrf_token(self)` (pattern of `portal/tests/test_addresses.py:85`) and `_hpe_post(self, path, data=None,
  files=None)` = `self.url_open(path, data={**(data or {}), "csrf_token": self._hpe_csrf()}, files=files,
  allow_redirects=False)`. Add `from . import common` to `tests/__init__.py`. Smoke test in `tests/test_leave_type_field.py` class
  `TestLeaveFixtures` method `test_fixtures_exist` (the ten types exist, `employee_a` has `type_paid` allocation of 10 days:
  `type_paid.with_context(employee_id=employee_a.id).virtual_remaining_leaves == 10`); it passes after T003.
  Test: `TestLeaveFixtures`
  Covers: setup (fixtures).
  Evidence: `make test ADDON=hr_portal_eg_leave`: 1 test, 0 failed, clean log (2026-12-24). `type_hidden` gets its unticked box
  in T003, when the field exists. `_hpe_csrf` and `_hpe_post` come from `HpeHttpCommon`. No red run: the test only checks the
  fixtures.
- [X] T002 [P] Update `addons/hr_portal_eg_leave/__manifest__.py` with the `data`, `demo` and `assets` lists of plan.md
  (keep `depends = ["hr_portal_eg", "hr_holidays"]`, version `19.0.1.0.0`, license `LGPL-3`), and create the three view files
  and `demo/hr_portal_eg_leave_demo.xml` as valid empty `<odoo/>` files plus an empty `static/src/interactions/` and
  `static/src/scss/hpe_time_off.scss` (one comment line) so the module installs after every later task. Test:
  `make test ADDON=hr_portal_eg_leave` installs and the log is clean (`TestLeaveFixtures` keeps passing).
  Covers: setup (manifest, empty files).
  Evidence: `make test ADDON=hr_portal_eg_leave`: installs, 1 test, 0 failed, clean log (2026-12-24). Corrected the same day: the
  `make test` of all addons warned that `static/src/interactions/**/*` matches nothing, so T025 adds that line with the script.

## Phase 2: Foundational data (blocks all stories)

- [X] T003 [US4] Field and view for the type checkbox. Tests in `tests/test_leave_type_field.py` class
  `TestLeaveTypeField(HpeLeaveCommon)`: `test_default_true` (new type: `hpe_portal_available is True`),
  `test_copy_keeps_value` (copy of a type with False stays False), `test_form_view_has_group` (`env.ref("hr_holidays.edit_holiday_status_form")`
  combined arch of `hr.leave.type` `get_view` contains `hpe_portal_available`), `test_field_follows_native_acl` (a user with only
  `base.group_user` cannot write it: `with self.assertRaises(AccessError)`). Implement `models/hr_leave_type.py` per
  `data-model.md` §1.1, `views/hr_leave_type_views.xml` (record id `hr_leave_type_view_form_hpe`), imports in `models/__init__.py`.
  Test: `TestLeaveTypeField`
  Covers: FR-016.
  Evidence: red first (`Invalid field hpe_portal_available`), then update run of the addon: 5 tests, 0 failed (2026-12-24).
- [X] T004 [US4] [STRONG] Company field, constraint and settings. Tests in `tests/test_company_setting.py` class
  `TestAnnualLeaveSetting(HpeLeaveCommon)`: `test_default_empty`, `test_shared_type_accepted` (type without company),
  `test_own_company_type_accepted`, `test_other_company_type_refused` (company A with `type_other_company` raises
  `ValidationError` with the text "The annual leave type must be shared or belong to this company."), `test_ondelete_set_null`
  (unlink the type: the field is empty), `test_settings_related_field` (`res.config.settings` `create({"hpe_annual_leave_type_id":
  type_paid.id}).execute()` writes the current company), `test_settings_view_has_block` (arch of
  `res.config.settings` contains `hpe_time_off_block`). Class `TestAuthorizationSetting(HpeLeaveCommon)`: `test_default_hours` (1.0 and 3.0), `test_day_type_refused`,
  `test_other_company_type_refused`, `test_shared_hour_type_accepted`, `test_invalid_hours_refused` (minimum 0, maximum below minimum, maximum 25: the
  constraint, with `mute_logger("odoo.sql_db")`), `test_settings_write_company`. Then set `company_a.hpe_authorization_type_id = type_hours` in `_hpe_leave_setup`. Implement `models/res_company.py`, `models/res_config_settings.py`,
  `views/res_config_settings_views.xml` (id `res_config_settings_view_form_hpe_leave`) per `data-model.md` §1.2-1.3. The `sudo()` of
  both constraints has its `# sudo:` comment.
  Test: `TestAnnualLeaveSetting`, `TestAuthorizationSetting`
  Covers: FR-017, FR-022.
  Evidence: red first (unknown fields), then update run of the addon: 18 tests, 0 failed (2026-12-24). Guard broken once: the
  company and the unit comparison in both constraints of `res_company.py`; `test_other_company_type_refused` (both classes) and
  `test_day_type_refused` failed; restored. The hours limits are a database constraint, so the test expects `CheckViolation`.
  `sudo()`: the two constraints of the plan inventory.

## Phase 3: User Story 1 (P1): see my balances and my requests

- [X] T005 [US1] [STRONG] Offered types. Tests in `tests/test_offered_types.py` class `TestOfferedTypes(HpeLeaveCommon)`:
  `test_returns_free_and_allocated_types` (for `employee_a`: `type_paid`, `type_free`, `type_half`, `type_hours`, `type_doc`,
  `type_auto` present), `test_type_without_allocation_hidden` (`type_noalloc` absent), `test_hidden_flag_removes_type`
  (`type_hidden` absent), `test_other_company_type_absent` (`type_other_company` absent for `employee_a`, present for
  `employee_c`), `test_shared_type_visible_to_both_companies` (type without company and without country present for both),
  `test_country_rule` (shared type whose `country_id` differs from the employee company's country is absent), `test_archived_type_absent`,
  `test_no_allocation_for_other_employee` (`employee_b` allocation does not make `type_noalloc` appear for `employee_c`),
  `test_result_is_ordered_by_sequence`, `test_hour_type_only_when_authorization` (`type_hours_other` absent; `type_hours` absent after the setting is cleared). Implement `hr.employee._hpe_offered_leave_types()` in `models/hr_employee.py` exactly as
  `contracts/methods.md` §1.4 (`_inherit = "hr.employee"`; `@api.model` is NOT used, the method uses `self.ensure_one()`).
  Test: `TestOfferedTypes`
  Covers: FR-005, FR-022.
  Evidence: update run: `TestOfferedTypes` 10 tests, 0 failed (2026-12-24). Each guard broken alone, each made its test fail,
  then restored: company (`test_other_company_type_absent`), portal box (`test_hidden_flag_removes_type`), country
  (`test_country_rule`), allocation (`test_type_without_allocation_hidden`), authorization type
  (`test_hour_type_only_when_authorization`), cache reset (`test_no_allocation_for_other_employee`). The reset is needed: Odoo
  caches `has_valid_allocation` without the employee (`hr_leave_type.py:213`, no `depends_context`). `sudo()`: as in the plan
  inventory.
- [X] T006 [US1] Balances. Tests in `tests/test_balances.py` class `TestBalances(HpeLeaveCommon)`: `test_only_allocation_types`
  (result has one dict, `type_id == type_paid.id`, `name`, `remaining == 10.0`, `unit == "days"`, `remaining_text == "10 days"`),
  `test_pending_request_reduces_balance` (a `confirm` request of 2 days -> 8.0), `test_approved_request_reduces_balance`,
  `test_refused_request_does_not_reduce`, `test_hour_type_balance_unit` (type `requires_allocation=True`, `request_unit="hour"`, set as authorization type of company A, allocation
  of 40 hours -> `unit == "hours"`, `remaining == 40.0`; if the native value is in days, record the difference as gap G-L1-062 and
  adapt the unit text, never the number), `test_equals_native_dashboard_value` (`remaining` equals
  `type_paid.get_allocation_data(employee_a, today)[employee_a][0][1]["virtual_remaining_leaves"]`, SC-003), `test_other_employee_not_included`
  (`employee_b` request does not change `employee_a`). Implement `hr.employee._hpe_time_off_balances()` per `contracts/methods.md`
  §1.5 using ONE `get_allocation_data` call. Constants `HPE_LEAVE_*` are added in T008; until then use literals and move them
  there.
  Test: `TestBalances`
  Covers: FR-002, SC-003.
  Evidence: update run: `TestBalances` 8 tests, 0 failed (2026-12-24); with `max_leaves` in place of `virtual_remaining_leaves`
  4 of them failed. The native value of an hour type is in hours (40.0 for 5 days of 8 hours): that half of G-L1-062 is settled,
  no adaptation needed.
- [X] T007 [US1] [STRONG] Ownership choke point. Tests in `tests/test_find_own_leave.py` class `TestFindOwnLeave(HpeLeaveCommon)`:
  `test_own_leave_found`, `test_foreign_leave_returns_empty` (leave of `employee_b` asked by `employee_a`), `test_other_company_leave_returns_empty`,
  `test_unknown_id_returns_empty`, `test_non_int_returns_empty` (`"1"`, `None`, `True`, `1.5`, `[1]`), `test_negative_and_zero_return_empty`,
  `test_result_is_sudo_record` (`result.env.su`). Implement `hr.employee._hpe_find_own_leave(leave_id)` per `contracts/methods.md` §1.7
  (reject `bool` explicitly: `isinstance(leave_id, int) and not isinstance(leave_id, bool)`).
  Test: `TestFindOwnLeave`
  Covers: FR-014.
  Evidence: red first (no such method), then update run: `TestFindOwnLeave` 7 tests, 0 failed (2026-12-24). Guards broken once
  each: the owner in the domain (`test_foreign_leave_returns_empty`, `test_other_company_leave_returns_empty` failed) and the
  type check (`test_non_int_returns_empty` failed); restored. `sudo()`: as in the plan inventory.
- [X] T008 [US1] Module constants and status helpers. Tests in `tests/test_detail_values.py` class `TestStatusMapping(HpeLeaveCommon)`:
  `test_status_map_all_states` (`HPE_LEAVE_STATUS_MAP` equals the dict of `data-model.md` §2 and covers every key of
  `hr.leave._fields["state"].selection`), `test_portal_status_per_leave` (records in `confirm`, `validate1`, `validate`, `refuse`, `cancel` give
  `pending`, `pending`, `approved`, `refused`, `cancelled`), `test_state_labels` (`_hpe_time_off_state_labels()` maps `confirm` to "To Approve"
  and `validate1` to "Second Approval"). Implement the constants of `data-model.md` §2 and `_hpe_time_off_state_labels`,
  `_hpe_portal_status` in `models/hr_leave.py`; replace the literals of T006 by `HPE_LEAVE_*`.
  Test: `TestStatusMapping`
  Covers: FR-004.
  Evidence: update run: `TestStatusMapping` 3 tests, 0 failed (2026-12-24). T006 used no literal, so nothing to replace.
- [X] T009 [US1] Page values. Tests in `tests/test_page_values.py` class `TestPageValues(HpeLeaveCommon)`: `test_empty` (no leave: `rows == []`,
  `total == 0`, `step == 20`, balances present), `test_rows_of_other_employee_excluded`, `test_order_start_date_desc`, `test_row_shape` (keys exactly
  `id, type_name, date_from, date_to, duration, portal_status, status_label, state_label, url`; `url == "/my/ess/time-off/%d" % id`; dates are strings
  from `format_date`), `test_status_labels` (`Pending`, `Approved`, `Refused`, `Cancelled`), `test_pagination` (25 leaves: page 1 has 20 rows, page 2 has
  5, `total == 25`), `test_page_beyond_end_is_empty`, `test_rows_are_plain_values` (no recordset anywhere in the result: walk the dict and assert types
  are `str`, `int`, `float`, `bool`, `list`, `dict`). Implement `_hpe_time_off_page_values(page=1)` per `contracts/methods.md` §1.6.
  Test: `TestPageValues`
  Covers: FR-003, FR-004.
  Evidence: red first (no such method), then update run: `TestPageValues` 8 tests, 0 failed (2026-12-24). With an empty domain
  `test_rows_of_other_employee_excluded` failed; restored. The page beyond the end is part of `test_pagination`;
  `test_can_request_authorization` is new. `_hpe_authorization_type()` (contract 1.4b) is added here, because the page needs it;
  its own tests come with T031.
- [X] T010 [US1] [STRONG] Detail values and the two guards. Tests in `tests/test_detail_values.py` class `TestDetailValues(HpeLeaveCommon)`:
  `test_foreign_leave_returns_none`, `test_shape` (keys of `contracts/methods.md` §1.8), `test_description_returned` (`private_name`), `test_attachment_names_only`
  (an attachment on the leave: list of `{"name": ...}` only, no id, no url), `test_period_text_half_day` ("Morning" / "Afternoon" text, "" for a full day of a half-day type), `test_period_text_hours`
  ("08:00 to 10:00", `is_authorization` True), `test_can_withdraw_matrix` and `test_can_cancel_matrix` (table-driven over states `confirm`, `validate1`, `validate`, `refuse`, `cancel` x start
  tomorrow / today / yesterday: withdraw only `confirm` with start >= today; cancel only `validate1` and `validate` with start >= today), `test_today_is_employee_timezone`
  (patch `hr.employee._hpe_today` to return the day after the start: both guards False). Implement `_hpe_leave_detail_values(leave_id)` and the private guards
  `_hpe_leave_can_withdraw(leave)` / `_hpe_leave_can_cancel(leave)` in `models/hr_employee.py` (`contracts/methods.md` §1.8).
  Test: `TestDetailValues`
  Covers: FR-004, FR-011, FR-012.
  Evidence: update run: `TestDetailValues` 10 tests, 0 failed (2026-12-24). Guards broken once each, restored: the file filter
  (`test_attachment_of_hr_not_shown`), the date in withdraw (`test_can_withdraw_matrix`, `test_today_is_employee_timezone`), the
  states of cancel (`test_can_cancel_matrix`, `test_shape`); the owner was broken in T007. New: only files added by the employee
  are listed (S-09, G-L1-123).
- [X] T011 [US2] Form values. Tests in `tests/test_form_values.py` class `TestFormValues(HpeLeaveCommon)`: `test_types_are_offered_types_only`, `test_type_dict_shape` (`id`, `name`,
  `request_unit` in `day`/`half_day`, `support_document`, `requires_allocation`, `remaining_text`), `test_authorization_type_absent`, `test_remaining_text_only_for_allocation_types`,
  `test_half_day_hours` (standard calendar: "08:00 - 12:00" and "13:00 - 17:00"), `test_half_day_hours_empty_when_days_differ`, `test_today_is_iso_date_of_employee_timezone`, `test_description_max` (1000).
  Implement `_hpe_half_day_hours()` and `_hpe_leave_form_values()` per `contracts/methods.md` §1.4c and §1.9.
  Test: `TestFormValues`
  Covers: FR-005, FR-006, FR-010.
  Evidence: red first (no such method), then update run: `TestFormValues` 9 tests, 0 failed (2026-12-24). New:
  `test_half_day_hours_empty_without_fixed_schedule`.
- [X] T016 [US1] List page: template and route. HTTP tests first in `tests/test_time_off_controller.py` class `TestTimeOffPages(HpeLeaveHttpCommon)`: `test_list_renders_for_employee`
  (login `hpe_emp_a`, GET `/my/ess/time-off` 200, contains "Time Off" and "Request time off"), `test_list_shows_balance_and_status` (`type_paid` name, "10 days", a `confirm` leave shows "Pending"),
  `test_list_empty_state` (text "You have no time off requests yet."), `test_list_shows_only_own_requests` (a leave of `employee_b` with a unique description-free type name is absent),
  `test_pager_second_page` (25 leaves: `?page=2` shows 5 rows; `?page=abc` and `?page=0` and `?page=-3` render page 1), `test_notice_code_rendered` (`?hpe_notice=time_off_submitted`
  shows the text in an `alert-success`, `time_off_locked` in an `alert-warning`; `?hpe_notice=<script>` shows nothing), `test_list_get_creates_no_records` (count of `hr.leave` and `mail.message` unchanged), `test_status_badge_classes`. Implement
  `controllers/portal.py` (`HrPortalLeave(HrPortal)`, `_logger`, route `hpe_time_off` of `contracts/routes.md` §1.1, `from odoo.addons.portal.controllers.portal import pager as portal_pager`),
  `controllers/__init__.py`, template `portal_hpe_time_off` (plan.md) in `views/portal_templates.xml`, and the notice codes of routes.md §3.3 through an override of
  `_hpe_notice_messages` (call `super()`, add the five codes) and `_hpe_notice_tones` (call `super()`, add the three `success` codes). `__init__.py` imports `controllers`.
  Test: `TestTimeOffPages`
  Covers: FR-002, FR-003, FR-004, FR-015.
  Evidence: red first (404), then update run: `TestTimeOffPages` 9 tests, 0 failed (2026-12-24). New:
  `test_authorization_button_needs_the_setting` (since T032 `TestAuthorizationRoutes.test_button_only_with_type`); the pager test also asks for a page number above the limit. Durations are in a
  plain `<bdi>`, because "3 أيام" in a left-to-right one would swap number and word.

## Phase 4: User Story 2 (P1): request time off

- [X] T012 [US2] [STRONG] `_hpe_leave_check` part 1: input validation. Tests in `tests/test_leave_check.py` class `TestLeaveCheckInput(HpeLeaveCommon)`, each calling
  `employee_a._hpe_leave_check(values, full=False)` with `assertRaises(UserError)` and comparing `exception.args[0]` with the fixed text: `test_type_missing_or_not_numeric` (None, "", "abc", "1; drop", "0", "-5", "99999999999"
  -> "This time off type is not available."), `test_type_not_offered` (`type_hidden`, `type_other_company`, `type_noalloc` -> same message), `test_bad_date_format` ("2026-13-01", "01/02/2026", "", None ->
  "Please enter a valid date."), `test_end_before_start`, `test_full_day_on_half_day_type` (periods `am` and `pm`), `test_half_day` (one date,
  the same period twice; period "xx" or absent -> "The selected period is not valid."; bad date), `test_leave_length_invalid` ("xx"), `test_leave_length_absent_is_full`, `test_half_day_refused_on_day_type` ("This time off type cannot be taken as a half day."),
  `test_authorization_type_refused_in_time_off_form`, `test_hours_ignored` (posted hours and native period keys change nothing), `test_description_too_long` (1001 characters), `test_unknown_keys_ignored` (`employee_id`, `state` in the dict change nothing).
  Implement steps 1-4 of `contracts/methods.md` §1.10 in `hr.employee._hpe_leave_check` (returns after step 4 for now with the vals dict; T013 completes it).
  Test: `TestLeaveCheckInput`
  Covers: FR-006, FR-008, FR-025.
  Evidence: update run: `TestLeaveCheckInput` 14 tests, 0 failed (2026-12-24). Guards broken once each, restored: the type taken
  from all types instead of the offered ones (`test_type_not_offered`, `test_authorization_type_refused_in_time_off_form`
  failed), the authorization type left in (`test_authorization_type_refused_in_time_off_form` failed). The tests compare
  `str(exception)`: the texts of `tools.validation` are lazy translations, so `args[0]` is not a string.
- [X] T013 [US2] [STRONG] `_hpe_leave_check` part 2: duration, overlap, balance, mandatory day, document. Tests in `tests/test_leave_check.py` class `TestLeaveCheckRules(HpeLeaveCommon)`:
  `test_no_working_time` (Saturday and Sunday only -> "The selected dates contain no working time."), `test_overlap_with_pending` (`confirm` leave on the same days -> "You already have time off on some of these days."),
  `test_overlap_with_approved`, `test_no_overlap_with_refused_or_cancelled`, `test_overlap_not_checked_when_full_false`, `test_balance_enough`, `test_balance_not_enough` (11 days of `type_paid` -> "You do not have enough balance for this time off type."),
  `test_balance_counts_pending` (8 pending days + 3 new -> refused), `test_balance_negative_cap` (type with `allows_negative=True`, `max_allowed_negative=2`: 12 days accepted, 13 refused),
  `test_mandatory_day` (create `hr.leave.mandatory.day` with `name`, `start_date`, `end_date` covering one requested day, company A -> "These dates include a mandatory working day."),
  `test_mandatory_day_other_company_ignored`, `test_document_required_missing` (`type_doc`, `upload=None` -> "Please attach a supporting document for this time off type."), `test_document_valid_pdf_accepted`
  (a werkzeug `FileStorage` with bytes `b"%PDF-1.4 ..."`), `test_document_too_large` (10 MB + 1), `test_document_wrong_type` (bytes of a `.exe` named `a.pdf`), `test_optional_document_checked_for_every_type` (the same two files on `type_free` are refused; no file is accepted), `test_order_of_checks` (a request that is both overlapping and over balance reports the overlap),
  `test_returns_transient_record` (third return value is an unsaved `hr.leave`: `not new_leave.id`; `hr.leave` row count unchanged). Implement steps 5-10 of `contracts/methods.md` §1.10 (`new()` record, durations, `dashboard_warning_message`,
  balance from `get_allocation_data`, `has_mandatory_day`, `validate_upload` of 002).
  Test: `TestLeaveCheckRules`
  Covers: FR-008, FR-010.
  Evidence: red first, then update run: `TestLeaveCheckRules` 18 tests and `TestLeaveCheckInput` 15, 0 failed (2026-12-24).
  Guards broken once each, restored: overlap (`test_overlap_with_pending`, `test_order_of_checks`), balance (4
  `test_balance_*`), the day of the balance (`test_balance_on_the_day_of_the_leave`), mandatory day (`test_mandatory_day`),
  required document (`test_document_required_missing`), `validate_upload` (`test_optional_document_checked_for_every_type`),
  longest range (`test_very_long_range_refused` did not end). Too large and wrong type are one table-driven test. New: G-L1-124.
  `sudo()`: also in `_hpe_leave_check_document` (one number of the own company).
- [X] T014 [US2] [STRONG] `_hpe_leave_create`. Tests in `tests/test_leave_create.py` class `TestLeaveCreate(HpeLeaveCommon)`: `test_creates_confirm_leave_for_session_employee` (`hr.leave` exists with `employee_id == employee_a`, `state == "confirm"`, type, dates, `number_of_days == 2.0`),
  `test_employee_id_in_values_is_ignored` (`values["employee_id"] = employee_b.id` -> leave still belongs to `employee_a`), `test_state_in_values_is_ignored`, `test_description_stored` (`private_name`), `test_half_day_leave_created` (both periods `"pm"`, `number_of_days == 0.5`),
  `test_attachment_linked_server_side` (`ir.attachment` with `res_model == "hr.leave"`, `res_id`, safe `name`, mimetype `application/pdf`),
  `test_attachment_name_is_basename` (upload named `../../etc/passwd.pdf` -> `passwd.pdf`), `test_optional_attachment_linked` (upload on `type_free` is linked too), `test_no_attachment_without_upload`, `test_approver_activity_created` (a `mail.activity` for the
  employee's time off approver exists: `leave.activity_ids`), `test_no_validation_type_is_auto_approved` (`type_auto` -> `state == "validate"`), `test_returns_int_id`, `test_check_failure_creates_nothing`. Implement `_hpe_leave_create(values, upload=None)` per `contracts/methods.md` §1.12
  steps 1-5 (row lock with `odoo.tools.SQL`, corrected in research D9, `check`, savepoint, native `create`, attachment, id).
  Test: `TestLeaveCreate`
  Covers: FR-009, FR-010.
  Evidence: red first (no such method), then update run: `TestLeaveCreate` 12 tests, 0 failed (2026-12-24). Guard broken once:
  the forced `employee_id` replaced by the posted one; `test_employee_id_in_values_is_ignored` failed; restored. `sudo()`:
  `_hpe_leave_create`, `_hpe_leave_attach` (inventory updated). `test_returns_int_id` is an assertion in the `_create` helper.
- [X] T015 [US2] [STRONG] Create: double submit, native errors, no leakage. Tests added to `tests/test_leave_create.py` class `TestLeaveCreateRobustness(HpeLeaveCommon)`: `test_double_submit_second_is_overlap` (call twice with the same values: the second raises "You already have time off on some of these days.", one leave only),
  `test_row_lock_statement_executed` (patch `self.env.cr.execute` wrapper through `unittest.mock.patch.object(type(self.env.cr), "execute", autospec=True, side_effect=...)` recording statements: one contains `FOR UPDATE` and `hr_employee` before the first `INSERT INTO "hr_leave"`),
  `test_native_validation_error_becomes_fixed_message` (patch `hr.leave.create` on the model class to raise `ValidationError("Employee Mona Adel has no allocation")`: the raised `UserError` text equals "Your time off request could not be submitted. Please check the dates and try again." and does not contain "Mona"; `assertLogs("odoo.addons.hr_portal_eg_leave", "INFO")` has one line),
  `test_native_error_is_not_shown` (same through the HTTP route is in T023; here the text check), `test_savepoint_rolls_back_leave_when_attachment_fails` (patch `ir.attachment.create` to raise `ValueError`: the exception is not swallowed AND no leave remains because the controller transaction rolls back; assert the leave is absent after the savepoint of the test),
  `test_unexpected_exception_propagates` (a `RuntimeError` from native create is not converted). Complete step 3-4 of `_hpe_leave_create` (log with `_logger.info("time off create refused: %s", exception)`; only `ValidationError` and `UserError` are mapped). Note in the pull request that real two-process concurrency is proven only by the manual two-tab step of `quickstart.md` §6.
  Test: `TestLeaveCreateRobustness`
  Covers: FR-009, SC-005.
  Evidence: update run: `TestLeaveCreateRobustness` 6 tests, 0 failed (2026-12-24). Guards broken once each, restored: the lock
  back to `FOR UPDATE` (`test_second_transaction_must_start_again`, `test_row_lock_statement_executed` failed), the mapping of
  native errors (`test_native_validation_error_becomes_fixed_message`), the savepoint (`test_no_leave_when_attachment_fails`,
  the savepoint test under a clearer name). The planned `FOR UPDATE` lock did not work: two real simultaneous submits made 2
  leaves; with the update they make 1 (research D9).
- [X] T017 [US2] Duration preview and SC-004. Tests in `tests/test_preview.py` class `TestLeavePreview(HpeLeaveCommon)`: `test_full_days` (Monday-Tuesday: `{"ok": True, "display": "2 days", "days": 2.0, "hours": 16.0}`), `test_range_with_weekend_counts_working_days_only` (Friday to Monday -> 2 days),
  `test_half_day` (`leave_length=half`, `am` -> 0.5 day), `test_no_working_time_message` (`ok` False, message of the spec), `test_invalid_input_returns_message_not_exception` (bad date -> `{"ok": False, "message": "Please enter a valid date."}`),
  `test_preview_creates_nothing` (counts of `hr.leave`, `mail.message`, `mail.activity` unchanged), `test_preview_skips_overlap_balance_mandatory` (overlapping and over-balance request still `ok` True), `test_preview_equals_created_duration` (SC-004: for full days, half day and a range with a weekend inside; T031 adds the authorization, preview `days`/`hours` equal `number_of_days`/`number_of_hours` of the leave created with `_hpe_leave_create`
  with the same values; this test also confirms research fact "UNVERIFIED: `new()` computes durations" - when it fails, record the finding as a gap and fix `_hpe_leave_check` step 5), `test_unexpected_error_returns_fixed_message` (patch `_hpe_leave_check` to raise `RuntimeError`: `{"ok": False, "message": "The duration could not be calculated."}` and one ERROR log).
  Implement `_hpe_leave_preview(values)` per `contracts/methods.md` §1.11.
  Test: `TestLeavePreview`
  Covers: FR-007, SC-004.
  Evidence: update run: `TestLeavePreview` 10 tests, 0 failed (2026-12-24). The preview equals the created duration for full
  days, a range with a weekend, half-day types over two days, a morning and an afternoon (SC-004); `new()` computes durations,
  G-L1-062 resolved. New: `test_operational_error_is_left_to_odoo`. Test and method were written together; no red run.
- [X] T022 [US2] Form and detail templates. Extend `tests/test_time_off_controller.py` with class `TestTimeOffTemplates(HpeLeaveHttpCommon)` (these tests use the routes of T023, so write the tests now and run them after T023): `test_form_lists_only_offered_types`
  (hidden and other-company type names absent), `test_form_has_csrf_and_enctype` (`enctype="multipart/form-data"` and a `csrf_token` input), `test_form_has_length_choice_and_document` (both `leave_length` radios and the file input exist), `test_balance_not_in_type_label`, `test_form_has_no_employee_or_state_field` (no input named `employee_id`, `state`, `company_id`, `user_id`), `test_detail_shows_fields` (type, dates, duration, "Pending", native label "To Approve"),
  `test_detail_buttons_for_confirm_future` (withdraw form present, cancel form absent), `test_detail_buttons_for_validate_future` (cancel present, withdraw absent), `test_detail_no_buttons_for_past_or_refused`, `test_templates_use_logical_classes` (body of form and detail has no `text-left`, `text-right`, `ml-`, `mr-`, `float-left`, `float-right`).
  Implement templates `portal_hpe_time_off_new` and `portal_hpe_time_off_detail` in `views/portal_templates.xml` exactly as plan.md (collapse confirmations, no inline JavaScript, `t-out` only, no `t-raw`).
  Test: `TestTimeOffTemplates` (after T023)
  Covers: FR-004, FR-006, FR-010.
  Evidence: red first with T023 (34 tests, 32 failed, 2 errors without the routes), then update run of
  `TestTimeOffTemplates`, `TestTimeOffRoutes` and `TestFormValues`: 44 tests, 0 failed (2026-12-24). `max_upload_mb`
  added to `_hpe_leave_form_values` (`sudo()`, one number of the own company, inventory updated). The style sheet shows
  the block of the chosen length, so the script of T025 does not have to.
- [X] T023 [US2] [STRONG] Routes: detail GET, new GET, new POST, preview POST. HTTP tests first in `tests/test_time_off_controller.py` class `TestTimeOffRoutes(HpeLeaveHttpCommon)`: `test_new_page_200`, `test_post_new_success_redirects_to_detail` (303 to `/my/ess/time-off/<id>?hpe_notice=time_off_submitted`; follow it: "Your time off request was submitted."),
  `test_post_new_creates_leave_for_session_employee`, `test_post_ignores_extra_parameters` (`employee_id`, `state`, `company_id`, `user_id`, `date_from`), `test_post_overlap_shows_fixed_message_and_refills_form` (HTTP 200, text of the overlap message, previously chosen date in the HTML), `test_post_balance_message`,
  `test_post_mandatory_day_message`, `test_post_hidden_type_message` ("This time off type is not available."), `test_post_end_before_start_message`, `test_post_missing_document_message`, `test_post_upload_too_big_message`, `test_post_without_csrf_is_400` (nothing created), `test_post_native_error_shows_fixed_text` (patch `hr.leave.create` to raise
  `ValidationError("Mona Adel secret")`: body contains the fixed submit-failure text and not "secret" or "Mona"), `test_post_unexpected_exception_shows_generic_text` (patch to raise `RuntimeError("boom")`: "Something went wrong. Please try again or contact HR." and "boom" absent), `test_detail_own_200`, `test_detail_foreign_404_same_as_unknown` (identical status and body length for Youssef's id and id 999999999),
  `test_get_new_has_no_side_effect`, `test_preview_ok_json`, `test_preview_message_json`, `test_preview_without_csrf_is_400`, `test_preview_declared_before_int_route` (POST `/my/ess/time-off/preview` is not 404). Implement in `controllers/portal.py` the methods `hpe_time_off_new`, `hpe_time_off_submit`, `hpe_time_off_detail`, `hpe_time_off_preview` exactly as `contracts/routes.md` §1.2, §1.3, §2.1, §2.4
  (`ALLOWED_KEYS` module constant; `request.params.get(key)` per key only; `files.get("attachment")`; no `**kw` forwarded; `_logger.exception` without echoing the exception). Sudo: none in the controller.
  Test: `TestTimeOffRoutes`
  Covers: FR-006 to FR-010, FR-014, FR-015, SC-005.
  Evidence: see T022 for the run. Guards broken once each, restored: the owner in the domain of `_hpe_find_own_leave`
  (`test_detail_foreign_404_same_as_unknown` failed), only text from the allowed keys
  (`test_post_file_in_place_of_text`), the generic text for an unexpected error
  (`test_post_unexpected_exception_shows_generic_text`). `sudo()`: none in the controller.

## Phase 5: User Story 3 (P2): withdraw or cancel

- [X] T018 [US3] [STRONG] `_hpe_leave_withdraw`. Tests in `tests/test_withdraw_cancel.py` class `TestWithdraw(HpeLeaveCommon)`: `test_withdraw_confirm_future_deletes` (returns True, record gone), `test_withdraw_foreign_returns_false` (record of `employee_b` kept), `test_withdraw_unknown_returns_false`,
  `test_withdraw_validate1_locked`, `test_withdraw_validate_locked`, `test_withdraw_refused_locked`, `test_withdraw_cancelled_locked`, `test_withdraw_started_locked` (start today or earlier per patched `_hpe_today`: start == today is allowed, start < today is locked; boundary tested both sides), each locked case raises `UserError` with
  "This request can no longer be changed from the portal. Please contact HR." and leaves the record; `test_withdraw_native_unlink_refusal_is_mapped` (patch `hr.leave.unlink` to raise `UserError("native text")` -> the locked text). Implement per `contracts/methods.md` §1.13.
  Test: `TestWithdraw`
  Covers: FR-011.
  Evidence: red first (no such method), then update run: `TestWithdraw` 8 tests, 0 failed (2026-12-24). The four locked
  states are one table-driven test, `test_withdraw_other_states_locked`. Two real transactions: a withdrawal that began
  before an approval or before another withdrawal gets a serialization error, and on its second try the locked text or
  "not found" (`test_withdraw_at_the_moment_of_an_approval`, `test_double_click_on_withdraw`).
  Guards broken once each, restored: `_hpe_leave_can_withdraw` (`test_withdraw_other_states_locked`,
  `test_withdraw_started_locked`, `test_withdraw_at_the_moment_of_an_approval` failed), the savepoint
  (`test_withdraw_native_unlink_refusal_is_mapped`), only `UserError` mapped (both tests with two transactions).
  `sudo()`: none new.
- [X] T019 [US3] [STRONG] `_hpe_leave_cancel`. Tests added to `tests/test_withdraw_cancel.py` class `TestCancel(HpeLeaveCommon)`: `test_cancel_approved_future` (state `cancel`, returns True), `test_cancel_validate1_future`, `test_cancel_with_reason_posts_internal_note` (last `mail.message` of the leave has subtype `mail.mt_note`, body contains the reason),
  `test_reason_is_escaped` (reason `<script>x</script>` appears escaped in the note body), `test_reason_too_long_501` ("The reason is too long. The maximum is 500 characters."; leave unchanged), `test_reason_500_ok`, `test_reason_none_ok`, `test_cancel_confirm_locked` (pending requests are withdrawn, not cancelled), `test_cancel_started_locked`, `test_cancel_refused_locked`,
  `test_cancel_already_cancelled_locked`, `test_cancel_foreign_returns_false`, `test_cancel_native_validation_error_mapped` (patch `hr.leave._action_user_cancel` to raise `ValidationError`: locked text), `test_cancel_guard_is_ours` (assert the leave `_check_approval_update` is bypassed under sudo, research fact `hr_leave.py:1467-1470`: a leave of `employee_b` is still refused by ownership, and a started leave of `employee_a` is refused by the portal guard). Implement per `contracts/methods.md` §1.14.
  Test: `TestCancel`
  Covers: FR-012.
  Evidence: red first (18 errors, no such method), then update run: `TestCancel` 15 tests and `TestWithdraw` 8, 0 failed
  (2026-12-24). The locked states are one table-driven test, `test_cancel_other_states_locked`; an unknown id is checked in
  `test_cancel_foreign_returns_false`. Two real transactions: a cancellation that began before a refusal, before a reset to
  approval or before another cancellation gets a serialization error, and on its second try the locked text
  (`test_cancel_at_the_moment_of_a_refusal`, `test_cancel_at_the_moment_of_a_reset`, `test_double_click_on_cancel`).
  Guards broken once each, restored: `_hpe_leave_can_cancel` (eight of these tests failed, with a refused request
  cancelled in `test_cancel_at_the_moment_of_a_refusal`), the length check (`test_reason_too_long_501`), the savepoint
  (`test_cancel_native_validation_error_mapped`), only `UserError` mapped (the three tests with two transactions).
  `sudo()`: none new; the leave comes from `_hpe_find_own_leave`.
- [X] T024 [US3] [STRONG] Routes: withdraw POST and cancel POST. HTTP tests first in `tests/test_time_off_controller.py` class `TestWithdrawCancelRoutes(HpeLeaveHttpCommon)`: `test_withdraw_success_redirect` (303 to `/my/ess/time-off?hpe_notice=time_off_withdrawn`, leave deleted), `test_cancel_success_redirect` (303 to detail with `time_off_cancelled`, state `cancel`), `test_cancel_with_reason_note`,
  `test_withdraw_foreign_404_and_unchanged`, `test_cancel_foreign_404_and_unchanged`, `test_withdraw_approved_redirects_locked_notice` (303 to detail `?hpe_notice=time_off_locked`; follow: the fixed text), `test_cancel_pending_locked_notice`, `test_cancel_started_locked_notice`, `test_reason_too_long_notice` (303 to detail with `time_off_reason_too_long`, leave unchanged), `test_withdraw_get_is_405`, `test_cancel_get_is_405`,
  `test_withdraw_without_csrf_is_400`, `test_cancel_without_csrf_is_400`, `test_extra_parameters_ignored` (`employee_id`, `state` in the POST). Implement `hpe_time_off_withdraw` and `hpe_time_off_cancel` exactly as `contracts/routes.md` §2.2-2.3 (`UserError` -> locked redirect; `False` -> `request.not_found()`; the cancel route checks `len(reason) <= 500` first and redirects with the reason notice).
  Test: `TestWithdrawCancelRoutes`
  Covers: FR-011, FR-012, FR-014, FR-015.
  Evidence: red first (13 of 14 tests failed, no such routes), then update run: `TestWithdrawCancelRoutes` 14 tests, 0 failed
  (2026-12-24). The tests of the two routes that check the same thing share one method (`test_foreign_404_and_unchanged`,
  `test_get_is_405`, `test_without_csrf_is_400`). Added: a file posted as the reason, an unexpected exception, a real retry
  after a serialization failure (`test_serialization_failure_is_retried`).
  Guards broken once each, restored: the owner in the domain of `_hpe_find_own_leave` (`test_foreign_404_and_unchanged`),
  re-raising `OperationalError` (`test_serialization_failure_is_retried`), CSRF (`test_without_csrf_is_400`), POST only
  (`test_get_is_405`), the catch of any exception (`test_unexpected_exception_shows_fixed_text`: status 500 without it).
  `sudo()`: none new.

## Phase 6: User Story 4 (P3) and dashboard hooks

- [X] T020 [US4] [STRONG] Annual leave balance, remaining days and pending count. Tests in `tests/test_annual_balance.py` class `TestAnnualBalance(HpeLeaveCommon)`: `test_none_when_no_type_configured`, `test_balance_of_configured_type` (company A type `type_paid` -> `{"remaining": 10.0, "unit": "days"}`), `test_none_when_type_archived`, `test_none_when_type_of_other_company`
  (configure `type_paid`, then change the type's `company_id` to company B: the constraint does not re-run on the type, the method returns `None`), `test_none_when_type_needs_no_allocation` (`type_free`), `test_zero_when_no_allocation_tuple` (`type_noalloc` configured -> `remaining == 0.0`), `test_hours_unit`, `test_remaining_days_wrapper` (`_hpe_annual_leave_remaining_days()` equals `balance["remaining"]`, `None` when balance is `None`),
  `test_other_company_employee_uses_own_company_setting` (company B type for `employee_c`), `test_pending_count_counts_confirm_and_validate1_only` (leaves in all five states -> 2), `test_pending_count_only_own` (a leave of `employee_b` is not counted), `test_pending_count_is_int`. Implement `_hpe_annual_leave_balance`, `_hpe_annual_leave_remaining_days`, `_hpe_pending_leave_count` per
  `contracts/methods.md` §1.15-1.17. The dashboard cards are NOT written here (spec 006 T005, gap G-L1-101).
  Test: `TestAnnualBalance`
  Covers: FR-018.
  Evidence: red first (14 errors, no such methods), then update run: `TestAnnualBalance` 14 tests, 0 failed (2026-12-24). Added
  here: a pending request lowers the balance, and a type shared by all companies works. Guards broken once each, restored: the
  owner in the domain of the count (`test_pending_count_only_own` failed), the company of the type
  (`test_none_when_type_of_other_company`), the archived type (`test_none_when_type_archived`).
- [X] T021 [US1] Service tile. Tests in `tests/test_tiles.py` class `TestTimeOffTile(HpeLeaveHttpCommon)`: `test_tile_appended_to_super` (patch the core hook to return one tile: the result has it plus the time off tile), `test_tile_shape` (exact dict of `contracts/methods.md` §1.1: key `time_off`, sequence 50, url `/my/ess/time-off`, icon `fa-calendar`, `badge` False), `test_tile_title_translated_string`,
  `test_dashboard_page_links_to_time_off` (HTTP: `/my/ess` as `hpe_emp_a` contains `href="/my/ess/time-off"`). Implement `_hpe_service_tiles` in `models/hr_employee.py`.
  Test: `TestTimeOffTile`
  Covers: FR-001.
  Evidence: red first (no `time_off` tile, no link on the dashboard), then update run: `TestTimeOffTile` 4 tests, 0 failed
  (2026-12-24). The class is an `HpeLeaveHttpCommon`, because one test opens the dashboard.
- [X] T025 [P] [US2] Interaction `static/src/interactions/time_off_preview.js` per plan.md (class `HpeTimeOffPreview`, selector `.o_hpe_time_off_form`, registry `public.interactions`, key `hr_portal_eg_leave.time_off_preview`): on start and on change of type or dates it applies the selected type's `data-unit` (shows `.o_hpe_choice` for `half_day`, then `.o_hpe_full` or `.o_hpe_half` by the chosen length; fills "Available balance"; makes the document required when `data-support == "1"`),
  collects only the preview fields into `FormData` with `odoo.csrf_token`, POSTs `/my/ess/time-off/preview` and writes `display` or `message` into `.o_hpe_duration` with `textContent`; `waitFor` on every `fetch`; debounce 300 ms; no `_t`, no `console.log`, no `innerHTML`. Test: Odoo tour is out of scope (spec 006); instead a static test in `tests/test_time_off_controller.py` class `TestPreviewAssets(TransactionCase)`: `test_js_has_no_forbidden_calls` (the file text contains none of `innerHTML`, `console.log`, `publicWidget`, `_t(`),
  `test_js_registered_in_manifest_assets` (manifest assets list contains the interactions glob), and the manual step of `quickstart.md` §3. On the authorization form (T032) it limits the end times to the company's minimum and maximum. Also fill `static/src/scss/hpe_time_off.scss` per plan.md.
  Test: `TestPreviewAssets`
  Covers: FR-007.
  Evidence: red first (no script, no asset line), then update run: `TestPreviewAssets` 3 tests and `TestTimeOffTemplates` 10, 0
  failed (2026-12-24). The third asset test finds the script in the bundle Odoo builds. The style sheet was filled in T016 and
  T022. The script sends nothing while a shown field is empty, and it has one text of its own (an expired session), in
  `portal_hpe_time_off_duration`. The end times are in the script; their form comes with T032. What the script does is proved in
  T035; the browser step of `quickstart.md` §3 is MANUAL and not run.
- [X] T026 [STRONG] Security test suite. `tests/test_time_off_security.py` class `TestTimeOffSecurity(HpeLeaveHttpCommon)` tagged `hpe_security`: `test_anonymous_redirected_to_login` (every route of `contracts/routes.md` §4: GET pages `assertRedirectsToLogin`; POST routes redirect, nothing created),
  `test_customer_get_redirects_to_my_with_notice` (login `hpe_customer`: list, new, detail -> 303 to `/my?hpe_notice=no_access`), `test_customer_preview_is_403_json`, `test_customer_post_creates_nothing`, `test_employee_a_cannot_open_b_leave` (detail 404, withdraw 404, cancel 404, records unchanged), `test_company_b_employee_cannot_open_company_a_leave`,
  `test_not_found_and_not_owned_are_indistinguishable` (status, body length), `test_post_without_csrf_400_all_post_routes`, `test_post_extra_fields_ignored`, `test_get_routes_change_nothing`, `test_revoked_employee_redirected` (set `hpe_portal_enabled = False` for `employee_a`: list and detail redirect to `/my?hpe_notice=no_access`), `test_archived_employee_redirected`,
  `test_call_kw_denied_on_leave_models` (`assertCallKwDenied` for `hpe_emp_a` and `hpe_customer` on `hr.leave` `search_read`, `hr.leave` `create`, `hr.leave.type` `search_read`, `hr.leave.allocation` `search_read`, and for the private methods `_hpe_leave_create`, `_hpe_find_own_leave` on `hr.employee`), `test_attachment_not_downloadable` (own leave with an attachment: `/web/content/<id>` as `hpe_emp_a` is not 200 and returns no bytes),
  `test_no_acl_rows_in_addon` (`ir.model.access` and `ir.rule` records whose xml id module is `hr_portal_eg_leave`: none; none names `base.group_portal` or `hr_portal_eg.group_hpe_employee`), `test_error_text_is_fixed` (force `ValidationError("Mona secret")` in `create`: response has no "secret"), `test_sudo_inventory_matches` (read `models/hr_employee.py` and `models/res_company.py` text: every line containing `sudo(` is preceded within 2 lines by a comment containing `sudo:`).
  Run through `make test ADDON=hr_portal_eg_leave TEST_TAGS=hpe_security`. Review line by line with `implementation-guide.md` §4.2.
  Test: `TestTimeOffSecurity`
  Covers: FR-014, FR-015, FR-019, SC-002, SC-005.
  Evidence: the pages exist since T032, so each guard was seen red on a broken copy. Update run (2026-12-24, rule 27): `TestTimeOffSecurity`
  15 tests and `TestSudoInventory` 2 tests, 0 failed. Broken once each, restored: the owner in `_hpe_find_own_leave`
  (`test_employee_a_cannot_open_b_leave`, `test_company_b_employee_cannot_open_company_a_leave` and
  `test_not_found_and_not_owned_are_indistinguishable` failed), a posted `employee_id` and a posted `notes` used in the create
  (`test_post_extra_fields_ignored`), the portal flag of a revoked employee (`test_revoked_employee_redirected`), the file of the own
  request made public (`test_attachment_not_downloadable`), CSRF of withdraw (`test_post_without_csrf_400_all_post_routes`), the
  native text in the create error (`test_error_text_is_fixed`), a read ACL for `group_hpe_employee` on `hr.leave`
  (`test_call_kw_denied_on_leave_models` and `test_no_acl_rows_in_addon`), a `sudo()` outside the inventory (both tests of
  `TestSudoInventory`). An archived employee is refused in more than one place: `test_archived_employee_redirected` still passed without
  the active filter and the group check, and failed when the portal flag was removed too. The three `test_customer_...` names of the task are one
  test, `test_customer_gets_nothing`. No new `sudo()`.
- [X] T027 [P] Query budget (SC-006). `tests/test_query_count.py` class `TestQueryCount(HpeLeaveHttpCommon)`: `test_list_query_count_does_not_grow` (log in, warm up, count queries of `GET /my/ess/time-off` with 1 request, create 19 more, count again with `self.assertQueryCount`-style helper or `self.cr.sql_log_count` difference: equal),
  `test_page_values_two_queries_for_rows` (the two searches of `_hpe_time_off_page_values` counted by statement text containing `FROM "hr_leave"`: at most 3). If counts grow, fix with prefetch (`mapped` before the loop), never raise the bound.
  Test: `TestQueryCount`
  Covers: SC-006 (query count).
  Evidence: update run (2026-12-24): `TestQueryCount` 3 tests, 0 failed. The page costs 31 queries with 1 request and with 20 (types without
  an allocation), and 32 with 3 and with 20 when a type has an allocation (`test_query_count_with_an_allocation`, added): Odoo reads
  the leaves of that type once for the balance. Seen red on a copy that searches each leave again: 70 instead of 32, and 42 reads of
  `hr.leave` where at most 3 are allowed. The bound of 3 leaves out what Odoo reads for the balances.
- [X] T028 [P] [US3] Demo data `demo/hr_portal_eg_leave_demo.xml` (listed in the manifest `demo`, records `noupdate="1"`, ids prefix `hpe_leave_`): (1) `hr.leave.allocation` `hpe_leave_alloc_mona`, `hpe_leave_alloc_youssef`, `hpe_leave_alloc_ahmed`: `name` "Paid Time Off (demo)", `holiday_status_id` `ref="hr_holidays.leave_type_paid_time_off"`, `number_of_days` 21,
  employee refs `hr_portal_eg.hpe_employee_mona` etc., `state` `confirm`, `date_from` `time.strftime('%Y-01-01')`, `date_to` `time.strftime('%Y-12-31')`, followed by one `<function model="hr.leave.allocation" name="action_approve">` per record (pattern `hr_holidays/data/hr_holidays_demo.xml:83-91,122-124`);
  (2) `hr.leave` `hpe_leave_mona_approved` (Paid Time Off, for Mona, two consecutive days in the past: `request_date_from` = today minus 21 days and `request_date_to` = today minus 20 days, written as `eval="(DateTime.today() + relativedelta(days=-21)).strftime('%Y-%m-%d')"`; if either day is not a working day of the Cairo calendar the implementer shifts both by whole weeks (-28 / -27) until both are working days),
  then validated by `<function model="hr.leave" name="_action_validate" eval="[[ref('hpe_leave_mona_approved')], False]"/>` (second argument `check_state=False`; the `function` tag calls the method with `getattr`, so a private name is allowed, `odoo/tools/convert.py:185-200`); `hpe_leave_mona_pending` (Paid Time Off, two weekdays about 10 and 11 days ahead chosen the same way, state stays `confirm`); (3) Hala: `res.groups` record `hr_holidays.group_hr_holidays_user` with `users` `Command.link(ref('hr_portal_eg.hpe_user_hala'))`
  and Hala added to `responsible_ids` of `hr_holidays.leave_type_paid_time_off` (second approver, gap G-L1-107); (4) both companies: `<function model="res.company" name="write">` setting `hpe_annual_leave_type_id` to `ref('hr_holidays.leave_type_paid_time_off')` for `hr_portal_eg.hpe_company_nile_heights` and `hr_portal_eg.hpe_company_nile_heights_ksa`;
  (5) `hr.leave.type` `hpe_leave_type_authorization` "Authorization" (`request_unit` `hour`, `requires_allocation` False, `leave_validation_type` `manager`, no company), set as `hpe_authorization_type_id` in the same `write` calls, and `hr_holidays.leave_type_unpaid` written to `request_unit` `half_day` so it stays requestable (gap G-L1-113). Karim needs nothing: native `hr.employee.create` makes the manager of an employee its `leave_manager_id` and adds the user to
  `hr_holidays.group_hr_holidays_responsible` (`hr_holidays/models/hr_employee.py:194-210`). Because demo dates age (gap G-L1-108), the file header comment says "reload with make demo".
  Test: `make demo` finishes with a clean log (`scripts/check_odoo_log.sh`), and spec 006 `TestDemoData.test_mona_has_pending_and_approved_leave` passes.
  Covers: FR-021.
  Evidence: `make demo DEMO_DB=hrp_demo005` finished with "OK - clean log" (2026-12-24), all three addons. What it holds is checked by
  `TestTimeOffDemo` (T036). The spec 006 test named above does not exist yet: not run. Three things differ from the text: the
  allocation runs from the year of today minus 21 days to the year of today plus 21 days, because in the last weeks of a year the
  pending request falls in January, outside an allocation of one calendar year; the two requests are a Wednesday and a Thursday (three weeks ago, and
  on or after today plus 10), checked by calculation for 800 days: always working days, never the "next Monday and Tuesday" of
  `quickstart.md` §3; the type "Authorization" has an empty country, otherwise Odoo gives it the country of the first company and
  Mona gets no button (new gap G-L1-126).
- [ ] T029 [MANUAL] Run the quickstart (`quickstart.md`) on a fresh `make demo` database in English and Arabic (Arabic RTL check manual while `rtlcss` is missing, G-GEN-012); fix findings with tests, not by editing expectations; record the result in the pull request.
  Covers: SC-001, SC-006 (time), FR-020 (Arabic screens).
  Evidence: MANUAL, for the maintainer.
- [X] T030 Coverage and lint: `make coverage ADDON=hr_portal_eg_leave` (>= 90 %), `make lint`, `make test ADDON=hr_portal_eg_leave` with a clean log (no WARNING, ERROR, CRITICAL), `make test ADDON=hr_portal_eg_leave TEST_TAGS=hpe_security`. Add tests for uncovered lines; never exclude files. Check `grep -rn "sudo(" addons/hr_portal_eg_leave` against the sudo inventory of plan.md.
  Covers: SC-007.
  Evidence: `make coverage ADDON=hr_portal_eg_leave` -> 315 tests, 0 failed, clean log, 545 statements, 1 missed, 99 %: the line
  that lets Odoo run a submit again. Added `TestTimeOffRoutes.test_serialization_failure_is_retried` (with a file); it fails when
  that `except` is removed. Then the addon in three parts under coverage: 316 tests, 0 failed, clean logs, 100 %.
  `make test ADDON=hr_portal_eg_leave TEST_TAGS=hpe_security` -> 0 failed, clean log; 185 of its tests are of this addon. `make lint`
  passed. The methods that call `sudo()` are those of the inventory (2026-12-24).

## Phase 7: User Story 5 (P2): authorization

- [X] T031 [US5] [STRONG] Authorization in the model. Tests first in `tests/test_authorization.py` class `TestAuthorization(HpeLeaveCommon)` (standard calendar: 08:00 - 12:00 and 13:00 - 17:00): `test_type_from_setting` (empty when the setting is empty, the type is archived, hidden, of another company, or changed to days),
  `test_form_values` (first option 08:00, last 17:00, `min_hours` 1.0, `max_hours` 3.0, `work_start`, `work_end`; `None` without a type), `test_create_two_hours` (09:00 to 11:00: `state == "confirm"`, `number_of_hours == 2.0`, `employee_id == employee_a`), `test_length_limits` (1 and 3 hours accepted, 0.5 and 3.5 refused with the fixed text),
  `test_company_limits_used` (maximum 2 in the settings: 3 hours refused), `test_bad_hours` ("-1", "24", "abc", "9.25", end <= start), `test_outside_schedule_refused` (07:00 to 09:00, 16:00 to 18:00, 17:00 to 18:00), `test_across_break_refused` (11:00 to 14:00), `test_non_working_day_refused`,
  `test_second_schedule_not_considered` (main schedule 08:00 - 16:00, `hpe_second_calendar_id` 10:00 - 18:00: 15:00 to 17:00 refused), `test_posted_type_ignored` (`holiday_status_id` of `type_paid` still creates `type_hours`), `test_upload_ignored`, `test_overlap_refused`,
  `test_no_allocation_no_limit` (four requests of 3 hours accepted), `test_balance_with_allocation` (type needs an allocation, 4 hours allocated: 3 accepted, then 2 refused with the balance text; `remaining_text == "4 hours"` before), `test_preview_equals_created_hours`. Implement `_hpe_authorization_type`, `_hpe_working_hours`, `_hpe_authorization_form_values`
  and the `authorization=True` path of `_hpe_leave_check`, `_hpe_leave_preview`, `_hpe_leave_create` (`contracts/methods.md` §1.4b, 1.4c, 1.9b to 1.12). Test: `TestAuthorization`
  Covers: FR-022 to FR-025, SC-004.
  Evidence: red first (no `authorization` argument, no form values), then update run: `TestAuthorization` 21 tests, and with the
  check, create and preview classes 82, 0 failed (2026-12-24). Added here: the hours of a changed schedule, a start at 00:00 (Odoo
  reads 0.0 as "not given"), an overlap with an approved request, a posted employee. Guards broken once each, restored: the
  counted length must equal the asked one (`test_outside_schedule_refused`, `test_across_break_refused`,
  `test_second_schedule_not_considered` and two more failed), the posted type is not read (`test_posted_type_ignored`), the limits
  of the company (`test_length_limits`, `test_company_limits_used`).
- [X] T032 [US5] [STRONG] Authorization page, routes and button. HTTP tests first in `tests/test_time_off_controller.py` class `TestAuthorizationRoutes(HpeLeaveHttpCommon)`: `test_button_only_with_type`, `test_form_200` (date, two time lists, hint with the working hours, no type, employee or file input), `test_form_without_type_redirects`, `test_post_success_redirects_to_detail`
  (detail shows "Date" and "Time"), `test_post_without_type_creates_nothing`, `test_post_invalid_refills_form`, `test_post_extra_parameters_ignored`, `test_post_without_csrf_is_400`, `test_preview_authorization`; add both routes to the route lists of `TestTimeOffSecurity` (anonymous, customer, revoked). Implement `contracts/routes.md` §1.2b, §2.1b and the `form` key
  of §2.4, template `portal_hpe_time_off_authorization`, the button on the list page, and the end times in the Interaction. Test: `TestAuthorizationRoutes`, `TestTimeOffSecurity`
  Covers: FR-022, FR-023.
  Evidence: red first (404 on both routes; the preview asked for a type), then update run (2026-12-24): `TestAuthorizationRoutes` 11 tests,
  `TestTimeOffSecurity` 4, `TestPreviewScript` 14, `TestTimeOffTemplates` 10, `TestTimeOffRoutes` 24, 0 failed. New:
  `test_form_shows_the_balance_of_an_allocation`, `test_post_unexpected_exception_shows_generic_text`. The script test now runs on the
  rendered page and posts to the server what the script sends. Broken once each, restored: CSRF on the POST route
  (`test_post_without_csrf_is_400` failed), the employee check of the POST route (`test_customer_gets_nothing`,
  `test_revoked_employee_redirected`), only the allowed keys and `authorization=True` (`test_post_extra_parameters_ignored`).
  `sudo()`: none.

## Phase 8: Checks added on 2026-12-24 (lessons of the reviews of 004)

These tasks add checks; they do not change what T001 to T032 ask for.

- [X] T034 [STRONG] Native entry points. Read "Native routes and methods" in `research.md`. In `tests/test_native_guard.py` class `TestNativeLeaveGuard(HpeLeaveHttpCommon)`
  tagged `hpe_security`, call each one as `hpe_emp_a` and `hpe_customer`: `test_leave_action_links_change_nothing` (`/leave/approve`, `/leave/validate`, `/leave/refuse` with a **valid**
  token, on own and foreign leaves, `confirm` and `validate`), `test_allocation_action_links_change_nothing` (`/allocation/validate`, `/allocation/refuse`), `test_native_rpc_methods_give_no_data`
  (every method of the research table), `test_portal_user_as_time_off_approver_cannot_approve` (`leave_manager_id` = the portal user), `test_internal_approver_keeps_native_links`. Where a call gives data or
  changes a record, add a guard as in `hr_portal_eg_attendance/controllers/native_guard.py`; keep native behaviour for internal users. Where Odoo already refuses, keep the test and add no
  code. Write in the documents only what the tests prove.
  Test: `TestNativeLeaveGuard`
  Covers: FR-013, FR-019, SC-002.
  Evidence: red first: 17 failures, all in two places (company holidays and mandatory days; return date of a colleague under the same
  parent contact); every other entry point was already refused. Then update run (2026-12-24): `TestNativeLeaveGuard` 8 tests, 0 failed,
  with this addon alone and with all addons, there together with `TestNativeAttendanceGuard` (14 tests, 0 failed). New guards in
  `models/native_guard.py`, no `sudo()`. Broken once each, restored: the internal-user check (`test_company_days_give_no_data` failed),
  the field access and the "on leave" filter (`test_return_date_of_a_colleague`). A search over all public methods found nothing more
  (`research.md`). New gap G-L1-125.
- [X] T035 Run the real script. `tests/time_off_preview_runner.js` and `tests/test_preview_script.py` class `TestPreviewScript(HpeLeaveHttpCommon)`, as `attendance_punch_runner.js` and `test_punch_script.py` of
  spec 004 (Node, stubbed browser, with `setup`, `willStart` and `start`): `test_registered_on_the_form`, `test_blocks_follow_the_type`, `test_document_required_follows_the_type`, `test_balance_follows_the_type`,
  `test_request_fields` (never the description or the file), `test_server_accepts_what_the_script_sends`, `test_message_written_as_text`, `test_network_failure_writes_nothing`,
  `test_expired_session_is_not_a_network_failure` (redirect to the login page), `test_late_answer_does_not_replace_newer`, `test_authorization_end_times`.
  Test: `TestPreviewScript`
  Covers: FR-007, FR-023.
  Evidence: the script exists since T025, so each proof was seen red on a broken copy. Update run: `TestPreviewScript` 14 tests, 0
  failed (2026-12-24). The runner gets the form of the page the server renders; the end times used a small form written in the test
  until T032 had the real one. Broken once each, restored: the check for a newer request
  (`test_late_answer_does_not_replace_newer` and `test_answer_during_the_debounce_is_dropped` failed), the count at a change
  (`test_answer_during_the_debounce_is_dropped`), the redirect (`test_expired_session_is_not_a_network_failure`), the emptied
  duration and the shortest length (`test_authorization_end_times`), the required document
  (`test_document_required_follows_the_type`).
- [X] T036 Checks no earlier task asks for. `tests/test_time_off_design.py` class `TestTimeOffDesign(HpeLeaveHttpCommon)`: `test_hostile_values_are_escaped` (type name, description, file name with HTML on every page),
  `test_dates_and_durations_in_ltr_bdi`, `test_names_in_bdi`, `test_decorative_icons_aria_hidden`, `test_status_shown_without_actions`, `test_scss_rules` (no hex colour, `--bs-`, `left`, `right`).
  `tests/test_time_off_demo.py` class `TestTimeOffDemo`: `test_demo_allocations_and_requests`, `test_demo_settings_and_roles`; skipped without demo data and run by `make demo-ci` like
  `TestDemoData` (the test named in T028 belongs to spec 006 and does not exist yet).
  Test: `TestTimeOffDesign`, `TestTimeOffDemo`
  Covers: FR-020 (texts, right to left), FR-021, design rules.
  Evidence: update run (2026-12-24): `TestTimeOffDesign` 6 tests, 0 failed. `TestTimeOffDemo` 2 tests, 0 failed, on a copy of a fresh
  `make demo` database; it is skipped without demo data. Found and fixed: the working hours of the authorization form were not in
  `<bdi dir="ltr">` (seen red). A duration is text ("2 days"), so it is in a plain `<bdi>`. Each other test was seen red on a broken
  copy: description as markup, file name outside `<bdi>`, an icon without `aria-hidden`, an empty status, `margin-left` and a hex colour.
  `make demo-ci` now names `TestTimeOffDemo` and ran it (T033). Looked at with headless Chrome on the demo
  database as Mona, 360 px, English and Arabic: list, form, authorization, pending request (the approved one in English only). No
  sideways scroll, no field, link or button under 44 px, right to left mirrored. Three small things to judge in T029: "Choose a time"
  is cut off in the two time lists, a single balance card fills half of the row, and the texts are English until spec 006. This does
  not replace T029.
- [X] T033 Close-out: `CHANGELOG.md` `[Unreleased]` (Added and Security, and the "empty addon" line of `hr_portal_eg_leave`); addon `README.rst`; sudo inventory of `plan.md` and `docs/security-model.md` against
  `grep -rn "sudo(" hr_portal_eg_leave`; gaps and index; `research.md` UNVERIFIED rows; `docs/odoo19-reference.md` for shared facts; `Status` of `spec.md`; manifest lists and `__init__.py` imports; the
  tables of this file; the grep of every number in the register. The `.pot` and Arabic come with spec 006.
  Test: `make test` (all addons), `make lint`, `make demo`, `make test-ci` when Docker is running.
  Covers: documents.
  Evidence: all addons at `e6b90ec`, in two runs at the same time: 386 and 526 tests, 0 failed, clean logs; `make demo`
  (`hrp_demo005`) clean log; `make lint` passed. After that only the test of T030 and documents changed; with it 913 tests. A script
  found every test named in the two tables above and every FR and SC of `spec.md`. `make test-ci` and `make demo-ci`
  NOT RUN then: Docker was off. Run later on 2026-12-24 by the review on this commit (`f20da06`): `make test-ci` 913 tests and
  `make demo-ci` 17 tests, the 2 of `TestTimeOffDemo` included, 0 failed, clean logs.
- [X] T037 [STRONG] Findings F-01 to F-05 of `review.md`. Balance of a request over two allocations (F-01), types with an allocation
  that starts later (F-02), a limit on how far away the first day is (F-03), approvers told of a cancellation without a reason (F-04),
  one close-out out of `f20da06` and the detached `e51edb0` (F-05).
  Covers: FR-005, FR-007, FR-008, FR-012, FR-024.
  Evidence: the new tests fail on the code of `f20da06`. The addon, as its `hpe_security` tests and the others: 195 + 133 = 328 tests; the
  other two addons 597; 0 failed, clean logs. `make coverage ADDON=hr_portal_eg_leave` 100 % (600 statements, 327 tests). `make lint`
  passed. `make demo` clean, `TestTimeOffDemo` 2 tests. In Docker `make test-ci` 924 tests and `make demo-ci`, 0 failed, clean logs.
  `test_accrual_leaves_later_requests_out` and two setups of `test_balance_is_the_one_of_odoo` were added after the coverage and
  `test-ci` runs; the code did not change after them. Guards broken once in a copy, each caught: the limit for past days
  (`test_first_day_too_far_away_refused`), the default reason (`test_approver_is_told_with_and_without_a_reason`), later allocations
  and ended ones (`test_allocation_of_a_later_period`), the balance of the first day (`test_balance_is_the_one_of_the_first_day`),
  the part of a request in each allocation (`test_balance_over_two_allocations`), later requests (`test_balance_is_the_one_of_odoo`)
  and later requests on an accrual plan (`test_accrual_leaves_later_requests_out`) (2026-12-24).

## Dependencies and order

T001 -> T002 -> T003 -> T004. T003 -> T005 -> T006 -> T007 -> T008 -> T009 -> T010 -> T011. T016 after T009 (template and list route; needs `_hpe_notice_messages` from 002). T012 -> T013 after T005, T006, T007. T013 -> T014 -> T015. T017 after T013 and T014. T018, T019 after T010 and T007. T020 after T006. T021 after T002.
T022 and T023 together after T011, T014, T017 (write the T022 tests first, T023 makes them pass). T024 after T018, T019, T022. T025 after T023. T026 after T023, T024. T027 after T016. T028 after T020 and spec 001 demo base. T031 after T014, T017; `test_second_schedule_not_considered` needs spec 003 T030. T032 after T023, T025, T026, T031. T029 and T030 after T032. T029 after T028. T030 last.
Added on 2026-12-24: T034 after T024 and T026. T035 after T025 and T032. T036 after T028 and T032. T030 after T034, T035 and T036. T033 after T030. T037 after the review. T029 is for the maintainer.

## Requirement coverage (keep in step with the tests)

| Requirement | Tasks | Tests (class.method) |
|---|---|---|
| FR-001 tile | T021 | `TestTimeOffTile.test_tile_shape`, `test_tile_appended_to_super`, `test_dashboard_page_links_to_time_off` |
| FR-002 balances | T006, T016 | `TestBalances.*`, `TestTimeOffPages.test_list_shows_balance_and_status` |
| FR-003 own requests, 20 per page | T009, T016 | `TestPageValues.test_rows_of_other_employee_excluded`, `test_order_start_date_desc`, `test_pagination`, `TestTimeOffPages.test_pager_second_page` |
| FR-004 status mapping | T008, T010, T022 | `TestStatusMapping.*`, `TestTimeOffTemplates.test_detail_shows_fields` |
| FR-005 offered types | T005, T011, T037 | `TestOfferedTypes.*`, `TestFormValues.test_types_are_offered_types_only` |
| FR-006 accepted fields | T012, T022, T023 | `TestLeaveCheckInput.*`, `TestTimeOffTemplates.test_balance_not_in_type_label`, `TestTimeOffRoutes.test_post_ignores_extra_parameters` |
| FR-007 preview | T017, T023, T035, T037 | `TestLeavePreview.test_preview_creates_nothing`, `test_balance_is_the_one_of_the_first_day`, `TestTimeOffRoutes.test_preview_ok_json`, `TestPreviewScript.*` |
| FR-008 checks and their order | T012, T013, T037 | `TestLeaveCheckRules.*`, for the balance `test_balance_is_the_one_of_odoo`; for the order `test_order_of_checks` (overlap before balance only, F-06 of `review.md`) |
| FR-009 native creation, fixed refusal | T014, T015, T023 | `TestLeaveCreate.*`, `TestLeaveCreateRobustness.*`, `TestTimeOffRoutes.test_post_native_error_shows_fixed_text` |
| FR-010 document | T013, T014, T022 | `TestLeaveCheckRules.test_document_required_missing`, `test_optional_document_checked_for_every_type` (too large and wrong type), `TestLeaveCreate.test_attachment_linked_server_side`, `test_attachment_name_ends_with_its_type` |
| FR-011 withdraw | T010, T018, T024 | `TestDetailValues.test_can_withdraw_matrix`, `TestWithdraw.*`, `TestWithdrawCancelRoutes.test_withdraw_success_redirect` |
| FR-012 cancel | T010, T019, T024, T037 | `TestDetailValues.test_can_cancel_matrix`, `TestCancel.*` (`test_approver_is_told_with_and_without_a_reason`), `TestWithdrawCancelRoutes.test_cancel_success_redirect` |
| FR-013 approval stays native | T034 | `TestNativeLeaveGuard.*` |
| FR-014 id with owner, same 404 | T007, T023, T024, T026 | `TestFindOwnLeave.*`, `TestTimeOffSecurity.test_not_found_and_not_owned_are_indistinguishable` |
| FR-015 POST and CSRF | T023, T024, T026 | `TestTimeOffSecurity.test_post_without_csrf_400_all_post_routes`, `test_get_routes_change_nothing` |
| FR-016 hide a type | T003, T005 | `TestLeaveTypeField.*`, `TestOfferedTypes.test_hidden_flag_removes_type` |
| FR-017 company settings | T004 | `TestAnnualLeaveSetting.*`, `TestAuthorizationSetting.*` |
| FR-018 data for the dashboard | T020 | `TestAnnualBalance.*` |
| FR-019 no access for others | T026, T034 | `TestTimeOffSecurity.*`, `TestNativeLeaveGuard.*` |
| FR-020 translatable, fixed texts | T026, T036 | `TestTimeOffSecurity.test_error_text_is_fixed`, `TestTimeOffDesign.*`; the Arabic texts and their test come with spec 006; MANUAL T029 |
| FR-021 demo data | T028, T036 | `TestTimeOffDemo.*` |
| FR-022 authorization form | T005, T031, T032 | `TestAuthorization.test_type_from_setting`, `test_posted_type_ignored`, `TestAuthorizationRoutes.*` |
| FR-023 length and working hours | T031, T032, T035 | `TestAuthorizationRoutes.test_form_200`, `test_preview_authorization`, `TestPreviewScript.test_authorization_end_times`, `TestAuthorization.test_length_limits`, `test_outside_schedule_refused`, `test_across_break_refused`, `test_bad_hours` |
| FR-024 monthly balance stays native | T031, T037 | `TestAuthorization.test_no_allocation_no_limit`, `test_balance_with_allocation`, `test_monthly_accrual_plan`, `test_accrual_of_a_later_month`, `test_accrual_leaves_later_requests_out` |
| FR-025 days here, hours there | T012, T031 | `TestLeaveCheckInput.test_authorization_type_refused_in_time_off_form`, `test_hours_ignored` |
| SC-001 request in under 1 minute on a phone | T029 | MANUAL only: it needs a person and a phone |
| SC-002 security tests | T026, T034 | `TestTimeOffSecurity.*`, `TestSudoInventory.*`, `TestNativeLeaveGuard.*` |
| SC-003 balance equals Odoo's | T006 | `TestBalances.test_equals_native_dashboard_value` |
| SC-004 preview equals stored duration | T017, T031 | `TestLeavePreview.test_preview_equals_created_duration`, `TestAuthorization.test_preview_equals_created_hours` |
| SC-005 no native error text | T015, T023, T026 | `TestLeaveCreateRobustness.test_native_validation_error_becomes_fixed_message`, `TestTimeOffRoutes.test_post_unexpected_exception_shows_generic_text`, `TestTimeOffSecurity.test_error_text_is_fixed` |
| SC-006 query count and 1 second | T027, T029 | `TestQueryCount.*`; the time is MANUAL |
| SC-007 coverage | T030 | the number in "Measured numbers" (not a test) |

## Design rules checklist

Source: `docs/design/design-guide.md` (sections 1 to 7). Every test named here exists and passed on 2026-12-24.
The MANUAL parts wait for T029.

| # | Rule | Checked by |
|---|---|---|
| D-01 | Bootstrap variables only: no hex colour, no `--bs-` prefix, no `.btn-secondary` (section 1) | T036 `test_scss_rules` |
| D-02 | List as cards below 768 px, table above; balances fill the row (section 7, row 005) | T016 `test_list_renders_for_employee`; MANUAL T029 |
| D-03 | Form order: type with read-only balance, length, dates, duration, reason, document (section 7) | T022; MANUAL T029 |
| D-04 | One `btn-primary` per screen; Request authorization is `btn-outline-primary`; `btn-outline-danger` opens a confirmation, `btn-danger` confirms (section 4) | T022, T032; MANUAL T029 |
| D-05 | Buttons, fields and links at least 44 px high; send and confirm full width on phones; field text 16 px below 768 px (sections 3, 4) | MANUAL T029 |
| D-06 | Notices: `success` for submitted, withdrawn, cancelled, `warning` for the others; a form error sits above the form (section 2) | T016 `test_notice_code_rendered`, T023 |
| D-07 | Empty state with a button, because the employee can act (section 2) | T016 `test_list_empty_state` |
| D-08 | Status badges use `text-bg-*`; the text is clear without colour (section 2) | T016 `test_status_badge_classes` |
| D-09 | `fa-calendar` on the tile; decorative icons `aria-hidden` (section 5) | T021 `test_tile_shape`, T036 `test_decorative_icons_aria_hidden` |
| D-10 | Logical classes and properties only (section 6) | T022 `test_templates_use_logical_classes`, T036 `test_scss_rules` |
| D-11 | Names in `<bdi>`; dates and times in `<bdi dir="ltr">` (section 6); a duration is text, in `<bdi>` | T036 `test_names_in_bdi`, `test_dates_and_durations_in_ltr_bdi` |
| D-12 | Page title `h2.h4`, `mb-3` between blocks, `o_hpe_narrow` for form and detail (section 3) | read in the template; MANUAL T029 |
| D-13 | No sideways scroll at 360 px, English and Arabic (section 6) | MANUAL T029 |

## Numbers register

A number written in more than one place. Change it only after its grep; fix every hit. "Places" means
`specs/005-time-off docs CHANGELOG.md hr_portal_eg_leave`.

| Number | Meaning | Authoritative place | Copies (grep) |
|---|---|---|---|
| 20 | requests per page | `HPE_LEAVE_PAGE_SIZE` (`data-model.md` §2) | `grep -rnw 20` in the places |
| 1096 | longest request in days (G-L1-124) | `HPE_LEAVE_MAX_DAYS` (`data-model.md` §2) | `grep -rnw 1096` in the places |
| 366 | most days between today and the first day of a request (G-L1-124) | `HPE_LEAVE_MAX_DISTANCE` (`data-model.md` §2) | `grep -rnw 366` in the places |
| 1000 | characters of the description | `HPE_LEAVE_DESCRIPTION_MAX` | `grep -rnw 1000` in the places |
| 500 | characters of the cancel reason | `HPE_LEAVE_REASON_MAX` | `grep -rnw 500` in the places |
| 1 and 3 hours | default authorization limits | `models/res_company.py` | `grep -rnE "1 (and\|to) 3 hours\|1\.0 and 3\.0"` in the places |
| 24 | highest maximum of an authorization | constraint in `models/res_company.py` | `grep -rnw 24` in the places |
| 23.5 | latest time of the authorization form | `HPE_LAST_HALF_HOUR` in `models/hr_employee.py` | `grep -rnw "23\.5"` in the places |
| 10 MB | default upload limit | `hpe_max_upload_mb` (spec 002) | `grep -rn "10 MB"` in the places |
| 50 | sequence of the tile | `contracts/methods.md` §1.1 | `grep -rn "sequence.*50"` in the places |
| 300 ms | debounce of the preview | `time_off_preview.js` | `grep -rnw 300` in the places |
| 21 days | demo allocation | `demo/hr_portal_eg_leave_demo.xml` | `grep -rnw 21` in the places |
| 5 | notice codes | `contracts/routes.md` §3.3 | `grep -rn "five codes"` in the places |

## Measured numbers (fill from real output; the reviewer re-measures)

| Number | Value | Command | Date |
|---|---|---|---|
| Tests of `hr_portal_eg_leave` / all addons / `hpe_security` of all addons | 329 / 929 / 445 | T037, then one test for the CSRF token (core) and three for the names of uploads (F-07) | 2026-12-24 |
| Coverage of `hr_portal_eg_leave` | 100 % (600 statements) | T037 | 2026-12-24 |
| Queries of `GET /my/ess/time-off` with 1 and 20 requests | 31 and 31 (32 and 32 with 3 and 20 requests, one type with an allocation) | T027, T037 | 2026-12-24 |

## Definition of done (spec 005)

- [X] Every task above that is not `[MANUAL]` is ticked with evidence and its `Test:` command passed.
- [X] `make test ADDON=hr_portal_eg_leave` is green with a clean log (no WARNING, ERROR, CRITICAL).
- [X] `make test ADDON=hr_portal_eg_leave TEST_TAGS=hpe_security` is green.
- [X] `make coverage ADDON=hr_portal_eg_leave` is at least 90 %.
- [X] `make lint` is green.
- [X] `grep -rn "sudo(" addons/hr_portal_eg_leave` lists only the methods of the sudo inventory in plan.md, each with a `# sudo:` comment.
- [X] No ACL row and no record rule exist in the addon; no `str(exception)` in any response or URL; no native error text is ever shown.
- [X] No `publicWidget`, no external JS, no `console.log`, no inline JavaScript in templates; logical Bootstrap classes only.
- [X] Balance on the portal equals the native Time Off dashboard value and the preview equals the stored duration (tests of T006 and T017 green).
- [X] `make demo` is clean.
- [ ] [MANUAL] The quickstart passed on a fresh `make demo` database in English and Arabic (including the two-tab step).
- [X] New gaps are in `docs/gaps/L1.md` or `docs/gaps/L1-part2.md`; the plan's sudo inventory matches the code.
