# Conventions

Naming, code style, file layout, tests, commits, branches, versions and translations for every
addon of this repository. Brief §5 is the source of the naming rules; tooling follows the OCA
hooks.

## 1. Naming (brief §5)

| Thing | Rule | Examples |
|---|---|---|
| Addon | `hr_portal_eg` and `hr_portal_eg_<area>` | `hr_portal_eg_attendance`, `hr_portal_eg_request_equipment` |
| New model | namespace `hr.portal.*`, file `models/hr_portal_<rest>.py`, class `HrPortal<Rest>` | `hr.portal.request.type` in `models/hr_portal_request_type.py`, class `HrPortalRequestType` |
| Abstract mixin | `hr.portal.<name>.mixin` | `hr.portal.chatter.mixin` |
| New field or method on a native model | prefix `hpe_` / `_hpe_` | `hr.work.location.hpe_radius_m`, `hr.employee._hpe_get_portal_employee()` |
| Public action method on a native model | `action_hpe_<verb>` | `hr.employee.action_hpe_grant_portal_access()` |
| Fields and methods of new models | no prefix needed | `hr.portal.request.state`, `action_submit()` |
| Company setting | `res.company.hpe_<name>` + related `res.config.settings.hpe_<name>` | `hpe_show_wage` |
| Security group | `hr_portal_eg.group_hpe_<role>` | `group_hpe_employee`, `group_hpe_officer`, `group_hpe_manager` |
| ACL row id | `access_<model_underscored>_<group_short>` | `access_hr_portal_request_officer` |
| Record rule id | `rule_<model_underscored>_<who>` | `rule_hr_portal_request_company`, `rule_hr_portal_request_involved` |
| Backend view | `<model_with_underscores>_view_<type>` | `hr_portal_request_view_form`, `hr_portal_request_view_list`, `hr_work_location_view_form_hpe` (inherited) |
| Action | `action_hpe_<name>` | `action_hpe_request_types` |
| Menu | `menu_hpe_<name>` | `menu_hpe_root`, `menu_hpe_request_types` |
| Portal template | `portal_hpe_<page>` | `portal_hpe_dashboard`, `portal_hpe_time_off_form` |
| Route | under `/my/ess`, kebab-case | `/my/ess/time-off`, `/my/ess/attendance/check`, `/my/ess/catalog/<int:type_id>/new` |
| Controller class | `HrPortal<Area>(HrPortal)` in `controllers/portal.py` | `HrPortalAttendance` |
| Controller method | `hpe_<page>[_<action>]` | `hpe_time_off_new`, `hpe_attendance_check` |
| Interaction | class `Hpe<Name>`, registry key `<addon>.<name>`, file `static/src/interactions/<name>.js` | `HpeAttendancePunch`, `hr_portal_eg_attendance.punch` |
| CSS classes | `o_hpe_<name>` | `o_hpe_tile`, `o_hpe_card` |
| Data / demo record ids | `<model_underscored>_<meaning>` with `hpe` where it avoids collisions | `hr_work_location_hpe_cairo_hq`, `res_users_hpe_mona` |
| Test file / class | `tests/test_<area>[_<kind>].py`, class `Test<Area><Kind>` | `tests/test_check_in_security.py`, `TestCheckInSecurity` |

Python: one model per file under `models/`, business logic as model methods (no service layer),
pure helpers without ORM state under `tools/`.

## 2. Code style and quality gates

The hooks of `.pre-commit-config.yaml`:

| Hook | Checks |
|---|---|
| `oca-fix-manifest-website` (OCA/maintainer-tools) | Every manifest's `website` is `https://github.com/MAbdallaDev/odoo-hr-portal-eg` |
| `oca-checks-odoo-module`, `oca-checks-po` (OCA/odoo-pre-commit-hooks v0.1.7) | Manifest, XML, CSV, `.po` files |
| `ruff` (`--fix`), `ruff-format` (v0.13.0) | Python lint and format; `.ruff.toml`: line length 88, rules `B`, `C90`, `E501`, `I`, `UP`; import sections future, stdlib, third-party, `odoo`, `odoo.addons`, first-party, local |
| `pylint_odoo` (OCA/pylint-odoo v10.0.8, `.pylintrc`) | Odoo-specific checks (translation calls, `sudo` patterns, manifest keys) |
| `prettier` 3.6.2 + `@prettier/plugin-xml` 3.4.2 | XML, JS, SCSS, JSON, YAML formatting |
| `pre-commit-hooks` v6.0.0 | trailing whitespace, end of file, debug statements, case conflicts, merge conflicts, `check-xml`, `check-yaml`, LF line endings |

Python rules beyond the linters:

