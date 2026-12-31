# Security model

The security design of releases 1.0 to 3.0: groups, access per model, the `sudo()` policy, the threats
and the test that proves each mitigation, and the handling of location data. It implements
brief §6 and constitution principle II (rules S-01..S-13). Native facts are verified in
[odoo19-reference.md](odoo19-reference.md).

> Field names of the release 3.0 models (`hr.portal.request*`) are the defaults used across these
> documents; specs 012-015 (`data-model.md`) are authoritative. When a spec renames a field, the
> rule domains below are updated in the same change.

## 1. Core decisions

1. **The employee user gets no model access by default.** `group_hpe_employee` receives **no
   `ir.model.access` row** on any native or new model in releases 1.0 to 3.0. Every portal page reads and
   writes through a narrow model method that runs after employee resolution and an ownership
   check and uses `sudo()` for the minimum operation (brief §6.3, "prefer no ACL at all").
   Reason: an ACL, even read-only with an owner rule, opens the generic routes to the employee:
   `/web/dataset/call_kw` (every readable field, including ones the page never shows),
   `/web/content` (every attachment of a readable record, `ir_attachment.py:515-575`),
   `/mail/chatter_fetch` (non-internal messages, `portal_thread.py:72`) and `/report/...`.
   A spec that needs an exception must justify it in its plan, keep it read-only with the owner
   rule `[('employee_id.user_id', '=', user.id)]`, and add the generic-route tests of §5.
2. **The employee always comes from the session** through
   `hr.employee._hpe_get_portal_employee()` (architecture §4.1), returned without sudo so that a
   forgotten `sudo()` fails closed.
3. **Ownership is part of the search.** Every id from a URL or form is looked up with
   `[('id', '=', <id>), <owner condition>]`. Not found and not owned are the same 404.
4. **No ACL or rule ever names `base.group_portal`.** A portal customer (Sara Customer) who is not
   a linked employee gets nothing from this project.
5. **Backend users keep native security.** Managers, HR, finance and IT use the native apps with
   their native groups; this project adds only what the new models and the configuration need.

## 2. Groups

| Group (XML id) | Implies | Privilege (user form) | Given to | Purpose |
|---|---|---|---|---|
| `hr_portal_eg.group_hpe_employee` | nothing | none (technical; set by the grant action) | Every linked employee user, portal or internal, with portal access granted | Marks "may use `/my/ess`". Carries no model access. |
| `hr_portal_eg.group_hpe_officer` | `base.group_user`, `hr.group_hr_user` | "Employee Self-Service" (`hr_portal_eg.res_groups_privilege_hpe`), category `base.module_category_human_resources` | HR officers (Hala) | Grants and revokes portal access, configures work-location geofences and request types, approves where configured, replies to employees, sees all ESS data of the company in the backend |
| `hr_portal_eg.group_hpe_manager` | `hr_portal_eg.group_hpe_officer`, `hr.group_hr_manager` | "Employee Self-Service" | HR manager / ESS administrator | Settings (`res.config.settings` Employee Portal block), deletion of configuration, everything an officer can do |

XML skeleton (Odoo 19 syntax; spec 002 holds the exact file):

```xml
<!-- addons/hr_portal_eg/security/hr_portal_eg_security.xml -->
<record id="res_groups_privilege_hpe" model="res.groups.privilege">
    <field name="name">Employee Self-Service</field>
    <field name="category_id" ref="base.module_category_human_resources"/>
</record>
<record id="group_hpe_employee" model="res.groups">
    <field name="name">Portal Employee</field>
</record>
<record id="group_hpe_officer" model="res.groups">
    <field name="name">Portal Officer</field>
    <field name="privilege_id" ref="res_groups_privilege_hpe"/>
    <field name="implied_ids" eval="[(4, ref('base.group_user')), (4, ref('hr.group_hr_user'))]"/>
</record>
<record id="group_hpe_manager" model="res.groups">
    <field name="name">Portal Manager</field>
    <field name="privilege_id" ref="res_groups_privilege_hpe"/>
    <field name="implied_ids" eval="[(4, ref('group_hpe_officer')), (4, ref('hr.group_hr_manager'))]"/>
</record>
```

