# Research: Project foundation

All paths are relative to the Odoo source root `odoo-src/odoo/` (commit `64caf95d`, read in WSL).
Anything not read is marked `UNVERIFIED` and has a gap.

## Verified facts

| # | Fact | Source |
|---|---|---|
| F1 | `hr.employee` has `_inherits = {'hr.version': 'version_id'}`; fields of the current version are readable on the employee | `addons/hr/models/hr_employee.py:45` |
| F2 | `user_id` on employee; SQL constraint `_user_uniq` (one employee per user per company) | `hr_employee.py:88`, `:250` |
| F3 | `_get_tz` exists on the employee | `hr_employee.py:1580` |
| F4 | `ir.model.access`: `hr.employee` full only for `group_hr_user`; `base.group_user` reads `hr.employee.public` | `addons/hr/security/ir.model.access.csv:4,6` |
| F5 | `hr` groups: privilege `:4`, `group_hr_user` `:10`, `group_hr_manager` `:18`; employee company rule includes `user_id = user.id` | `addons/hr/security/hr_security.xml:4,10,18,28` |
| F6 | `res.groups` has `privilege_id`, `implied_ids`, `user_ids`, `comment` | `odoo/addons/base/models/res_groups.py:17,29,36,69` |
| F7 | `base.group_portal` | `odoo/addons/base/security/base_groups.xml:78`; `template_portal_user_id` `:98`; `default_user_group` `:114` |
| F8 | `res.users.group_ids` (Odoo 19 name) | `odoo/addons/base/models/res_users.py:257` |
| F9 | `has_group`, `_is_internal`, `_is_portal`, `_is_public` | `res_users.py:1072,1171,1175,1179` |
| F10 | `CustomerPortal`, `_prepare_portal_layout_values`, `_prepare_home_portal_values`, `home` | `addons/portal/controllers/portal.py:142,146,166,185` |
| F11 | `portal.portal_breadcrumbs` tests fixed `page_name` values | `addons/portal/views/portal_templates.xml:124` |
| F12 | `portal.portal_layout` `:144`, `portal_my_home` `:204`, `portal_docs_entry` `:237` | same file |
| F13 | `http.route` `:754`; CSRF checked for `type='http'` `:2568`; `Request.csrf_token` `:2010`; `redirect` `:2176`; `not_found` `:2169`; `render` `:2192`; `Response` `:1744`; `qcontext` `:1795` | `odoo/http.py` |
| F14 | `env._()` accepts lazy strings | `odoo/orm/environments.py:315` |
| F15 | `LazyGettext` `:589`, `LazyTranslate` near `:655`, `_lt` alias `:685` | `odoo/tools/translate.py` |
| F16 | `guess_mimetype` `:192`, SVG check `:117`, WEBP check `:122` | `odoo/tools/mimetypes.py` |
| F17 | `new_test_user` `:195-239` (password is login padded with `x` to 8 characters), `loaded_demo_data` `:241`, `TransactionCase` `:990`, `HttpCase` `:2230`, `url_open` `:2357`, `authenticate` `:2393`, `make_jsonrpc_request` `:2643`, `JsonRpcException` `:2224`, `tagged` `:2747` | `odoo/tests/common.py` |
| F18 | Private methods cannot be called remotely | `odoo/service/model.py:53`, `odoo/orm/utils.py:73` |
| F19 | `call_kw` endpoint | `addons/web/controllers/dataset.py:28-29` |
| F20 | `fields.Date.context_today(record, timestamp=None)` | `odoo/orm/fields_temporal.py:120` |
| F21 | `hr` demo data is loaded as `demo`; it sets `base.default_user_group` to imply `hr.group_hr_manager` | `addons/hr/__manifest__.py:51-52`, `addons/hr/data/hr_demo.xml` (top) |
| F22 | EGP and SAR currencies are `active=False` by default | `odoo/addons/base/data/res_currency_data.xml:843,1678` |
| F23 | Version fields used by the demo: `country_id :71`, `identification_id :73`, `date_version :64`, `department_id :127`, `job_id :130`, `job_title :131`, `work_location_id :142`, `resource_calendar_id :150`, `contract_date_start :156`, `wage :178`, `contract_type_id :185` | `addons/hr/models/hr_version.py` |
| F24 | `hr.employee.work_contact_id` and user sync | `hr_employee.py:125`, `:1360` |
| F25 | `--dev`, `--test-tags`, `--with-demo`, `--load-language` options; `reload` needs `inotify` or `watchdog` | `odoo/tools/config.py:428,292,238,412`; `odoo/service/server.py:32-47` |
| F26 | Resource calendar demo `resource_calendar_std_38h` (38 h, id used by the sister demo) | `addons/resource/data/resource_demo.xml:28` |

## Decisions

### D1. Group names and implications
- **Decision**: as brief §6.1. **Rationale**: the officer must pass `hr.group_hr_user` ACLs natively (F4). **Alternatives**: custom ACL rows for officers (more code, more drift).

