# Routes: Multi-level approval engine

## No HTTP route in this spec

Spec 014 adds **no controller and no portal route**. Approvers are internal users and work in the
backend (brief section 1). Everything below is backend UI or ORM calls through the standard
`/web/dataset/call_kw` endpoint (`auth='user'`, JSON-RPC, CSRF-protected by Odoo's web client),
which is why every public method re-checks permission itself (see `methods.md`).

Portal-facing consequences (implemented by 013 and 015, relying on this spec):

- The employee sees the state label, the timeline and the public comments of refuse/return only
  through `/my/ess/requests/catalog/<int:request_id>` (015). The engine stores the public comment in
  `hr.portal.request.approval.comment`; 015 reads it through a plain-value method, never exposing
  the line records or `resolution_note`.
- After a "Returned" decision the employee uses the 013 routes `/my/ess/requests/catalog/<id>/edit`
  (GET, POST); the POST calls `_hpe_submit()` which calls this spec's `_hpe_start_approval()`.
- A failure of the engine during submission (`MSG_NO_APPROVER`, `MSG_LOCK`, `MSG_STATE`) reaches the
  portal form as the fixed `UserError` text (013 re-renders the form with that text).

## Backend menus and window actions (all new, in `views/hr_portal_request_menus.xml`)

| XML id | Type | Label | Parent | Groups | Target |
|---|---|---|---|---|---|
| `menu_hpe_request_root` | menu | Requests | (root) | `base.group_user` | created by 012 |
| `menu_hpe_request_to_approve` | menu | To Approve | `menu_hpe_request_root` (sequence 10) | `base.group_user` | `action_hpe_request_to_approve` |
| `menu_hpe_request_all` | menu | All Requests | `menu_hpe_request_root` (sequence 30) | `hr_portal_eg.group_hpe_officer` | `action_hpe_request_all` |

(`menu_hpe_request_to_fulfil`, sequence 20, belongs to spec 015.)

| Action XML id | Model | View modes | Domain | Context | Notes |
|---|---|---|---|---|---|
| `action_hpe_request_to_approve` | `hr.portal.request` | `list,form` | `[('is_current_approver', '=', True)]` | `{'create': False}` | help text "Nothing is waiting for your decision." |
| `action_hpe_request_all` | `hr.portal.request` | `list,form` | none | `{'create': False, 'search_default_filter_active': 1}` | officers only |

`create: False` hides the "New" button: employees create requests in the portal only; the model has
no create ACL for users anyway.

## Views (file `views/hr_portal_request_views.xml`; `<list>`, not `<tree>`)

- `hr_portal_request_view_list`: columns `name`, `employee_id`, `type_id`, `category_id` (optional
  hide), `submitted_date`, `approver_summary`, `state` (badge decoration: `submitted`/`in_approval`
  info, `approved`/`done` success, `refused` danger, `returned` warning, `cancelled` muted),
  `company_id` (group `base.group_multi_company`), `activity_ids` (widget `list_activity`).
- `hr_portal_request_view_form`: header with the Approve button (`type="object"`
  `name="action_approve"` class `btn-primary`, `invisible="not is_current_approver"`), Refuse
  (`action_open_refuse_wizard`), Return to employee (`action_open_return_wizard`), Reassign approver
  (`action_open_reassign_wizard`, `groups="hr_portal_eg.group_hpe_officer"`,
  `invisible="not current_approval_id"`) and the statusbar
  `state` (`statusbar_visible="draft,submitted,in_approval,approved,in_fulfilment,done"`); the
  sheet shows the requester, type, dates, amount, quantity, item, location, description, attachments
  (all `readonly="1"`), a notebook page "Approval" with `approval_ids` (embedded list
  `hr_portal_request_approval_view_list`: `approval_round`, `sequence` handle off, `name`,
  `approver_names`, `status`, `decided_by_id`, `decided_at`, `comment`, `resolution_note`), the
  chatter (`mail.thread` + `activity_ids`). The buttons use `invisible` conditions only for
  convenience; permission is enforced in Python.
- `hr_portal_request_view_search`: search fields `name`, `employee_id`, `type_id`, `department_id`;
  filters `filter_to_approve` ("To approve by me": `[('is_current_approver', '=', True)]`),
  `filter_active` ("Open": `[('state', 'in', ['submitted', 'in_approval', 'approved', 'in_fulfilment'])]`),
  `filter_returned`, `filter_refused`, `filter_done`; group by `state`, `type_id`, `employee_id`,
  `company_id`.
- `hr_portal_request_approval_view_list`: the embedded list above (`create="0" edit="0" delete="0"`).
- Wizard forms in `wizard/hr_portal_request_wizard_views.xml`:
  `hr_portal_request_decision_wizard_view_form` (readonly `request_id`, `comment` required, buttons
  "Confirm" `action_confirm` class `btn-primary` and "Cancel" `special="cancel"`; the confirm button
  label changes by `decision` with two buttons shown by `invisible`: "Refuse" for `refuse`, "Return"
  for `return`), `hr_portal_request_reassign_wizard_view_form` (`request_id` readonly, `user_id`,
  `reason`).

## Error cases at the RPC boundary (summary)

| Caller | Call | Result |
|---|---|---|
| Portal user, customer, `group_hpe_employee` only | any call on `hr.portal.request*` | `AccessError` (no ACL) |
| Internal user not involved | `search_read` | empty list (record rule) |
| Internal user not involved | `action_approve` on a known id | `AccessError` (record rule: record not readable) |
| Involved user, not the pending approver | `action_approve` | `AccessError` `MSG_FORBIDDEN` |
| Pending approver | `write({'state': 'approved'})` | `AccessError` (no write ACL, and 013's protected-field guard) |
| Anybody | `create` on `hr.portal.request.approval` | `AccessError` |
| Anybody | `_hpe_decide`, `_hpe_start_approval` | method is private: RPC error "private method" |
| Pending approver | `action_refuse('')` | `UserError` `MSG_COMMENT` |