Native groups the personas rely on (not created by this project):

| Persona | Native groups (demo) | Why |
|---|---|---|
| Mona, Youssef, Ahmed | `base.group_portal` + `group_hpe_employee` | Portal employees |
| Karim | `base.group_user`; `leave_manager_id` of Mona and Youssef; `hr_expense.group_hr_expense_team_approver`; `parent_id.user_id` of their employees | Approves time off and expenses natively; approver of release 3.0 "direct manager" steps |
| Hala | `group_hpe_officer` (+ implied `hr.group_hr_user`), `hr_holidays.group_hr_holidays_user`, `hr_attendance.group_hr_attendance_user` (demo) | HR officer |
| Omar | `base.group_portal` + `group_hpe_employee`, without the access flag | An employee without portal access; IT fulfilment in release 3.0 |
| Sara Customer | `base.group_portal` only | Negative tests: must get nothing |

Capability matrix (releases 1.0 to 3.0):

| Capability | Sara (portal, not employee) | Employee (`group_hpe_employee`) | Karim (manager, internal) | Officer | Manager |
|---|---|---|---|---|---|
| See the ESS card on `/my` and open `/my/ess` | no (card hidden, redirect) | yes | only if granted as employee | only if granted as employee | only if granted as employee |
| Own profile, department, contract pages | no | yes (wage only with `hpe_show_wage`) | as employee | as employee | as employee |
| Check in/out with geofence | no | yes | as employee | as employee | as employee |
| Request / withdraw / cancel own time off | no | yes | as employee; approves in backend | approves in backend | approves in backend |
| Create / submit own expenses (2.0) | no | yes | approves (team approver) | native expense rights | native expense rights |
| Own equipment, acknowledge custody, request maintenance (2.0) | no | yes | native | native | native |
| Submit, resubmit, cancel own catalog requests (3.0) | no | yes | approves own steps | approves own steps, reads all | reads all, configures |
| Grant / revoke portal access | no | no | no | yes | yes |
| Configure geofences, request types | no | no | no | yes | yes |
| Employee Portal settings (`hpe_show_wage`, retention, upload size) | no | no | no | no | yes; Odoo saves settings only for its own administrator (G-L1-021) |

## 3. Access per model

Legend: R/W/C/D = read/write/create/delete (`perm_read`, `perm_write`, `perm_create`,
`perm_unlink`). "Native" rows exist in Odoo and are not changed by this project. "New" rows are
created by the addon named. `group_hpe_employee` has **no row anywhere** (§1.1).

### 3.1 Release 1.0

**`hr.employee`** (native; `hr_portal_eg` adds `hpe_portal_enabled` and `hpe_name_ar`; `hr_portal_eg_attendance`
adds `hpe_extra_work_location_ids`)

| Group | R | W | C | D | Source |
|---|---|---|---|---|---|
| `hr.group_hr_user` (so `group_hpe_officer`) | 1 | 1 | 1 | 1 | native `hr/security/ir.model.access.csv:4` |
| `base.group_system` | 1 | 0 | 0 | 0 | native `:5` |
| `base.group_user`, `base.group_portal`, `group_hpe_employee` | 0 | 0 | 0 | 0 | no row (internal users read `hr.employee.public`) |

Rules: native global multi-company rule `hr.hr_employee_comp_rule`. New fields carry
`groups="hr.group_hr_user"`. Portal read path: `_hpe_get_portal_employee()` (internal sudo search bound
to `env.user`, returns a non-sudo record) then `_hpe_*` methods that use `sudo()` internally and
return dicts. Two methods without an argument answer about the user of the session only: `_hpe_user_is_employee()` (a bool: linked to an
active employee of any company) and `_hpe_account_header_values()` (for the header, on every portal page of every logged-in user: own name, menu, and the name and initials
of the company of the session; a user without an employee record gets the own user name). `hpe_name_ar` is
not on `hr.employee.public` or `res.users`, so an internal user without HR rights cannot read it (spec 018).

**`hr.version`** (native, read only by this project for the contract page)

