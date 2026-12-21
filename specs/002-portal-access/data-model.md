# Data Model: Portal access, security model and portal shell

Addon `hr_portal_eg` (files under `addons/hr_portal_eg/`). Names of spec 001 are reused unchanged: field
`hr.employee.hpe_portal_enabled` (`Boolean`, `copy=False`, `readonly=True`, `groups="hr.group_hr_user"`), groups
`group_hpe_employee`, `group_hpe_officer`, `group_hpe_manager`, privilege `res_groups_privilege_hpe`.
Native facts are in `research.md`.

## 1. Fields added to native models

### 1.1 `hr.employee` (file `models/hr_employee_access.py`, class `HrEmployee`, `_inherit = "hr.employee"`)

| Field | Type | Attributes | Notes |
|---|---|---|---|
| `hpe_portal_state` | Selection | string "Portal Access", selection `[("not_granted", "Not Granted"), ("active", "Active"), ("broken", "Needs Attention")]`, `compute="_compute_hpe_portal_state"`, not stored, `groups="hr.group_hr_user"` | read-only summary for the backend |

`_compute_hpe_portal_state`, `@api.depends("hpe_portal_enabled", "active", "user_id", "user_id.active", "user_id.all_group_ids")`:

1. flag off or employee archived: `not_granted`;
2. flag on, `user_id` set, user active and `hr_portal_eg.group_hpe_employee` in `user_id.all_group_ids`: `active`;
3. flag on in any other case: `broken` ("Needs Attention").

Reading the user and its groups happens in the compute with `# sudo:` (`user_id.sudo()`), because an HR user may
not read every user's groups; the result is only a selection key.

No other stored field is added to `hr.employee` by this spec. `hpe_portal_enabled` is not redefined; its
`readonly=True` only affects forms, the grant and revoke methods write it.

### 1.2 `res.company` (file `models/res_company.py`, class `ResCompany`)

| Field | Type | Attributes | Constraint |
|---|---|---|---|
| `hpe_show_wage` | Boolean | string "Show Wage on the Portal", `default=False` | none |
| `hpe_max_upload_mb` | Integer | string "Maximum Upload Size (MB)", `default=10`, `required=True` | `_hpe_max_upload_mb_range = models.Constraint("CHECK (hpe_max_upload_mb BETWEEN 1 AND 25)", "The maximum upload size must be between 1 and 25 MB.")`; `@api.constrains("hpe_max_upload_mb")` `_check_hpe_max_upload_mb` raises the same message as a `ValidationError` at ORM level |

Both are readable by every user who can read the company (portal users read their own company, base access
row line 44 of the base CSV); they are not secrets. Writing needs the settings form (native administrator).

### 1.3 `res.config.settings` (file `models/res_config_settings.py`, class `ResConfigSettings`)

| Field | Definition |
|---|---|
| `hpe_show_wage` | `fields.Boolean(related="company_id.hpe_show_wage", readonly=False)` |
| `hpe_max_upload_mb` | `fields.Integer(related="company_id.hpe_max_upload_mb", readonly=False)` |

`company_id` exists on the settings model (`base_setup`).

## 2. New model `hr.portal.access.wizard` (file `models/hr_portal_access_wizard.py`, class `HrPortalAccessWizard`)

`_name = "hr.portal.access.wizard"`, `_description = "Grant Portal Access"`, `models.TransientModel`.

| Field | Type | Attributes |
|---|---|---|
| `employee_id` | Many2one `hr.employee` | `required=True`, `readonly=True`, `ondelete="cascade"`, `string="Employee"` |
| `company_id` | Many2one `res.company` | `related="employee_id.company_id"` (not stored) |
| `user_id` | Many2one `res.users` | `compute="_compute_user_id"`, `string="Existing User"`, not stored; value `employee_id.user_id` |
| `login` | Char | `compute="_compute_login"`, `store=True`, `readonly=False`, `string="Login (Email)"`; depends on `employee_id`; value: the linked user's login when `user_id` is set, else `email_normalize(employee_id.work_email) or ""` |
| `send_invitation` | Boolean | `default=True`, `string="Send Invitation Email"` |

