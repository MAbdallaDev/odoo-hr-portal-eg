# Methods: Multi-level approval engine

All methods are on `hr.portal.request` (file `models/hr_portal_request_engine.py`,
`_inherit = 'hr.portal.request'`) unless another model is named. Methods starting with `_` cannot be
called over RPC (`odoo/odoo/service/model.py:45-68`). Public methods (`action_*`) are the only ones
RPC can reach; each re-checks permission itself, never trusting the button visibility.

Fixed messages (all translated with `_()`; user-facing errors never contain `str(exception)`):

| Code | Exception | Text |
|---|---|---|
| `MSG_FORBIDDEN` | `AccessError` | "You are not allowed to perform this action on this request." |
| `MSG_STATE` | `UserError` | "This request is no longer waiting for this action. Reload the page." |
| `MSG_LOCK` | `UserError` | "This request is being updated by someone else. Reload the page and try again." |
| `MSG_COMMENT` | `UserError` | "Please write a comment: the employee will see it." |
| `MSG_NO_APPROVER` | `UserError` | "This request cannot be submitted because no approver is available. Please contact HR." |
| `MSG_REASSIGN_USER` | `UserError` | "Choose an internal user who can access this company." |
| `MSG_REASSIGN_SELF` | `UserError` | "The requester cannot be the approver." |
| `MSG_REASSIGN_NONE` | `UserError` | "This request has no pending approval step." |
| `MSG_COMMENT_LONG` | `ValidationError` | "The comment cannot be longer than 2000 characters." |

Module constants in `hr_portal_request_engine.py`: `ACTIVITY_APPROVAL = 'hr_portal_eg_request.mail_act_hpe_request_approval'`,
`COMMENT_MAX = 2000`, `DECIDING_STATES = ('submitted', 'in_approval')`.

## A. Public methods (RPC-callable buttons)

### `action_approve(self)`

- **Inputs**: one request. **Caller**: the Approve button of the request form (current approver).
- **Steps**: `ensure_one()`; `_hpe_lock()`; `invalidate_recordset()`; `_hpe_check_can_decide(self.env.user)`;
  `self.sudo()._hpe_decide('approved', False)` (sudo: the engine writes protected fields and
  lines; the user was just verified, `self.env.user` stays the decider).
- **Returns**: `True` (the form reloads). **Raises**: `AccessError` `MSG_FORBIDDEN`,
  `UserError` `MSG_STATE` / `MSG_LOCK`.
- **Side effects**: see `_hpe_decide`.

### `action_open_refuse_wizard(self)` / `action_open_return_wizard(self)`

- One request. Run `_hpe_check_can_decide(self.env.user)` (no lock), then return the window action
  `{'type': 'ir.actions.act_window', 'name': <Refuse request | Return request>,
  'res_model': 'hr.portal.request.decision.wizard', 'view_mode': 'form', 'target': 'new',
  'context': {'default_request_id': self.id, 'default_decision': 'refuse' | 'return'}}`.
- Raises as `action_approve`.

### `action_refuse(self, comment)` / `action_return(self, comment)`

- **Inputs**: `comment` str (required). **Caller**: `hr.portal.request.decision.wizard.action_confirm()`
  (and RPC: the checks are inside, so direct calls are safe).
- **Steps**: `ensure_one()`; `comment = (comment or '').strip()`; if empty `UserError` `MSG_COMMENT`;
  if longer than `COMMENT_MAX` `ValidationError` `MSG_COMMENT_LONG`; `_hpe_lock()`;
  `invalidate_recordset()`; `_hpe_check_can_decide(self.env.user)`;
  `self.sudo()._hpe_decide('refused' | 'returned', comment)`.
- **Returns**: `True`.

### `action_open_reassign_wizard(self)`

- One request; caller must be an officer (`has_group('hr_portal_eg.group_hpe_officer')`) else
  `AccessError` `MSG_FORBIDDEN`; the request must have a pending line (`current_approval_id`) else
  `UserError` `MSG_REASSIGN_NONE`. Returns the window action for
  `hr.portal.request.reassign.wizard` (`target: 'new'`, context `default_request_id`).

## B. Private engine methods

### `_hpe_lock(self)`

