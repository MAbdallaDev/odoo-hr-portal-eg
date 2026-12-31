# Data Model: Multi-level approval engine

Addon `hr_portal_eg_request`. Names are final (they come from the release 1.2 design and are used by
specs 015-017). No field is added to a native Odoo model.

## 1. New model `hr.portal.request.approval`

File `addons/hr_portal_eg_request/models/hr_portal_request_approval.py`, class
`HrPortalRequestApproval(models.Model)`.

- `_name = 'hr.portal.request.approval'`
- `_description = 'Employee Portal Request Approval Line'`
- `_order = 'request_id, approval_round, sequence, id'`
- No `mail.thread` (history is logged on the request).
- Created and changed only by the engine on `sudo()` (no create/write/unlink ACL for anybody).

| Field | Type | Attributes |
|---|---|---|
| `request_id` | Many2one `hr.portal.request` | `required=True`, `ondelete='cascade'`, `index=True` |
| `company_id` | Many2one `res.company` | `related='request_id.company_id'`, `store=True`, `index=True` |
| `approval_round` | Integer | `required=True` (1 for the first submission) |
| `sequence` | Integer | `required=True` (copied from the step) |
| `step_id` | Many2one `hr.portal.request.type.step` | `ondelete='set null'` |
| `name` | Char | `required=True` (snapshot of `step._hpe_label()`), string "Step" |
| `approver_kind` | Selection `APPROVER_KINDS` | `required=True` (imported from `hr_portal_request_type_step.py`) |
| `approver_user_ids` | Many2many `res.users` | relation `hr_portal_request_approval_user_rel`, columns `approval_id`, `user_id`, string "Approvers" |
| `approver_names` | Char | `compute='_compute_approver_names'` (not stored): names joined by ", ", for list views |
| `status` | Selection | `[('waiting', 'Waiting'), ('pending', 'Pending'), ('approved', 'Approved'), ('refused', 'Refused'), ('returned', 'Returned'), ('skipped', 'Skipped'), ('cancelled', 'Cancelled')]`, `required=True`, `default='waiting'`, `index=True` |
| `decided_by_id` | Many2one `res.users` | `ondelete='restrict'`, `readonly=True` |
| `decided_at` | Datetime | `readonly=True` |
| `comment` | Text | public comment of the decider (shown to the employee by spec 015) |
| `resolution_note` | Char | system note: fallback reason, skip reason, reassignment reason (internal, never shown to the employee) |

Constraints:

| Name | Kind | Definition / rule | Message |
|---|---|---|---|
| `_decision_consistency` | `models.Constraint` | `CHECK (status NOT IN ('approved', 'refused', 'returned') OR (decided_by_id IS NOT NULL AND decided_at IS NOT NULL))` | "A decided approval line needs the decider and the decision time." |
| `_check_comment_length` | `@api.constrains('comment')` | `len(comment) <= 2000` | "The comment cannot be longer than 2000 characters." |
| `_check_comment_required` | `@api.constrains('status', 'comment')` | status in `refused`, `returned` needs a non-blank comment | "Please write a comment: the employee will see it." |

Compute: `_compute_approver_names` depends on `approver_user_ids.name`.

Line life cycle (statuses):

```text
waiting --(previous line approved)--> pending --approve--> approved
                                         |--refuse--> refused       (remaining waiting lines -> cancelled)
                                         |--return--> returned      (remaining waiting lines -> cancelled)
                                         |--cancel (015) / reassign-no-change
(created as skipped when no human is needed)  skipped
waiting or pending --(request cancelled, refused, returned)--> cancelled
```

## 2. Fields added to `hr.portal.request` (spec 014)

File `addons/hr_portal_eg_request/models/hr_portal_request_engine.py`,
`_inherit = 'hr.portal.request'` (spec 013 owns `hr_portal_request.py`; the engine lives in its own
file to keep both files small). Names are those of the release 1.2 design.

| Field | Type | Attributes |
|---|---|---|
| `approval_ids` | One2many `hr.portal.request.approval` / `request_id` | `copy=False`, string "Approval Steps" |
| `approval_round` | Integer | `default=0`, `copy=False`, `readonly=True` (0 until first submission) |
| `current_approval_id` | Many2one `hr.portal.request.approval` | `compute='_compute_current_approval'` (the pending line, else empty), not stored |
| `is_current_approver` | Boolean | `compute='_compute_is_current_approver'`, `search='_search_is_current_approver'`, not stored; true when the current user is one of the pending line's approvers |
| `approver_summary` | Char | `compute='_compute_current_approval'`: names of the pending approvers, empty when none |
| `closed_date` | Datetime | `copy=False`, `readonly=True`; set when the request reaches a final state. Design §3.4 lists it under spec 015; 014 sets it, so 014 declares it and 015 repeats the identical declaration (harmless) |

