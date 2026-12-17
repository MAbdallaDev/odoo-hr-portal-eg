---
description: "Task list for spec 012: request types (catalog configuration)"
---

# Tasks: Request types (catalog configuration)

**Input**: Design documents from `/specs/012-request-types/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/methods.md,
contracts/routes.md, quickstart.md. Specs 001 and 002 done.

**Tests**: mandatory (constitution V). Write the test first, see it fail, implement, run the
command of the task, then `make test ADDON=hr_portal_eg_request` and `make lint`.

**Organization**: grouped by user story (US1..US6 of spec.md). `[STRONG]` = security groups, ACLs,
record rules, `sudo()`, concurrency, report access or chatter filtering (implement or review with a
strong model).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, no dependency on unfinished tasks)
- **[Story]**: US1..US6
- Paths are relative to the repository root.

## Phase 1: Setup

- [ ] T001 Create the addon skeleton `addons/hr_portal_eg_request/`: `__init__.py` (`from . import models`), `models/__init__.py` (empty for now), `tests/__init__.py` (empty for now), `README.rst` (title "ESS HR Portal – Egypt: Request Catalog", 5-line description from spec.md, "Configuration" section listing *Requests > Configuration*), `__manifest__.py` with `name` "ESS HR Portal – Egypt: Request Catalog", `version` `19.0.1.2.0`, `category` "Human Resources", `summary` "Configurable request catalog with multi-level approval for the employee portal", `author` "Mostafa Abdallah", `website` `https://github.com/MAbdallaDev/odoo-hr-portal-eg`, `license` `LGPL-3`, `depends` `['hr_portal_eg']`, `data` `[]`, `demo` `[]`, `installable` True, `application` False, `auto_install` False. Test: the addon installs on a fresh database with an empty test run and a clean log. Command: `make test ADDON=hr_portal_eg_request`
- [ ] T002 Create shared fixtures `addons/hr_portal_eg_request/tests/common.py` exactly as described in plan "Test fixtures" below (classes `HpeRequestCommon(TransactionCase)` and `HpeRequestHttpCommon(HpeRequestCommon, HttpCase)`), and a first test `addons/hr_portal_eg_request/tests/test_request_type.py` class `TestRequestType(HpeRequestCommon)` with `test_fixtures` asserting that `emp_mona.parent_id == emp_karim`, `user_hala.has_group('hr_portal_eg.group_hpe_officer')` and `not user_sara.has_group('hr_portal_eg.group_hpe_employee')`; import both modules in `tests/__init__.py`. Test: `TestRequestType.test_fixtures`. Command: `make test ADDON=hr_portal_eg_request TEST_TAGS=/hr_portal_eg_request:TestRequestType.test_fixtures`

Test fixtures (T002), all users created with `new_test_user(self.env, login=..., password=<login>, groups=..., company_id=..., company_ids=...)`:

| Attribute | Groups | Company |
|---|---|---|
| `user_mona`, `user_youssef` | `base.group_portal,hr_portal_eg.group_hpe_employee` | `company` |
| `user_ahmed` | `base.group_portal,hr_portal_eg.group_hpe_employee` | `company_ksa` |
| `user_sara` | `base.group_portal` | `company` |
| `user_karim`, `user_omar`, `user_finance` | `base.group_user` | `company` |
| `user_hala` | `hr_portal_eg.group_hpe_officer` | `company` + `company_ksa` |

`company = self.env.company`; `company_ksa = res.company` "Nile Heights KSA (Test)" with
`currency_id = base.SAR`. Employees `emp_mona`, `emp_youssef`, `emp_karim`, `emp_hala`, `emp_omar`,
`emp_ahmed` (`user_id` set, portal ones with `hpe_portal_enabled=True`); department `dept_sales`
(manager `emp_karim`) and sub-department `dept_sales_cairo` (parent `dept_sales`);
`emp_mona.department_id = dept_sales_cairo`, `emp_youssef.department_id = dept_sales`, both
`parent_id = emp_karim`; job `job_account_manager` on `emp_mona`; `group_finance` (`res.groups`
"Finance (test)", `user_ids = user_finance`); `category` ("Travel (test)"). Helper
`_make_type(**overrides)` returns a type in `company` with `description_mode='optional'` and one
`direct_manager` step created with `Command.create`. Specs 013-015 add helpers `_make_request`,
`_approve_as` to the same file. `HpeRequestHttpCommon` adds `_login(user)`
(`self.authenticate(user.login, user.login)`), `_open(url, **kw)` (`self.env.flush_all()`,
`url_open`, `self.env.invalidate_all()`), `_csrf_token()` (GET `/my`, regex
`csrf_token: "([^"]+)"`), `_post(url, data, files=None)` (adds `csrf_token`).