| Group | R | W | C | D | Source |
|---|---|---|---|---|---|
| `hr.group_hr_user`, `hr.group_hr_manager` | 1 | 1 | 1 | 1 | native `hr/security/ir.model.access.csv:20-21` |
| `group_hpe_employee` | 0 | 0 | 0 | 0 | no row |

Contract fields (`contract_date_start`, `contract_date_end`, `wage`, `contract_type_id`, ...) are
`groups="hr.group_hr_manager"`. The portal reads them in `hr.employee._hpe_contract_values()`
under sudo; `wage` is included only when `employee.company_id.hpe_show_wage` is true and never in
cards, tiles or logs (S-11). The contract PDF is made by `hr.employee._hpe_contract_pdf()`, which refuses every employee
except the one of the session. It has no `ir.actions.report` record, so the generic routes of T5 have nothing to print (spec 018, D18).

**`hr.work.location`** (native; `hr_portal_eg` adds `hpe_name_ar`, readable like `name`; `hr_portal_eg_attendance` adds `hpe_geofence_enabled`,
`hpe_latitude`, `hpe_longitude`, `hpe_radius_m`, `hpe_max_accuracy_m`)

| Group | R | W | C | D | Source |
|---|---|---|---|---|---|
| `base.group_user` | 1 | 0 | 0 | 0 | native `hr/security/ir.model.access.csv:16` |
| `hr.group_hr_manager` (so `group_hpe_manager`) | 1 | 1 | 1 | 1 | native `:17` |
| `group_hpe_officer` | 1 | 1 | 1 | 0 | **new** `hr_portal_eg_attendance`: officers configure geofences and type the Arabic name (with the core addon alone only HR managers do: G-L1-134); rule `rule_hr_work_location_hpe_officer_company`: own companies only (spec 019, decision 26) |
| `group_hpe_employee` | 0 | 0 | 0 | 0 | no row |

`hpe_latitude` and `hpe_longitude` have `groups="hr.group_hr_user"` (spec 019, decision 27).

Constraints (spec 004): latitude in [-90, 90], longitude in [-180, 180], radius and maximum
accuracy positive and bounded. Portal read path: allowed locations computed inside the check-in
method under sudo; the page shows only location names.

**`hr.department`**: native read for `base.group_user`, full for `hr.group_hr_user`
(`hr/security/ir.model.access.csv:8-9`); no row for `group_hpe_employee`; the department page
reads name, manager name and members' names/job titles under sudo, pinned to the employee's own
department.

**`hr.attendance`** (native; `hr_portal_eg_attendance` adds `hpe_in_work_location_id`,
`hpe_in_distance_m`, `hpe_out_work_location_id`, `hpe_out_distance_m`)

| Group | R | W | C | D | Source |
|---|---|---|---|---|---|
| `hr_attendance.group_hr_attendance_own_reader` (implied by `base.group_user`) | 1 | 0 | 0 | 0 | native `hr_attendance/security/ir.model.access.csv:5`, rule `hr_attendance_rule_attendance_simple_user` (own) |
| `hr_attendance.group_hr_attendance_officer` / `_user` / `_manager` | 1 | 1 | 1 | 1 | native `:2-4` with officer rule (managed employees) |
| `group_hpe_employee` (portal) | 0 | 0 | 0 | 0 | no row |

Rules: native global `hr_attendance_rule_employee_company`. Writes from the portal only through
`hr.employee._hpe_attendance_check(...)` under sudo after the employee row lock; the native systray
routes, open to every logged-in user, answer portal users 404 (`controllers/native_guard.py`); the public native kiosk routes stay open to
whoever has the kiosk address (G-L1-040). New fields are
readonly in the UI and visible to attendance officers. Internal employees who also use the portal
keep the native own-reader access (that is native behaviour, not a grant of this project).

Since spec 018 the server also decides whether a check-in is possible now (one a day, working time, day off). `_hpe_attendance_status()` and
`_hpe_attendance_shifts()` read the schedule, the absences, the attendances and the company of `self` only; no value of the request enters.
Opening the page writes nothing: a forgotten attendance is ended only by the next accepted check-in
(`_hpe_attendance_end_left_open`, inside its savepoint).

