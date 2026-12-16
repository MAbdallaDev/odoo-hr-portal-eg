# Data Model: Request submission from the portal catalog

Addon `hr_portal_eg_request`. This spec adds one model (`hr.portal.request`), one sequence, two
computed members on `hr.portal.request.type` and one override on `hr.employee`. Field names are
final and used by specs 014-017. Fields and methods of the approval engine (014) and of fulfilment
(015) are added to the same class by those specs; this document lists them only as "reserved" so
that no name is reused.

## 1. `hr.portal.request`

File `addons/hr_portal_eg_request/models/hr_portal_request.py`, class
`HrPortalRequest(models.Model)`.

- `_name = 'hr.portal.request'`
- `_description = 'Employee Portal Request'`
- `_inherit = ['mail.thread', 'mail.activity.mixin', 'hr.portal.chatter.mixin']` (the abstract
  mixin comes from spec 008 in `hr_portal_eg`)
- `_order = 'id desc'`
- `_check_company_auto = True`
- `_mail_post_access = 'read'` (internal approvers with read access may post on the request in the
  backend; employees post through the portal route of spec 008 with `sudo()`)

Module constants:

```text
STATES = [('draft', 'Draft'), ('submitted', 'Submitted'), ('in_approval', 'In approval'),
          ('approved', 'Approved'), ('in_fulfilment', 'In fulfilment'), ('done', 'Done'),
          ('refused', 'Refused'), ('returned', 'Returned'), ('cancelled', 'Cancelled')]
EDITABLE_STATES = ('draft', 'returned')
PROTECTED_FIELDS = frozenset({'name', 'type_id', 'employee_id', 'company_id', 'department_id',
    'state', 'approval_ids', 'approval_round', 'submitted_date', 'attachment_ids',
    'fulfilment_user_ids', 'fulfilment_blocked', 'fulfilment_issue', 'resolution', 'closed_date',
    'date_from', 'date_to', 'single_date', 'amount', 'currency_id', 'quantity', 'item_reference',
    'location', 'description'})
MAX_YEARS_AHEAD = 2
TEXT_LIMITS = {'item_reference': 200, 'location': 200, 'description': 5000}
```

`PROTECTED_FIELDS` is the `_HPE_PROTECTED_FIELDS` of the design notes; the name here has no
underscore so that tests and bridges can import it. Fields that do not exist yet in this spec
(`approval_ids`, `approval_round`, `fulfilment_*`, `resolution`, `closed_date`) are listed already:
`set(vals) & PROTECTED_FIELDS` is harmless for names that are not fields.

### 1.1 Fields added by this spec (013)

| Field | Type | Attributes |
|---|---|---|
| `name` | Char | `string='Reference'`, `required=True`, `readonly=True`, `copy=False`, `default='/'`, `index=True` (replaced by the sequence on create) |
| `type_id` | Many2one `hr.portal.request.type` | `required=True`, `ondelete='restrict'`, `index=True`, `tracking=True`, `check_company=True` |
| `category_id` | Many2one | `related='type_id.category_id'`, `store=True`, `index=True` |
| `behaviour` | Selection | `related='type_id.behaviour'`, `store=True` |
| `employee_id` | Many2one `hr.employee` | `required=True`, `ondelete='restrict'`, `index=True`, `tracking=True`, `check_company=True` |
| `company_id` | Many2one `res.company` | `required=True`, `index=True` (set from the employee on create, never changed) |
| `department_id` | Many2one `hr.department` | snapshot of `employee.department_id` at create and at every submission |
| `state` | Selection `STATES` | `required=True`, `default='draft'`, `tracking=True`, `index=True`, `copy=False` |
| `date_from`, `date_to`, `single_date` | Date | |
| `amount` | Monetary | `currency_field='currency_id'` |
| `currency_id` | Many2one `res.currency` | |
| `quantity` | Integer | |
| `item_reference` | Char | |
| `location` | Char | |
| `description` | Text | |
| `attachment_ids` | Many2many `ir.attachment` | relation `hr_portal_request_ir_attachment_rel`, columns `request_id`, `attachment_id`, `copy=False`, string "Attachments" |
| `submitted_date` | Datetime | `readonly=True`, `copy=False` (last submission, UTC) |
| `type_name` | Char | `related='type_id.name'` (not stored; list and search convenience) |