---

## Phase 2: Foundational (blocking)

- [ ] T003 [P] Create `addons/hr_portal_eg_request/models/hr_portal_request_category.py` with model `hr.portal.request.category` and all fields of data-model.md §1 (`hr.portal.request.category.name`, `.sequence`, `.description`, `.icon`, `.active`, `.type_ids`, `.type_count`), `_compute_type_count`; import it in `models/__init__.py`. Test: `TestRequestType.test_category_create` creates a category and asserts defaults (`sequence` 10, `icon` `fa-folder-open-o`, `active`). Command: `make test ADDON=hr_portal_eg_request TEST_TAGS=/hr_portal_eg_request:TestRequestType.test_category_create`
- [ ] T004 Create `addons/hr_portal_eg_request/models/hr_portal_request_type.py` with constants `FIELD_MODES`, `FIELD_KEYS`, `ICON_PATTERN`, `BASE_MIMETYPES`, `HEIC_MIMETYPES` and model `hr.portal.request.type` with all fields of data-model.md §2.1-§2.5 (no constraints and no methods yet except `_compute_step_count` and `_compute_eligibility_summary` returning "All employees" for now); import it. Test: `TestRequestType.test_type_defaults` asserts every default of spec.md US4 scenario 3 and data-model.md §2.3. Command: `make test ADDON=hr_portal_eg_request TEST_TAGS=/hr_portal_eg_request:TestRequestType.test_type_defaults`
- [ ] T005 Create `addons/hr_portal_eg_request/models/hr_portal_request_type_step.py` with `APPROVER_KINDS` and model `hr.portal.request.type.step` (data-model.md §3 fields `type_id`, `sequence`, `name`, `approver_kind`, `user_id`, `group_id`, `skip_if_requester`, `company_id`; no constraints yet); import it. Test: `TestRequestType.test_step_create` creates a type with two steps via `Command.create` and asserts their order by `sequence`. Command: `make test ADDON=hr_portal_eg_request TEST_TAGS=/hr_portal_eg_request:TestRequestType.test_step_create`
- [ ] T006 [STRONG] Create `addons/hr_portal_eg_request/security/ir.model.access.csv` with exactly the six rows of data-model.md §5 and `addons/hr_portal_eg_request/security/hr_portal_request_security.xml` with the two global rules of data-model.md §6 (`hr_portal_request_type_rule_company`, `hr_portal_request_type_step_rule_company`); add both files first in the manifest `data` list. Test: T007 tests. Command: `make test ADDON=hr_portal_eg_request TEST_TAGS=/hr_portal_eg_request:TestRequestTypeSecurity`
- [ ] T007 [STRONG] Write `addons/hr_portal_eg_request/tests/test_request_type_security.py` class `TestRequestTypeSecurity(HpeRequestHttpCommon)` with: `test_no_acl_row_for_portal_groups` (search `ir.model.access` on the three models: no row with `group_id` in `base.group_portal`, `base.group_public`, `hr_portal_eg.group_hpe_employee`, and no row with empty group); `test_rpc_employee_cannot_read_types` (`_login(user_mona)`, `make_jsonrpc_request('/web/dataset/call_kw/hr.portal.request.type/search_read', {...})` raises `JsonRpcException` with message `odoo.exceptions.AccessError`); `test_rpc_customer_cannot_read_categories` (same with `user_sara` on `hr.portal.request.category`); `test_rpc_employee_cannot_read_steps`; `test_internal_user_read_only` (`with_user(user_karim)` can `search` types, `write` raises `AccessError`); `test_officer_other_company_hidden` (type in `company_ksa`; `with_user(user_hala).with_context(allowed_company_ids=[company.id])` search does not return it); `test_web_image_does_not_leak_type_image` (type with a small PNG in `image_1920`; as mona GET `/web/image/hr.portal.request.type/<id>/image_128`: body differs from the stored `image_128` bytes). Import in `tests/__init__.py`. Test: the class above. Command: `make test ADDON=hr_portal_eg_request TEST_TAGS=/hr_portal_eg_request:TestRequestTypeSecurity`

