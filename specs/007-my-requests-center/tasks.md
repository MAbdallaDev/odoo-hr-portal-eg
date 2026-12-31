---

description: "Task list for 007 My Requests center"
---

# Tasks: My Requests center

**Input**: Design documents from `specs/007-my-requests-center/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/routes.md,
contracts/methods.md, quickstart.md. Release 1.0 (001-006) merged.

**Tests**: mandatory (constitution principle V). Write each test first, see it fail, then
implement. All test classes are decorated `@tagged('post_install', '-at_install')`.

**Organization**: grouped by user story. `[P]` = can run in parallel (different files, no
dependency). `[STRONG]` = security-sensitive (sudo, ownership); implement or review with a strong
model.

**Commands**: `make test ADDON=<addon> TEST_TAGS=/<addon>:<Class>[.<method>]` (spec 001). Example:
`make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestHpeRequestsFilter`.

## Phase 1: Setup (shared release 1.1 test fixtures)

- [ ] T001 Create `addons/hr_portal_eg/tests/common_l2.py` with class `HpeL2Fixtures` (plain mixin, no base class) and classmethod `_hpe_setup_l2_fixtures(cls)` that creates, using `odoo.tests.common.new_test_user` and the password constant `HPE_TEST_PASSWORD = 'hpe-Test-2026!'`: company `cls.company_eg = cls.env.company`; `cls.company_ksa` (`res.company`, name "HPE Test KSA", currency `base.SAR`); department `cls.dept_sales` ("HPE Sales", company EG); users `cls.user_karim` (groups `base.group_user`), `cls.user_hala` (groups `base.group_user,hr_portal_eg.group_hpe_officer`), `cls.user_mona`, `cls.user_youssef` (groups `base.group_portal,hr_portal_eg.group_hpe_employee`), `cls.user_ahmed` (same groups, `company_id`/`company_ids` = KSA), `cls.user_sara` (groups `base.group_portal` only); logins `hpe_karim`, `hpe_hala`, `hpe_mona`, `hpe_youssef`, `hpe_ahmed`, `hpe_sara`; employees `cls.emp_karim` (user karim, dept sales), `cls.emp_mona` (user mona, `parent_id` karim, dept sales, `tz='Africa/Cairo'`, `hpe_portal_enabled=True`), `cls.emp_youssef` (same pattern), `cls.emp_ahmed` (user ahmed, company KSA, `hpe_portal_enabled=True`). Add `tests/__init__.py` import of nothing for this file (it is a helper, not a test module). Also add a test class `TestHpeL2Fixtures(TransactionCase, HpeL2Fixtures)` in `addons/hr_portal_eg/tests/test_requests_filter.py` (created here) with `setUpClass` calling `super()` then `cls._hpe_setup_l2_fixtures()`.
  Test: `TestHpeL2Fixtures.test_fixtures_resolve_portal_employee` asserts `self.env['hr.employee'].with_user(self.user_mona)._hpe_get_portal_employee() == self.emp_mona` and `... .with_user(self.user_sara)._hpe_get_portal_employee()` is empty. Command: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestHpeL2Fixtures`.

---

## Phase 2: Foundational (core framework methods, blocking every story)