Reserved for later specs (do not use these names for anything else): 014 `approval_ids`,
`approval_round`, `current_approval_id`, `is_current_approver`, `approver_summary`; 015
`fulfilment_user_ids`, `is_fulfilment_member`, `fulfilment_blocked`, `fulfilment_issue`,
`resolution`, `closed_date`, `portal_status`; 016 and 017 their own prefixed fields (`att_*`,
`ot_*`, `borrow_*`).

Placement of the record: `employee_id.company_id` is the request company; the multi-company check
(`_check_company_auto`) therefore also verifies that `type_id.company_id == company_id`
(spec 012: types carry a company).

### 1.2 Constraints

`models.Constraint` (class attributes):

| Name | Definition | Message |
|---|---|---|
| `_name_uniq` | `UNIQUE (name)` | "The request reference must be unique." |
| `_amount_positive` | `CHECK (amount IS NULL OR amount >= 0)` | "The amount cannot be negative." |
| `_quantity_positive` | `CHECK (quantity IS NULL OR quantity >= 0)` | "The quantity cannot be negative." |
| `_date_order` | `CHECK (date_from IS NULL OR date_to IS NULL OR date_from <= date_to)` | "The end date cannot be before the start date." |

These are the last line of defence; the portal parsing (contracts/methods.md) refuses the same
cases first with the messages of spec.md.

### 1.3 Write, unlink and create guards

- `write(vals)`: `if not self.env.su and set(vals) & set(self._hpe_protected_fields()): raise
  AccessError(_("You are not allowed to modify this request directly."))`. All business methods run
  on `sudo()` records, so they pass. No ACL row gives write permission to anybody (section 3), so
  this guard is defence in depth against a later ACL change or a bridge addon (test creates a
  temporary ACL row to prove it).
- `unlink()`: `if not self.env.su and any(r.state not in ('draft', 'cancelled') for r in self):
  raise UserError(_("Only draft or cancelled requests can be deleted."))`. ACL allows unlink only to
  `group_hpe_manager` (section 3).
- `create(vals_list)`: no override; the portal path is `_hpe_portal_create()` on a `sudo()` model.
  No ACL grants create, so RPC `create` by any user raises `AccessError`.

### 1.4 State machine owned by this spec

```text
(new) --create(submit=False)--> draft
(new) --create(submit=True)---> submitted        (then spec 014 may move it on in the same transaction)
draft --_hpe_submit()-------> submitted
returned --_hpe_submit()----> submitted
```

All other transitions belong to specs 014 (decisions) and 015 (fulfilment, cancel). `submitted_date`
is written by `_hpe_submit()`.

## 2. Sequence

File `addons/hr_portal_eg_request/data/ir_sequence_data.xml` (`noupdate="1"`):

| XML id | `name` | `code` | `prefix` | `padding` | `number_next` | `company_id` | `implementation` |
|---|---|---|---|---|---|---|---|
| `seq_hpe_request` | "Employee Portal Request" | `hr.portal.request` | `HPR/%(year)s/` | 5 | 1 | empty (all companies) | `standard` |

The year in the prefix is the year of the creation date. The counter does not restart each year
(G-L3-011). The reference is drawn by `_hpe_next_reference(company)` (methods.md).

## 3. Access rights (rows added by this spec to `security/ir.model.access.csv`)

```csv
id,name,model_id:id,group_id:id,perm_read,perm_write,perm_create,perm_unlink
access_hr_portal_request_user,hr.portal.request user,model_hr_portal_request,base.group_user,1,0,0,0
access_hr_portal_request_officer,hr.portal.request officer,model_hr_portal_request,hr_portal_eg.group_hpe_officer,1,0,0,0
access_hr_portal_request_manager,hr.portal.request manager,model_hr_portal_request,hr_portal_eg.group_hpe_manager,1,0,0,1
```

No row for `hr_portal_eg.group_hpe_employee`, `base.group_portal` or `base.group_public`: employees
read and write their requests only through the portal controllers (brief §6.3). Nobody has create or
write permission on the model: the portal creates and edits with narrow `sudo()` methods; the
backend decisions of spec 014 are RPC buttons that call private methods on `sudo()` after their own
permission check.

## 4. Record rules (`security/hr_portal_request_security.xml`, rules added by this spec)

