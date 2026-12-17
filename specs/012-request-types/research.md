# Research: Request types (catalog configuration)

Source checked: Odoo 19.0 Community, `odoo-src/odoo` at commit `64caf95d` (2026-12-02), path
convention of `docs/odoo19-reference.md` (apps relative to `odoo-src/odoo/addons/`, framework paths
start with `odoo/odoo/`). Facts already in `docs/odoo19-reference.md` are cited as "ref §n".

## Decisions

### D1. Fixed field set stored as columns on the type

- **Decision**: eight `<field>_mode` selections (`hidden` / `optional` / `required`) and eight
  `<field>_label` translatable Char fields on `hr.portal.request.type`.
- **Rationale**: brief §9 fixes the field set and forbids a form builder; columns are trivially
  validated server-side and translated with Odoo's field translation.
- **Alternatives considered**: a `hr.portal.request.type.field` line model (more flexible ordering,
  but invites a form builder and needs more security rules); JSON configuration (not translatable,
  not editable in standard views).

### D2. Eligibility with two many2many fields and `child_of`

- **Decision**: `eligible_department_ids` and `eligible_job_ids`; empty = all; both = AND;
  departments matched with `child_of` on the employee's department.
- **Rationale**: `hr.department` is a parent store (`_parent_store = True`, `parent_path`), so
  `child_of` is cheap; the brief lists departments and job positions as the eligibility criteria.
- **Alternatives considered**: a selection "all / departments / jobs" (cannot combine), employee
  tags (`hr.employee.category`, not requested by the brief), a domain field (too technical for HR).

### D3. Company required on types, categories shared

- **Decision**: `company_id` required on types (default current company) and on steps (related);
  categories have no company.
- **Rationale**: approver users and groups are company specific; multi-company rule
  `[('company_id', 'in', company_ids)]` keeps officers inside their companies.
- **Alternatives considered**: optional company (shared types) – rejected because a specific
  approver would not have access to every company.

### D4. Behaviour selection extended by bridges

- **Decision**: `behaviour = fields.Selection([('generic', 'Generic')], default='generic',
  required=True)`; bridges use `selection_add=[...]`, `ondelete={'<key>': 'set default'}`.
- **Rationale**: Odoo supports `selection_add` with an `ondelete` policy per added value; a required
  selection must define a policy other than `set null` (verified below), and `set default` keeps
  records valid after uninstalling a bridge.
