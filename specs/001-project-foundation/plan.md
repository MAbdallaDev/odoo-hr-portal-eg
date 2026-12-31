# Implementation Plan: Project foundation

**Branch**: `001-project-foundation` | **Date**: 2026-12-09 | **Spec**: [spec.md](spec.md)

## Summary

Create the repository tooling, three installable addons, the core groups, the extension points of
brief §12 and the test/demo base. Tooling is adapted from an earlier Odoo project of the author. Only
the core addon has code; `hr_portal_eg_attendance` and `hr_portal_eg_leave` are skeletons.

## Technical Context

**Language/Version**: Python 3.12, Odoo 19.0 Community (commit `64caf95d`), QWeb, SCSS
**Primary Dependencies**: `hr`, `portal`, `auth_signup` (core addon depends: `hr`, `portal`; `auth_signup` is a dependency of `portal`)
**Storage**: PostgreSQL 16; role `odoo19_hr_portal`; databases `hrp_dev`, `hrp_test`, `hrp_demo`
**Testing**: Odoo `TransactionCase` / `HttpCase`, tags `post_install`, `-at_install`, `hpe_security`; coverage >= 90 %
**Target Platform**: Linux (WSL2 Ubuntu 24.04), HTTP port 8020; phones as browsers
**Project Type**: Odoo addon repository (three addons at the root, branch `19.0` for the Apps Store)
**Performance Goals**: `_hpe_get_portal_employee()` costs at most 3 queries (one sudo search, one group check, prefetch)
**Constraints**: no Enterprise module, no new Python dependency, no ACL on `base.group_portal`
**Scale/Scope**: about 12 Python files, 6 XML files, 1 SCSS file, 15 tooling files

## Constitution Check

| Rule | Status |
|---|---|
| Employee from the session, never from a request value | design: the method takes no argument |
| No ACL for `base.group_portal` or `group_hpe_employee` | no `ir.model.access.csv` in the core of 1.0; test T012 |
| `sudo()` only in model methods with `# sudo:` | inventory below |
| Fixed translated messages | `contracts/methods.md` §3 |
| Mobile-first, logical Bootstrap classes only | templates use `ms-`/`me-`/`text-start`/`text-end` |
| Tests before implementation | tasks.md order |

## Project Structure

### Documentation

```text
specs/001-project-foundation/
  spec.md plan.md research.md data-model.md quickstart.md tasks.md
  checklists/requirements.md
  contracts/routes.md contracts/methods.md
```

### Source Code (repository root)

```text
Makefile  odoo.conf.example  requirements-dev.txt  .coveragerc  .ruff.toml  .pylintrc
prettier.config.cjs  .pre-commit-config.yaml  .gitignore  .gitattributes  CHANGELOG.md  LICENSE
scripts/check_odoo_log.sh  scripts/release_apps.sh
docker/Dockerfile.ci  docker/docker-compose.ci.yml  .github/workflows/ci.yml
hr_portal_eg/
  __init__.py  __manifest__.py  README.rst
  security/hr_portal_eg_security.xml
  models/__init__.py  models/hr_employee.py
  controllers/__init__.py  controllers/portal.py
  tools/__init__.py  tools/validation.py
  views/portal_templates.xml
  static/src/scss/hpe_portal.scss  static/description/icon.png (placeholder from the sister project)
  data/hpe_demo_companies.xml  data/hpe_demo_users.xml  data/hpe_demo_employees.xml
  tests/__init__.py  tests/common.py  tests/test_groups.py  tests/test_portal_employee.py
  tests/test_validation.py  tests/test_portal_controller.py  tests/test_demo_data.py
hr_portal_eg_attendance/  (__init__, __manifest__, README.rst, controllers/ models/ tools/ tests/ empty packages)
hr_portal_eg_leave/       (__init__, __manifest__, README.rst, controllers/ models/ tests/ empty packages)
```

**Structure Decision**: one addon per release 1.0 feature family; the core owns plumbing, groups and the test base.

### Manifests

`hr_portal_eg`: name "Employee Self-Service (ESS) HR Portal – Egypt", version `19.0.1.0.0`, category `Human Resources`,
author "Mostafa Abdallah", license `LGPL-3`, depends `["hr", "portal"]`, data `security/hr_portal_eg_security.xml`,
`views/portal_templates.xml`; demo the three `data/hpe_demo_*.xml` in this order (companies, users, employees);
assets `web.assets_frontend`: `hr_portal_eg/static/src/scss/hpe_portal.scss`; `application` false; `installable` true.