### D2. No `ir.model.access.csv` in the core
- **Decision**: no file. The employee group needs no access: reads go through model methods under `sudo()`. **Rationale**: brief §6.2 and T1-T3 of the security model; a file would invite `base.group_portal` rows.

### D3. Employee resolution uses `sudo()` for the search only
- **Decision**: search under `sudo()` with fixed domain, return `employees.with_env(self.env)`. **Rationale**: portal users cannot read `hr.employee` (F4); returning a sudo record would leak rights. `with_env` rebinds without elevating.
- **Alternatives**: `hr.employee.public` (no `user_id` flag, cannot check `hpe_portal_enabled`).

### D4. Employee group not in the privilege selection
- **Decision**: privilege `res_groups_privilege_hpe` holds officer and manager only. **Rationale**: privilege groups render as a mutually exclusive selection in the user form; the employee group is a separate checkbox set by the grant action (spec 002). `privilege_id` field exists (F6). Verified in T010 (source, not clicked in the browser): a group without a privilege is a checkbox in the "Extra Rights" section (`web/static/src/webclient/res_user_group_ids_field/res_user_group_ids_field.js`, `this.extraCategory`), and that section is drawn only in developer mode (`odoo.debug`, same file). Officer and manager form one selection under Human Resources.

### D5. Notice codes in the query string
- **Decision**: redirects carry `?hpe_notice=<code>`; the text is looked up in `_hpe_notice_messages()`, unknown codes ignored. **Rationale**: no flash storage in Odoo portal; user text never echoed (XSS, T-class). Home override injects into `response.qcontext` (F13: `Response` `:1744`, `qcontext` `:1795`).

### D6. Own breadcrumbs
- **Decision**: `portal_hpe_layout` sets `breadcrumbs_searchbar` and renders `portal_hpe_breadcrumbs`. **Rationale**: F11.

### D7. `_hpe_today` uses the employee timezone
- **Decision**: `fields.Date.context_today(self.with_context(tz=tz))` with `tz = self.sudo()._get_tz()` (F3, F20; sudo: G-L1-111). **Rationale**: brief §9. `_get_tz()` always ends with `'UTC'` (`hr_employee.py:1580-1585`). An empty context tz would fall back to the user's tz, then UTC (`odoo/orm/environments.py:286-294`), covered by `test_today_empty_tz`.

### D8. Validation messages are lazy
- **Decision**: `LazyTranslate(__name__)` named `_lt` locally (F15) and exceptions `HpeUserError`, our subclass of `odoo.exceptions.UserError` (G-L1-115); controllers call `request.env._(...)` (F14). **Rationale**: the module has no env. G-L1-005.

### D9. MIME sniffing
- **Decision**: `guess_mimetype(content)` (F16) must be in `{application/pdf, image/jpeg, image/png, image/webp}`; the filename and the browser MIME are ignored; SVG is rejected because it sniffs as `image/svg+xml`. The kept name ends with an extension of the detected type, because HR opens a downloaded file by its extension (added 2026-12-24, F-07 of `specs/005-time-off/review.md`).

### D10. Demo users use explicit groups
- **Decision**: `group_ids` explicit; internal demo users get `Command.set([base.group_user, ...])`; portal users `Command.set([base.group_portal])` is not allowed in an internal/portal exclusive scheme without care, so portal users are created through `res.users` with `group_ids = [Command.set([ref('base.group_portal'), ref('hr_portal_eg.group_hpe_employee')])]` and the post-install test checks `_is_portal()`. VERIFIED in T023 (2026-12-17): a data file creates portal users with `Command.set([base.group_portal, hr_portal_eg.group_hpe_employee])`. An explicit `group_ids` replaces the default (`res.users._default_groups`, `odoo-src/odoo/odoo/addons/base/models/res_users.py:203`, and `base.default_user_group` which `hr` makes imply `hr.group_hr_manager`, `odoo-src/odoo/addons/hr/data/hr_demo.xml:10`); `_check_disjoint_groups` (`res_users.py:541`) accepts portal plus `group_hpe_employee` because that group implies nothing; `hr` creates no employee for a user created without `create_employee` (`addons/hr/models/res_users.py:162-177`). `TestDemoData.test_personas_groups` passes on `hrp_demo` (G-L1-006). **Rationale**: F21.

### D11. Demo companies activate currencies
- **Decision**: the companies file sets `active` on `base.EGP` and `base.SAR` first (F22). **Alternatives**: USD companies (wrong for the personas).

### D12. Tooling from the sister project
- **Decision**: copy and adapt (plan table). Venv `venv` (G-L1-001); no auto-reload (F25, G-L1-003).

### D13. Log checker
- **Decision**: the script takes the addon names as arguments and fails on lines containing ` WARNING `, ` ERROR `, ` CRITICAL ` and when an addon ran no test. **Rationale**: it is the quality gate of every spec. Odoo logs `0 failed, 0 error(s) of 0 tests` as a WARNING when no test matches (message: `odoo/odoo/tests/result.py:198`, seen 2026-12-16); that one line is allowed only with `--no-tests`.

## UNVERIFIED summary

CI run (G-L1-004).