- **Alternatives considered**: boolean flags per behaviour (does not scale, breaks the "missing
  addon must not break" rule); separate models per behaviour (duplicates the engine).

### D5. Portal reads configuration through plain-value methods

- **Decision**: `hr.portal.request.type._hpe_portal_catalog(employee)` (sudo search, returns list
  of dicts) and `_hpe_portal_form_fields()` (dicts); no ACL for employees.
- **Rationale**: brief §6.3 and §6.7, constitution S-03/S-07; a portal user with read ACL could
  otherwise enumerate types of all companies through `/web/dataset/call_kw` (ref §2, call_kw).
- **Alternatives considered**: read ACL for `group_hpe_employee` with a record rule on eligibility
  (eligibility by department `child_of` in a record rule is possible but the brief prefers no ACL).

### D6. Image served by a dedicated route in 013

- **Decision**: store the image with `image.mixin`; spec 013 serves `image_128` through
  `/my/ess/catalog/<int:type_id>/image` with `ir.binary._get_image_stream_from()` after the
  eligibility check.
- **Rationale**: employees have no ACL, so `/web/image` would return a placeholder or require
  granting access; the own route keeps S-03 and S-10.
- **Alternatives considered**: base64 data URI in the page (mimetype unknown, larger HTML), public
  attachment (would expose images to anyone).

### D7. Demo data references personas by login

- **Decision**: `<field name="fulfilment_user_ids" search="[('login', '=', 'omar')]"/>` style
  references.
- **Rationale**: logins are fixed by brief §13; XML ids of spec 001 demo users are not part of the
  §12 contract. The XML loader supports `search` for many2one (first match) and many2many (all
  matches).
- **Alternatives considered**: `ref('hr_portal_eg.user_demo_omar')` (couples to an unknown id).

### D8. Approver kinds

- **Decision**: `direct_manager` (`employee.parent_id.user_id`), `department_manager`
  (`employee.department_id.manager_id.user_id`), `hr_officers` (`group_hpe_officer` users),
  `user`, `group`. Resolution is spec 014.
- **Rationale**: brief §9 list; native fields exist (below).

## Verified Odoo 19 facts

| Fact | Source |
|---|---|
| `image.mixin` model; `image_1920` (Image, max 1920), `image_128` (related, stored, max 128) | `odoo/odoo/addons/base/models/image_mixin.py:8`, `13`, `19` |
| `models.Constraint(definition, message)` | ref §1 (`odoo/odoo/orm/table_objects.py:79`) |
| `_check_company_auto` class attribute and `check_company=True` on fields | ref §1 (`odoo/odoo/orm/models.py:451`, `4015`) |
| `fields.Selection(selection_add=..., ondelete={value: policy})`; required selection fields must not use `set null` for added values | `odoo/odoo/orm/fields_selection.py:39`, `67`, `130-145` |
| `fields.Html` sanitizes by default (`sanitize = True`) | `odoo/odoo/orm/fields_textual.py:578` |
| Domain operators `child_of` / `parent_of` supported | `odoo/odoo/orm/domains.py:1065`, `1733` |
| Domain operator `any` / `not any` (used later in record rules) | `odoo/odoo/orm/domains.py:82`, `255` |
| `hr.department` `_parent_store = True`, `parent_path` (indexed), `parent_id`, `manager_id` (`hr.employee`), `company_id`, `active` | `hr/models/hr_department.py:17`, `35`, `23`, `25`, `22`, `21` |
| `hr.job` `_name`, `name` (translate), `company_id`, `active`, `department_id` | `hr/models/hr_job.py:9`, `15`, `39`, `14`, `38` |
| `hr.employee` reads `department_id`, `job_id` from `hr.version` through `_inherits` | `hr/models/hr_employee.py:45`; `hr/models/hr_version.py:127`, `130` |
| `hr.employee.parent_id` (Manager), `user_id`, `company_id`, `active` | ref §4 (`hr/models/hr_employee.py:195`, `88`, `119`, `118`) |
| `res.groups.user_ids` (explicit users), `all_user_ids` (users including implied groups; computed with search method) | `odoo/odoo/addons/base/models/res_groups.py:17`, `18-19`, `229`, `247` |
| `res.groups.privilege_id` (groups created in XML may set it; not required) | `odoo/odoo/addons/base/models/res_groups.py:36` |
| `res.users.share` (stored compute), `company_ids`, `_is_internal()` | `odoo/odoo/addons/base/models/res_users.py:234`, `247`, `1171` |
| `res.currency.name`, `active` | `odoo/odoo/addons/base/models/res_currency.py:27`, `41` |
| XML ids `base.main_company`, `base.EGP`, `base.USD`, `base.SAR` | `odoo/odoo/addons/base/data/res_company_data.xml:4`; `odoo/odoo/addons/base/data/res_currency_data.xml:843`, `5`, `1678` |
| XML loader: `Command` available in `eval` | `odoo/odoo/tools/convert.py:45` |
| XML loader: `<field search="[...]">` sets many2many to all matches and many2one to the first match | `odoo/odoo/tools/convert.py:406-418` |
| Kanban views use `<t t-name="card">` in 19 | `hr/views/hr_department_views.xml:114` |
| Menu `web_icon="module,static/description/icon.png"` syntax | `hr_attendance/views/hr_attendance_view.xml:468` |
| `<list>` not `<tree>` | ref §10 |
| Group `hr.group_hr_user` / `hr.group_hr_manager` (implied by our officer/manager groups per brief §6.1) | ref §4 (`hr/security/hr_security.xml:10-25`) |
| RPC entry `/web/dataset/call_kw/<path>` (`auth='user'`) | ref §2 (`web/controllers/dataset.py:28-29`) |
| Methods starting with `_` are not callable over RPC; `@api.private` also blocks | `odoo/odoo/service/model.py:45-68`; `odoo/odoo/orm/decorators.py:328` |
| Test helper `new_test_user(env, login, groups, **kwargs)`; `HttpCase.make_jsonrpc_request` raises `JsonRpcException(code, message)` whose message is the error class name (for example `odoo.exceptions.AccessError`) | `odoo/odoo/tests/common.py:195`, `2643-2663`, `2224-2227` |
| Test tags `[-][tag][/module][:class][.method]` | ref §1 (`odoo/odoo/tests/tag_selector.py:11-20`) |
| `ir.ui.menu._visible_menu_ids(debug=False)` (menu visibility per user, used in tests) | `odoo/odoo/addons/base/models/ir_ui_menu.py:75` |
| `model.get_views(views, options=None)` (loads and validates views, used in tests) | `odoo/odoo/addons/base/models/ir_ui_view.py:2926` |
| `odoo.tools.mute_logger` (silence `odoo.sql_db` when testing SQL constraints) | `odoo/odoo/tools/misc.py:746` |
| `fields.Selection._description_selection(env)` (translated labels) | `odoo/odoo/orm/fields_selection.py:199` |

## Facts not verifiable here (contracts of other specs)

| Item | Owner | Handling |
|---|---|---|
| Groups `hr_portal_eg.group_hpe_officer`, `group_hpe_manager`, `group_hpe_employee` | 002 | Names fixed by brief §5/§6; used as is |
| Field `hr.employee.hpe_portal_enabled` | 002 | Name fixed by brief §6.4 |
| Demo logins `mona`, `karim`, `hala`, `omar` | 001/006 | Fixed by brief §13 |
| Core icon `hr_portal_eg/static/description/icon.png` (used as menu icon until 017 adds an own icon) | 001 | Each addon of 001 has an icon (OCA module check requires it) |