**Checkpoint**: models exist, access is closed to portal users.

---

## Phase 3: User Story 1 - Define a request type and its form (Priority: P1) 🎯 MVP

**Goal**: an officer configures fields, labels and rules; the portal form description is correct.

**Independent Test**: create a type with mixed modes and labels; `_hpe_portal_form_fields()` returns
the visible fields in order with labels and required flags.

- [ ] T008 [US1] Add tests to `addons/hr_portal_eg_request/tests/test_request_type.py` (`TestRequestType`): `test_amount_min_negative_refused`, `test_amount_range_refused`, `test_quantity_range_refused`, `test_attachment_limits_refused` (count 0, 11; size 0, 26), `test_date_range_max_days_negative_refused`, `test_approval_deadline_range_refused`, `test_icon_regex_refused` (`<script>`, `fa-`, `FA-PLANE`; accepts `fa-plane`, `fa-file-text-o`), `test_short_description_too_long_refused` (161 characters). Each asserts the exact message of data-model.md §2.6 (`ValidationError` for Python constraints; for `models.Constraint` assert the raised error inside `mute_logger('odoo.sql_db')` and `self.env.cr.savepoint()`). Test: these methods fail. Command: `make test ADDON=hr_portal_eg_request TEST_TAGS=/hr_portal_eg_request:TestRequestType`
- [ ] T009 [US1] Implement in `addons/hr_portal_eg_request/models/hr_portal_request_type.py` the six `models.Constraint` of data-model.md §2.6 (`hr.portal.request.type.amount_min`, `.amount_max`, `.quantity_min`, `.quantity_max`, `.attachment_max_count`, `.attachment_max_size_mb`, `.date_range_max_days`, `.approval_deadline_days`) and the Python constraints `_check_icon`, `_check_short_description` with their messages; add `_check_icon` to `hr_portal_request_category.py` (import `ICON_PATTERN`). Test: T008 methods pass. Command: `make test ADDON=hr_portal_eg_request TEST_TAGS=/hr_portal_eg_request:TestRequestType`
- [ ] T010 [US1] Add tests `test_form_fields_order_and_labels` (date range required, location required, description required with label "Purpose of the trip": `_hpe_portal_form_fields()` keys are `['date_range', 'location', 'description']`, labels "Dates", "Location", "Purpose of the trip", required flags all True, inputs as contracts/methods.md), `test_form_fields_amount_extras` (min, max, currencies EGP and USD, `default_currency_id` = first allowed), `test_form_fields_attachment_accept` (HEIC off: `'.pdf,.jpg,.jpeg,.png,.webp'`; on: plus `',.heic,.heif'`), `test_currency_fallback_company` (no `currency_ids`: `_hpe_allowed_currencies()` is `company.currency_id`), `test_allowed_mimetypes` to `TestRequestType`. Test: they fail. Command: `make test ADDON=hr_portal_eg_request TEST_TAGS=/hr_portal_eg_request:TestRequestType`
- [ ] T011 [US1] Implement `_hpe_default_labels()` (`@api.model`, dict of translated default labels), `_hpe_field_label(key)`, `_hpe_portal_form_fields()`, `_hpe_allowed_currencies()`, `_hpe_allowed_mimetypes()` and `_hpe_portal_type_values()` in `addons/hr_portal_eg_request/models/hr_portal_request_type.py` exactly as contracts/methods.md. Test: T010 methods pass. Command: `make test ADDON=hr_portal_eg_request TEST_TAGS=/hr_portal_eg_request:TestRequestType`
- [ ] T012 [P] [US1] Create `addons/hr_portal_eg_request/views/hr_portal_request_type_views.xml`: `hr_portal_request_type_view_list` (`<list>` with handle `sequence`, `name`, `category_id`, `company_id` (groups `base.group_multi_company`), `behaviour`, `step_count`, `eligibility_summary`, `active` invisible), `hr_portal_request_type_view_kanban` (`<t t-name="card">` with icon class, name, short description, category), `hr_portal_request_type_view_form` (header-less form; `image_1920` widget `image` with `preview_image` `image_128`; fields `name`, `short_description`, `category_id`, `icon`, `company_id`, `behaviour`, `sequence`, `active` widget `boolean_toggle`; notebook pages "Form" (mode and label pairs per field in `FIELD_KEYS` order, rule fields with `invisible` when the related mode is `hidden`), "Approval" (`step_ids` editable list with handle, `approver_kind`, `name`, `user_id` `invisible="approver_kind != 'user'"` `required="approver_kind == 'user'"`, `group_id` likewise for `group`, `skip_if_requester`; `approval_deadline_days`), "Eligibility" (`eligible_department_ids`, `eligible_job_ids` widget `many2many_tags`), "Fulfilment and cancel" (`fulfilment_mode`, `fulfilment_user_ids` `invisible="fulfilment_mode != 'users'"`, `fulfilment_group_id` `invisible="fulfilment_mode != 'group'"`, `allow_cancel_until`), "Instructions" (`description`)), `hr_portal_request_type_view_search` (filters `active`/`archived` (`active = False`), group by `category_id`, `company_id`, `behaviour`), action `action_hpe_request_type` (`view_mode` `kanban,list,form`, `context` `{'search_default_group_category': 1}` only if a filter named `group_category` exists in the search view). Add the file to the manifest after security. Test: `TestRequestType.test_views_load` uses `self.env['hr.portal.request.type'].get_views([(False, 'list'), (False, 'form'), (False, 'kanban'), (False, 'search')])` without error. Command: `make test ADDON=hr_portal_eg_request TEST_TAGS=/hr_portal_eg_request:TestRequestType.test_views_load`
- [ ] T013 [P] [US1] Create `addons/hr_portal_eg_request/views/hr_portal_request_category_views.xml`: `hr_portal_request_category_view_list` (editable bottom, handle `sequence`, `name`, `description`, `icon`, `type_count`), `hr_portal_request_category_view_form`, action `action_hpe_request_category` (`list,form`); add to manifest. Test: `TestRequestType.test_category_views_load` (same `get_views` check). Command: `make test ADDON=hr_portal_eg_request TEST_TAGS=/hr_portal_eg_request:TestRequestType.test_category_views_load`
- [ ] T014 [US1] Create `addons/hr_portal_eg_request/views/hr_portal_request_menus.xml` with `menu_hpe_request_root` "Requests" (`groups="base.group_user"`, `web_icon="hr_portal_eg,static/description/icon.png"`, sequence 75), `menu_hpe_request_config` "Configuration" (parent root, sequence 100, `groups="hr_portal_eg.group_hpe_officer"`), `menu_hpe_request_type` "Request Types" (action `action_hpe_request_type`, sequence 10), `menu_hpe_request_category` "Categories" (action `action_hpe_request_category`, sequence 20); add it to the manifest after the view files. Test: `TestRequestType.test_config_menu_visibility`: `self.env['ir.ui.menu'].with_user(user_karim)._visible_menu_ids()` contains the root and not `menu_hpe_request_config`; with `user_hala` contains both. Command: `make test ADDON=hr_portal_eg_request TEST_TAGS=/hr_portal_eg_request:TestRequestType.test_config_menu_visibility`