- [ ] T002 [P] Write tests in `addons/hr_portal_eg/tests/test_requests_filter.py`, class `TestHpeRequestsFilter(TransactionCase)`: `test_status_labels_cover_all_statuses` (keys == `HPE_REQUEST_STATUSES`), `test_validate_row_accepts_valid_row`, `test_validate_row_rejects_missing_key`, `test_validate_row_rejects_unknown_status`, `test_validate_row_rejects_external_url` (`https://evil.example`, `//evil.example`, `/web/login`, `/my/ess\\x`), `test_validate_row_rejects_non_datetime_date`, `test_clean_requests_logs_warning` (use `self.assertLogs('odoo.addons.hr_portal_eg.models.hr_employee', 'WARNING')`). Build rows with a helper `_row(**overrides)` returning a valid row dict (`source_key='test_src'`, `url='/my/ess/test/1'`, `date=datetime(2026, 12, 1, 10, 0)`).
  Test: the methods above fail before T003. Command: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestHpeRequestsFilter`.
- [ ] T003 Add to `addons/hr_portal_eg/models/hr_employee.py` the module constants of `data-model.md` §1 (`HPE_REQUEST_STATUSES`, `HPE_REQUEST_STATUS_BADGE`, `HPE_REQUEST_SORTINGS`, `HPE_REQUESTS_SOURCE_LIMIT`, `HPE_REQUESTS_PAGE_SIZE`, `HPE_REQUESTS_SEARCH_MAX`, `HPE_REQUEST_ROW_KEYS`), a module logger `_logger = logging.getLogger(__name__)`, and the methods `_hpe_request_status_labels`, `_hpe_validate_request_row`, `_hpe_clean_requests` exactly as in `contracts/methods.md` (row rules: `data-model.md` §2 `Request row.*`).
  Test: `TestHpeRequestsFilter` tests of T002 pass. Command as T002.
- [ ] T004 [P] Add tests to `TestHpeRequestsFilter`: `test_filter_by_status`, `test_filter_by_source`, `test_filter_by_date_bounds_end_exclusive` (row at exactly `date_to` excluded), `test_search_is_case_insensitive_and_arabic` (search `"إجازة"` matches name `"إجازة سنوية"`, search `"ANNUAL"` matches `"Annual Leave"`), `test_unknown_filter_values_fall_back` (`status='bogus'` returns all), `test_sort_date_desc_default`, `test_sort_date_asc`, `test_sort_name`, `test_sort_status_order` (order follows `HPE_REQUEST_STATUSES`, ties newest first), `test_source_options_unique_sorted`.
  Test: fail before T005. Command as T002.
- [ ] T005 Implement `_hpe_filter_requests` and `_hpe_request_source_options` (`@api.model`) in `addons/hr_portal_eg/models/hr_employee.py` as in `contracts/methods.md` (pure functions, no query).
  Test: T004 tests pass; add `test_filter_does_not_query` using `with self.assertQueryCount(0):` around one call. Command as T002.
- [ ] T006 [P] Add tests to `TestHpeRequestsFilter` (class needs `HpeL2Fixtures` for `self.emp_mona`; make the class `TestHpeRequestsFilter(TransactionCase, HpeL2Fixtures)` with `setUpClass` calling `cls._hpe_setup_l2_fixtures()`): `test_collect_requests_core_returns_empty_list`, `test_utc_bounds_cairo` (`emp_mona._hpe_requests_utc_bounds(date(2026, 12, 10), date(2026, 12, 10))` returns `(datetime(2026, 12, 9, 22, 0), datetime(2026, 12, 10, 22, 0))` for `Africa/Cairo` UTC+2), `test_utc_bounds_none`, `test_display_rows_adds_keys` (`date_display`, `status_label`, `badge_class` present; input row not modified; a row dated `datetime(2026, 12, 10, 21, 30)` UTC, which is 23:30 on 10 December in Cairo, gets `date_display == format_date(env, date(2026, 12, 10))`).
  Test: fail before T007. Command as T002.
- [ ] T007 Implement `_hpe_collect_requests` (core, returns `[]`, `ensure_one()`), `_hpe_requests_utc_bounds` and `_hpe_requests_display_rows` in `addons/hr_portal_eg/models/hr_employee.py` (contract in `contracts/methods.md`; each `sudo()` with a one-line comment). [STRONG]
  Test: T006 tests pass. Command as T002.

**Checkpoint**: framework methods ready; no page yet.

---

## Phase 3: User Story 1 - See all my requests in one list (Priority: P1) 🎯 MVP

**Goal**: `/my/ess/requests` lists the employee's own requests (time off) with badges and links,
table on desktop, cards on mobile, empty state.

**Independent Test**: Mona sees exactly her three time-off requests; Youssef's are absent.

### Tests for User Story 1

- [ ] T008 [P] [US1] Create `addons/hr_portal_eg/tests/test_requests_page.py`, class `TestHpeRequestsPage(HttpCase, HpeL2Fixtures)`; patch rows with `patch.object(self.registry['hr.employee'], '_hpe_collect_requests', lambda emp, **kw: [dict(r) for r in ROWS])` where `ROWS` has 3 valid rows (`source_key='test_src'`, urls `/my/ess/test/<n>`). Tests: `test_page_lists_rows` (authenticate `hpe_mona`, GET `/my/ess/requests`, status 200, the three names and their `/my/ess/test/<n>` links in the HTML), `test_empty_state_without_rows` (patch returns `[]`; text "You have not made any request yet."), `test_invalid_row_not_rendered` (a row with url `https://evil.example/x` is absent from HTML), `test_anonymous_redirected_to_login` (no authenticate; `allow_redirects=False`; status 303 and `Location` contains `/web/login`), `test_non_employee_portal_user_redirected` (authenticate `hpe_sara`; response is a redirect to `/my` and contains no row name), `test_mobile_cards_markup_present` (HTML contains the card container class `o_hpe_request_cards` and the table class `o_hpe_request_table`).
  Test: fail before T009-T011. Command: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestHpeRequestsPage`.

### Implementation for User Story 1

- [ ] T009 [US1] Create `addons/hr_portal_eg/controllers/requests.py` with `class HrPortalRequests(HrPortal)` and route `hpe_requests` exactly as in `contracts/routes.md` (processing steps 1-11; parameters validated per `data-model.md` §4). Import it in `addons/hr_portal_eg/controllers/__init__.py`. No `sudo()` in the controller. [STRONG]
  Test: `TestHpeRequestsPage.test_anonymous_redirected_to_login`, `test_non_employee_portal_user_redirected` pass (after T011 for the others). Command as T008.
- [ ] T010 [P] [US1] Create `addons/hr_portal_eg/views/portal_requests_templates.xml` with template `portal_hpe_status_badge` (params `status`, `label`, `badge_class`: `<span t-attf-class="badge rounded-pill {{badge_class}}" t-out="label"/>`, all text via `t-out` on plain strings) and template `portal_hpe_requests` that calls `portal.portal_layout`, shows the title "My Requests", then `portal_hpe_requests_table` (a `<table>` inside `div.table-responsive.d-none.d-md-block.o_hpe_request_table`, columns Request / Type / Requested on / Status; each name is `<a t-att-href="row['url']" t-out="row['name']"/>`, summary under it in `small.text-muted`) and `portal_hpe_requests_cards` (`div.d-md-none.o_hpe_request_cards`, one `a.list-group-item` per row with name, source, date, badge), the two empty states and `<t t-call="portal.pager"/>` when `pager['page_count'] > 1`. Use only logical classes (`ms-*`, `me-*`, `text-start`, `text-end`); no inline style.
  Test: `TestHpeRequestsPage.test_page_lists_rows`, `test_empty_state_without_rows`, `test_invalid_row_not_rendered`, `test_mobile_cards_markup_present` pass. Command as T008.
- [ ] T011 [US1] Add `'views/portal_requests_templates.xml'` to the `data` list of `addons/hr_portal_eg/__manifest__.py` (after the release 1.0 portal templates).
  Test: all `TestHpeRequestsPage` tests of T008 pass. Command as T008.

### Time-off source (part of User Story 1)

- [ ] T012 [P] [US1] Create `addons/hr_portal_eg_leave/tests/test_time_off_requests_source.py`, class `TestTimeOffRequestsSource(TransactionCase, HpeL2Fixtures)` (import from `odoo.addons.hr_portal_eg.tests.common_l2`). In `setUpClass` create leave type `cls.leave_type` (`hr.leave.type`: name "HPE Annual", `requires_allocation=False`, `leave_validation_type='manager'`, `request_unit='day'`) and a helper `_leave(employee, day, state)` that creates `hr.leave` with `sudo()` (`employee_id`, `holiday_status_id`, `request_date_from`=`request_date_to`=`day`) on working days from `date(2030, 1, 7)` (a Monday) onward, then `sudo().write({'state': state})` when `state != 'confirm'` (allowed under sudo: `hr_leave.py:1467-1470`). Tests: `test_every_native_state_is_mapped` (for every key of `self.env['hr.leave']._fields['state'].selection`, the key is in `HPE_LEAVE_STATUS_MAP` and in `_hpe_time_off_state_labels()`), `test_state_mapping_values` (the 5 pairs of `data-model.md` §3.1), `test_rows_only_for_own_employee` (leaves for Mona and Youssef; `emp_mona._hpe_collect_requests()` has only Mona's ids), `test_row_shape` (keys, `source_key == 'time_off'`, `url == '/my/ess/time-off/<id>'`, `name == 'HPE Annual'`, `date == leave.create_date`), `test_date_bounds_filter_create_date` (set `create_date` of one leave with SQL `UPDATE hr_leave SET create_date = %s WHERE id = %s`, then `invalidate_model`), `test_limit_per_source` (`limit_per_source=2` returns 2 newest), `test_private_description_not_exposed` (set `private_name="Secret medical reason"` with sudo; no row value contains it).
  Test: fail before T013-T014. Command: `make test ADDON=hr_portal_eg_leave TEST_TAGS=/hr_portal_eg_leave:TestTimeOffRequestsSource`.
- [ ] T013 [US1] In `addons/hr_portal_eg_leave/models/hr_leave.py` (create it with `class HrLeave(models.Model): _inherit = 'hr.leave'` if spec 005 did not; import it in `models/__init__.py`) add module constant `HPE_LEAVE_STATUS_MAP` (`data-model.md` §1), `@api.model _hpe_time_off_state_labels()` and `_hpe_request_row(self, labels=None)` as in `contracts/methods.md`, using `odoo.tools.misc.format_date`.
  Test: `test_every_native_state_is_mapped`, `test_state_mapping_values`, `test_row_shape`, `test_private_description_not_exposed` pass. Command as T012.
- [ ] T014 [US1] In `addons/hr_portal_eg_leave/models/hr_employee.py` (file of spec 005) add `_hpe_time_off_request_rows` and the `_hpe_collect_requests` override as in `contracts/methods.md` (one `search_fetch`, `sudo()` with the comment `# sudo: employees have no ACL on hr.leave; the domain restricts to the session employee`). [STRONG]
  Test: all `TestTimeOffRequestsSource` tests pass. Command as T012.