No `_sql_constraints`, no Python constraint (the grant method validates, so that the same checks apply to
every caller). Methods are in `contracts/methods.md`.

## 3. Constraints on existing models

### 3.1 Flag requires user (file `models/hr_employee_access.py`)

```python
@api.constrains("hpe_portal_enabled", "user_id")
def _check_hpe_portal_user(self):
    for employee in self:
        if employee.hpe_portal_enabled and not employee.user_id:
            raise ValidationError(self.env._(
                "An employee with portal access must have a linked user. Revoke the portal access first."))
```

It also stops an administrator from clearing `user_id` while access is on. Spec 001's demo and tests always
set `user_id` together with the flag, so they are unaffected (task T007 re-runs them).

## 4. Portal access states and transitions

| State (`hpe_portal_state`) | Flag | Linked user | Group on user | Employee active |
|---|---|---|---|---|
| `not_granted` | off | any | any (normally absent) | any |
| `active` | on | yes, active | present | yes |
| `broken` | on | missing, archived, or group missing | | yes |

| From | Action | To | Notes |
|---|---|---|---|
| `not_granted` | grant (new user) | `active` | user created from the portal template, linked, group added |
| `not_granted` | grant (existing user) | `active` | group added only |
| `broken` | grant | `active` | repairs the group; no new user; no invitation unless the user never logged in and the option is on |
| `active` / `broken` | revoke | `not_granted` | flag off; group removed unless another flagged employee uses the user |
| `active` / `broken` | employee archived | `not_granted` | same effect as revoke |
| any | employee un-archived | unchanged | access is never restored automatically |

Access to the portal at any moment means: `_hpe_get_portal_employee()` (spec 001) returns the employee, which
requires the group, an active employee in the user's main company and the flag.

## 5. Security model

### 5.1 Groups (unchanged from spec 001, one addition)

| XML id | Name | Implies | Given by |
|---|---|---|---|
| `hr_portal_eg.group_hpe_employee` | Portal Employee | nothing | the grant (and demo data) |
| `hr_portal_eg.group_hpe_officer` | Portal Officer | `base.group_user`, `hr.group_hr_user` | HR |
| `hr_portal_eg.group_hpe_manager` | Portal Manager | `group_hpe_officer`, `hr.group_hr_manager` | HR / administrator |

Addition (task T003): in `security/hr_portal_eg_security.xml`, record `group_hpe_manager` gets
`<field name="user_ids" eval="[(4, ref('base.user_root')), (4, ref('base.user_admin'))]"/>`, the same pattern as
`hr.group_hr_manager` (`hr/security/hr_security.xml:24`). Implications are not changed.

### 5.2 Access rows created by this spec (`security/ir.model.access.csv`)

```text
id,name,model_id:id,group_id:id,perm_read,perm_write,perm_create,perm_unlink
access_hr_portal_access_wizard_officer,hr.portal.access.wizard officer,model_hr_portal_access_wizard,group_hpe_officer,1,1,1,0
```

`group_hpe_manager` gets the same rights through `group_hpe_officer`. There is **no** row for
`base.group_portal`, none for `group_hpe_employee`, none for `base.group_user`. Odoo's own `hr` addon also
declares rows for its transient wizards (`hr/security/ir.model.access.csv:12-15`), so a row is expected.

### 5.3 Record rules created by this spec (`security/ir_rules.xml`, `<odoo noupdate="1">`)

| XML id | Model | Groups | Domain | Perms |
|---|---|---|---|---|
| `rule_hr_portal_access_wizard_company` | `hr.portal.access.wizard` | global | `[('employee_id.company_id', 'in', company_ids)]` | all |
| `rule_hr_portal_access_wizard_own` | `hr.portal.access.wizard` | `group_hpe_officer` | `[('create_uid', '=', user.id)]` | all |

The second rule follows the native pattern `change_password_own_rule`
(`odoo/addons/base/security/base_security.xml:155-158`). No other rule is created by this spec.

### 5.4 What a portal employee can reach through the generic routes (isolation matrix)

"Generic routes" are `/web/dataset/call_kw`, `/web/content`, `/mail/...` and `/report/...`. The employee group
has no row; the rows below are native and are asserted by `TestAccessMatrix` (task T023).