**Checkpoint**: US1 works in the backend.

---

## Phase 4: User Story 2 - Ordered approval steps (Priority: P1)

**Goal**: steps are validated and ordered.

**Independent Test**: constraints and labels of steps, copy keeps steps.

- [ ] T015 [US2] Add to `TestRequestType`: `test_active_type_needs_step` (create active type with `step_ids` empty: `ValidationError` "An active request type needs at least one approval step."; inactive type without steps is allowed; activating it raises), `test_user_step_requires_user`, `test_group_step_requires_group` (SQL constraint messages of data-model.md §3), `test_user_step_must_be_internal` (portal user: message "The approver ... must be an internal user."), `test_user_step_company_access` (user without `company_ksa` on a KSA type: "... has no access to the company of this request type."), `test_step_label_default` (`_hpe_label()` returns "Direct manager" when `name` empty, custom name otherwise), `test_copy_duplicates_steps` (copy has same step count and name "<name> (copy)"). Test: they fail. Command: `make test ADDON=hr_portal_eg_request TEST_TAGS=/hr_portal_eg_request:TestRequestType`
- [ ] T016 [US2] Implement in `addons/hr_portal_eg_request/models/hr_portal_request_type_step.py` the constraints `_user_required`, `_group_required` (`models.Constraint`), `_check_user` and `_hpe_label()`; in `hr_portal_request_type.py` implement `_check_steps` (`@api.constrains('active', 'step_ids')`) and `copy_data()` override adding " (copy)" with `self.env._("%(name)s (copy)", name=...)`. Test: T015 methods pass. Command: `make test ADDON=hr_portal_eg_request TEST_TAGS=/hr_portal_eg_request:TestRequestType`

