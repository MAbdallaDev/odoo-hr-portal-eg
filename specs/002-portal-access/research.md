# Research: Portal access, security model and portal shell

Odoo source: commit `64caf95d`, paths below are relative to `odoo-src/odoo/` of the WSL working copy
(`~/odoo_projects/odoo-real-estate-eg/odoo-src/odoo`). Every fact the spec relies on was read there.
Spec 001 names are taken from `specs/001-project-foundation/` and are not re-verified here.

## 1. Decisions

### D1. Close G-L1-008 with a `res.users.write` override that refuses protected fields for portal users

- **Problem**: `hr` adds `HR_WRITABLE_FIELDS` to `SELF_WRITEABLE_FIELDS` (`addons/hr/models/res_users.py:122-124`).
  `res.users.write` lets a user write own fields when all keys are self-writable, then escalates to `sudo()`
  (`odoo/addons/base/models/res_users.py:611-621`). Portal users have a read row on `res.users` (base CSV line 84)
  and `/web/dataset/call_kw` is available to them, so a portal employee can write `work_location_id`, `work_email`,
  `pin`, `barcode`, private data by RPC. `work_location_id` is the key of the geofence of spec 004.
- **Decision**: option A of G-L1-008: override `write` in `addons/hr_portal_eg/models/res_users.py`, before `super()`,
  for portal users only, refusing the 35 fields of `data-model.md` §5.5 with `AccessError`.
- **Why**: it runs before the native escalation, covers RPC and ORM, is 12 lines, and does not touch internal
  users or sudo code (the `hr` flows, `auth_signup`, the employee sync all run as superuser).
- **Rejected**: (B) removing names from `SELF_WRITEABLE_FIELDS` in `__init__`/property: the property is evaluated
  per call but is shared by internal users' preferences, which must keep working, and other addons extend it
  (calendar, mail, im_livechat); (C) a record rule on `res.users`: rules cannot restrict by field; (D) removing the
  portal read row on `res.users`: breaks native portal behaviour (`/my/account`, chatter author names).
- **Why 35 and not 21**: 21 base HR fields, plus 5 synced fields, plus the 7 `hr_homeworking` weekday fields (G-L1-090), plus `category_ids` and `employee_bank_account_ids` (in `HR_WRITABLE_FIELDS` of Odoo builds before upstream commit `25a51651`, 2026-11-27; the CI image `19.0-20261112` has them). The 5 synced: `res.users.write` copies `name`, `email`, `image_1920`, `tz` to the employee under `sudo`
  (`addons/hr/models/res_users.py:180-183`, `:229-244`) and `phone` goes to the work contact (the employee's
  `work_phone`/`work_email` are computed from it, `addons/hr/models/hr_employee.py:831-850`). `email`, `name`,
  `image_1920`, `tz` are in the native self-writable list (`odoo/addons/base/models/res_users.py:189-193`), so they
  are a second path to change employee data. Safe fields (`lang`, `signature`, `action_id`, `company_id`) are not
  in the list.
- **Consequence (G-L1-023, G-L1-024)**: portal users cannot rename themselves from the `/web` preferences, which
  they cannot open anyway (`hr/views/res_users.xml:78,228` hide the form for share users). The native `/my/account`
  page writes the partner, not the user (`addons/portal/controllers/portal.py:560`); that path is a separate gap.

### D2. No access row and no record rule for `base.group_portal` or `group_hpe_employee`

Security-model §1.1 and specs 004 to 006 assume it. The portal reads HR data only through controller methods that
pin the employee from the session (`_hpe_get_portal_employee`) and use narrow `sudo()` inside models. Spec 002
adds one access row (grant dialog) for officers, and two rules for that transient model. The "rule catalogue"
(`data-model.md` §5.4) fixes the exact domains for a future exception.

### D3. Linking and granting live on the employee, the dialog is a thin transient model

- The core logic is `hr.employee._hpe_grant_portal_access(login, send_invitation)`: one place checks
  officer rights, validates, creates the user, links, adds the group, sets the flag and logs the note.
  Both the dialog button and a direct RPC call to the public `action_hpe_grant_portal_access` reach the same checks.