- `self.ensure_one()`; `self.lock_for_update()` (`odoo/odoo/orm/models.py:5583`: `SELECT ... FOR
  UPDATE SKIP LOCKED`; raises `LockError` when the row is locked by another transaction, it does
  not wait). Catch `LockError` and raise `UserError(MSG_LOCK)`. Called at the start of every
  decision, reassignment and (spec 013) submission.
- No return value. The caller must `invalidate_recordset()` afterwards because the cache may hold a
  state that changed in a transaction that committed before the lock was taken.

### `_hpe_check_can_decide(self, user)`

- **Returns** the pending approval line (sudo) when `user` may decide now; otherwise raises:
  1. `AccessError` `MSG_FORBIDDEN` when `user` is the requester (`employee_id.sudo().user_id`);
  2. `AccessError` when `user` is in no line's `approver_user_ids` with status other than
     `waiting` (not involved);
  3. `UserError` `MSG_STATE` when `state` not in `DECIDING_STATES` or there is no pending line;
  4. `AccessError` when `user` is not in the pending line's `approver_user_ids`.
- Pure read; uses `self.sudo()` for the lines because the caller may only read part of the data.

### `_hpe_hr_officer_users(self)`

- Returns `self.env.ref('hr_portal_eg.group_hpe_officer').sudo().all_user_ids` (users of the group
  and of groups implying it: `group_hpe_manager`). Not filtered. (`sudo` comment: "reading group
  membership for approver resolution").

### `_hpe_eligible_approver_users(self, users)`

- **Inputs**: `res.users` recordset. **Returns** the subset with `user.active` and `user._is_internal()`
  and `self.company_id in user.company_ids` (`odoo/odoo/addons/base/models/res_users.py:1171`, `247`).
  The requester is NOT removed here (the resolver needs to know whether the requester was present).

### `_hpe_resolve_step_approvers(self, step)`

- **Inputs**: one `hr.portal.request.type.step` (sudo allowed). `self` one request with `employee_id`.
- **Returns**: `(users, status, note)`: `users` a `res.users` recordset (never containing the
  requester), `status` in `'waiting'` or `'skipped'`, `note` a translated str or `False`.
- **Algorithm** (employee read with `sudo()`, comment "approver resolution reads manager records
  the requester may not read"):
  1. raw users by `step.approver_kind`:
     `direct_manager`: `employee.parent_id.user_id` only when `employee.parent_id.active`, reason if
     empty: "the employee has no manager" (no `parent_id`), "the manager is archived", "the manager
     has no user";
     `department_manager`: `employee.department_id.manager_id.user_id` (same checks; reasons "the
     employee has no department", "the department has no manager", ...);
     `hr_officers`: `_hpe_hr_officer_users()`;
     `user`: `step.user_id`;
     `group`: `step.group_id.sudo().all_user_ids` (empty reason "the approver group has no
     eligible user").
  2. `eligible = _hpe_eligible_approver_users(raw)`; reason when `raw` non-empty and `eligible`
     empty: "the approver is archived, not an internal user or has no access to this company".
  3. `requester_user = employee.user_id`; `was_requester = requester_user in eligible`;
     `eligible -= requester_user`.
  4. If `eligible`: return `(eligible, 'waiting', False)`.
  5. If `was_requester` and `step.skip_if_requester`: return `(empty, 'skipped',
     _("Skipped: the approver is the requester."))`.
  6. Fallback: `officers = _hpe_eligible_approver_users(_hpe_hr_officer_users()) - requester_user`.
     If `officers`: return `(officers, 'waiting', _("Fallback to HR officers: %(reason)s.",
     reason=reason))` where `reason` is the specific reason found above or "the approver is the
     requester" when `was_requester`.
  7. Else raise `UserError(MSG_NO_APPROVER)`.
- Skip rule detail: only `was_requester` triggers skip; an empty raw set never skips.
- Side effects: none.

### `_hpe_start_approval(self)`

- Replaces the empty hook of spec 013 (called by `_hpe_submit()` after it has locked the request,
  checked eligibility, set `state = 'submitted'` and `submitted_date`). `self` one request in state
  `submitted`; the caller runs in a sudo environment (the method begins with `self = self.sudo()`
  when `not self.env.su`, comment "engine writes protected fields").
- **Steps**: (1) if `state != 'submitted'` raise `UserError(MSG_STATE)`; (2) `approval_round += 1`;
  (3) for each step of `type_id.step_ids` in order call `_hpe_resolve_step_approvers(step)` (any
  `UserError` aborts the whole submission, rolled back by the caller's transaction);
  (4) create one `hr.portal.request.approval` per step: `approval_round`, `sequence=step.sequence`,
  `step_id`, `name=step._hpe_label()`, `approver_kind`, `approver_user_ids=[Command.set(ids)]`,
  `status` from the resolver, `resolution_note=note`; (5) set the first line whose status is
  `waiting` to `pending`; (6) post the internal note "Approval started (round %(round)s)." and one
  internal note per fallback or skip note; (7) if a pending line exists call
  `_hpe_schedule_approval_activities(line)` else (all skipped) post "Approved automatically: every
  step was skipped." and call `_hpe_finalize_approval()`.
- **Returns**: `None`. **Raises**: `UserError(MSG_NO_APPROVER)`, `UserError(MSG_STATE)`.

### `_hpe_schedule_approval_activities(self, approval)`

- For each user in `approval.approver_user_ids` call
  `self.activity_schedule(ACTIVITY_APPROVAL, date_deadline=today + type.approval_deadline_days,
  summary=_("Approve request %(ref)s", ref=self.name), note=<employee name and type name, escaped>,
  user_id=user.id)` (`odoo/addons/mail/models/mail_activity_mixin.py:373`). `today` is
  `fields.Date.context_today(self)`.

### `_hpe_close_activities(self, xmlid, done_user=None, feedback=None)`

- Closes the automated activities of type `xmlid` on `self`: if `done_user` is given,
  `activity_feedback([xmlid], user_id=done_user.id, feedback=feedback)` first (marks that user's
  to-do done, posting the feedback as an internal note), then `activity_unlink([xmlid])` for all
  remaining ones (`mail_activity_mixin.py:475`, `491`). Never raises when there is none.

### `_hpe_decide(self, decision, comment)`

- **Inputs**: `decision` in `'approved'`, `'refused'`, `'returned'`; `comment` str or False.
  **Callers**: `action_approve`, `action_refuse`, `action_return` only, after `_hpe_lock()` and
  `_hpe_check_can_decide()`. `self` is a sudo record; the decider is `self.env.user` (sudo keeps the
  user, `odoo/odoo/orm/models.py:5973`).
- **Steps**: (1) re-run `line = self._hpe_check_can_decide(self.env.user)` (defence in depth, no
  harm when repeated); (2) validate `decision` (else `ValueError`: programming error) and the comment
  rules (required for refused/returned, `COMMENT_MAX`); (3) write the line: `status`, `decided_by_id`,
  `decided_at = fields.Datetime.now()`, `comment`; (4) close the activities with
  `_hpe_close_activities(ACTIVITY_APPROVAL, done_user=user, feedback=comment)`; (5) by decision:
  - `approved`: if a later line of the same round has status `waiting` -> `state = 'in_approval'`
    and `_hpe_activate_next_step()`; else `_hpe_finalize_approval()`.
  - `refused`: `_hpe_cancel_open_approvals(None)` (remaining lines `cancelled`), `state='refused'`,
    `closed_date = now`.
  - `returned`: `_hpe_cancel_open_approvals(None)`, `state='returned'`.
  (6) post the internal note; (7) call `_hpe_on_decision(line, decision)`.
- **Returns**: the decided line. **Raises**: as `_hpe_check_can_decide`.

### `_hpe_activate_next_step(self)`

- Sets the first `waiting` line of the current round to `pending` and calls
  `_hpe_schedule_approval_activities(line)`. Skipped lines are never waiting, so they are passed
  over. Raises nothing; does nothing when no waiting line is left (the caller checks).

### `_hpe_finalize_approval(self)`

- Called when no waiting line is left. Steps: `self._hpe_behaviour_on_approved()` (hook of spec 013's
  contract: core no-op, bridges 016/017 override; an exception rolls back the whole decision);
  then if `type_id.fulfilment_mode == 'none'`: `state='approved'`, `closed_date=now`; else
  `self._hpe_start_fulfilment()`.
- Returns `None`.

### `_hpe_start_fulfilment(self)` (stub in 014, real in 015)

- 014 stub: `write({'state': 'in_fulfilment'})` and post the internal note "Fulfilment started."
  No activity, no team (the stub exists so the state machine is complete; spec 015 task replaces the
  body with: copy fulfilment users, schedule the fulfilment activities, notify the employee). A test
  of 014 asserts only the state; 015 replaces that test.

### `_hpe_cancel_open_approvals(self, note)`

- Sets every line of the request with status `waiting` or `pending` to `cancelled` (with
  `resolution_note=note` when given) and removes the approval to-dos
  (`_hpe_close_activities(ACTIVITY_APPROVAL)`). Callers: `_hpe_decide` (refuse, return), spec 015
  cancellation. Does not change `state`.

### `_hpe_reassign(self, user, reason)`

- **Inputs**: `user` one `res.users`; `reason` non-blank str. **Caller**: reassign wizard only.
- **Steps**: `_hpe_lock()`; `invalidate_recordset()`; caller must be an officer else `AccessError`
  `MSG_FORBIDDEN`; pending line must exist (`MSG_REASSIGN_NONE`); `user != requester user`
  (`MSG_REASSIGN_SELF`); `_hpe_eligible_approver_users(user)` non-empty (`MSG_REASSIGN_USER`);
  set the line's `approver_user_ids = [Command.set([user.id])]`, append to `resolution_note`
  "Reassigned by %(officer)s: %(reason)s"; `_hpe_close_activities(ACTIVITY_APPROVAL)`;
  `_hpe_schedule_approval_activities(line)`; internal note. Runs on `self.sudo()`.
- Returns the line.

### `_hpe_on_decision(self, approval, decision)`

- Empty extension point (no-op, returns `None`). Spec 015 overrides it (calling `super()`) to notify
  the employee on `refused` and `returned` with the public comment and on the final approval.
  Runs inside the decision transaction.

### Compute and search methods

`_compute_current_approval`, `_compute_is_current_approver`, `_search_is_current_approver`
(`data-model.md` section 2). `_compute_current_approval` picks the line with `status == 'pending'`
(there is at most one: Python constraint `_check_single_pending` on the request, message "A request
cannot have two pending approval steps.").

## C. Wizard methods

### `hr.portal.request.decision.wizard.action_confirm(self)`

- `self.ensure_one()`; `request = self.request_id` (in the user's environment, so record rules and
  ACL apply); `method = self._hpe_decision_methods().get(self.decision)`; if `None` raise
  `UserError(_("This action is not available."))`. `_hpe_decision_methods()` returns
  `{'refuse': 'action_refuse', 'return': 'action_return'}` in 014; spec 015 extends it with
  `fulfil_done`, `fulfil_blocked`, `officer_cancel`. Calls `getattr(request, method)(self.comment)`,
  returns `{'type': 'ir.actions.act_window_close'}`. All permission and state checks are those of
  the called public method.

### `hr.portal.request.reassign.wizard.action_confirm(self)`

- `self.ensure_one()`; calls `self.request_id.sudo()._hpe_reassign(self.user_id, self.reason)` and
  returns `{'type': 'ir.actions.act_window_close'}`. `sudo` comment: "the engine writes lines;
  the officer check is inside `_hpe_reassign` and uses `self.env.user`, which `sudo()` keeps". A
  non-officer who creates the wizard by RPC and confirms it gets `AccessError` `MSG_FORBIDDEN`.

## D. Extension points consumed from other specs

| Hook | Defined in | Used by 014 |
|---|---|---|
| `_hpe_submit()`, `_hpe_check_submittable()` | 013 | 013 calls `_hpe_start_approval()` |
| `_hpe_behaviour_on_approved()` | 013 contract, bridges override | `_hpe_finalize_approval()` |
| `_hpe_protected_fields()` | 013 | engine writes under `sudo()` |
| `_hpe_on_decision()`, `_hpe_cancel_open_approvals()`, `_hpe_decision_methods()` | 014 | spec 015 |