- Translations: `self.env._("Text %(name)s", name=value)` in models, `_lt()` for module-level
  constants, never f-strings or `%` inside the translated text.
- No `print`, no bare `except:`; catch specific exceptions; log with `_logger = logging.getLogger(__name__)`.
- Every `sudo()` has a `# sudo:` comment (security-model §4).
- `fields.Datetime` values are naive UTC; convert with the employee's timezone (architecture §9).
- SQL only through the ORM or `odoo.tools.SQL`; never string formatting into SQL.

XML rules: `<list>` not `<tree>`; settings with `<app>/<block>/<setting>`; QWeb uses `t-out`
(escaped), never `t-raw`; no inline `style` with `left`/`right`.

JS rules: ES modules, Interaction API only, `_t()` for strings, no `console.log` left in code.

## 3. Manifest template

```python
{
    "name": "ESS HR Portal: Attendance",
    "summary": "Geofenced check-in and check-out from the employee portal",
    "version": "19.0.1.0.0",
    "category": "Human Resources",
    "license": "LGPL-3",
    "author": "Mostafa Abdallah",
    "website": "https://github.com/MAbdallaDev/odoo-hr-portal-eg",
    "depends": ["hr_portal_eg", "hr_attendance"],
    "data": [
        "security/ir.model.access.csv",
        "security/ir_rules.xml",
        "views/hr_work_location_views.xml",
        "views/portal_templates.xml",
    ],
    "demo": ["demo/hr_portal_eg_attendance_demo.xml"],
    "assets": {
        "web.assets_frontend": [
            "hr_portal_eg_attendance/static/src/interactions/**/*",
            "hr_portal_eg_attendance/static/src/scss/**/*",
        ],
    },
    "images": ["static/description/cover.png"],
    "installable": True,
    "auto_install": False,
}
```

- `name` (brief §5): the app `hr_portal_eg_suite` is "Employee Self-Service (ESS) HR Portal"
  and the only addon with `application: True`; every other addon is "ESS HR Portal: <Feature>", for example "ESS HR Portal: Time Off".
- `data` order: security groups XML, `ir.model.access.csv`, record rules, data, views, menus,
  templates.
- `auto_install: True` only for `hr_portal_eg_request_attendance` and
  `hr_portal_eg_request_equipment` (brief §4).
- `external_dependencies` must stay empty (no extra Python or JS libraries).
- `images`: `cover.png`, drawn by `scripts/make_addon_images.py`. Only the app `hr_portal_eg_suite` has `cover.gif`, which moves; its
  `cover.png` is the first picture of it. Both, and the icon of the app, were made by hand.

## 4. File layout of an addon

```text
<addon>/
├── __init__.py                 # from . import controllers, models (and tools if any)
├── __manifest__.py
├── README.rst                  # OCA-style module readme (Apps Store)
├── controllers/__init__.py, portal.py
├── data/                       # records loaded on install/update
├── demo/                       # only with demo data
├── i18n/<addon>.pot, ar.po
├── models/__init__.py, <one model per file>.py
├── security/<addon>_security.xml (core only: groups), ir.model.access.csv, ir_rules.xml
├── static/description/icon.png, index.html, cover.png, screenshots
├── static/src/interactions/*.js, scss/*.scss
├── tests/__init__.py, common.py, test_*.py
├── tools/__init__.py, <helpers>.py
└── views/<model>_views.xml, portal_templates.xml, res_config_settings_views.xml, menus.xml
```

Repository root: the addons (`hr_portal_eg*/`), `docs/`, `specs/`, `scripts/`, `docker/`,
`.github/workflows/ci.yml`, `Makefile`, `odoo.conf.example`, `requirements-dev.txt`,
`.pre-commit-config.yaml`, `.pylintrc`, `.ruff.toml`, `prettier.config.cjs`, `.coveragerc`,
`.gitignore`, `CHANGELOG.md`, `LICENSE`, `README.md`, `AGENTS.md`, `CLAUDE.md`.

## 5. Tests

- Framework: `odoo.tests` `TransactionCase` (model logic) and `HttpCase` (routes, templates,
  security). Every class is decorated with `@tagged("post_install", "-at_install")`; security
  classes add `"hpe_security"`.
- Users are created in `setUpClass` with `new_test_user(cls.env, login=..., groups=...)`; tests
  never use admin for the behaviour under test and never rely on demo data.
  The tests must also pass on a database that has the demo data (Odoo.sh loads it): never give a test
  record a unique value of a demo record, such as the company name "Nile Heights Developments".
  Check with `make test ARGS=--with-demo`.
- Files per area: `test_<area>_model.py`, `test_<area>_controller.py`,
  `test_<area>_security.py`; shared fixtures in `tests/common.py` (the core's
  `HpeTestCommon` from spec 002, imported by other addons as
  `from odoo.addons.hr_portal_eg.tests.common import HpeTestCommon`).
