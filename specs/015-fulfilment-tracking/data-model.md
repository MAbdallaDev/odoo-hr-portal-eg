# Data Model: Fulfilment, tracking and conversation

Addon `hr_portal_eg_request`. This spec adds fields to `hr.portal.request` (defined by 013 and 014),
activity types, one wizard field, views and one record-rule change. No new table except one
relation table. Names are final (design notes §3.4, §4, §9, §10).

## 1. Fields added to `hr.portal.request`

File `addons/hr_portal_eg_request/models/hr_portal_request_fulfilment.py`, class
`HrPortalRequestFulfilment(models.Model)` with `_inherit = 'hr.portal.request'` (extension file, no
`_name`).

Module constants of the same file:

```text
HPE_CLOSED_STATES = ('approved', 'done', 'refused', 'cancelled')
HPE_TEXT_MAX = 2000        # resolution, blocked reason, cancel reason, decision comment
HPE_EMPLOYEE_CANCEL_STATES = {   # policy -> states (besides draft and returned) where the employee may cancel
    'never': (),
    'before_decision': ('submitted',),
    'before_final_approval': ('submitted', 'in_approval'),
    'before_done': ('submitted', 'in_approval', 'approved', 'in_fulfilment'),
}
HPE_OFFICER_CANCEL_STATES = ('submitted', 'in_approval', 'returned', 'in_fulfilment')
```

Class attribute (defined here unless 013 already defined it; search the file first):

```text
_HPE_PORTAL_STATUS = {'draft': 'draft', 'submitted': 'pending', 'in_approval': 'pending',
    'returned': 'returned', 'approved': 'approved', 'in_fulfilment': 'approved', 'done': 'done',
    'refused': 'refused', 'cancelled': 'cancelled'}
```

| Field | Type | Attributes |
|---|---|---|
| `fulfilment_user_ids` | Many2many `res.users` | relation `hr_portal_request_fulfilment_user_rel`, columns `request_id`, `user_id`; `copy=False`; `readonly=True`; `domain=[('share', '=', False)]`; string "Fulfilment Team"; written only by `_hpe_start_fulfilment` and `_hpe_resume_fulfilment` (protected field) |
| `is_fulfilment_member` | Boolean | `compute='_compute_is_fulfilment_member'`, `search='_search_is_fulfilment_member'`, not stored; true when `self.env.user in record.fulfilment_user_ids` |
| `fulfilment_blocked` | Boolean | `copy=False`, `tracking=True`, `readonly=True`, string "Fulfilment Blocked" |
| `fulfilment_issue` | Text | `copy=False`, `readonly=True`, string "Fulfilment Issue", help "Internal. Never shown to the employee." |
| `resolution` | Text | `copy=False`, `readonly=True`, string "Result Message", help "Public message sent to the employee when the request is done." |
| `closed_date` | Datetime | `copy=False`, `readonly=True`, string "Closed On" |
| `portal_status` | Selection | `[('draft', 'Draft'), ('pending', 'Pending'), ('returned', 'Returned'), ('approved', 'Approved'), ('refused', 'Refused'), ('done', 'Done'), ('cancelled', 'Cancelled')]`, `compute='_compute_portal_status'`, not stored, depends `state`; value `_HPE_PORTAL_STATUS.get(state)` |

`fulfilment_user_ids`, `fulfilment_blocked`, `fulfilment_issue`, `resolution`, `closed_date` are in
`_HPE_PROTECTED_FIELDS` (013): a write by a non-superuser raises `AccessError`. All writes of this
spec go through `self.sudo().write(...)` inside the business methods with the comment
`# sudo: protected fields are written only by this business method after its own checks`.

SQL constraints (`models.Constraint`):

| Name | Definition | Message |
|---|---|---|
| `_closed_date_consistency` | `CHECK (closed_date IS NULL OR state IN ('approved', 'done', 'refused', 'cancelled'))` | "A request that is not closed cannot have a closing date." |
| `_blocked_only_in_fulfilment` | `CHECK (NOT fulfilment_blocked OR state IN ('in_fulfilment', 'cancelled'))` | "Only a request in fulfilment can be blocked." |

