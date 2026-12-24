# Implementation Plan: Employee profile, job and contract summary

**Branch**: `003-profile-contract` | **Date**: 2026-12-12 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `specs/003-profile-contract/spec.md`

## Summary

Spec 003 gives the portal employee three read-only pages under `/my/ess` (My Profile, My Contract, My Department), each
fed by one `hr.employee` model method that reads native data under a narrow `sudo()` and returns plain values. The
contract page reads the employee's **current `hr.version`** (Odoo 19 has no `hr.contract`), shows the wage only when the
company setting `hpe_show_wage` of spec 002 is on, and is proven by sentinel tests never to show other people's data,
other versions or any of the 48 marker values. The spec contributes the three dashboard tiles, closes the native
write paths that would let an employee change HR-managed contact data (`/my/account`, `/my/address/submit`,
`/my/deactivate_account`; gap G-L1-023 decision B) and adds demo contract data. It also closes G-L1-036 by overriding
`res.users._self_accessible_fields()` so portal users cannot read group-limited fields of their own user by RPC
(FR-053). One optional field is added (`resource.calendar.hpe_second_calendar_id`, FR-024); no model, access
row, record rule or JavaScript.

## Technical Context

**Language/Version**: Python 3.12 (Odoo 19.0), QWeb, SCSS (a few lines)
**Primary Dependencies**: `hr` (`hr.version`, `hr.department`, `hr.job`, `hr.work.location`, `hr.contract.type`), `resource`
(through `hr`), `portal` (`CustomerPortal`), all already dependencies of the addon (spec 001 manifest `hr`, `portal`)
**Storage**: none (reads only)
**Testing**: `TransactionCase` and `HttpCase`, tags `post_install`, `-at_install`, security classes add `hpe_security`;
`make test ADDON=hr_portal_eg`; coverage at least 90% of new code
**Target Platform**: Odoo 19 Community on WSL2 (port 8020), Odoo.sh later
**Project Type**: Odoo addon (`hr_portal_eg`)
**Performance Goals**: each page at most `HPE_PROFILE_MAX_QUERIES = 40` SQL queries (regression guard)
**Constraints**: no ACL for `base.group_portal` or `group_hpe_employee`; employee from the session only; every `sudo()`
commented; no wage unless the company allows it; portal self-read of `res.users` hides fields with `groups` (FR-053);
logical Bootstrap classes only; every message translated
**Scale/Scope**: one employee per request; department list capped at 100 rows

## Constitution Check

Brief sections 6, 7 and 10 are the project constitution.

| Rule | Status | How |
|---|---|---|
| 6.1 groups | pass | no group added or changed |
| 6.2 no model access for `base.group_portal` | pass | no access row; tests `TestProfileAccess.test_rpc_denied_*` and the 002 scan |
| 6.3 prefer no ACL, narrow sudo | pass | three model methods, plain values; inventory below |
| 6.4 employee from the session | pass | `_hpe_get_portal_employee()` only; routes read no parameter |
| 6.5 ids in URLs are owned or 404 | pass | no id is accepted anywhere; `/my/ess/<page>/<id>` has no route (404) |
| 6.6 `auth="user"`, POST with CSRF | pass | three GET pages `auth="user"`; native POST routes keep CSRF |
| 6.7 `sudo()` policy | pass | sudo only after resolution, inside the three methods and two bool helpers, always commented |
| 6.8 validation | n/a | no input is accepted; `partner_id` of the guard is parsed defensively |
| 6.9, 6.10 chatter, reports | n/a | nothing from chatter or reports is shown; chatter marker test proves it |
| 6.11 wage | pass | switch default off; key absent; field not read; only the contract page; tests |
| 6.12 fixed messages | pass | `data-model.md` section 8 |
| 6.13 security tests | pass | anonymous, Sara, Omar, plain internal, A vs B, revoke variants, RPC, wage, account guard |
| 7 naming (`hpe_`, `portal_hpe_<page>`) | pass | `_hpe_profile_values`, `portal_hpe_profile`, `hpe_profile`, `HrPortalProfile` |
| 7 Odoo 19 API, Bootstrap 5 logical classes, no JS | pass | bare `@route()` on overrides (F51); `ms-*`, `me-*` |
| 10 tests first, `[STRONG]` flags, coverage, lint | pass | `tasks.md` |
| 10 docs and gaps | pass | G-L1-023 resolved, G-L1-030 to G-L1-039 added |

No violation; Complexity Tracking is empty.

## Project Structure

### Documentation

```text
specs/003-profile-contract/
  spec.md  plan.md  research.md  data-model.md  quickstart.md  tasks.md
  checklists/requirements.md
  contracts/routes.md  contracts/methods.md
```

### Source code (paths relative to the repository root)