| XML id | Groups | Domain | Perms |
|---|---|---|---|
| `hr_portal_request_rule_company` | global | `[('company_id', 'in', company_ids)]` | all |
| `hr_portal_request_rule_involved` | `base.group_user` | `[('employee_id.user_id', '=', user.id)]` in 013 (an internal employee reading his or her own requests in the backend); spec 014 replaces the domain with the full "involved" domain of its data model (own requests OR current or past approver OR fulfilment member) | read |
| `hr_portal_request_rule_officer` | `hr_portal_eg.group_hpe_officer` | `[(1, '=', 1)]` | all |

Odoo combines the rules of the user's groups with OR and then applies the global rules with AND
(ref §5 "record rules"), so an internal non-officer sees only the involved requests of his or her
companies, and an officer sees every request of his or her companies. The path
`employee_id.user_id` is evaluated with the access rules of `hr.employee` for the reading user (the
many2one traversal in `odoo/odoo/orm/domains.py:1002` does not bypass access); internal users may
read employees of their companies (core HR rules), so the rule works for them.

## 5. Changes on `hr.portal.request.type` (added by this spec)

File `addons/hr_portal_eg_request/models/hr_portal_request_type.py` (already created by 012).

| Member | Definition |
|---|---|
| `request_count` | Integer, `compute='_compute_request_count'`; one `_read_group` on `hr.portal.request` grouped by `type_id` (record rules of the reading user apply); `0` when the user cannot read requests |
| `action_view_requests()` | returns an `ir.actions.act_window` dict (list, form) of the requests of the type (smart button) |
| `write()` override | refuses a change of `company_id` when a request of the type exists (message: "The company of a request type that already has requests cannot be changed.") |

The company is also read-only in the form view when `request_count > 0`.

## 6. Changes on `hr.employee`

File `addons/hr_portal_eg_request/models/hr_employee.py`: `_inherit = 'hr.employee'`, override of
`_hpe_service_tiles()` (brief §12) appending the tile of the catalog. No new field.

## 7. Backend views (basic, extended by 014 and 015)

File `addons/hr_portal_eg_request/views/hr_portal_request_views.xml`:

- `hr_portal_request_view_list`: `<list create="0" delete="0">` fields `name`, `type_id`,
  `employee_id`, `department_id`, `submitted_date`, `state` (badge decoration), `company_id`
  (multi-company group).
- `hr_portal_request_view_form`: `<form create="0" edit="0" delete="0">`: statusbar on `state`
  (`statusbar_visible="draft,submitted,in_approval,approved,done"`), sheet with the entered values
  (each field `invisible` when the type mode is hidden is not possible without related fields, so
  all non-empty values are shown: `invisible="not date_from"` etc.), attachments widget
  `many2many_binary` read-only, chatter (`<chatter/>`).
- `hr_portal_request_view_search`: search on `name`, `employee_id`, `type_id`; filters `draft`,
  `submitted`, `returned`; group by `type_id`, `state`, `employee_id`.
- Smart button on `hr_portal_request_type_view_form` (`button_box`, `request_count`,
  `action_view_requests`), added by an inherited view `hr_portal_request_type_view_form_requests`
  in the same file.
- Action `action_hpe_request_all` is created by spec 014 (menu "All Requests"); this spec defines
  only the generic action used by the smart button (`action_view_requests()` builds it in code, no
  XML action).

## 8. Portal templates (QWeb, file names fixed here)

| File | Template ids |
|---|---|
| `views/portal_catalog_templates.xml` | `portal_hpe_catalog`, `portal_hpe_catalog_form`, `portal_hpe_catalog_field` |
| `views/portal_request_templates.xml` | `portal_hpe_request_detail` |

Template variables are plain values only (dicts, lists, strings, numbers, dates formatted as
strings by the model), never recordsets (brief §6.7). Placeholders for bridge addons:
`<div id="hpe_behaviour_fields"/>` (form), `<div id="hpe_behaviour_detail"/>` and
`<div id="hpe_behaviour_actions"/>` (detail).

## 9. Relations summary

```text
hr.portal.request * --- 1 hr.portal.request.type  (ondelete restrict)
hr.portal.request * --- 1 hr.employee             (ondelete restrict)
hr.portal.request * --- 1 res.company
hr.portal.request * --- 0..1 hr.department        (snapshot)
hr.portal.request * --- * ir.attachment           (res_model/res_id also point to the request)
```

Attachments created by the portal carry `res_model = 'hr.portal.request'` and `res_id = <request
id>`, so Odoo's attachment access check (`ir.attachment._check_access`) grants them only to users
who can read the request: employees (no ACL) never reach them through `/web/content`.
