# Data Model: Request types (catalog configuration)

Addon `hr_portal_eg_request`. All models are new (`hr.portal.*` namespace, brief §5); no field is
added to a native model in this spec. Field names here are final and used by specs 013-017.

## 1. `hr.portal.request.category`

File `addons/hr_portal_eg_request/models/hr_portal_request_category.py`, class
`HrPortalRequestCategory(models.Model)`.

- `_name = 'hr.portal.request.category'`
- `_description = 'Employee Portal Request Category'`
- `_order = 'sequence, name, id'`

| Field | Type | Attributes |
|---|---|---|
| `name` | Char | `required=True`, `translate=True`, string "Name" |
| `sequence` | Integer | `default=10` |
| `description` | Char | `translate=True`, string "Description", help "One line shown under the category title in the portal catalog." |
| `icon` | Char | `default='fa-folder-open-o'`, string "Icon", help "Font Awesome 4 class, for example fa-plane." |
| `active` | Boolean | `default=True` |
| `type_ids` | One2many `hr.portal.request.type` / `category_id` | string "Request Types" |
| `type_count` | Integer | `compute='_compute_type_count'` (count of active types, all companies the user can read) |

Constraints:

- Python `@api.constrains('icon')` `_check_icon`: value must match `^fa-[a-z0-9-]+$` (module-level
  constant `ICON_PATTERN = re.compile(r'^fa-[a-z0-9-]+$')` defined in
  `models/hr_portal_request_type.py` and imported here). Message: "The icon must be a Font Awesome
  class such as fa-plane."

## 2. `hr.portal.request.type`

File `addons/hr_portal_eg_request/models/hr_portal_request_type.py`, class
`HrPortalRequestType(models.Model)`.

- `_name = 'hr.portal.request.type'`
- `_description = 'Employee Portal Request Type'`
- `_inherit = ['image.mixin']`
- `_order = 'sequence, name, id'`
- `_check_company_auto = True`

Module constants (same file):

```text
FIELD_MODES = [('hidden', 'Hidden'), ('optional', 'Optional'), ('required', 'Required')]
FIELD_KEYS = ('date_range', 'single_date', 'amount', 'quantity', 'item', 'location', 'description', 'attachment')
ICON_PATTERN = re.compile(r'^fa-[a-z0-9-]+$')
BASE_MIMETYPES = frozenset({'application/pdf', 'image/jpeg', 'image/png', 'image/webp'})
HEIC_MIMETYPES = frozenset({'image/heic', 'image/heif'})
```

`FIELD_KEYS` is also the display order of the fields in the portal form.

### 2.1 Identity and card

| Field | Type | Attributes |
|---|---|---|
| `name` | Char | `required=True`, `translate=True` |
| `short_description` | Char | `translate=True`, string "Card Text", help "Shown on the catalog card (160 characters maximum)." |
| `description` | Html | `translate=True`, string "Instructions", sanitized (default), shown above the portal form |
| `category_id` | Many2one `hr.portal.request.category` | `required=True`, `ondelete='restrict'`, `index=True` |
| `sequence` | Integer | `default=10` |
| `active` | Boolean | `default=True` |
| `company_id` | Many2one `res.company` | `required=True`, `default=lambda self: self.env.company`, `index=True` |
| `icon` | Char | `default='fa-file-text-o'` |
| `image_1920`, `image_128` | Image | from `image.mixin` |
| `behaviour` | Selection | `[('generic', 'Generic')]`, `required=True`, `default='generic'`, string "Behaviour", help "Special effects added by bridge addons (attendance correction, overtime, borrow item)." |

### 2.2 Eligibility

| Field | Type | Attributes |
|---|---|---|
| `eligible_department_ids` | Many2many `hr.department` | relation `hr_portal_request_type_department_rel`, columns `type_id`, `department_id`; string "Departments", help "Empty: all departments. Sub-departments are included." |
| `eligible_job_ids` | Many2many `hr.job` | relation `hr_portal_request_type_job_rel`, columns `type_id`, `job_id`; string "Job Positions", help "Empty: all job positions." |
| `eligibility_summary` | Char | `compute='_compute_eligibility_summary'`: "All employees", or "N department(s), M job position(s)" (translated, with named placeholders) |