(`cancelled` is allowed with the blocked flag so that cancelling a blocked request does not need to
clear it; `_hpe_apply_cancel` keeps the flag for history.)

### 1.1 `closed_date` maintenance (write hook)

Override `write(self, vals)` in `hr_portal_request_fulfilment.py`:

```text
if 'state' in vals and 'closed_date' not in vals:
    if vals['state'] in HPE_CLOSED_STATES: vals = dict(vals, closed_date=fields.Datetime.now())
    else: vals = dict(vals, closed_date=False)
return super().write(vals)
```

Reason: 014 moves requests to `approved`, `refused` without knowing this field; the hook keeps one
rule for every caller (G-L3-061). The protected-field check of 013 runs inside `super().write()`.

### 1.2 Tracking

`state` and `fulfilment_blocked` are tracked (013 sets `tracking=True` on `state`). Tracking
messages are notifications (`message_type = 'notification'`), never visible to the employee
(`_hpe_portal_messages()` keeps only `comment`).

## 2. Activity types (file `addons/hr_portal_eg_request/data/mail_activity_type_data.xml`, `noupdate="1"`)

014 creates `mail_act_hpe_request_approval`. This spec appends two records (same file):

| XML id | `name` | `summary` | `icon` | `res_model` | `delay_count` | `category` |
|---|---|---|---|---|---|---|
| `mail_act_hpe_request_fulfilment` | "Request to fulfil" | "Fulfil request" | `fa-wrench` | `hr.portal.request` | 2 | `default` |
| `mail_act_hpe_request_blocked` | "Request blocked in fulfilment" | "Fulfilment blocked" | `fa-exclamation-triangle` | `hr.portal.request` | 1 | `default` |

`res_model` is set with `<field name="res_model">hr.portal.request</field>` (a selection field; the
value must be the model name, as in `hr_holidays/data/mail_activity_type_data.xml:5-10`). Activities
are scheduled with `activity_schedule(xmlid, date_deadline, summary, note, user_id=...)`
(`mail/models/mail_activity_mixin.py:373`), which sets `automated = True`.

## 3. Wizard field (`hr.portal.request.decision.wizard`, 014)

File `addons/hr_portal_eg_request/wizard/hr_portal_request_decision_wizard.py` (014, modified):

| Field | Type | Attributes |
|---|---|---|
| `comment_help` | Char | `compute='_compute_comment_help'`, depends `decision`; translated explanation shown above the text box |

Values of `comment_help`:

| `decision` | Text |
|---|---|
| `refuse` | "The employee will see this comment." (014) |
| `return` | "The employee will see this comment and can correct and resubmit the request." (014) |
| `fulfil_done` | "The employee will receive this message by email and on the request page." |
| `fulfil_blocked` | "Internal: only HR and the team see this. The employee is not notified." |
| `officer_cancel` | "The employee will receive this reason by email and on the request page." |

If 014 already added `comment_help` with the first two values, add the other three.

## 4. State machine additions (full machine in design notes §6)

| From | To | Method | Guard |
|---|---|---|---|
| `submitted`, `in_approval` | `in_fulfilment` | `_hpe_start_fulfilment()` (from `_hpe_finalize_approval`) | `type_id.fulfilment_mode != 'none'` |
| `in_fulfilment` | `done` | `_hpe_fulfil_done(resolution)` | member, not blocked |
| `in_fulfilment` | `in_fulfilment` (blocked on) | `_hpe_fulfil_blocked(reason)` | member, not blocked |
| `in_fulfilment` (blocked) | `in_fulfilment` (blocked off) | `_hpe_resume_fulfilment()` | officer, blocked |
| `draft`, `returned` | `cancelled` | `_hpe_cancel_by_employee(employee)` | owner |
| `submitted`, `in_approval`, `approved`, `in_fulfilment` | `cancelled` | `_hpe_cancel_by_employee(employee)` | owner and policy |
| `submitted`, `in_approval`, `returned`, `in_fulfilment` | `cancelled` | `_hpe_officer_cancel(reason)` | officer |

## 5. Access rights