| Model | Rights of a portal user (native) | Native rule | Result for Mona |
|---|---|---|---|
| `hr.employee` | none (rows only for `hr.group_hr_user` and system read) | `hr.hr_employee_comp_rule` includes `user_id = user.id` but needs an access row first | refused |
| `hr.employee.public` | `base.group_user` only | | refused |
| `hr.version` | `hr.group_hr_user`, `hr.group_hr_manager` | | refused |
| `hr.department`, `hr.job` | `base.group_user` read, HR users full | | refused |
| `hr.work.location` | `base.group_user` read, HR manager full | | refused |
| `res.users` | read for `base.group_portal` | portal rule `commercial_partner_id = user.commercial_partner_id` plus global `share = False or company_ids in company_ids` | only her own user (and users sharing her commercial partner, gap G-L1-029) |
| `res.partner` | read for `base.group_portal` | `id child_of user.commercial_partner_id` | her own partner tree |
| `res.company` | read for `base.group_portal` | `id in company_ids` | her own company only |
| `res.groups`, `ir.model.access`, `ir.rule`, `ir.model` | none for portal | | refused |
| `ir.attachment` | row for `group_portal_public` with all rights 0 | | refused |
| `hr.portal.access.wizard` | none for portal or employee | | refused |

Everything an employee sees comes from methods of spec 001 and later specs that search with the employee
pinned to `self.id` (`_hpe_*` methods under `sudo()` with a comment); this is the "own records only" guarantee.
No record rule is needed for `group_hpe_employee` because it has no access row. If a later spec ever justifies
an exception (security-model §1.1) it MUST use this exact rule shape and add the generic-route tests of
security-model §5:

| Catalogue rule (not created now) | Domain |
|---|---|
| Employee reads own record | `[('employee_id.user_id', '=', user.id)]` |
| Employee reads own record, multi-company | `[('employee_id.user_id', '=', user.id), ('company_id', 'in', company_ids)]` |

### 5.5 Protected user fields (`models/res_users.py`, constant `HPE_PORTAL_PROTECTED_USER_FIELDS`)

A `frozenset` of currently 35 names. The real rule is the sentinel test
`test_protected_fields_cover_hr_self_writeable`: the set must cover both `hr.models.res_users.HR_WRITABLE_FIELDS`
and `res.users._get_employee_fields_to_sync()`. It is the union of `hr.models.res_users.HR_WRITABLE_FIELDS`
(21 names: `hr/models/res_users.py:27-49`), the four base fields that `hr` copies from the user to the employee
(`_get_employee_fields_to_sync`, `hr/models/res_users.py:180-183`: `name`, `email`, `image_1920`, `tz`), the
seven weekday location fields that `hr_homeworking` adds to `_get_employee_fields_to_sync()` and
`SELF_WRITEABLE_FIELDS` (`odoo/addons/hr_homeworking/models/res_users.py:10-16,30-39`: `monday_location_id`
through `sunday_location_id`), and `phone` (a related field of the user's partner, which is the employee's work
contact):

| Group | Fields |
|---|---|
| Work data | `work_location_id`, `work_email`, `work_phone`, `mobile_phone`, `job_title`, `barcode`, `pin` |
| Identity copied to the employee | `name`, `display_name`, `email`, `phone`, `image_1920`, `tz` |
| Private data | `private_street`, `private_street2`, `private_city`, `private_state_id`, `private_zip`, `private_country_id`, `private_phone`, `private_email`, `km_home_work`, `visa_expire`, `additional_note` |
| Emergency | `emergency_contact`, `emergency_phone` |
| Tags and bank accounts (self-writable on Odoo builds before 2026-11-27, `HR_WRITABLE_FIELDS`; removed upstream by `25a51651`) | `category_ids`, `employee_bank_account_ids` |
| Weekday work locations (`hr_homeworking`) | `monday_location_id`, `tuesday_location_id`, `wednesday_location_id`, `thursday_location_id`, `friday_location_id`, `saturday_location_id`, `sunday_location_id` |

Count check: 7 + 6 + 11 + 2 + 7 + 2 = 35.