**`hr.leave`** (native; `hr_portal_eg_leave` adds `hr.portal.chatter.mixin` at release 2.0)

| Group | R | W | C | D | Source |
|---|---|---|---|---|---|
| `base.group_user` | 1 | 1 | 1 | 1 | native `hr_holidays/security/ir.model.access.csv:4`, filtered by rules `hr_leave_rule_employee` (read own), `hr_leave_rule_employee_update`, `hr_leave_rule_employee_unlink` (own, `confirm`/`validate1`) |
| `hr_holidays.group_hr_holidays_user` / `_manager` | 1 | 1 | 1 | 1 | native `:2-3` |
| `group_hpe_employee` (portal) | 0 | 0 | 0 | 0 | no row |

Portal create: `_hpe_leave_create(values)` with allow-listed keys (`holiday_status_id`,
`request_date_from`, `request_date_to`, `request_date_from_period`, `request_date_to_period`,
`request_hour_from`, `request_hour_to`, `name`), `employee_id` forced to the session employee,
leave type checked against the employee's company and allowed types. Portal withdraw/cancel:
see §4.3.

Native methods that answer every logged-in user with company holidays, mandatory days or the return date of a colleague refuse
portal users (`hr_portal_eg_leave/models/native_guard.py`; tested list in `specs/005-time-off/research.md`).

**`hr.leave.type`, `hr.leave.allocation`**: native rules and ACLs unchanged; no row for
`group_hpe_employee`. Types and balances are read under sudo with the employee in context
(`with_context(employee_id=employee.id)`), filtered on the employee's company. `_hpe_authorization_left()` (spec 018) reads
the allocation and the requests of `self` for one type, that of the settings or of an own request; one number and its texts leave the method.

**`res.company`, `res.config.settings`**: new `hpe_*` company fields are written only through
the settings view, restricted to `group_hpe_manager` (the settings `<app>` has
`groups="hr_portal_eg.group_hpe_manager"`). Odoo lets every portal user read the own company by RPC
(`base/security/ir.model.access.csv:44`), so a new company field needs a group: `hpe_check_in_early_minutes` and `hpe_several_check_ins`
have `base.group_user` (`TestAttendanceRulesSecurity.test_settings_not_readable_or_writable_by_rpc`).

### 3.2 Release 2.0

**`hr.expense`** (native; `hr_portal_eg_expense` adds the chatter mixin)

| Group | R | W | C | D | Source |
|---|---|---|---|---|---|
| `base.group_user` | 1 | 1 | 1 | 1 | native `hr_expense/security/ir.model.access.csv:2`, rules `ir_rule_hr_expense_employee`, `ir_rule_hr_expense_employee_not_draft` |
| `hr_expense.group_hr_expense_team_approver` / `_manager`, `account.group_account_invoice` | as native | | | | native `:3-5` |
| `group_hpe_employee` (portal) | 0 | 0 | 0 | 0 | no row |

Portal create: allow-listed `name`, `product_id` (must be `can_be_expensed` and of the
employee's company), `total_amount_currency` (finite, > 0, bounded), `currency_id` (company
currency unless the spec allows others), `date` (not in the future), `description`; receipt via
`validate_upload`; `payment_mode` forced to `own_account`. Submit through native `action_submit()`
under sudo (it checks `env.user.employee_id == expense.employee_id`, which holds because sudo keeps
the user). Draft edits and deletion only while `state == 'draft'`.

**`product.product`** (expense categories): read under sudo with domain
`[('can_be_expensed', '=', True), ('company_id', 'in', [employee company, False])]`; no ACL
change.

**`maintenance.equipment`** (native; `hr_portal_eg_equipment` adds the custody acknowledgement
fields of spec 010)

| Group | R | W | C | D | Source |
|---|---|---|---|---|---|
| `base.group_user` | 1 | 0 | 0 | 0 | native `maintenance/security/ir.model.access.csv:2`, rule `equipment_rule_user` (follower) |
| `maintenance.group_equipment_manager` | 1 | 1 | 1 | 1 | native `:3` |
| `group_hpe_employee` (portal) | 0 | 0 | 0 | 0 | no row |

