# Implementation Plan: Request submission from the portal catalog

**Branch**: `013-request-submission` | **Date**: 2026-12-08 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/013-request-submission/spec.md`

## Summary

Add to `hr_portal_eg_request` the request record (`hr.portal.request`), its reference sequence,
the portal catalog page, the type image route, the request form (new, edit), draft and submit with
server-side validation driven by the type configuration, the request detail page (basic version),
the attachment download route, the "Requests" dashboard tile, protected-field guards and the
access rules (no ACL for employees). Submission calls an empty hook `_hpe_start_approval()` that
spec 014 fills; spec 015 completes the detail page (timeline, conversation, cancel).

## Technical Context

**Language/Version**: Python 3.12, Odoo 19.0 Community (source commit `64caf95d`, see
`docs/odoo19-reference.md` and G-GEN-011)

**Primary Dependencies**: `hr_portal_eg` (controller base `HrPortal`, `_hpe_get_portal_employee()`,
validation helpers, chatter mixin `hr.portal.chatter.mixin` of spec 008, service tiles hook),
`portal`, `mail` (thread, activity mixin, sequence from `base`). No new Python or JS dependency.

**Storage**: PostgreSQL 16: new table `hr_portal_request`, relation table
`hr_portal_request_ir_attachment_rel`, one `ir.sequence` row.

**Testing**: `TransactionCase` for models, `HttpCase` for routes (`HpeRequestHttpCommon`), tagged
`post_install`, `-at_install`; `make test ADDON=hr_portal_eg_request`.

**Target Platform**: Odoo 19 server (WSL2 Ubuntu 24.04 dev, Docker CI); mobile-first portal pages.

**Project Type**: Odoo addon (backend model + portal controllers and QWeb templates, no JS).

**Performance Goals**: catalog page: 3 SQL queries for types and categories (spec 012); request
creation with 3 attachments under 300 ms server time; detail page one search plus one read.

**Constraints**: no ACL for `group_hpe_employee` or `base.group_portal`; employee only from the
session; 404 for anything not owned; allow-listed inputs; fixed messages; no JavaScript needed for
forms; `<list>` views; `models.Constraint`.

**Scale/Scope**: up to 50,000 requests per company; 5 attachments per request by default.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Gate | How this plan meets it | Status |
|---|---|---|
| I. Community only | Depends on `hr_portal_eg` only; no Enterprise module | Pass |
| II. Security first | S-rows below | Pass |
| III. Native records | New model justified (no Community request catalog); uses native `ir.sequence`, `ir.attachment`, `mail.thread`, `hr.employee`, `hr.department`, `res.currency` | Pass |
| IV. Verified facts | `research.md` lists each native fact with `path:line` | Pass |
| V. Small tested tasks | `tasks.md`: one method or route per task, test first | Pass |
| VI. Frontend | Server-rendered QWeb, Bootstrap 5 logical classes (`ms-*`, `text-start`), no JS, no external library; 360 px grid | Pass |
| VII. Privacy | Request values are personal data of the employee; only the owner (portal) and involved internal users see them; wage never involved | Pass |
| VIII. Docs and gaps | G-L3-009, 010, 011..017, 018, 019, 020, 021, 022, 025 | Pass |
| S-01 Groups | Uses `group_hpe_officer`/`group_hpe_manager` for ACL rows; no new group | Pass |
| S-02 No portal-wide access | No ACL row or rule names `base.group_portal`; test `test_no_acl_row_for_portal_groups` extended to the request model | Pass |
| S-03 Prefer no ACL | Employees have no ACL; controllers resolve the employee, check ownership, call narrow `sudo()` methods | Pass |
| S-04 Employee from session | `_hpe_employee_or_redirect()` first in every route; `employee_id` never read from the request | Pass |
| S-05 Ownership or 404 | Every id is searched with the owner in the domain; uniform `request.not_found()` | Pass |
| S-06 Routes | `auth='user'`, POST with CSRF, allow-listed inputs, no `**kw` into ORM | Pass |
| S-07 `sudo()` | Only in `_hpe_portal_create`, `_hpe_portal_update`, `_hpe_save_uploads`, `_hpe_next_reference`, tile count, controller lookups; each with a comment; templates receive plain dicts | Pass |
| S-08 Validation | Finite numbers inside ranges, dates parsed server-side in the employee timezone, uploads with size and MIME allow-list from content, text length limits | Pass |
| S-09 Chatter | Not exposed in this spec (spec 015 uses the 008 mixin); employee request files are served from `attachment_ids` only | Pass |
| S-10 Reports/downloads | Attachment route checks ownership through the request; no report in this spec | Pass |
| S-11 Wage | Not touched | N/A |
| S-12 Errors | Fixed messages; only `UserError` shown; no `str(exception)` of other errors | Pass |
| S-13 Security tests | `TestRequestSecurity`: employee B, customer Sara, anonymous, RPC, tampered fields, other employee's attachment | Pass |

Post-design re-check: Pass (Complexity Tracking empty).

## Project Structure

### Documentation (this feature)

```text
specs/013-request-submission/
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