Computes: `_compute_current_approval` depends on `approval_ids.status`, `approval_ids.approver_user_ids`,
`approval_ids.approval_round`; `_compute_is_current_approver` depends on `current_approval_id` and
the context user (`@api.depends_context('uid')`).

`_search_is_current_approver(operator, value)`: accepts only `=` / `!=` with a boolean; returns

```text
[('approval_ids', 'any', [('status', '=', 'pending'), ('approver_user_ids', 'in', [self.env.uid])])]
```

for "is current approver" and the `not any` form of the same for its negation. Other operators:
`NotImplementedError` is not used; raise `UserError(_("Unsupported search on this field."))`.

`state` values and `_HPE_PORTAL_STATUS` are defined by spec 013 (see its data model); this spec
changes `state` only through the transition methods (section 4).

Protected fields (spec 013 `_HPE_PROTECTED_FIELDS`) already contain `approval_ids`,
`approval_round`, `state`, `closed_date`; the engine writes them under `sudo()`.

## 3. Wizards (TransientModel)

### 3.1 `hr.portal.request.decision.wizard`

File `addons/hr_portal_eg_request/wizard/hr_portal_request_decision_wizard.py`.

| Field | Type | Attributes |
|---|---|---|
| `request_id` | Many2one `hr.portal.request` | `required=True`, `readonly=True`, `ondelete='cascade'` |
| `decision` | Selection | `[('refuse', 'Refuse'), ('return', 'Return to employee'), ('fulfil_done', 'Mark done'), ('fulfil_blocked', 'Cannot fulfil'), ('officer_cancel', 'Cancel request')]`, `required=True`, `readonly=True` |
| `comment` | Text | `required=True`, string "Comment", help "The employee will see this comment." (for `fulfil_blocked` and `officer_cancel` the help text of spec 015 applies: internal reason) |

Spec 014 uses `refuse` and `return`; the other values are used by spec 015, which adds the
view texts and the dispatch entries. `action_confirm()` is in `contracts/methods.md`.

### 3.2 `hr.portal.request.reassign.wizard`

File `addons/hr_portal_eg_request/wizard/hr_portal_request_reassign_wizard.py`.

| Field | Type | Attributes |
|---|---|---|
| `request_id` | Many2one `hr.portal.request` | `required=True`, `readonly=True`, `ondelete='cascade'` |
| `user_id` | Many2one `res.users` | `required=True`, string "New Approver", `domain="[('share', '=', False)]"` |
| `reason` | Text | `required=True` |

## 4. State machine (approval phase)

States of `hr.portal.request.state`: `draft`, `submitted`, `in_approval`, `approved`,
`in_fulfilment`, `done`, `refused`, `returned`, `cancelled` (selection defined by spec 013).

```text
draft ----------------------\                                 +--> refused   (final)
returned ----(resubmit)-----+--> submitted --approve(non-final)--> in_approval --approve(non-final)--> in_approval
                            |        |                                |
                            |        +--approve(final)----+           +--approve(final)--+
                            |        +--refuse------------+--> refused                   |
                            |        +--return------------+--> returned                  |
                            |                                                            v
                            +--> approved (all steps skipped, no fulfilment)     approved | in_fulfilment
```

| From | To | Method | Guard | Caller |
|---|---|---|---|---|
| (013) draft, returned | submitted | `_hpe_submit()` calls `_hpe_start_approval()` | 013 checks (state, eligibility, lock) | 013 portal create/update/submit routes |
| submitted | submitted | `_hpe_start_approval()` (first line made pending) | at least one non-skipped line | `_hpe_submit()` |
| submitted | approved / in_fulfilment | `_hpe_start_approval()` then `_hpe_finalize_approval()` | all lines skipped | `_hpe_submit()` |
| submitted, in_approval | in_approval | `_hpe_decide('approved', comment)` then `_hpe_activate_next_step()` | state in (`submitted`, `in_approval`); decider is an approver of the pending line; a later non-skipped line exists | `action_approve()` |
| submitted, in_approval | approved | `_hpe_decide('approved', ...)` then `_hpe_finalize_approval()` | as above; no later non-skipped line; `type.fulfilment_mode == 'none'` | `action_approve()` |
| submitted, in_approval | in_fulfilment | same, fulfilment configured: `_hpe_finalize_approval()` calls `_hpe_start_fulfilment()` | as above | `action_approve()` |
| submitted, in_approval | refused | `_hpe_decide('refused', comment)` | as above + non-blank comment | `action_refuse(comment)` |
| submitted, in_approval | returned | `_hpe_decide('returned', comment)` | as above + non-blank comment | `action_return(comment)` |
| submitted, in_approval | (same) | `_hpe_reassign(user, reason)` | caller is an officer; pending line exists; new user eligible and not the requester | `action_confirm()` of the reassign wizard |
| submitted, in_approval | cancelled | spec 015 `_hpe_cancel_by_employee()` / `_hpe_officer_cancel()` call `_hpe_cancel_open_approvals(note)` | owned by 015 | 015 |