No new ACL row (models already covered by 013/014). `hr.portal.request.decision.wizard`: existing
row `base.group_user 1,1,1,0` (014).

## 6. Record rule change (`security/hr_portal_request_security.xml`, file created by 014, modified here)

014 cannot reference `fulfilment_user_ids` before this spec defines it. This spec replaces the
domain of `hr_portal_request_rule_involved` (group `base.group_user`) by the full domain of design
notes §10:

```text
['|', '|',
 ('approval_ids', 'any', [('approver_user_ids', 'in', [user.id]), ('status', '!=', 'waiting')]),
 ('approval_ids.decided_by_id', '=', user.id),
 ('fulfilment_user_ids', 'in', [user.id])]
```

If 014 shipped the first two clauses only, add the third. `hr_portal_request_approval_rule_involved`
uses `[('request_id', 'any', <same domain>)]` and is updated the same way. Officer and company rules
are unchanged. No rule for `group_hpe_employee` or `base.group_portal`.

## 7. Views and menus (backend)

| XML id | File | Description |
|---|---|---|
| `hr_portal_request_view_form_fulfilment` | `views/hr_portal_request_fulfilment_views.xml` | inherits `hr_portal_request_view_form` (014): header buttons, "Fulfilment" page |
| `hr_portal_request_view_search_fulfilment` | same | inherits `hr_portal_request_view_search`: filters `filter_in_fulfilment`, `filter_blocked`, `filter_to_fulfil`, `filter_closed` |
| `hr_portal_request_view_list_fulfilment` | same | list for "To Fulfil" (name, employee, type, state, `fulfilment_blocked`, activity date) |
| `action_hpe_request_to_fulfil` | same | window action, domain `[('state', '=', 'in_fulfilment')]`, context `{'search_default_filter_to_fulfil': 1}` |
| `menu_hpe_request_to_fulfil` | `views/hr_portal_request_menus.xml` (014, modified) | "To Fulfil", parent `menu_hpe_request_root`, sequence 20, groups `base.group_user` |

Form header buttons (all `type="object"`, shown by `invisible`, enforced again in Python):

| Button | `name` | `invisible` |
|---|---|---|
| Mark done | `action_open_done_wizard` | `state != 'in_fulfilment' or fulfilment_blocked or not is_fulfilment_member` |
| Cannot fulfil | `action_open_blocked_wizard` | same |
| Resume fulfilment | `action_resume_fulfilment` | `state != 'in_fulfilment' or not fulfilment_blocked` and groups `hr_portal_eg.group_hpe_officer` |
| Cancel request | `action_open_cancel_wizard` | `state not in ('submitted', 'in_approval', 'returned', 'in_fulfilment')` and groups `hr_portal_eg.group_hpe_officer` |

Page "Fulfilment" (visible when `fulfilment_mode` of the type is not none or the state is closed):
`fulfilment_user_ids` (widget `many2many_tags`), `fulfilment_blocked`, `fulfilment_issue` (visible
when `fulfilment_blocked`), `resolution`, `closed_date`.

"To Fulfil" shows requests where the user is a member (the record rule `involved` gives members
access; officers have the officer rule). Filter `filter_to_fulfil`: `[('is_fulfilment_member',
'=', True), ('state', '=', 'in_fulfilment')]`.

## 8. Portal templates (new file `views/portal_request_tracking_templates.xml`)

| Template id | Purpose |
|---|---|
| `portal_hpe_request_timeline` | the timeline, called with `timeline` (dict, see methods §`_hpe_portal_timeline`) |
| `portal_hpe_request_chat` | conversation block: wraps the 008 block `hr_portal_eg.portal_hpe_chatter` |
| `portal_hpe_request_cancel_modal` | confirmation modal and POST form of the cancel button |
| `portal_hpe_request_detail_tracking` | `inherit_id="hr_portal_eg_request.portal_hpe_request_detail"`: adds the three blocks and the result block (xpaths in `plan.md`) |

## 9. Demo data

None new. The demo types of 012 already contain fulfilment (`hpe_request_type_it_access` with
Omar, `hpe_request_type_employment_letter` with the officer group). Quickstart uses them.