**Checkpoint**: US1 and US2 complete.

---

## Phase 5: User Story 3 - Eligibility and company (Priority: P2)

**Goal**: `_hpe_is_eligible(employee)` follows FR-010/FR-011.

**Independent Test**: eligibility matrix over department, sub-department, job, company, archive.

- [ ] T017 [US3] Create `addons/hr_portal_eg_request/tests/test_request_catalog_values.py` class `TestRequestCatalogValues(HpeRequestCommon)` with `test_eligible_without_restriction`, `test_eligible_sub_department` (type on `dept_sales`, mona in `dept_sales_cairo` eligible, an employee of a new "Finance" department not), `test_eligible_department_and_job` (both set: youssef without job not eligible, mona with `job_account_manager` eligible), `test_other_company_not_eligible` (ahmed), `test_archived_type_not_eligible`, `test_archived_category_not_eligible`, `test_type_without_steps_not_eligible` (inactive type with no steps, then activated through SQL-free path is impossible: assert inactive returns False), `test_eligibility_summary` ("All employees", "1 department(s), 1 job position(s)"); import in `tests/__init__.py`. Test: they fail. Command: `make test ADDON=hr_portal_eg_request TEST_TAGS=/hr_portal_eg_request:TestRequestCatalogValues`
- [ ] T018 [STRONG] [US3] Implement `_hpe_is_eligible(employee)` and `_compute_eligibility_summary` in `addons/hr_portal_eg_request/models/hr_portal_request_type.py` exactly as contracts/methods.md (the department `child_of` search uses `sudo()` with the comment "department hierarchy check for an employee already resolved from the session"). Test: T017 methods pass. Command: `make test ADDON=hr_portal_eg_request TEST_TAGS=/hr_portal_eg_request:TestRequestCatalogValues`

---

## Phase 6: User Story 4 - Fulfilment, cancel policy, attachments (Priority: P2)

**Goal**: fulfilment configuration is consistent; defaults are right.

**Independent Test**: constraints of fulfilment; defaults (already in T004).

- [ ] T019 [US4] Add to `TestRequestType`: `test_fulfilment_users_required` ("Select at least one fulfilment user."), `test_fulfilment_group_required` ("Select the fulfilment group."), `test_fulfilment_none_ignores_users` (mode `none` with users saved is allowed). Test: they fail. Command: `make test ADDON=hr_portal_eg_request TEST_TAGS=/hr_portal_eg_request:TestRequestType`
- [ ] T020 [US4] Implement `_check_fulfilment` (`@api.constrains('fulfilment_mode', 'fulfilment_user_ids', 'fulfilment_group_id')`) in `addons/hr_portal_eg_request/models/hr_portal_request_type.py`. Test: T019 methods pass. Command: `make test ADDON=hr_portal_eg_request TEST_TAGS=/hr_portal_eg_request:TestRequestType`

---

## Phase 7: User Story 5 - Catalog structure, images, ordering (Priority: P3)

**Goal**: `_hpe_portal_catalog(employee)` returns the grouped, ordered, plain-value catalog.

**Independent Test**: catalog structure for mona and ahmed.

- [ ] T021 [US5] Add to `TestRequestCatalogValues`: `test_catalog_category_order` (categories sequence 20 and 10: order by sequence; types by sequence then name), `test_catalog_hides_empty_categories`, `test_catalog_other_company_types_hidden` (ahmed sees only KSA types), `test_catalog_image_flag` (`has_image` True and `image_url` `/my/ess/catalog/<id>/image` when `image_1920` set; False otherwise), `test_catalog_values_are_plain` (walk the result: only `dict`, `list`, `str`, `int`, `bool`, `Markup` or `False`; no `BaseModel` instance), `test_category_delete_restricted` (unlink of a used category raises an error; archive works). Test: they fail. Command: `make test ADDON=hr_portal_eg_request TEST_TAGS=/hr_portal_eg_request:TestRequestCatalogValues`
- [ ] T022 [STRONG] [US5] Implement `_hpe_portal_catalog(employee)` (`@api.model`) in `addons/hr_portal_eg_request/models/hr_portal_request_type.py` exactly as contracts/methods.md (single `sudo()` search with the comment "employee already resolved; employees have no ACL on request types"). Test: T021 methods pass. Command: `make test ADDON=hr_portal_eg_request TEST_TAGS=/hr_portal_eg_request:TestRequestCatalogValues`