Everything else (for example `approved`, `done`, `refused`, `returned`, `cancelled`, `draft`,
`in_fulfilment` as the source of an approval decision) is invalid and raises
`UserError("This request is no longer waiting for this action. Reload the page.")`.

`closed_date` (declared in section 2): set by `_hpe_decide('refused')` and
by `_hpe_finalize_approval()` when the request ends in `approved`.

## 5. Activity type (`data/mail_activity_type_data.xml`, `noupdate="1"`)

| XML id | Name | Summary | Icon | `res_model` | `delay_count` | Category |
|---|---|---|---|---|---|---|
| `mail_act_hpe_request_approval` | Request Approval | Request approval | `fa-check-square-o` | `hr.portal.request` | 2 | default |

The `res_model` is set by XML as `<field name="res_model">hr.portal.request</field>` (a selection
over models: the model must exist when the data loads, so the data file is loaded after the models,
which the manifest order guarantees). Spec 015 adds `mail_act_hpe_request_fulfilment` and
`mail_act_hpe_request_blocked` to the same file.

## 6. Access rights (rows added by this spec to `security/ir.model.access.csv`)

```csv
access_hr_portal_request_approval_user,hr.portal.request.approval user,model_hr_portal_request_approval,base.group_user,1,0,0,0
access_hr_portal_request_approval_officer,hr.portal.request.approval officer,model_hr_portal_request_approval,hr_portal_eg.group_hpe_officer,1,0,0,0
access_hr_portal_request_decision_wizard_user,hr.portal.request.decision.wizard user,model_hr_portal_request_decision_wizard,base.group_user,1,1,1,0
access_hr_portal_request_reassign_wizard_user,hr.portal.request.reassign.wizard user,model_hr_portal_request_reassign_wizard,base.group_user,1,1,1,0
```

Request ACL rows (`base.group_user` 1,0,0,0; officer 1,0,0,0; manager 1,0,0,1) belong to spec 013
(model creation). No row for `hr_portal_eg.group_hpe_employee`, `base.group_portal` or
`base.group_public` anywhere. Transient models have no unlink ACL need (vacuum cleans them).

## 7. Record rules (rows added to `security/hr_portal_request_security.xml`)

`<involved>` below is the domain text

```text
['|', '|',
 ('employee_id.user_id', '=', user.id),
 ('approval_ids', 'any', [('approver_user_ids', 'in', [user.id]), ('status', '!=', 'waiting')]),
 ('approval_ids', 'any', [('decided_by_id', '=', user.id)])]
```

(The design wrote `approval_ids.decided_by_id`; the `any` form is used because a dotted path on a
one2many in a rule is a join that is harder to reason about; the first term is added so an
internal employee can read their own requests in the backend). Spec 015 owns the field
`fulfilment_user_ids`: it replaces `domain_force` of this rule (same XML id, `<record id="hr_portal_request_rule_involved" ...>` in its own security file) by the same domain plus the extra term
`('fulfilment_user_ids', 'in', [user.id])` and one more leading `'|'`. Spec 014 must not reference that field.

| XML id | Model | Groups | Domain | Perms |
|---|---|---|---|---|
| `hr_portal_request_rule_involved` | `hr.portal.request` | `base.group_user` | `<involved>` | read, write, create, unlink (ACL decides what is possible) |
| `hr_portal_request_approval_rule_company` | `hr.portal.request.approval` | global | `[('company_id', 'in', company_ids)]` | all |
| `hr_portal_request_approval_rule_involved` | `hr.portal.request.approval` | `base.group_user` | `[('request_id', 'any', <involved>)]` | all |
| `hr_portal_request_approval_rule_officer` | `hr.portal.request.approval` | `hr_portal_eg.group_hpe_officer` | `[(1, '=', 1)]` | all |

Spec 013 owns `hr_portal_request_rule_company` (global) and `hr_portal_request_rule_officer`
(`[(1, '=', 1)]`, officers). Group rules of the same model are OR-ed, global rules are AND-ed with
them. `user` and `company_ids` are in the rule evaluation context
(`odoo/odoo/addons/base/models/ir_rule.py:41-50`). No rule names `base.group_portal`.

## 8. Chatter and tracking

- `state`, `type_id`, `employee_id` are tracked (declared by 013). Tracking messages are internal
  (subtype `mail.mt_note` or the model's tracked subtype) and never visible to the employee.
- Each decision posts an internal note: `message_post(body=..., message_type='comment',
  subtype_xmlid='mail.mt_note')` with the fixed template "<decider> approved/refused/returned step
  '<step>'." plus the comment when given.

## 9. Relations summary

```text
hr.portal.request 1 --- * hr.portal.request.approval * --- * res.users (approvers)
                                   |  * --- 0..1 res.users (decided_by)
                                   |  * --- 0..1 hr.portal.request.type.step (snapshot source)
hr.portal.request 1 --- * mail.activity (type mail_act_hpe_request_approval, one per pending approver)
```