Owner condition: `('employee_id', '=', employee.id)` (field from `hr_maintenance`). Custody
acknowledgement writes only the acknowledgement fields of spec 010, under sudo, after the owner
check.

**`maintenance.request`** (native; `hr_portal_eg_equipment` adds the chatter mixin)

| Group | R | W | C | D | Source |
|---|---|---|---|---|---|
| `base.group_user` | 1 | 1 | 1 | 1 | native `maintenance/security/ir.model.access.csv:4`, rule `equipment_request_rule_user` |
| `maintenance.group_equipment_manager` | as native | | | | native |
| `group_hpe_employee` (portal) | 0 | 0 | 0 | 0 | no row |

Portal create: allow-listed `name`, `description` (plain text converted to HTML server-side),
`equipment_id` (must be owned by the employee), `priority` (in `'0'..'3'`); `employee_id` forced;
`maintenance_type` forced to `corrective`. Owner condition for reading:
`('employee_id', '=', employee.id)`.

**`mail.message`, `ir.attachment`** (native, all releases): no ACL change. The employee reads
messages only through `_hpe_portal_messages()` (filter of S-09) and downloads attachments only
through the ESS attachment route that checks: attachment in `message.attachment_ids` of a visible
message of an owned record of an allow-listed source. Attachments uploaded by the employee are
created under sudo with `res_model`/`res_id` of the owned record.

### 3.3 Release 3.0 (new models of `hr_portal_eg_request`)

**`hr.portal.request.type`**

| Group | R | W | C | D |
|---|---|---|---|---|
| `base.group_user` | 1 | 0 | 0 | 0 |
| `group_hpe_officer` | 1 | 1 | 1 | 0 |
| `group_hpe_manager` | 1 | 1 | 1 | 1 |
| `group_hpe_employee` | 0 | 0 | 0 | 0 |

Rules: global `[('company_id', 'in', company_ids)]`. Portal catalog: read under sudo with
`active`, company and eligibility conditions (all employees, departments, job positions).

**Approval step lines of `hr.portal.request.type`** (model named in spec 012): same ACLs as the
type; global company rule through the type.

**`hr.portal.request`**

| Group | R | W | C | D |
|---|---|---|---|---|
| `base.group_user` (approvers, fulfilment members) | 1 | 0 | 0 | 0 |
| `group_hpe_officer` | 1 | 1 | 1 | 0 |
| `group_hpe_manager` | 1 | 1 | 1 | 1 |
| `group_hpe_employee` | 0 | 0 | 0 | 0 |

Rules:

| Rule | Groups | Domain | Perms |
|---|---|---|---|
| Company | global | `[('company_id', 'in', company_ids)]` | all |
| Involved internal user | `base.group_user` | `['\|', '\|', ('approval_ids.approver_user_ids', 'in', user.id), ('fulfilment_user_ids', 'in', user.id), ('employee_id.user_id', '=', user.id)]` | read |
| Officers see all | `group_hpe_officer` | `[(1, '=', 1)]` | all |

State changes by approvers and fulfilment members go through action methods
(`action_approve`, `action_refuse`, `action_return`, `action_done`, names per spec 014/015) that
check the caller is the expected actor of the current step and then write under sudo; there is no
generic write access for them. The employee creates, resubmits and cancels only through narrow
methods called by the portal controller.

**`hr.portal.request.approval`**

| Group | R | W | C | D |
|---|---|---|---|---|
| `base.group_user` | 1 | 0 | 0 | 0 |
| `group_hpe_officer` | 1 | 1 | 0 | 0 |
| `group_hpe_manager` | 1 | 1 | 1 | 1 |
| `group_hpe_employee` | 0 | 0 | 0 | 0 |

Rules: global company rule through `request_id.company_id`; `base.group_user` read when
`approver_user_ids` contains the user or the user can read the request.

**Bridge addons (016, 017)**: no new ACL for `group_hpe_employee`. Applying an approved
attendance correction writes `hr.attendance` under sudo inside the request's apply method, keeps
the original values on the request, and is covered by a `[STRONG]` task.

## 4. `sudo()` policy and inventory