Files created (C) or changed (M) by this spec, all under `addons/hr_portal_eg_request/`:

```text
addons/hr_portal_eg_request/
├── __init__.py                                      (M) add `from . import controllers`
├── __manifest__.py                                  (M) data: sequence, security rows, request views, portal templates; assets
├── models/
│   ├── __init__.py                                  (M) import hr_portal_request, hr_employee
│   ├── hr_portal_request.py                         (C) hr.portal.request (fields, parsing, create/update, submit, guards)
│   ├── hr_portal_request_type.py                    (M) request_count, action_view_requests, write guard for company
│   └── hr_employee.py                               (C) _hpe_service_tiles (catalog tile + returned badge)
├── controllers/
│   ├── __init__.py                                  (C)
│   ├── portal_catalog.py                            (C) HrPortalCatalog: catalog, image, new (GET/POST)
│   └── portal_request.py                            (C) HrPortalRequestDetail: detail, edit, submit, attachment
├── security/
│   ├── ir.model.access.csv                          (M) three rows for hr.portal.request
│   └── hr_portal_request_security.xml               (M) three rules
├── data/
│   └── ir_sequence_data.xml                         (C) seq_hpe_request
├── views/
│   ├── hr_portal_request_views.xml                  (C) backend list, form, search (read-only)
│   ├── hr_portal_request_type_views.xml             (M) smart button, company readonly
│   ├── portal_catalog_templates.xml                 (C) portal_hpe_catalog, portal_hpe_catalog_form, portal_hpe_catalog_field
│   └── portal_request_templates.xml                 (C) portal_hpe_request_detail
├── static/src/scss/hpe_catalog.scss                 (C) card icon circle, equal-height cards (logical properties only)
└── tests/
    ├── __init__.py                                  (M)
    ├── common.py                                    (M) helpers _make_request, _form_post, _upload
    ├── test_request_model.py                        (C) TestRequestModel
    ├── test_request_parse.py                        (C) TestRequestParse
    ├── test_request_submit.py                       (C) TestRequestSubmit
    ├── test_request_attachments.py                  (C) TestRequestAttachments
    ├── test_catalog_controller.py                   (C) TestCatalogController
    ├── test_request_controller.py                   (C) TestRequestController
    └── test_request_security.py                     (C) TestRequestSecurity
```

Manifest `data` order after this spec (spec 012 order kept; new entries marked):
`security/ir.model.access.csv`, `security/hr_portal_request_security.xml`, `data/ir_sequence_data.xml`
(new), views of 012, `views/hr_portal_request_views.xml` (new), `views/hr_portal_request_menus.xml`,
`views/portal_catalog_templates.xml` (new), `views/portal_request_templates.xml` (new). Manifest
`assets`: `'web.assets_frontend': ['hr_portal_eg_request/static/src/scss/hpe_catalog.scss']`.

**Structure Decision**: controllers split in two files by page family (catalog vs request) so that
specs 015 and 017 extend the request controller without touching the catalog one; the whole
business logic lives in model methods (brief §5).

## Design Decisions

1. **Two-step safety for writes**: controller resolves employee and owner; the model method re-checks
   state and eligibility; `write()` refuses protected fields outside `sudo()`. A mistake in one layer
   does not open the others.
