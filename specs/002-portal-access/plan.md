# Implementation Plan: Portal access, security model and portal shell

**Branch**: `002-portal-access` | **Date**: 2026-12-12 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `specs/002-portal-access/spec.md`

## Summary

Spec 002 lets HR officers grant and revoke portal access from the employee form (a thin grant dialog plus
methods on `hr.employee`), closes security gap G-L1-008 with a `res.users.write` override that refuses 35 protected
fields for portal users, completes and proves the security model (one access row and two record rules in total,
none for portal or employee groups, administrator in the manager group), turns spec 001's minimal `/my/ess` into the
real landing (welcome, cards, tiles, navigation, empty state) with a server-decided entry card on `/my`, and adds the
company-scoped "Employee Portal" settings app and backend menu that later specs extend. No JavaScript, no new HTTP
route except the replaced `GET /my/ess`.

## Technical Context

**Language/Version**: Python 3.12 (Odoo 19.0 requirement), XML views and QWeb, SCSS
**Primary Dependencies**: `hr`, `portal`, `auth_signup`, `base_setup` (through `hr`), `mail` (all already dependencies of spec 001's addon or of `hr`)
**Storage**: PostgreSQL through the ORM; one transient model, two fields on `res.company`, one computed field on `hr.employee`
**Testing**: Odoo `TransactionCase` and `HttpCase`, `make test ADDON=hr_portal_eg`, coverage at least 90% of new code
**Target Platform**: Odoo 19 Community, Odoo.sh staging and production (see `docs/project-brief.md`)
**Project Type**: Odoo addon (one module, `hr_portal_eg`)
**Performance Goals**: `/my/ess` regression guard `HPE_SHELL_MAX_QUERIES = 20`; grant of one employee under 1 second
**Constraints**: no `sudo()` without comment; no ACL for `base.group_portal`; employee from session only; logical Bootstrap classes only; every message translated
**Scale/Scope**: tens to a few thousand employees per company; one grant at a time

## Constitution Check

Brief §6 (security), §7 (code conventions) and §10 (definition of done) are the project constitution.

| Rule | Status | How |
|---|---|---|
| §6.1 groups follow the model | pass | groups unchanged; only the administrator is added to the manager group (T007) |
| §6.2 no ACL for `base.group_portal` | pass | one row, officer group only; scan test `test_module_acl_rows` (T003) |
| §6.3 record rules scoped to the employee | pass | the employee group has no row, so no rule is needed; the catalogue gives the exact future domains (`data-model.md` §5.4); wizard rules by company and creator |
| §6.4 `auth="user"`, 404 for not owned | pass | the single route; `contracts/routes.md` §1 fixes the 404 rule |
| §6.5 employee from session only | pass | `_hpe_get_portal_employee()`; no id in URLs |
| §6.6 narrow `sudo()` with comment | pass | inventory below; every call has `# sudo:` |
| §6.7 no raw exception text to users | pass | fixed translated messages (`data-model.md` §5.6) |
| §6.13 revocation effective at once | pass | resolved per request; tests T023 |
| §7 naming (`hpe_`, `_hpe_`, `hr.portal.*`) | pass | `hr.portal.access.wizard`, `hpe_portal_state`, `hpe_show_wage`, `hpe_max_upload_mb` |
| §7 Odoo 19 API (`models.Constraint`, `<list>`, `self.env._`) | pass | used in data-model and tasks |
| §7 logical Bootstrap classes, no inline styles in templates | pass | `col-*`, `g-2`, `ms-*`; the settings view uses one inline width as native views do (backend only) |
| §10 tests first, `[STRONG]` flagged, coverage, lint | pass | tasks.md format; DoD list |
| §10 docs and gaps updated | pass | G-L1-008/009 resolved, G-L1-020 to 029 added |

No violation; the Complexity Tracking table below is empty by design.

## Project Structure

### Documentation

```text
specs/002-portal-access/
  spec.md  plan.md  research.md  data-model.md  quickstart.md  tasks.md
  checklists/requirements.md
  contracts/routes.md  contracts/methods.md
```

### Source code (paths relative to the repository root; layout as `docs/architecture.md`)

```text
addons/hr_portal_eg/
  __manifest__.py                         edit: data and assets lists
  models/
    __init__.py                           edit: import the five modules below
    hr_employee_access.py                 new: state, constraint, grant, revoke, archive hook, upload bytes
    hr_portal_access_wizard.py            new: transient model
    res_users.py                          new: G-L1-008 override and the 35-field constant
    res_company.py                        new: hpe_show_wage, hpe_max_upload_mb
    res_config_settings.py                new: related fields
  controllers/portal.py                   edit: route, items, clean tiles, home values, _hpe_render nav
  security/
    hr_portal_eg_security.xml             edit: administrator in manager group
    ir.model.access.csv                   new: one row
    ir_rules.xml                          new: two rules
  views/
    hr_portal_access_wizard_views.xml     new
    hr_employee_views.xml                 new: form, search, list, action
    res_config_settings_views.xml         new: app, action
    menus.xml                             new
    portal_templates.xml                  new: dashboard, nav, /my entry
  static/src/scss/hpe_portal.scss         new
  tests/
    common_access.py  test_access_fixtures.py  test_access_matrix.py  test_res_users_protection.py
    test_portal_state.py  test_grant_permissions.py  test_grant.py  test_grant_invitation.py
    test_grant_wizard.py  test_revoke.py  test_portal_shell.py  test_backend_views.py
    test_settings.py  test_isolation.py
```

**Structure Decision**: one addon; all models extend native ones except the wizard. Layout follows specs 004 to 006
(gap G-L1-020 about the root path used in spec 001).

## Design notes

1. **Grant core on the employee, wizard only collects input.** Public methods check the officer group and call
   `_hpe_`-prefixed cores. Calls by RPC and by the wizard share the same checks.
2. **One group only.** The grant never edits other groups or the user type (`research.md` D4).
3. **Revoke keeps the user.** Group removal is guarded by a count of other flagged employees of the same user.
4. **Per-request truth.** Nothing about access is cached; `/my` no longer relies on Odoo's counters (D7).
5. **Fail closed.** Unknown tile data is dropped or defaulted by `_hpe_clean_tiles`; unknown notice codes are ignored.
6. **Stability of names for later specs.** `_hpe_dashboard_items`, template ids, CSS classes, `menu_hpe_root`,
   the settings anchor and the constants listed in `data-model.md` §7 are frozen; spec 006 relies on them.

## Sudo inventory

| Where | What | Why it is safe |
|---|---|---|
| `_hpe_grant_portal_access` | read `user_id` fields and groups of the linked user | officer cannot read every user; result used only for checks |
| same | search `res.users` by login/partner/email, `active_test=False` | existence check; nothing returned to the caller |
| same | `res.users` create from template, `write` `group_ids` and `user_id` | officer has no user rights; values built in code, one fixed group id |
| same | `_create_work_contacts()` and write of the empty contact email, when the employee has no work contact or no email on it | officer may lack contact rights; only the employee's own work contact and the normalised email are touched |
| same | `write` flag; invitation `action_reset_password` | readonly field; signup mail needs user rights |
| `_hpe_revoke_portal_access` | read linked user's group membership, write flag, count other flagged employees, remove group | only a membership boolean, a count, and one fixed group id; officer and record access checked first |
| `write` archive hook | `with_context(hpe_auto_revoke=True).sudo()` revoke | archiving users may lack officer rights; key honoured only under `su` |
| `_compute_hpe_portal_state` | read user active and groups | returns a selection key only |
| `_hpe_max_upload_bytes` | read company integer | one integer; caller is the resolved employee |
| wizard computes | read linked user login | display to an officer of that employee's company |

No `sudo()` in controllers; none returns records to the portal user.

## Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| `_create_user_from_template` behaves differently with `partner_id` (UNVERIFIED at runtime) | grant fails for new users | test T011 on a real database; fallback: create with `Command`-free values and `copy` from `base.template_portal_user_id` then set `partner_id`; adjust before merging |
| Odoo upgrade adds a self-writable HR field | G-L1-008 hole reopens | sentinel test T006 |
| Settings saved only by administrators | managers confused | G-L1-021, quickstart text |
| Spec 001 layout template differs from assumption (position of `t-out="0"`) | nav not shown | T027 inspects the real template first; test `TestPortalNav` |
| Native `res_users_rule_portal` with a shared parent partner | employees read each other's users | G-L1-029, grant never sets `parent_id`, tested |
| Archive hook runs on every `hr.employee.write` | cost | only evaluated when `vals` contains `active` |
| Employee has two flagged records of one user in two companies | wrong group removal | revoke counts others (T017 `test_shared_user_keeps_group`) |

## Dependencies and order

Spec 001 first. Within 002: T001, T002; security foundation T003 to T007; grant T008 to T016 (T012 before T014,
T016 before the final matrix check); revoke T017 to T020; shell T021 to T029 (T022 before T024, T024 before
T027 and T029); views T030 to T032; settings T033 to T035 (T035 enables the settings menu); proof T036, T037.
Specs 003 to 006 depend on: the shell (tiles, cards, nav), the settings app anchor, `_hpe_max_upload_bytes`,
`hpe_show_wage`, the menu root and the protected-fields override.

## Complexity Tracking

No constitution violation to justify.