`hr_portal_eg_attendance`: depends `["hr_portal_eg", "hr_attendance"]`; `hr_portal_eg_leave`: depends `["hr_portal_eg", "hr_holidays"]`; both empty `data`.

## Design

### Groups (`security/hr_portal_eg_security.xml`)

`res.groups.privilege` `res_groups_privilege_hpe` (name "Employee Self-Service", category `base.module_category_human_resources`);
`group_hpe_employee` (name "Portal Employee", no implied), `group_hpe_officer` ("Portal Officer", implied `base.group_user`, `hr.group_hr_user`),
`group_hpe_manager` ("Portal Manager", implied `group_hpe_officer`, `hr.group_hr_manager`). The employee group is meant for portal users, so it is
not placed in the privilege selection (`privilege_id` empty) to avoid a UI exclusive choice (research D4).

### Employee resolution (`models/hr_employee.py`)

```python
def _hpe_get_portal_employee(self):
    user = self.env.user
    if user._is_public() or not user.has_group("hr_portal_eg.group_hpe_employee"):
        return self.browse()
    employees = self.sudo().with_context(active_test=True).search(  # sudo: portal users have no read access on hr.employee
        [("user_id", "=", user.id), ("company_id", "=", self.env.company.id), ("hpe_portal_enabled", "=", True)],
        limit=2,
    )
    if len(employees) != 1:
        return self.browse()
    return employees.with_env(self.env)
```

Two employees for one user in one company is prevented by `_user_uniq` per company (`hr_employee.py:250`), so `limit=2` is a guard only.

### Sudo inventory

| Location | Why | Guard |
|---|---|---|
| `hr.employee._hpe_get_portal_employee` | portal user cannot read `hr.employee` | domain fixed to `env.user`, `env.company`; result re-bound to the caller's env |
| `hr.employee._hpe_today` | portal user cannot read the working calendar (G-L1-111) | only the timezone name is used |
| `hr.employee._hpe_portal_header_values` | portal user cannot read `hr.employee` | four fields, returned as plain strings |

No other `sudo()` in this spec (tests excepted).
The last two methods are only called on the employee returned by the first one.

### Controller (`controllers/portal.py`) - see `contracts/methods.md` §2

`HrPortal(CustomerPortal)`; no route besides `/my/ess` (minimal) and the `home()` override. Own
breadcrumbs because `portal.portal_breadcrumbs` hard-codes `page_name` checks (`portal/views/portal_templates.xml:124`).

### Templates (`views/portal_templates.xml`)

`portal_hpe_layout`, `portal_hpe_breadcrumbs`, `portal_hpe_notice`, `portal_hpe_empty_state`, `portal_hpe_dashboard` (welcome + empty state, spec 002 completes; the layout itself does not repeat the employee's name), inherit of `portal.portal_my_home` that renders the notice.

### Tooling adaptation table

| File | Change from sister project |
|---|---|
| `Makefile` | variables `ADDONS = hr_portal_eg hr_portal_eg_attendance hr_portal_eg_leave`, port 8020, DB names, `venv` |
| `odoo.conf.example` | `addons_path`, `db_user = odoo19_hr_portal`, `http_port = 8020`; no `db_password` line (`False` logs a warning in Odoo 19 and fails the log check) |
| `.pre-commit-config.yaml` | same hooks; excludes `odoo-src/` |
| `scripts/check_odoo_log.sh` | same logic; the addon name is hard-coded in the sister script, so take the tested addons from `ADDON` / `ADDONS` |
| `docker/docker-compose.ci.yml` | stack name, image name, database and addon list; same pinned images |
| `scripts/check_us_tests.sh` | not copied (it reads the sister project's business document); remove its hook too |
| `scripts/release_apps.sh` | module list of three addons |
| `.github/workflows/ci.yml` | job `test` with Postgres 16 service, installs the three addons, runs `check_odoo_log.sh` |

## Complexity Tracking

| Deviation | Why | Simpler alternative rejected because |
|---|---|---|
| Extension points in 001 though brief says 002 | 001 must be testable | G-L1-002 |
| Test base in the core `tests/` | shared by three addons via import | duplicating fixtures drifts |

## Open gaps

G-L1-001 .. G-L1-009 (`docs/gaps/L1.md`).
