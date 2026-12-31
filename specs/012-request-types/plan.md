# Implementation Plan: Request types (catalog configuration)

**Branch**: `012-request-types` | **Date**: 2026-12-08 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/012-request-types/spec.md`

## Summary

Create the release 1.2 addon `hr_portal_eg_request` and its configuration layer: three models
(`hr.portal.request.category`, `hr.portal.request.type`, `hr.portal.request.type.step`), backend
views and menus for HR officers, access rules (officers manage, internal users read, portal users
nothing), plain-value methods that later specs use to build the portal catalog and forms, and demo
types for the brief §13 personas. No portal page is delivered here (spec 013), no request record
(spec 013) and no approval execution (spec 014).

## Technical Context

**Language/Version**: Python 3.12, Odoo 19.0 Community (source commit `64caf95d`, see
`docs/odoo19-reference.md` and G-GEN-011)

**Primary Dependencies**: `hr_portal_eg` (release 1.0 core: groups, `hr.employee` helpers), which brings
`hr`, `portal`, `mail`. Odoo modules used directly: `base` (`image.mixin`, `res.groups`,
`res.users`, `res.currency`), `hr` (`hr.department`, `hr.job`, `hr.employee`).

**Storage**: PostgreSQL 16, new tables `hr_portal_request_category`, `hr_portal_request_type`,
`hr_portal_request_type_step` and five relation tables (see `data-model.md`).

**Testing**: Odoo `TransactionCase` tagged `post_install`, `-at_install`; HTTP/RPC checks with
`HttpCase.make_jsonrpc_request`; `make test ADDON=hr_portal_eg_request`.

**Target Platform**: Odoo 19 server on Linux (WSL2 Ubuntu 24.04 for development, CI Docker image).

**Project Type**: Odoo addon (backend configuration).

**Performance Goals**: catalog description for one employee built with at most 3 SQL queries for
types and categories (one search per model, no per-type query); under 50 ms for 200 types.

**Constraints**: no ACL for `group_hpe_employee` or `base.group_portal`; Community only; fixed field
set (no form builder); `models.Constraint` for SQL checks; `<list>` views.

**Scale/Scope**: up to ~200 types and ~30 categories per database; ~10 steps per type.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Gate | How this plan meets it | Status |
|---|---|---|
| I. Community only | Depends only on `hr_portal_eg`; no Enterprise module; the Approvals app is replaced, not referenced | Pass |
| II. Security first | See S-rows below | Pass |
| III. Native records | A new model is justified: Odoo 19 Community has no request catalog (the Approvals app is Enterprise). Users, groups, departments, jobs, currencies are native records referenced, not copied | Pass |
| IV. Verified facts | Every native name is listed in `research.md` with `path:line` or cited from `docs/odoo19-reference.md` | Pass |
| V. Small tested tasks | `tasks.md`: one model or view per task, test first, `make test ADDON=hr_portal_eg_request TEST_TAGS=...` | Pass |
| VI. Frontend | No portal page in this spec; icons are Font Awesome 4 classes shipped with Odoo, validated by regex | Pass |
| VII. Privacy | Configuration holds no personal data except approver user references | Pass |
| VIII. Docs and gaps | Undecided items in `docs/gaps/L3.md` (G-L3-001..004, 006, 008) | Pass |
| S-01 Groups | Uses `group_hpe_officer` / `group_hpe_manager` from 002; creates no implication; the demo group `group_hpe_demo_finance` implies nothing | Pass |
| S-02 No portal-wide access | No ACL row or rule names `base.group_portal`; test `test_portal_user_has_no_access` | Pass |
| S-03 Prefer no ACL | `group_hpe_employee` gets no ACL on the three models; the portal reads through `_hpe_portal_catalog()` / `_hpe_portal_form_fields()` called by spec 013 after employee resolution | Pass |
| S-04 Employee from session | The plain-value methods take the employee as an argument supplied by the controller of 013, which gets it from `_hpe_get_portal_employee()` | Pass |
| S-05 Ownership or 404 | Not applicable here (no route); 013 uses `_hpe_is_eligible()` as the ownership condition for type ids | N/A |
| S-06 Routes | No route in this spec | N/A |
| S-07 `sudo()` | `_hpe_portal_catalog()` uses `sudo()` once (search of types for an already resolved employee) with a comment; returns dicts only | Pass |
| S-08 Validation | Configuration limits enforced by `models.Constraint` and `@api.constrains`; icon regex; label length | Pass |
| S-09 Chatter | Configuration models have no chatter | N/A |
| S-10 Reports/downloads | Type image served only by 013's own route after eligibility check; no `/web/image` access for employees (no ACL) | Pass |
| S-11 Wage | Not touched | N/A |
| S-12 Errors | All constraint messages are fixed translated strings listed in `data-model.md` | Pass |
| S-13 Security tests | `TestRequestTypeSecurity`: employee and portal customer RPC `search_read` on the three models raise access errors; officer of company A cannot read types of company B; internal non-officer cannot write | Pass |

Post-design re-check: Pass (no violation; Complexity Tracking empty).

## Project Structure

### Documentation (this feature)

```text
specs/012-request-types/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── routes.md
│   └── methods.md
├── checklists/requirements.md
└── tasks.md
```

### Source Code (repository root)

Files created (C) or changed (M) by this spec:

```text
addons/hr_portal_eg_request/
├── __init__.py                                   (C) imports models
├── __manifest__.py                               (C) name, version 19.0.1.2.0, depends ['hr_portal_eg'], data, demo
├── README.rst                                    (C) short description, configuration steps
├── models/
│   ├── __init__.py                               (C)
│   ├── hr_portal_request_category.py             (C) hr.portal.request.category
│   ├── hr_portal_request_type.py                 (C) hr.portal.request.type
│   └── hr_portal_request_type_step.py            (C) hr.portal.request.type.step
├── security/
│   ├── ir.model.access.csv                       (C) rows for the three models
│   └── hr_portal_request_security.xml            (C) company rules for type and step
├── views/
│   ├── hr_portal_request_category_views.xml      (C) list, form, action_hpe_request_category
│   ├── hr_portal_request_type_views.xml          (C) list, kanban, form, search, action_hpe_request_type
│   └── hr_portal_request_menus.xml               (C) menu_hpe_request_root, menu_hpe_request_config, two config menus
├── demo/
│   ├── hr_portal_request_demo_groups.xml         (C) group_hpe_demo_finance
│   ├── hr_portal_request_category_demo.xml       (C) four categories
│   └── hr_portal_request_type_demo.xml           (C) four types with steps
└── tests/
    ├── __init__.py                               (C)
    ├── common.py                                 (C) HpeRequestCommon fixtures (shared by 012-017)
    ├── test_request_type.py                      (C) TestRequestType
    ├── test_request_catalog_values.py            (C) TestRequestCatalogValues
    └── test_request_type_security.py             (C) TestRequestTypeSecurity