### 4.1 Rules

1. `sudo()` appears only in model methods (never in controllers, templates or JS-facing
   helpers), after the employee is resolved and the owner condition is in the domain or checked.
   One documented exception: `HrPortalAccountGuard._hpe_partner_is_employee_contact`
   (`hr_portal_eg/controllers/account_guard.py`), which returns only yes or no.
2. Every call has a comment on the same or previous line starting with `# sudo:` and saying why
   and what bounds it. Example: `# sudo: no ACL for portal employees; domain pinned to self.id`.
3. The result is reduced to plain values before leaving the method. Methods named
   `_hpe_*_values` return dicts; `_hpe_*_create` return an id; nothing returns a sudo recordset
   to a controller except `_hpe_get_portal_employee()`, which returns a non-sudo record.
4. Native business methods called under sudo are listed with the guard the portal performs
   itself (4.3).
5. Each spec's `plan.md` contains a **sudo inventory** table: file, method, why, bound. Reviewers
   compare it with `grep -rn "sudo(" addons/<addon>`; any call not in the table fails review.

### 4.2 Inventory template (each plan fills it)

| File | Method | Why sudo | Bound by |
|---|---|---|---|
| `hr_portal_eg/models/hr_employee.py` | `_hpe_get_portal_employee` | portal users cannot read `hr.employee` | `user_id = env.uid`, `company_id = env.company`, `hpe_portal_enabled` |
| `hr_portal_eg_leave/models/hr_employee.py` | `_hpe_find_own_leave` | no ACL on `hr.leave` | `employee_id = self.id` in the search |

### 4.3 Native guards that `sudo()` bypasses

| Native code | What it checks | Under `sudo()` | Portal method must |
|---|---|---|---|
| `hr.leave._check_approval_update` (`hr_holidays/models/hr_leave.py:1467-1470`) | allowed state transitions per user | returns `True` (superuser) | check owner, current state in (`validate1`, `validate`) and that it has not started, by the hour, before `_action_user_cancel(reason)` |
| `hr.leave` record rules (`hr_leave_rule_employee_*`) | owner, editable states | not applied | add the owner condition and allowed states to its own search |
| `hr.leave._unlink_if_correct_states` (`:1020-1034`) | non-officer may delete only `confirm`/`validate1`/`cancel`, not in the past | still applied (uses `env.user.has_group`, sudo keeps the user) | not used by the portal: a withdrawn request is cancelled, after a check of the owner and `state == 'confirm'` |
| `hr.expense.action_submit` (`hr_expense/models/hr_expense.py:1132-1146`) | caller is the expense employee | still applied (`env.user.employee_id`), depends on `env.company` | check owner and `state == 'draft'` first |
| `hr.expense` record rules | own draft only for write | not applied | check owner and `state == 'draft'` before any write or unlink |
| `ir.attachment._check_access` | linked record readable | not applied | only attach to an owned record; serve only through the ESS route |
| `mail.thread.message_post` access checks | write/post right on the record | not applied | fix `message_type`, `subtype_xmlid`, `author_id`; plain-text body |

## 5. Threats, mitigations and proving tests

Test names are the defaults each spec uses (class in `tests/test_<area>_security.py`, tagged
`post_install`, `-at_install`, `hpe_security`). Run all of them with
`make test TEST_TAGS=hpe_security`.