- Test method names describe the behaviour: `test_check_in_outside_radius_rejected`.
- Selecting tests: `make test ADDON=<addon> TEST_TAGS=<spec>`, where the spec follows
  `[-][tag][/module][:class][.method]`, for example `/hr_portal_eg_leave:TestTimeOffSecurity` or
  `hpe_security`.
- `make test` fails on any failing test, on any `WARNING`/`ERROR`/`CRITICAL` line in the log, and
  when no test of the addon ran (`scripts/check_odoo_log.sh`).
- Coverage: `make coverage` (all addons) or `make coverage ADDON=<addon>` (that addon only), target at least 90 %
  per addon; tests, demo loaders and manifests
  are not counted (`.coveragerc`).

## 6. Commits

Conventional Commits, scope = spec number when the change belongs to a spec:

```text
feat(004): reject check-in when the position is older than 120 s

Task: T014 (specs/004-geofenced-attendance/tasks.md)
Test: TestCheckInModel.test_stale_position_rejected
```

| Type | Use |
|---|---|
| `feat` | New behaviour from a task |
| `fix` | Bug fix |
| `test` | Tests only |
| `docs` | Documentation, specs, gaps |
| `refactor` | No behaviour change |
| `chore` | Tooling, CI, dependencies, release bookkeeping |
| `i18n` | Translation files |

One task per commit where possible; never mix two specs in one commit. Commit messages are in
English. AI-assisted commits keep the co-author trailer the tool adds.

## 7. Branches and pull requests

- `main`: always installable and green. Never commit to it directly.
- Feature branches named like the spec folder: `NNN-short-name` (for example
  `004-geofenced-attendance`); a fix after release: `fix/<short-name>`.
- One pull request per spec (or per coherent group of tasks of one spec), merged with a merge
  commit after CI is green and the review checklist (implementation-guide §4) is complete.
- `19.0`: the branch the Odoo Apps Store reads, generated from `main` by `make release-apps`
  after a release (addons at the repository root), never edited by hand. Created at release 1.0.
- Tags `v1.0.0`, `v2.0.0`, `v3.0.0` (and `v1.0.1` style for fixes) on `main` at each release.

## 8. Versions

| Release | Manifest version of the addons that are new or changed in it |
|---|---|
| 1.0 | `19.0.1.0.0` |
| 2.0 | `19.0.2.0.0` |
| 3.0 | `19.0.3.0.0` |

- A release that adds a large part of the product raises the first number (2.0, 3.0). Small additions to a release
  raise the second one (1.1).
- A new addon starts at the version of its release; an existing addon that a later release changes
  gets the version of that release; an unchanged addon keeps its version.
- Fixes after a release bump the last digit (`19.0.1.0.1`).
- A change that needs data migration ships a script in
  `migrations/<new version>/pre-migrate.py` or `post-migrate.py`, with a test.
- `CHANGELOG.md` follows Keep a Changelog with sections per release (`Added`, `Changed`,
  `Fixed`, `Security`).

## 9. Translations

1. Write every user-visible string in English in code and templates (translatable).
2. Export the template and the Arabic catalog (from the repository root):

   ```bash
   make i18n ADDON=<addon>      # without ADDON: every addon
   ```

   It installs the addons without demo data in a throw-away database and runs these commands of Odoo 19:

   ```bash
   venv/bin/python odoo-src/odoo/odoo-bin i18n loadlang -c odoo.conf -d hrp_i18n -l ar
   venv/bin/python odoo-src/odoo/odoo-bin i18n export -c odoo.conf -d hrp_i18n <addon> -l pot ar
   ```

   The module names stand before `-l`, which takes every word after it. The export writes `<addon>/i18n/<addon>.pot` and
   `<addon>/i18n/ar.po`. `scripts/finish_po.py` then sets the headers `Language` and `Plural-Forms`, which Odoo leaves
   out, and takes back the Arabic that Odoo exports empty: a text that is the same in Arabic ("GPS") and every text of
   the Python code. So use `make i18n`, never the bare export, on a translated addon.
3. Translate `ar.po` with [translation-glossary.md](translation-glossary.md): Modern Standard
   Arabic on screens, one Arabic term per English term, placeholders kept as they are.
4. Load Arabic in a test database with `odoo-bin i18n loadlang -c odoo.conf -d <database> -l ar` (`-l ar_001` works too, but logs
   "Ignoring not found languages"), or with `make demo`, which loads it, and check every page in Arabic, right to left.
5. `oca-checks-po` must pass; untranslated strings at release time are a release blocker.