- The dialog exists only to show the login before creating a user (an HR officer must see which email becomes
  the login) and to carry the invitation option. It is transient so nothing stays.
- Odoo has its own `portal.wizard` for partners (`addons/portal/wizard/portal_wizard.py:139-187`); it is for
  customers, archives users on revoke and does not know employees, so it is not reused. Its method
  `_create_user` (`:207-217`) is the pattern: `_create_user_from_template` with `no_reset_password`.
- The native `hr.employee.action_create_user` (`addons/hr/models/hr_employee.py:993`, `action_create_users`
  `:1026-1091`) creates **internal** users. It stays as is, for internal staff; spec 002 never calls it.

### D4. Grant adds exactly one group and never changes the user type

`res.users` forbids more than one of internal/portal/public (`_check_disjoint_groups`,
`odoo/addons/base/models/res_users.py:541-554`). The grant uses `Command.link(group_hpe_employee)` on
`group_ids`. Group `group_hpe_employee` implies nothing, so adding it to an internal user does not widen his rights.
A new user comes from `base.template_portal_user_id` (`odoo/addons/base/data/base_groups.xml` lines 98-104 of
`base_groups.xml`) through `_create_user_from_template` (`addons/auth_signup/models/res_users.py:111-129`), which
copies the template's groups (portal only) and requires `login` and a partner or a name.

### D5. Revoke removes the flag and the group, never archives the user

An archived user cannot receive the reset email and loses every other portal document; the user may be internal.
Session tokens depend on `id`, `login`, `password`, `active` (`res_users.py:835-836`), so archiving would kill the
session but group changes do not (gap G-L1-022). Revocation is immediate anyway, because
`_hpe_get_portal_employee()` (spec 001) reads the flag and the group on every request and `group_ids` writes clear
the access caches (`res_users.py:640-642`).

### D6. Invitation by the native signup mail

`user.with_context(create_user=True).action_reset_password()` renders `auth_signup.portal_set_password_email` for
portal users (`addons/auth_signup/models/res_users.py:156-230`, template `auth_signup/data/mail_template_data.xml:250`).
It raises `UserError` when the user has no email or is archived; the grant catches it, tells the officer, and keeps
the grant. During tests no mail is sent (`odoo/addons/base/models/ir_mail_server.py:375`); tests mock
`_action_reset_password` and assert the call.

### D7. `/my` card without Odoo's counters

The native card uses `placeholder_count` filled by `/my/counters` and the session cache `portal_counters`
(`addons/portal/controllers/portal.py:166-182`, `portal/static/src/interactions/portal_home_counters.js`). The JS
reads `data-placeholder_count` for every returned key, and the cached counters would keep a revoked user's card.
Spec 002 overrides `_prepare_home_portal_values(counters)`; when `counters` is empty (the page render), it adds a
boolean `hpe_has_access` and the template shows a card without any counter. This deviates from the illustration
in `docs/architecture.md` (a `portal_docs_entry` with `placeholder_count`), and is the safer variant.

### D8. Dashboard contract for spec 006

`_hpe_dashboard_items(employee)` returns `(cards, tiles)`; `_hpe_service_tiles()` and `_hpe_dashboard_cards()` stay
the extension points on `hr.employee` (spec 001). 002 filters and sorts; 006 adds isolation. 002 does not define
`HPE_CARD_TONES` (006 does). The layout classes are those of spec 006's tests (`o_hpe_cards`, `o_hpe_card`,
`o_hpe_tiles`).

### D9. Settings app on `res.config.settings`

Same pattern as `hr_attendance` (`addons/hr_attendance/views/res_config_settings_views.xml:3-34`): an `<app>` with
`name`, `<block>` and `<setting company_dependent="1">`, related fields on `company_id`. Native saving requires
`env.is_admin()` (`odoo/addons/base/models/res_config.py:367-368`) and access row only for `base.group_system`
(base CSV line 131): so the app is visible to `group_hpe_manager`, but saving needs an Odoo administrator
(gap G-L1-021). 002 does not weaken this (`security-model` forbids weakening security controls it does not own).

### D10. The administrator is a member of `group_hpe_manager`

Without it the administrator would not see the app or menus. Same `user_ids` pattern as `hr.group_hr_manager`
(`addons/hr/security/hr_security.xml:24`).