```text
addons/hr_portal_eg/
  __manifest__.py                          edit: data += views/portal_profile_templates.xml, views/resource_calendar_views.xml ; demo += data/hpe_demo_contracts.xml
  models/
    __init__.py                            edit: import hr_employee_profile, resource_calendar
    res_users.py                           edit: _self_accessible_fields override for portal users (G-L1-036, FR-053);
                                                spec 002 write() protection unchanged
    resource_calendar.py                   new: hpe_second_calendar_id and its constraint
    hr_employee_profile.py                 new: _hpe_service_tiles override, _hpe_profile_values, _hpe_contract_values,
                                                _hpe_schedule_rows, _hpe_empty_contract_values, _hpe_department_values
  tools/
    __init__.py                            edit only if it lists modules (spec 001 keeps it empty: no change)
    profile.py                             new: contract_status, float_to_hhmm, format_hours, HPE_DEPARTMENT_MEMBERS_LIMIT
  controllers/
    __init__.py                            edit: import profile, account_guard
    profile.py                             new: HrPortalProfile (3 routes)
    account_guard.py                       new: HrPortalAccountGuard (3 overrides, 2 helpers, notice codes)
  views/
    portal_profile_templates.xml           new: portal_hpe_profile, portal_hpe_contract, portal_hpe_department, portal_hpe_info_row
    resource_calendar_views.xml            new: field "Second Schedule" on the native schedule form
  static/src/scss/hpe_portal.scss          edit: .o_hpe_avatar, .o_hpe_info, .o_hpe_identity, .o_hpe_week
  data/
    hpe_demo_contracts.xml                 new: demo contract types, Youssef's fixed term, Mona's old version
  tests/
    __init__.py                            edit: import the new test modules
    common_profile.py                      new: HpeProfileMixin, HpeProfileCommon, HpeProfileHttpCommon, markers
    test_profile_fixtures.py               new: TestProfileFixtures
    test_profile_helpers.py                new: TestProfileHelpers
    test_profile_values.py                 new: TestProfileValues
    test_second_schedule.py                new: TestSecondSchedule
    test_contract_values.py                new: TestContractValues, TestWageRule
    test_department_values.py              new: TestDepartmentValues
    test_profile_tiles.py                  new: TestProfileTiles
    test_profile_pages.py                  new: TestProfilePages, TestContractPage, TestDepartmentPage, TestProfileTemplates, TestProfileDesign, TestProfileQueries
    test_profile_security.py               new: TestProfileAccess, TestNeverExposed, TestWageExposure, TestRpcSelfRead, TestSudoInventory, TestHostileValues
    test_account_guard.py                  new: TestAccountGuard
    test_profile_demo.py                   new: TestProfileDemo
```

**Structure Decision**: one addon; model methods on `hr.employee` (spec 001 and 002 pattern), one controller class per
purpose, one template file for the three pages, pure helpers in `tools/` so that they are testable without a database.

## Design

1. **Plain values only.** The three methods return dicts of strings, booleans, integers and lists. The controller passes
   the dict, never the employee (`_hpe_render` pops `employee`). Templates cannot reach a field by mistake.
2. **Current version only.** `employee.current_version_id` (research F3, F4); `version_id` and context keys are never used
   (F5).
3. **Wage in one place.** Section 5.2 of `data-model.md`; the last step of `_hpe_contract_values`.
4. **Explicit list of fields.** The methods read the fields of the read map and nothing else; the never-exposed list is
   tested with markers, so a new Odoo field cannot leak.
5. **Read-only pages, guarded native paths.** `HrPortalAccountGuard` refuses the three native paths for employees
   (research D6) before native code runs.
6. **Fail closed.** Unknown or empty data renders as "Not set"; nothing falls back to another version, employee or
   company.
7. **Frozen names for spec 006**: tile keys `contract`, `department`, `profile`, sequences 10, 20, 30, urls, icons,
   titles; page ids `hpe_profile`, `hpe_contract`, `hpe_department`; wage row id `hpe_contract_wage`.
8. **Own-user RPC restriction.** `res.users._self_accessible_fields()` removes group-limited fields from the readable
   set for `share` users only (portal and public), with no cache and no `sudo()`; internal users and spec 002's write
   protection are unchanged. Tested by `TestRpcSelfRead` (T037, T023).

## Sudo inventory

See `data-model.md` section 5.4 (five entries, six calls). No `sudo()` in templates; none returns a record; every call
carries a `# sudo:` comment.

## Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Native `res.users` self-read exposes own HR private fields by RPC (research F33-F35) | an employee reads own pin, notes | fixed in T037: `_self_accessible_fields` hides fields with `groups` for `share` users; `TestRpcSelfRead` (G-L1-036, FR-053) |
| Odoo changes the version selection or field groups | wrong version or a visible wage | tests `TestContractValues.test_current_version_*` and `TestWageRule` fail first |
| A later spec adds a card showing money | wage on the dashboard | spec 006 test `test_wage_never_on_dashboard`; our `TestWageExposure` loads `/my/ess` too |
| A bare `@route()` override logs a warning at install | log checker fails | tasks T001 and T026 check the install log; copy the parent arguments if needed |
| `create_version` in fixtures behaves differently | fixtures fail | T002 builds versions with `create_version` and falls back to `hr.version.create` with explicit dates |
| Guard blocks a legitimate address edit of a customer who is also an employee | confusion | by design for employee contacts; documented in G-L1-023 and the quickstart |
| Portal layout of spec 001 does not render `t-out="0"` as assumed | pages blank | T008 inspects `portal_hpe_layout` first; the page tests assert the section ids |

## Dependencies and order

Spec 001 (groups, `HrPortal`, layout, helpers, test base, demo personas) and spec 002 (shell, navigation, `hpe_show_wage`,
access flows, `HpeAccessMixin`) first. Inside 003: T001, T002, helpers T003-T004, profile T005-T008, contract and wage T009-T014,
department T015-T018, tiles T019, self-read fix T037 before security proof T020-T024, account guard T025-T026, demo and polish T027-T028 and T030, added checks T031-T033
(sudo inventory, hostile values, design), document close-out T034, automated final gate T029, then the two MANUAL tasks T035 (quickstart) and T036 (360 px, 992 px, Arabic) that only
the maintainer ticks. Spec 006 depends on: the three tiles and
urls answering 200, the page ids, and the wage rule (`hpe_show_wage` never on the dashboard). Specs 004 and 005 are
independent of 003.

## Complexity Tracking

No constitution violation to justify.