---

## Phase 8: User Story 6 - Demo catalog (Priority: P3)

**Goal**: demo types for the personas.

**Independent Test**: `make demo` log clean; four types exist.

- [ ] T023 [P] [US6] Create `addons/hr_portal_eg_request/demo/hr_portal_request_demo_groups.xml` with `group_hpe_demo_finance` (data-model.md §7, member found with `search="[('login', '=', 'hala')]"`). Add to manifest `demo`. Test: `make demo` log clean. Command: `make demo`
- [ ] T024 [P] [US6] Create `addons/hr_portal_eg_request/demo/hr_portal_request_category_demo.xml` with the four categories of data-model.md §7. Add to manifest `demo` after the groups file. Command: `make demo`
- [ ] T025 [US6] Create `addons/hr_portal_eg_request/demo/hr_portal_request_type_demo.xml` with the four types of data-model.md §7 (steps with `eval="[Command.create({'sequence': 10, 'approver_kind': 'direct_manager'}), Command.create({'sequence': 20, 'approver_kind': 'hr_officers'})]"`; group step `Command.create({'sequence': 20, 'approver_kind': 'group', 'group_id': ref('group_hpe_demo_finance')})`; fulfilment users with `search="[('login', '=', 'omar')]"`; currencies `eval="[Command.set([ref('base.EGP'), ref('base.USD')])]"`). Add to manifest `demo`. Test: `make demo` log clean and, in `make shell` on `hrp_demo`, `env['hr.portal.request.type'].search_count([])` is 4 (plus bridge types). Command: `make demo`

---

## Phase 9: Polish and cross-cutting

- [ ] T026 [P] Complete `addons/hr_portal_eg_request/README.rst` (configuration steps of quickstart.md §3, list of approver kinds, link to `docs/gaps/L3.md`). Command: `make lint`
- [ ] T027 Run `make coverage` and add tests until `hr_portal_eg_request` reaches 90 % of statements for the files of this spec (`models/hr_portal_request_category.py`, `models/hr_portal_request_type.py`, `models/hr_portal_request_type_step.py`). Command: `make coverage ADDON=hr_portal_eg_request`
- [ ] T028 Run quickstart.md by hand (sections 2-4) on `hrp_demo` and fix any difference. Command: `make demo && make run DB=hrp_demo`

---

## Dependencies & Execution Order

- T001 → T002 → T003/T004/T005 → T006 → T007 (foundation).
- US1 (T008-T014) after foundation; US2 (T015-T016) after T005; US3 (T017-T018) after T004/T005;
  US4 (T019-T020) after T004; US5 (T021-T022) after T018; US6 (T023-T025) after T016 and T020.
- Polish last. Spec 013 starts after T022.

## Parallel Example

```bash
# After T006, in parallel (different files):
Task: "T012 type views in views/hr_portal_request_type_views.xml"
Task: "T013 category views in views/hr_portal_request_category_views.xml"
```

## Implementation Strategy

MVP = Phases 1-4 (configuration with steps in the backend). Then US3-US5 for the portal-facing
values used by spec 013, then demo data.

## Definition of done (spec 012)

- [ ] All tasks ticked; `make test ADDON=hr_portal_eg_request` passes with a clean log.
- [ ] `make lint` clean; coverage of this spec's files ≥ 90 %.
- [ ] No ACL row or rule names `base.group_portal`, `base.group_public` or `group_hpe_employee`
      (test `test_no_acl_row_for_portal_groups`).
- [ ] RPC access errors proven for employee and customer (S-13).
- [ ] `make demo` installs with the four demo types and a clean log.
- [ ] Quickstart passed by hand; gaps G-L3-001..004, 006, 008 present in `docs/gaps/L3.md`.