```

Later specs add to the same addon: 013 (request model, sequence, portal controllers and templates),
014 (approval engine, wizards, request views), 015 (fulfilment, My Requests, dashboard), 017
(i18n, release files).

**Structure Decision**: one Odoo addon following brief §5 (one model per file under `models/`,
views per model, security folder, tests folder). The manifest `data` list is ordered: security,
data, views, wizard views, menus, portal templates; each later spec appends its files in that order
(see `tasks.md` T002).

## Design Decisions

1. **Fixed field set as eight selection fields plus eight label fields** on the type
   (`<field>_mode`, `<field>_label`) instead of a line model. Simple to validate, to render and to
   translate; matches brief §9 ("no form builder").
2. **Eligibility as two many2many fields** (`eligible_department_ids`, `eligible_job_ids`), empty =
   everyone, both = AND. Departments match with `child_of` (sub-departments included) using the
   native `parent_path` of `hr.department`.
3. **Company required on types, categories shared.** Approver users and groups are company
   specific; a shared type would need per-company steps. Categories are only labels.
4. **Behaviour selection on the type** (`behaviour`, default `generic`) extended by bridges with
   `selection_add` and `ondelete='set default'`, so uninstalling a bridge never blocks.
5. **Icon or image.** `image.mixin` provides `image_1920`/`image_128`; `icon` (Font Awesome 4
   class, regex-checked) is the fallback. The image is served to employees by spec 013 through its
   own route (employees have no ACL, so `/web/image` would not work and must not be opened).
6. **Portal reads through plain values.** `_hpe_portal_catalog(employee)` and
   `_hpe_portal_form_fields()` return dicts and lists of strings/numbers, so templates never get a
   record (S-07).
7. **Read access for all internal users.** Approvers (managers, finance, IT) are plain internal
   users; they must read the type name and steps of requests they decide. Writes stay with
   officers.
8. **Root menu "Requests"** visible to `base.group_user` (approvers need it in spec 014);
   "Configuration" visible to officers (G-L3-004 for integration with a core menu).
9. **Demo data references personas by login** with the XML `search` attribute (supported by
   `odoo/odoo/tools/convert.py:406-418`), so this spec does not depend on the XML ids chosen by
   spec 001.
10. **Steps created inline with `Command.create`** in demo XML (Command is in the XML eval context,
    `odoo/odoo/tools/convert.py:45`), so the "at least one step" constraint holds at creation.

## Risks

| Risk | Mitigation |
|---|---|
| The "at least one step" constraint blocks imports that create types before steps | Constraint only on active types; create inactive, add steps, activate; documented in README |
| Group steps with large groups (for example `base.group_user`) create many activities in 014 | Documented in the type form help text; 014 limits nothing but officers choose groups |
| A specific approver loses company access after configuration | 014 resolves at submission and falls back to HR officers (G-L3-005) |
| Label overrides used for long texts break the card layout | Labels are Char fields; the form view shows a help text; 013 truncates nothing but uses `text-break` |
| Icon field used to inject markup | Regex `^fa-[a-z0-9-]+$` constraint; templates use `t-att-class` (escaped) |

## Dependencies on other specs

| Spec | What this spec uses | Contract |
|---|---|---|
| 001 | Repository, Makefile (`make test ADDON=... TEST_TAGS=...`, `make demo`), demo personas and companies (by login) | brief §3, §13 |
| 002 | Groups `hr_portal_eg.group_hpe_officer`, `group_hpe_manager`, `group_hpe_employee`; field `hr.employee.hpe_portal_enabled` (test fixtures) | brief §6.1, §12 |
| 013 | Uses `_hpe_portal_catalog`, `_hpe_portal_type_values`, `_hpe_portal_form_fields`, `_hpe_is_eligible`, `_hpe_allowed_currencies`, `_hpe_allowed_mimetypes`; adds the request model that `request_count` counts | `contracts/methods.md` |
| 014 | Reads `step_ids`, `approval_deadline_days` | `contracts/methods.md` |
| 015 | Reads `fulfilment_mode`, `fulfilment_user_ids`, `fulfilment_group_id`, `allow_cancel_until` | `data-model.md` |
| 016, 017 | Extend `behaviour` with `selection_add` | `data-model.md` |

`request_count` and `action_view_requests` are added by spec 013 (task in 013) because the request
model does not exist yet when 012 is implemented.

## Complexity Tracking

No constitution violation.