### D11. Tests of RPC refusal

`HttpCase.make_jsonrpc_request` raises `JsonRpcException` whose message is the exception class name
(`odoo/tests/common.py:2224-2227`, `:2643-2663`). Tests post to `/web/dataset/call_kw/res.users/write` after
`self.authenticate(login, password)` (`:2393`), through the helper `assertCallKwDenied` of spec 001.

## 2. Verified facts

All paths relative to `odoo-src/odoo/`.

| # | Fact | Source |
|---|---|---|
| F1 | `SELF_READABLE_FIELDS` defined; `SELF_WRITEABLE_FIELDS` = `signature, action_id, company_id, email, name, image_1920, lang, tz, phone` | `odoo/addons/base/models/res_users.py:176`, `:189-193` |
| F2 | `_self_accessible_fields` merges both lists | `odoo/addons/base/models/res_users.py:195-201` |
| F3 | `res.users.write`: when `self == env.user` and all keys are self-writable, it continues as `self.sudo()` | `odoo/addons/base/models/res_users.py:602`, `:611-621` |
| F4 | Writing `group_ids` clears access caches | `odoo/addons/base/models/res_users.py:640-642` |
| F5 | `res.users.create` | `odoo/addons/base/models/res_users.py:585` |
| F6 | User type groups are mutually exclusive (`_check_disjoint_groups`), type groups come from `res.groups._get_user_type_groups` | `odoo/addons/base/models/res_users.py:541-554`; `odoo/addons/base/models/res_groups.py:285-292` |
| F7 | Fields `group_ids` and `all_group_ids` (the latter computed, sudo) | `odoo/addons/base/models/res_users.py:257-259` |
| F8 | `has_group` (non-self, non-internal callers get `AccessError`), `_has_group`, `_get_group_ids` | `odoo/addons/base/models/res_users.py:1072-1089`, `:1091`, `:1104` |
| F9 | `_is_internal`, `_is_portal`, `_is_public`, `_is_system` use sudo internally; `_is_admin` = superuser or `base.group_erp_manager` | `odoo/addons/base/models/res_users.py:1171-1185`, `:1187-1189` |
| F10 | Session token fields are `id, login, password, active` | `odoo/addons/base/models/res_users.py:835-836` |
| F11 | `login` required, unique key `_login_key` | `odoo/addons/base/models/res_users.py:216`, `:274` |
| F12 | `HR_READABLE_FIELDS` and `HR_WRITABLE_FIELDS` (21 names) | `addons/hr/models/res_users.py:15-25`, `:27-49` |
| F13 | `hr` adds `HR_WRITABLE_FIELDS` to `SELF_WRITEABLE_FIELDS` | `addons/hr/models/res_users.py:122-124` |
| F14 | `_get_employee_fields_to_sync` = `name, email, image_1920, tz`; `write` syncs them to employees under sudo (email to `work_email`) | `addons/hr/models/res_users.py:180-183`, `:193-245`, `:229-244` |
| F15 | `employee_ids` on user, related `work_location_id` with `related_sudo=True`, `create_employee_id` | `addons/hr/models/res_users.py:61`, `:71`, `:99` |
| F16 | `hr.employee` inherits mail thread/activity/resource/avatar mixins; `_mail_post_access = 'read'`; `_inherits` `hr.version` | `addons/hr/models/hr_employee.py:42-45` |
| F17 | `user_id` related `resource_id.user_id`, stored, `readonly=False` | `addons/hr/models/hr_employee.py:88-96` |
| F18 | `work_email` is a stored compute from `work_contact_id`; `work_phone`; `work_contact_id` | `addons/hr/models/hr_employee.py:122-125`, `:831-837`, `:839-850` |
| F19 | `barcode` and `pin` restricted to `hr.group_hr_user` | `addons/hr/models/hr_employee.py:210-211` |
| F20 | `_user_uniq = models.Constraint('unique (user_id, company_id)')` | `addons/hr/models/hr_employee.py:250-253` |
| F21 | `_create_work_contacts`, `_sync_user` (sets `work_contact_id` from the user partner), `action_create_user(s)`, `create`, `write`, `action_archive` | `addons/hr/models/hr_employee.py:808-819`, `:1360-1369`, `:993`, `:1026-1091`, `:1400-1445`, `:1447`, `:1528` |
| F22 | `soft_reload` is returned natively after a user action | `addons/hr/models/hr_employee.py:1087-1091` |
| F23 | HR groups: privilege, `group_hr_user`, `group_hr_manager` with `user_ids` of `base.user_root` and `base.user_admin` | `addons/hr/security/hr_security.xml:4`, `:10-16`, `:18-25`, `:24` |
| F24 | `hr_employee_comp_rule` domain includes `('user_id','=',user.id)` | `addons/hr/security/hr_security.xml:28-37` |
| F25 | HR ACL: `hr.employee` row, `hr.employee.public`, transient HR wizards have rows, work location, version | `addons/hr/security/ir.model.access.csv:4`, `:6`, `:12-15`, `:16-17`, `:20-21` |
| F26 | Base ACL: attachments portal none, `res.partner` portal read, `res.company` portal, `res.users` portal read, `res.users` erp manager, `res.config.settings` only `base.group_system` | `odoo/addons/base/security/ir.model.access.csv:4`, `:74`, `:44`, `:84`, `:86`, `:131` |
| F27 | Base ACL: `ir.model.access`, `ir.rule`, `res.groups` only for erp manager (groups readable by `group_user`) | `odoo/addons/base/security/ir.model.access.csv:14`, `:28`, `:67-68` |
| F28 | Base rules: portal company rule `[('id','in',company_ids)]`; `res_users_rule`; portal users rule on `commercial_partner_id`; own-record rule on a transient model (`change_password_own_rule`) | `odoo/addons/base/security/base_security.xml:105-111`, `:141-146`, `:148-153`, `:155-158` |
| F29 | Partner rule for portal/public: `id child_of user.commercial_partner_id.id`, read only | `odoo/addons/base/security/base_security.xml:22-28` |
| F30 | Groups `group_portal`, `template_portal_user_id`, `default_user_group` | `odoo/addons/base/data/base_groups.xml:78`, `:98-104`, `:114` |
| F31 | `res.config.settings.set_values`, `execute`, admin check `is_admin()` raising "Only administrators can change the settings" | `odoo/addons/base/models/res_config.py:298`, `:351`, `:367-368` |
| F32 | `Environment.is_admin` and sudoed `env.user` | `odoo/orm/environments.py:182-185`, `:207-213` |
| F33 | `res.config.settings.company_id` defined in `base_setup`; `hr` depends on `base_setup` | `addons/base_setup/models/res_config_settings.py:11-12`; `addons/hr/__manifest__.py:14` |
| F34 | Settings app precedent: `<app ... name groups>`, `<block title name>`, `<setting company_dependent="1">` | `addons/hr_attendance/views/res_config_settings_views.xml:3-34` |
| F35 | Settings action with `module` context and menuitem | `addons/hr_attendance/views/res_config_settings_views.xml:84-91` |
| F36 | Related-field pattern for company options | `addons/hr_attendance/models/res_config_settings.py:16` |
| F37 | HR settings app inherit, base view | `addons/hr/views/res_config_settings_views.xml:3-10`; `odoo/addons/base/views/res_config_settings_views.xml:4` |
| F38 | `auth_signup`: `state` (new/active), `signup`, `_signup_create_user`, `_create_user_from_template`, `action_reset_password`, `_action_reset_password`, `create` auto-invite unless `no_reset_password`, `write` archive cancels signup, `copy` | `addons/auth_signup/models/res_users.py:22-35`, `:38`, `:92`, `:111-129`, `:144-154`, `:156-230`, `:269-280`, `:282-285`, `:294-298` |
| F39 | Mail templates `portal_set_password_email`, `set_password_email` | `addons/auth_signup/data/mail_template_data.xml:250`, `:5` |
| F40 | Native portal wizard grant/revoke, `_create_user`, `_send_email` | `addons/portal/wizard/portal_wizard.py:139-165`, `:167-187`, `:207-217`, `:219-233` |
| F41 | No mail sent while testing | `odoo/addons/base/models/ir_mail_server.py:375` |
| F42 | `CustomerPortal`, `_prepare_portal_layout_values`, `_prepare_home_portal_values(counters)`, `/my/counters`, `home`, `account` | `addons/portal/controllers/portal.py:142`, `:146-164`, `:166-173`, `:175-182`, `:184-188`, `:190` |
| F43 | Portal templates: `portal_breadcrumbs`, `portal_layout`, `portal_my_home`, `portal_docs_entry` (`config_card`, `placeholder_count`, `force_show`) | `addons/portal/views/portal_templates.xml:124-133`, `:144-186`, `:204-235` (category div `:214`), `:237-255` |
| F44 | Portal counters JS | `addons/portal/static/src/interactions/portal_home_counters.js` |
| F45 | `route` decorator with `readonly` option; `redirect` (303 default); `not_found`; `render` | `odoo/http.py:754`, `:795`, `:2176-2185`, `:2169`, `:2192` |
| F46 | `ir.http._redirect` | `odoo/addons/base/models/ir_http.py:378` |
| F47 | Employee form: `view_employee_form`, `<header groups="hr.group_hr_user">` with the `action_create_user` button, `hr_settings` page, `<group string="User" name="user">`, `view_employee_filter` (inactive filter), `view_employee_tree`, action `open_view_employee_list_my` | `addons/hr/views/hr_employee_views.xml:85`, `:90-98` (button `:91`), `:358`, `:360`, `:5`, `:66`, `:449`, `:663` |
| F48 | Menus `menu_hr_root`, `menu_human_resources_configuration` | `addons/hr/views/hr_views.xml:4-9`, `:45-50` |
| F49 | Native preferences form: `work_location_id` editable for internal users, hidden for share users | `addons/hr/views/res_users.xml:78`, `:228` |
| F50 | `new_test_user` (password = login padded with `x` to 8 chars), `JsonRpcException`, `authenticate`, `url_open`, `make_jsonrpc_request` | `odoo/tests/common.py:195-239`, `:2224-2227`, `:2393`, `:2357`, `:2643-2663` |
| F51 | Message subtypes `mail.mt_comment`, `mail.mt_note` | `addons/mail/data/mail_message_subtype_data.xml:5`, `:10` |
| F52 | `message_post(..., subtype_xmlid=...)` signature | `addons/mail/models/mail_thread.py:2205-2212` |
| F53 | Client actions `soft_reload`, `display_notification`; field widget `badge` | `addons/web/static/src/webclient/actions/client_actions.js:26`, `:102`; `addons/web/static/src/views/fields/badge/badge_field.js:66` |
| F54 | Route wrapper keeps `original_routing` (so overriding a route method without a new `@route` inherits its options) | `odoo/http.py:842`, `:926-932` |
| F55 | Menu visibility is computed from groups (`_visible_menu_ids`) | `odoo/addons/base/models/ir_ui_menu.py:75` |
| F56 | `check_access(operation)` checks both ACLs and record rules; `check_access_rule()` is deprecated since 18.0 and logs a warning | `odoo/orm/models.py:4106-4144`, `:4182-4190` |
| F57 | Odoo 19 view validation warns when an `alert-*` element has no `role` (`alert`, `alertdialog` or `status`) | `odoo/addons/base/models/ir_ui_view.py:2281-2290` |

## 3. Unverified items

| Item | Marker | Handling |
|---|---|---|
| Exact behaviour of `res.users.copy` inside `_create_user_from_template` when `partner_id` is given | UNVERIFIED at runtime (the native portal wizard does the same call, `portal_wizard.py:207-217`) | Test `test_grant_creates_portal_user` in T012 proves it on the real database; fallback in the plan risk table |
| Field `global` on `ir.rule` when `groups` is omitted | not needed: a rule without groups is global by definition of `ir.rule` | none |
| SQL query count of `/my/ess` | UNVERIFIED, depends on the other specs | the test uses a regression constant; gap G-L1-089 (spec 006) owns the budget |
| Behaviour of the `many2one_avatar_user` widget in a list of `hr.employee` | UNVERIFIED (widget exists for user fields; not read) | the list uses the plain `user_id` field if the view test fails; T018 states the check |

The `many2one_avatar_user` item is the only one that changes a deliverable; no gap is needed because the
fallback is a one-word change within the same task.