### 2.3 Field configuration

Mode fields, all `fields.Selection(FIELD_MODES, required=True)`:

| Field | Default | Default label (used when the override is empty) |
|---|---|---|
| `date_range_mode` | `'hidden'` | "Dates" |
| `single_date_mode` | `'hidden'` | "Date" |
| `amount_mode` | `'hidden'` | "Amount" |
| `quantity_mode` | `'hidden'` | "Quantity" |
| `item_mode` | `'hidden'` | "Item" |
| `location_mode` | `'hidden'` | "Location" |
| `description_mode` | `'optional'` | "Description" |
| `attachment_mode` | `'hidden'` | "Attachments" |

Label override fields, all `fields.Char(translate=True)`: `date_range_label`, `single_date_label`,
`amount_label`, `quantity_label`, `item_label`, `location_label`, `description_label`,
`attachment_label`.

### 2.4 Validation rules

| Field | Type | Attributes |
|---|---|---|
| `allow_past_dates` | Boolean | `default=False`, help "Allow dates before today (employee timezone)." |
| `date_range_max_days` | Integer | `default=0`, help "Maximum number of days of the date range, both ends included. 0: no limit." |
| `amount_min` | Float | `digits=(16, 2)`, `default=0.0` |
| `amount_max` | Float | `digits=(16, 2)`, `default=1000000.0` |
| `currency_ids` | Many2many `res.currency` | relation `hr_portal_request_type_currency_rel`, columns `type_id`, `currency_id`; string "Allowed Currencies", help "Empty: the company currency only." |
| `quantity_min` | Integer | `default=1` |
| `quantity_max` | Integer | `default=1000` |
| `attachment_max_count` | Integer | `default=5` |
| `attachment_max_size_mb` | Integer | `default=10`, string "Max Size per File (MB)" |
| `attachment_allow_heic` | Boolean | `default=False`, string "Allow HEIC Photos" |

### 2.5 Approval, fulfilment, cancel

| Field | Type | Attributes |
|---|---|---|
| `step_ids` | One2many `hr.portal.request.type.step` / `type_id` | `copy=True`, string "Approval Steps" |
| `step_count` | Integer | `compute='_compute_step_count'` |
| `approval_deadline_days` | Integer | `default=2`, string "Days to Decide" |
| `fulfilment_mode` | Selection | `[('none', 'No fulfilment'), ('users', 'Specific users'), ('group', 'User group')]`, `required=True`, `default='none'` |
| `fulfilment_user_ids` | Many2many `res.users` | relation `hr_portal_request_type_fulfilment_user_rel`, columns `type_id`, `user_id`; `domain="[('share', '=', False)]"` |
| `fulfilment_group_id` | Many2one `res.groups` | `ondelete='restrict'` |
| `allow_cancel_until` | Selection | `[('never', 'Never after submission'), ('before_decision', 'Until the first decision'), ('before_final_approval', 'Until final approval'), ('before_done', 'Until the request is done')]`, `required=True`, `default='before_final_approval'`, string "Employee May Cancel" |

Spec 013 adds `request_count` (Integer, compute) and `action_view_requests()`; specs 016/017 add
behaviour-specific configuration fields (see their data models).

### 2.6 Constraints

`models.Constraint` (class attributes):

| Name | Definition | Message |
|---|---|---|
| `_amount_min_positive` | `CHECK (amount_min >= 0)` | "The minimum amount cannot be negative." |
| `_amount_range` | `CHECK (amount_max >= amount_min)` | "The minimum amount cannot be greater than the maximum amount." |
| `_quantity_range` | `CHECK (quantity_min >= 1 AND quantity_max >= quantity_min)` | "Quantity: the minimum must be at least 1 and not greater than the maximum." |
| `_attachment_limits` | `CHECK (attachment_max_count BETWEEN 1 AND 10 AND attachment_max_size_mb BETWEEN 1 AND 25)` | "Attachments: allow between 1 and 10 files of 1 to 25 MB each." |
| `_date_range_max_days_positive` | `CHECK (date_range_max_days >= 0)` | "The maximum number of days cannot be negative." |
| `_approval_deadline_range` | `CHECK (approval_deadline_days BETWEEN 0 AND 30)` | "The days to decide must be between 0 and 30." |