2. **Savepoint per portal operation** (`with self.env.cr.savepoint()` in `_hpe_portal_create` and
   `_hpe_portal_update`): a failure in validation, upload storage or (spec 014) approver resolution
   rolls back everything of that operation, including attachments, and the controller can still render
   the form on the same cursor (FR-012).
3. **Parse by visible field list**: `_hpe_parse_portal_values` loops over `type._hpe_portal_form_fields()`
   and reads only the `inputs` of those entries: hidden fields cannot be written by a crafted form and
   unknown parameters are never looked at.
4. **Required only on submit**: format and range checks always run (a draft never holds junk), the
   required check runs on submit and again in `_hpe_check_submittable()` against the **current** type
   configuration.
5. **References at creation**: `ir.sequence` `next_by_code` with the employee's company; drafts consume
   numbers (G-L3-010); the year prefix comes from the creation date, the counter never resets
   (G-L3-011).
6. **Attachments through the request**: `ir.attachment` with `res_model`/`res_id` set server-side plus
   the many2many `attachment_ids`; the download route looks the file up through the request. Generic
   `/web/content` stays closed because employees cannot read the request (G-L3-009).
7. **Empty approval hook**: `_hpe_start_approval()` keeps 013 shippable and testable alone; 014
   overrides it (`_hpe_submit`: the entry is in 013, the engine in 014).
8. **Errors re-render the form with HTTP 200** (no 4xx), keeping the plain-HTML flow simple and
   compatible with JavaScript disabled; only unknown ids return 404.
9. **Record rule for internal users in 013 is "own requests"**; 014 widens it to approvers and
   fulfilment members (the rule id stays the same so 014 only changes its domain).
10. **Type image from a dedicated route** (decision D6 of spec 012).

## Risks

| Risk | Mitigation |
|---|---|
| Stored files are written before the savepoint rolls back (filestore orphans) | Odoo's attachment garbage collector removes unreferenced files (`ir.attachment._gc_file_store`); documented, no extra code |
| Reference numbers consumed by rolled-back or cancelled drafts | Accepted (G-L3-010); a request is never renumbered |
| Browser sends a very large multipart body | Odoo's `max_file_upload_size` / reverse proxy limit; per-file limit enforced by `validate_upload`; count limit enforced before storage; documented in README |
| Spec 002 `parse_int` semantics differ from the assumption | The parser pre-checks integers with a regex; G-L3-022 records the assumption |
| `employee_id.user_id` rule path fails for an internal user without `hr.employee` access | Core HR gives `base.group_user` read on employees (UNVERIFIED for restricted custom setups); test `test_internal_user_sees_own_request` |
| Double click creates two requests | Accepted, cancel in spec 015 (G-L3-018) |

## Dependencies on other specs

| Spec | What this spec uses | Contract |
|---|---|---|
| 002 | `HrPortal`, `_hpe_employee_or_redirect()`, `_hpe_render()`, `_hpe_get_portal_employee()`, `tools.validation` (`parse_date`, `parse_float`, `parse_int`, `validate_upload`), groups, `hpe_portal_enabled` | brief §12 |
| 006 | `_hpe_service_tiles()` consumers (dashboard tiles) | brief §12 |
| 008 | abstract `hr.portal.chatter.mixin` inherited by the request; routes used by 015 | brief §12 |
| 012 | all type configuration methods: `_hpe_is_eligible`, `_hpe_portal_catalog`, `_hpe_portal_type_values`, `_hpe_portal_form_fields`, `_hpe_field_label`, `_hpe_allowed_currencies`, `_hpe_allowed_mimetypes` | `specs/012-request-types/contracts/methods.md` |
| 014 | replaces `_hpe_start_approval()`, widens the "involved" rule, adds `approval_ids` | `contracts/methods.md` §4 |
| 015 | extends `_hpe_portal_detail_values()`, adds cancel route and `portal_status` | `contracts/methods.md` §5 |
| 016, 017 | behaviour hooks (`_hpe_behaviour_*`), extra inputs, extra protected fields | `contracts/methods.md` §2, §4, §5 |

## Complexity Tracking

No constitution violation.