Rule (see `contracts/methods.md` §3.1; the sentinel test `test_protected_fields_cover_hr_self_writeable` is the
real rule for new Odoo fields): for a user who is a portal user and not running in superuser mode, any
`write` whose keys intersect the set raises `AccessError` with the message below. Safe self-writable fields
such as `lang`, `signature`, `action_id`, `company_id` stay allowed (native).

### 5.6 Fixed messages of this spec (all translated with `self.env._`)

| Where | Text |
|---|---|
| Not an officer (grant, revoke, wizard) | "Only HR officers can grant or revoke portal access." |
| Archived employee | "Archived employees cannot get portal access." |
| Invalid login | "Please enter a valid email address as the login." |
| Login already used | "A user with this email already exists but is not linked to this employee. Ask an administrator to link it on the Settings tab of the employee." |
| Linked user archived | "The user linked to this employee is archived. Ask an administrator to restore it first." |
| Company mismatch | "The main company of the user must be the company of the employee." |
| Flag without user | "An employee with portal access must have a linked user. Revoke the portal access first." |
| Protected fields | "You are not allowed to change these details yourself. Please contact HR." |
| Upload limit | "The maximum upload size must be between 1 and 25 MB." |
| Notification, granted | "Portal access granted to %(name)s." |
| Notification, granted and invited | "Portal access granted to %(name)s. An invitation email was sent." |
| Notification, invitation failed | "Portal access granted to %(name)s, but the invitation email could not be sent." |
| Notification, revoked | "Portal access revoked for %(name)s." |
| Note on the employee, granted | "Portal access granted by %(user)s." |
| Note on the employee, revoked | "Portal access revoked by %(user)s." |
| Note on the employee, archived | "Portal access revoked because the employee was archived." |
| Dashboard empty state title / text | "Nothing to show yet" / "No services are available for you yet. Please contact HR." |
| `/my` card | title "Employee Self-Service", text "Attendance, time off, requests and your HR information" |

## 6. Views, actions and menus

| XML id | Kind | Definition |
|---|---|---|
| `hr_employee_view_form_hpe` | form inherit of `hr.view_employee_form` | in `//header` (inside `groups="hr.group_hr_user"`): hidden fields `hpe_portal_enabled`, `hpe_portal_state` and `active` (`invisible="1"`, needed by the button conditions); button `action_hpe_grant_portal_access` (string "Grant Portal Access", `type="object"`, `invisible="hpe_portal_state == 'active' or not active"`, `groups="hr_portal_eg.group_hpe_officer"`); button `action_hpe_revoke_portal_access` (string "Revoke Portal Access", `invisible="not hpe_portal_enabled"`, `confirm="Revoke the portal access of this employee? The employee will not be able to use Employee Self-Service."`, `groups="hr_portal_eg.group_hpe_officer"`), inserted `before` the button `action_create_user` (`hr/views/hr_employee_views.xml:91`); in `//group[@name='user']` (`hr_employee_views.xml:360`) field `hpe_portal_state` with `widget="badge"` and `decoration-success="hpe_portal_state == 'active'"`, `decoration-warning="hpe_portal_state == 'broken'"`, `groups="hr.group_hr_user"` |
| `hr_employee_view_search_hpe` | search inherit of `hr.view_employee_filter` | after `//filter[@name='inactive']`: filters `hpe_portal_granted` ("Portal Access Granted", `[('hpe_portal_enabled', '=', True)]`), `hpe_portal_not_granted` ("No Portal Access", `[('hpe_portal_enabled', '=', False)]`), `hpe_portal_attention` ("Portal Access Needs Attention", `[('hpe_portal_enabled', '=', True), '|', ('user_id', '=', False), ('user_id.active', '=', False)]`), all `groups="hr.group_hr_user"` |
| `hr_employee_view_list_hpe_access` | list (primary, `inherit_id` none) of `hr.employee` | fields `name`, `department_id`, `job_id`, `company_id` (`groups="base.group_multi_company"`), `work_email`, `user_id` (`widget="many2one_avatar_user"`), `hpe_portal_state` (`widget="badge"`, same decorations), `active` (`column_invisible="1"`) |
| `hr_portal_access_wizard_view_form` | form of the wizard | see §6.1 |
| `action_hpe_portal_access` | `ir.actions.act_window` | name "Portal Access", `res_model="hr.employee"`, `view_mode="list,form"`, list view `hr_employee_view_list_hpe_access`, search view `hr.view_employee_filter` |
| `res_config_settings_view_form` | form inherit of `base.res_config_settings_view_form`, priority 90 | see §6.2 |
| `action_hpe_config_settings` | `ir.actions.act_window` | name "Settings", `res_model="res.config.settings"`, `view_mode="form"`, context `{'module': 'hr_portal_eg', 'bin_size': False}` (pattern of `hr_attendance/views/res_config_settings_views.xml:84-89`) |
| `menu_hpe_root` | `menuitem` | name "Employee Portal", parent `hr.menu_hr_root`, sequence 98, `groups="hr_portal_eg.group_hpe_officer"` |
| `menu_hpe_portal_access` | `menuitem` | name "Portal Access", parent `menu_hpe_root`, action `action_hpe_portal_access`, sequence 5, `groups="hr_portal_eg.group_hpe_officer"` |
| `menu_hpe_settings` | `menuitem` | name "Settings", parent `menu_hpe_root`, action `action_hpe_config_settings`, sequence 90, `groups="hr_portal_eg.group_hpe_manager"` |