Python constraints:

| Method | `@api.constrains` | Rule | Message |
|---|---|---|---|
| `_check_steps` | `'active', 'step_ids'` | every active type has at least one step | "An active request type needs at least one approval step." |
| `_check_fulfilment` | `'fulfilment_mode', 'fulfilment_user_ids', 'fulfilment_group_id'` | `users` needs users; `group` needs a group | "Select at least one fulfilment user." / "Select the fulfilment group." |
| `_check_icon` | `'icon'` | `ICON_PATTERN.match(icon)` | "The icon must be a Font Awesome class such as fa-plane." |
| `_check_short_description` | `'short_description'` | length <= 160 | "The card text cannot be longer than 160 characters." |

## 3. `hr.portal.request.type.step`

File `addons/hr_portal_eg_request/models/hr_portal_request_type_step.py`, class
`HrPortalRequestTypeStep(models.Model)`.

- `_name = 'hr.portal.request.type.step'`
- `_description = 'Employee Portal Request Approval Step'`
- `_order = 'sequence, id'`
- `_check_company_auto = True`

Module constant `APPROVER_KINDS = [('direct_manager', 'Direct manager'), ('department_manager',
'Department manager'), ('hr_officers', 'HR officers'), ('user', 'Specific user'), ('group',
'Specific group')]` (imported by spec 014 for `hr.portal.request.approval.approver_kind`).

| Field | Type | Attributes |
|---|---|---|
| `type_id` | Many2one `hr.portal.request.type` | `required=True`, `ondelete='cascade'`, `index=True` |
| `sequence` | Integer | `default=10` |
| `name` | Char | `translate=True`, string "Label", help "Empty: the approver kind is used as label." |
| `approver_kind` | Selection `APPROVER_KINDS` | `required=True`, `default='direct_manager'` |
| `user_id` | Many2one `res.users` | `domain="[('share', '=', False)]"`, `ondelete='restrict'` |
| `group_id` | Many2one `res.groups` | `ondelete='restrict'` |
| `skip_if_requester` | Boolean | `default=True`, string "Skip if Approver Is the Requester" |
| `company_id` | Many2one | `related='type_id.company_id'`, `store=True`, `index=True` |

Constraints:

| Name | Kind | Definition / rule | Message |
|---|---|---|---|
| `_user_required` | `models.Constraint` | `CHECK (approver_kind != 'user' OR user_id IS NOT NULL)` | "Select the approver user of each 'Specific user' step." |
| `_group_required` | `models.Constraint` | `CHECK (approver_kind != 'group' OR group_id IS NOT NULL)` | "Select the approver group of each 'Specific group' step." |
| `_check_user` | `@api.constrains('user_id', 'type_id')` | user internal (`not user.share`) and `type_id.company_id in user.company_ids` | "The approver %(user)s must be an internal user." / "The approver %(user)s has no access to the company of this request type." |

Methods: `_hpe_label()` returns `self.name` or the translated label of `approver_kind`
(`dict(self._fields['approver_kind']._description_selection(self.env))[self.approver_kind]`,
`odoo/odoo/orm/fields_selection.py:199`).

## 4. Relations summary

```text
hr.portal.request.category 1 --- * hr.portal.request.type 1 --- * hr.portal.request.type.step
hr.portal.request.type * --- * hr.department (eligible)       step * --- 0..1 res.users (approver)
hr.portal.request.type * --- * hr.job (eligible)              step * --- 0..1 res.groups (approver)
hr.portal.request.type * --- * res.currency (allowed)
hr.portal.request.type * --- * res.users (fulfilment)         type * --- 0..1 res.groups (fulfilment)
hr.portal.request.type * --- 1 res.company
```