| # | Threat | Mitigation | Test that proves it |
|---|---|---|---|
| T1 | **IDOR**: Mona changes `/my/ess/time-off/<id>` (or any id in a URL or form) to Youssef's record | Owner condition inside the search; same 404 for "missing" and "not yours" (S-05) | `test_other_employee_<record>_is_404`: Youssef's id and a non-existent id both return 404 with identical body; POST on the other's id changes nothing |
| T2 | **RPC bypass** via `/web/dataset/call_kw` (`search_read`, `read`, `write`, `create`, `unlink`, `message_post`) as the portal employee | No ACL for `group_hpe_employee`; native ACLs do not cover portal users | `test_call_kw_<model>_denied`: `make_jsonrpc_request('/web/dataset/call_kw', ...)` as Mona on every model the spec touches returns an access error; same for Sara |
| T3 | **Mass assignment**: extra POST fields (`employee_id`, `state`, `payment_mode`, `wage`, `company_id`) | Allow-listed parameters only; server forces owner, state and company; no `**kw` into `create`/`write` (S-06) | `test_post_extra_fields_ignored`: POST with `employee_id=<Youssef>`, `state=validate` creates a record for Mona in the initial state |
| T4 | **Upload abuse**: huge files, executable or HTML disguised as PDF, SVG with script, path tricks in names | `validate_upload`: size limit (company setting, default 10 MB), MIME sniffed with `guess_mimetype` and checked against the allow-list (PDF, JPEG, PNG, WEBP), file name reduced to a safe base name without hidden characters that ends with the extension of the detected type, stored as `ir.attachment` linked server-side | `test_upload_too_large_rejected`, `test_upload_html_as_pdf_rejected`, `test_upload_svg_rejected`, `test_upload_filename_ends_with_its_type`, `test_upload_valid_pdf_linked_to_owned_record` |
| T5 | **Report printing via generic routes** `/report/pdf/<report>/<ids>` and `/report/download` | No ACL for the employee, so native reports raise `AccessError`; any project report checks owner and state in its `_get_report_values` (S-10); portal downloads use ESS routes | `test_generic_report_route_denied` (native `hr_expense.report_expense` on Mona's own expense returns an error for Mona); for each project report `test_report_values_check_owner_and_state` calling `_get_report_values` as another employee and in a wrong state; the contract PDF: `TestContractPdfSecurity.test_generic_report_routes`, `test_no_report_record`, `test_model_refuses_other_employees` |
| T6 | **Chatter leakage**: internal notes, tracking values, log notes, attachments of the record, other records' messages | `_hpe_portal_messages()` filter (comment + `mail.mt_comment` + not internal); attachments only from those messages; source allow-list; owner check (S-09) | `test_internal_note_not_visible`, `test_tracking_not_visible`, `test_record_attachment_not_downloadable`, `test_message_attachment_downloadable_by_owner_only`, `test_unknown_source_key_404` |
| T7 | **Generic chatter and content routes**: `/mail/chatter_fetch`, `/portal/chatter_init`, `/web/content/<id>` | No read access on the records, no `access_token` issued for them | `test_chatter_fetch_denied`, `test_web_content_attachment_denied` (Mona cannot fetch an attachment of her own leave through `/web/content`) |
| T8 | **GPS spoofing** (DevTools override, fake-GPS apps) | Cannot be prevented in a browser. Server checks ranges, accuracy, freshness and radius; stores coordinates, distance, IP and browser for audit; documentation and UI never claim proof of presence (constitution VII) | `test_out_of_range_coordinates_rejected`, `test_low_accuracy_rejected`, `test_stale_position_rejected`, `test_outside_radius_rejected`; quickstart documents spoofing explicitly |
| T9 | **Replay / double submit**: double tap, resent POST, two tabs | Employee row lock before reading the open attendance; explicit `action` compared with the current state; native single-open-attendance constraint; forms are POST-redirect-GET; catalog submit is idempotent on state | `test_double_check_in_creates_one_attendance` (two sequential calls with `action=check_in`), `test_check_out_without_open_attendance_rejected`, `test_resubmit_same_request_no_duplicate` |
| T10 | **Cross-company**: Ahmed (KSA) sees Cairo data or types | Employee resolved in `env.company`; configuration filtered by the employee's company; global company rules on new models | `test_other_company_types_not_listed`, `test_other_company_record_404` |
| T11 | **CSRF** on state changes | `type='http'` POST routes with CSRF enabled; no state change on GET or on `type='jsonrpc'` | `test_post_without_csrf_rejected` (HTTP 400, nothing created) |
| T12 | **Non-employee portal user** (Sara) and **anonymous** visitors | `group_hpe_employee` + `hpe_portal_enabled` required; `auth='user'` | `test_portal_user_without_group_gets_nothing` (redirect to `/my`, no card on `/my`), `test_anonymous_redirected_to_login` |
| T13 | **XSS** through message bodies, reasons, descriptions | Plain text from the employee converted with `plaintext2html`; templates use `t-out` (escaped); HTML fields sanitized by the ORM | `test_script_in_message_is_escaped` |
| T14 | **Error leakage** (`str(e)`, tracebacks, SQL errors in responses or URLs) | Fixed messages; `?hpe_notice=<code>` only; details only in the server log (S-12) | `test_error_message_is_fixed_text` (force a `ValidationError` and assert the response contains only the fixed message) |
| T15 | **Wage exposure** | Hidden unless `hpe_show_wage`; only on the contract page and in its PDF (S-11) | `test_wage_hidden_by_default`, `test_wage_never_on_dashboard`, `TestContractPdf.test_wage_follows_the_setting` |
| T16 | **Privilege escalation through grant**: officer grants an internal user or grants himself manager rights | Grant only adds `group_hpe_employee` (and `base.group_portal` for a new user); never touches other groups; only officers may call it | `test_grant_adds_only_employee_group`, `test_employee_cannot_call_grant` |

Shared test helpers (spec 002, `addons/hr_portal_eg/tests/common.py`): a base class creating the
personas with `new_test_user` (never demo data), and assertions
`assertHpeNotFound(url, method="GET", data=None)`,
`assertCallKwDenied(login, model, method, args)`, `assertRedirectsToLogin(url)`.

## 6. Privacy and location data

| Data | Where | Who can see it | Retention |
|---|---|---|---|
| Latitude, longitude of accepted check-in/out | `hr.attendance.in_latitude`, `in_longitude`, `out_latitude`, `out_longitude` (native) | Attendance officers/managers (native), never other employees; the employee sees only the matched location name and the distance | Company setting `hpe_location_retention_days` (default `180`; `0` = keep as long as the attendance) |
| Matched work location and distance | `hpe_in_work_location_id`, `hpe_in_distance_m`, `hpe_out_*` | Same | Same as the attendance |
| Location text and IP address | `in_location`, `in_ip_address`, `out_*` (native) | Attendance officers | Same as coordinates |
| Browser | `in_browser`, `out_browser` (native) | Attendance officers | Same as the attendance (kept by the cleanup, gap G-L1-120) |
| Accuracy of accepted check-in/out | `hpe_in_accuracy_m`, `hpe_out_accuracy_m` (spec 004, FR-010) | Attendance officers | Same as coordinates (gap G-L1-120) |
| Position timestamp | Request only, not stored | n/a | n/a |
| Rejected attempts | Not stored in releases 1.0 to 3.0 (only a server log line without coordinates) | n/a | n/a |

Rules:

- Location is read only on a button press (constitution VII); no background reading.
- When `hpe_location_retention_days > 0`, a daily scheduled action (spec 004) clears the
  coordinates, location text, IP address and accuracy of attendances older than the period, keeping
  times, mode, browser, the matched location and the distance (gap G-L1-120). The default is 180
  days; `0` keeps everything with the attendance (gap G-GEN-009).
- The quickstart and the Apps Store description state that browser GPS can be faked.
- The profile page shows the employee's own private data only if spec 003 lists the field; no
  colleague's private data is ever shown.

## 7. Security checklist for every spec (S-13)

- [ ] Employee A gets 404 on every URL and POST that names employee B's record.
- [ ] Sara (portal, not employee) is redirected from every `/my/ess` URL and sees no ESS card.
- [ ] Anonymous requests to every `/my/ess` URL are redirected to `/web/login`.
- [ ] `call_kw` on every model the spec touches is denied for the employee and for Sara.
- [ ] Every state-changing route rejects a request without CSRF token.
- [ ] Extra POST fields are ignored (owner, state, company forced).
- [ ] Every upload path rejects oversize and wrong-type files.
- [ ] Chatter shows only public comments and their attachments (from spec 008 on).
- [ ] One cross-company case (Ahmed) is covered.
- [ ] The plan's sudo inventory matches `grep -rn "sudo(" addons/<addon>`.
- [ ] No row in any `ir.model.access.csv` names `base.group_portal` or `group_hpe_employee`
      (unless the plan justifies a read-only exception).