Specs 004 and later attach to `menu_hpe_root` (spec 004 uses sequence 10 for "Work Locations").

### 6.1 Wizard form `hr_portal_access_wizard_view_form`

`<form string="Grant Portal Access">`: hidden `employee_id`, `user_id`, `company_id`; a `<group>` with
`employee_id` (readonly), `user_id` (readonly, `invisible="not user_id"`), `login` (always shown,
`required="not user_id"`, `readonly="user_id"`), `send_invitation`; an info `<div class="alert alert-info" invisible="not user_id">` with the text "This
employee already has a user. Only the portal employee group is added; the user type and other groups do not
change."; `<footer>`: button `action_grant` (string "Grant Access", `type="object"`, `class="btn-primary"`,
`data-hotkey="q"`) and a cancel button (`special="cancel"`, string "Cancel").

### 6.2 Settings view `res_config_settings_view_form`

```xml
<xpath expr="//form" position="inside">
    <app data-string="Employee Portal" string="Employee Portal" name="hr_portal_eg"
         groups="hr_portal_eg.group_hpe_manager">
        <block title="Contract" name="hpe_contract_block">
            <setting id="hpe_show_wage_setting" string="Show Wage" company_dependent="1"
                     help="Show the wage on the contract page of the portal. It is never shown on the dashboard.">
                <field name="hpe_show_wage"/>
            </setting>
        </block>
        <block title="Uploads" name="hpe_uploads_block">
            <setting id="hpe_max_upload_setting" string="Maximum Upload Size" company_dependent="1"
                     help="Largest file an employee may upload from the portal, in megabytes (1 to 25).">
                <field name="hpe_max_upload_mb" class="text-center" style="width: 6ch;"/><span class="ms-2">MB</span>
            </setting>
        </block>
    </app>
</xpath>
```

Specs 004 and 005 add blocks with `<xpath expr="//app[@name='hr_portal_eg']" position="inside">`.

## 7. Module constants

| Name | File | Value |
|---|---|---|
| `HPE_PORTAL_PROTECTED_USER_FIELDS` | `models/res_users.py` | the currently 35 names of §5.5 (a `frozenset` literal; the sentinel test is the real rule) |
| `HPE_URL_PREFIX` | `controllers/portal.py` | `"/my/ess"` |
| `HPE_ICON_PATTERN` | `controllers/portal.py` | `re.compile(r"^fa-[a-z0-9-]+$")` |
| `HPE_DEFAULT_ICON` | `controllers/portal.py` | `"fa-circle"` |
| `HPE_SHELL_MAX_QUERIES` | `tests/test_portal_shell.py` | `20` (regression guard only: 13 queries measured warm; G-L1-089 is the real budget) |

## 8. Demo data

None added by this spec (gap G-L1-020). The personas of spec 001 already carry the flags: Mona, Youssef,
Mostafa and Ahmed have access; Omar has the group but the flag off, which is the starting point of quickstart step 7.