## 5. Access rights (`security/ir.model.access.csv`, rows added by this spec)

```csv
id,name,model_id:id,group_id:id,perm_read,perm_write,perm_create,perm_unlink
access_hr_portal_request_category_user,hr.portal.request.category user,model_hr_portal_request_category,base.group_user,1,0,0,0
access_hr_portal_request_category_officer,hr.portal.request.category officer,model_hr_portal_request_category,hr_portal_eg.group_hpe_officer,1,1,1,1
access_hr_portal_request_type_user,hr.portal.request.type user,model_hr_portal_request_type,base.group_user,1,0,0,0
access_hr_portal_request_type_officer,hr.portal.request.type officer,model_hr_portal_request_type,hr_portal_eg.group_hpe_officer,1,1,1,1
access_hr_portal_request_type_step_user,hr.portal.request.type.step user,model_hr_portal_request_type_step,base.group_user,1,0,0,0
access_hr_portal_request_type_step_officer,hr.portal.request.type.step officer,model_hr_portal_request_type_step,hr_portal_eg.group_hpe_officer,1,1,1,1
```

No row for `hr_portal_eg.group_hpe_employee`, `base.group_portal` or `base.group_public`.
`group_hpe_manager` inherits the officer rows through the implication of brief §6.1.

## 6. Record rules (`security/hr_portal_request_security.xml`)

| XML id | Model | Groups | Domain | Perms |
|---|---|---|---|---|
| `hr_portal_request_type_rule_company` | `hr.portal.request.type` | global (no group) | `[('company_id', 'in', company_ids)]` | all |
| `hr_portal_request_type_step_rule_company` | `hr.portal.request.type.step` | global | `[('company_id', 'in', company_ids)]` | all |

Categories have no rule (no company, no personal data).

## 7. Demo data

`demo/hr_portal_request_demo_groups.xml`:

- `group_hpe_demo_finance` (`res.groups`): name "Finance approvers (demo)", `user_ids` with
  `search="[('login', '=', 'hala')]"` (G-L3-002). No `implied_ids`, no `privilege_id`.

`demo/hr_portal_request_category_demo.xml`:

| XML id | Name | Sequence | Icon |
|---|---|---|---|
| `hpe_request_category_travel` | Travel | 10 | `fa-plane` |
| `hpe_request_category_purchasing` | Purchasing | 20 | `fa-shopping-cart` |
| `hpe_request_category_it` | IT | 30 | `fa-laptop` |
| `hpe_request_category_hr_letters` | HR letters | 40 | `fa-envelope-o` |

`demo/hr_portal_request_type_demo.xml` (all `company_id` = `base.main_company`):

| XML id | Name | Category | Fields | Steps (`Command.create`) | Fulfilment | Other |
|---|---|---|---|---|---|---|
| `hpe_request_type_business_trip` | Business trip | travel | date_range required, location required, description required (label "Purpose of the trip") | direct_manager; hr_officers | none | icon `fa-plane`, `date_range_max_days` 30, cancel `before_final_approval` |
| `hpe_request_type_purchase` | Purchase request | purchasing | amount required, quantity required, description required (label "What do you need and why?"), attachment required (label "Quotation") | direct_manager; group `group_hpe_demo_finance` | none | icon `fa-shopping-cart`, currencies EGP and USD, amount 1-200000, `attachment_max_count` 3, `attachment_max_size_mb` 5 |
| `hpe_request_type_it_access` | IT access request | it | description required (label "Which system and which access?") | direct_manager | users: `search="[('login', '=', 'omar')]"` | icon `fa-key`, cancel `before_done` |
| `hpe_request_type_employment_letter` | Salary/employment certificate letter | hr_letters | description required (label "Purpose of the letter"), item optional (label "Addressed to") | hr_officers | group `hr_portal_eg.group_hpe_officer` | icon `fa-file-text-o`, cancel `before_decision` |

Short descriptions (card text): "Travel for work: dates, destination and purpose.", "Buy goods or
services for your team.", "Ask IT for access to a system or tool.", "A signed letter confirming your
employment or salary."