- [ ] T015 [US1] Add `test_query_count_independent_of_rows` to `TestTimeOffRequestsSource`: create 2 leaves for Mona, `self.env.invalidate_all()`, measure `q1 = self.cr.sql_log_count` delta around `self.emp_mona._hpe_collect_requests()`; create 20 more leaves, invalidate, measure `q2`; `assertEqual(q1, q2)`. If it fails, fix `_hpe_time_off_request_rows` (no per-record query: read only fields fetched by `search_fetch` and `holiday_status_id.name`).
  Test: `TestTimeOffRequestsSource.test_query_count_independent_of_rows`. Command as T012.
- [ ] T016 [P] [US1] Create `addons/hr_portal_eg_leave/tests/test_time_off_requests_page.py`, class `TestTimeOffRequestsPage(HttpCase, HpeL2Fixtures)` with the same leave helper: `test_mona_sees_only_her_requests` (3 leaves Mona, 1 Youssef; GET `/my/ess/requests` as `hpe_mona`; Mona's three `/my/ess/time-off/<id>` links present, Youssef's id link absent), `test_ahmed_does_not_see_other_company` (as `hpe_ahmed`, none of Mona's links), `test_call_kw_on_hr_leave_denied` (as `hpe_mona`, `self.make_jsonrpc_request('/web/dataset/call_kw', {'model': 'hr.leave', 'method': 'search_read', 'args': [[]], 'kwargs': {'fields': ['name']}})` raises `odoo.tests.common.JsonRpcException`), `test_sara_gets_nothing` (as `hpe_sara`: redirect, no link).
  Test: these four tests pass. Command: `make test ADDON=hr_portal_eg_leave TEST_TAGS=/hr_portal_eg_leave:TestTimeOffRequestsPage`. [STRONG]

**Checkpoint**: MVP: the list works with the time-off source.

---

## Phase 4: User Story 2 - Find a request quickly (Priority: P2)

**Goal**: filter form, search, sort, pagination keeping filters, no-match state, invalid input
handling.

**Independent Test**: 45 patched rows, `status=pending`, a date range and a search; 3 pages;
page 2 links keep the filters.

- [ ] T017 [P] [US2] Add tests to `TestHpeRequestsPage`: `test_filter_status_query` (`?status=pending` shows only pending names), `test_search_query`, `test_date_range_query_uses_employee_tz` (three rows dated UTC `2026-12-09 21:30` (Cairo 9 Dec 23:30), `2026-12-10 21:30` (Cairo 10 Dec 23:30) and `2026-12-10 23:00` (Cairo 11 Dec 01:00); `?date_from=2026-12-10&date_to=2026-12-10` shows only the second), `test_invalid_params_do_not_fail` (`?status=bogus&sortby=bogus&date_from=2026-13-45` returns 200 and the text "The date filter was ignored because it is not valid."), `test_from_after_to_ignored`, `test_no_match_state` (text "No request matches your filters." and a link `href="/my/ess/requests"`), `test_pagination_keeps_filters` (45 rows; `?status=pending` with 45 pending rows: 20 rows on page 1; HTML has a link to `/my/ess/requests/page/2?status=pending`; GET that page shows rows 21-40), `test_page_beyond_last_shows_last_page` (`/my/ess/requests/page/99` returns 200 with the last 5 rows), `test_search_is_truncated` (a 300-character search does not fail).
  Test: fail before T018. Command as T008.
- [ ] T018 [US2] Add template `portal_hpe_requests_filters` to `addons/hr_portal_eg/views/portal_requests_templates.xml` and call it at the top of `portal_hpe_requests`: a `<form method="get" action="/my/ess/requests" class="row g-2 mb-3">` with `select[name=status]` (from `status_options`, current selected), `select[name=source]` (only when `len(source_options) > 1`, first option "All sources"), `input[type=date][name=date_from]`, `input[type=date][name=date_to]`, `input[type=search][name=search][maxlength=100]`, `select[name=sortby]`, a submit button "Apply" and, when `filters_active`, a link "Clear filters" to `/my/ess/requests`; plus the `alert alert-warning` for `date_error` and the no-match state. Responsive columns: `col-12 col-md-*`.
  Test: all T017 tests pass. Command as T008.

**Checkpoint**: list plus filters.

---

## Phase 5: User Story 3 - Know at a glance what is waiting (Priority: P2)

**Goal**: dashboard card "Pending requests" and tile badge.

**Independent Test**: 2 pending + 1 approved rows: card value "2", tone `warning`, tile badge 2.

- [ ] T019 [P] [US3] Create `addons/hr_portal_eg/tests/test_requests_dashboard.py`, class `TestHpeRequestsDashboard(TransactionCase, HpeL2Fixtures)` with the same row patch: `test_pending_count` (2), `test_card_contribution` (card with `key == 'requests_pending'`, `value == '2'`, `tone == 'warning'`, `url == '/my/ess/requests?status=pending'`), `test_card_neutral_when_zero`, `test_tile_contribution` (tile `key == 'requests'`, `url == '/my/ess/requests'`, `icon == 'fa-inbox'`, `badge == 2`; `badge is None` when no pending), `test_super_chain_kept` (cards and tiles from release 1.0 still present: compare keys with the result of the unpatched release 1.0 methods).
  Test: fail before T020. Command: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestHpeRequestsDashboard`.
- [ ] T020 [US3] In `addons/hr_portal_eg/models/hr_employee.py` add `_hpe_pending_request_count` and the overrides of `_hpe_service_tiles` and `_hpe_dashboard_cards` exactly as in `contracts/methods.md` (call `super()` first; append; return).
  Test: all `TestHpeRequestsDashboard` tests pass. Command as T019.
- [ ] T021 [US3] Add `test_dashboard_card_counts_time_off` to `addons/hr_portal_eg_leave/tests/test_time_off_requests_page.py`: Mona has 2 `confirm` and 1 `validate` leaves; `self.emp_mona._hpe_dashboard_cards()` contains the card `requests_pending` with `value == '2'`; GET `/my/ess` as `hpe_mona` contains "Pending requests".
  Test: `TestTimeOffRequestsPage.test_dashboard_card_counts_time_off`. Command as T016.

---

## Phase 6: User Story 4 - New services appear automatically (Priority: P3)

**Goal**: robustness of the extension point with several sources.

- [ ] T022 [P] [US4] Add tests to `TestHpeRequestsPage`: `test_source_filter_hidden_with_one_source` (no `select[name=source]` in HTML), `test_source_filter_shown_with_two_sources` (rows from `test_src` and `other_src`; both labels in the select; `?source=other_src` shows only those rows), `test_unknown_source_param_falls_back` (`?source=nope` shows all rows). Implement any missing template condition in `addons/hr_portal_eg/views/portal_requests_templates.xml`.
  Test: the three tests pass. Command as T008.
- [ ] T023 [US4] Add `test_override_only_appends` to `addons/hr_portal_eg_leave/tests/test_time_off_requests_source.py`: with `patch.object(self.registry['hr.employee'], '_hpe_time_off_request_rows', lambda emp, **kw: [])` the result of `self.emp_mona._hpe_collect_requests()` is `[]` (the override adds only its own rows and keeps what `super()` returned); without the patch and with `limit_per_source=1` it returns exactly one row with `source_key == 'time_off'`.
  Test: `TestTimeOffRequestsSource.test_override_only_appends`. Command as T012.

---

## Phase 7: Polish & cross-cutting concerns

- [ ] T024 Run `make test ADDON=hr_portal_eg`, `make test ADDON=hr_portal_eg_leave`, `make coverage ADDON=hr_portal_eg_leave` (statements of the files touched by this spec at least 90 %), `make lint`; then walk through `specs/007-my-requests-center/quickstart.md` by hand on `hrp_demo` (English and Arabic, 360 px). Record any deviation as a gap in `docs/gaps/L2.md`.
  Test: all commands green; quickstart scenarios A-D and the negative checks pass.

---

## Dependencies & Execution Order

- Phase 1 (T001) → Phase 2 (T002-T007) → Phase 3 (T008-T016) → Phases 4, 5, 6 (independent of
  each other) → Phase 7.
- Within Phase 3: T008 → T009 → T010 → T011; T012 → T013 → T014 → T015; T016 after T011 and T014.
- Release 1.0 dependencies: 002 (`HrPortal`, `_hpe_render`, `_hpe_employee_or_redirect`,
  `_hpe_get_portal_employee`, `_hpe_service_tiles`, `parse_date`), 005 (`hr_portal_eg_leave`
  addon, `models/hr_employee.py`), 006 (`_hpe_dashboard_cards`, dashboard template).

## Parallel Example: User Story 1

```text
T010 templates (hr_portal_eg/views/portal_requests_templates.xml)
T012 time-off source tests (hr_portal_eg_leave/tests/test_time_off_requests_source.py)
T016 time-off page tests (hr_portal_eg_leave/tests/test_time_off_requests_page.py)
```

## Implementation Strategy

MVP = Phases 1-3 (list with the time-off source). Then Phase 4 (filters), Phase 5 (dashboard),
Phase 6 (multi-source robustness), Phase 7.

## Definition of done (spec 007)

- [ ] All tasks T001-T024 ticked; every named test exists and passes with `make test`.
- [ ] `TestTimeOffRequestsSource.test_every_native_state_is_mapped` passes on the Odoo 19 clone.
- [ ] Security tests pass: other employee absent, other company absent, `sara` redirected,
      anonymous redirected, `call_kw` on `hr.leave` denied.
- [ ] Query-count test passes (SC-004).
- [ ] No ACL or record rule added; `grep -rn "group_portal" addons/hr_portal_eg/security` finds
      nothing new.
- [ ] Every `sudo()` added has a one-line comment.
- [ ] Coverage of the new code at least 90 %; `make lint` clean.
- [ ] Quickstart passed by hand in English and Arabic at 360 px width.
- [ ] Gaps found during implementation added to `docs/gaps/L2.md`.
