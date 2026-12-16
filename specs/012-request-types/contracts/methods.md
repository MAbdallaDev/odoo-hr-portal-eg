# Methods: Request types (catalog configuration)

All methods are on models of `hr_portal_eg_request`. Methods starting with `_` are not callable
over RPC (`odoo/odoo/service/model.py:45-68`); they are called by server code only. None of them
returns a record to a template: the `_hpe_portal_*` methods return plain values.

## `hr.portal.request.type`

### `_hpe_is_eligible(self, employee)`

- **Inputs**: `self` one type (may be a sudo record); `employee` one `hr.employee` (may be sudo),
  already resolved from the session by the caller (`_hpe_get_portal_employee()`).
- **Returns**: `bool`. True only when all hold:
  1. `self.active` and `self.category_id.active`;
  2. `self.company_id == employee.company_id`;
  3. `self.step_ids` is not empty;
  4. no `eligible_department_ids`, or the employee has a department and
     `self.env['hr.department'].sudo().search_count([('id', '=', employee.department_id.id),
     ('id', 'child_of', self.eligible_department_ids.ids)])` is 1 (sudo: department hierarchy
     check for an already resolved employee);
  5. no `eligible_job_ids`, or `employee.job_id in self.eligible_job_ids`.
- **Raises**: nothing (`ensure_one()` aside).
- **Side effects**: none.
- **Callers**: controllers of spec 013 (as the ownership/visibility condition of a type id),
  `_hpe_portal_catalog`, `hr.portal.request._hpe_check_submittable()` (013).

### `_hpe_portal_catalog(self, employee)` (`@api.model`)

- **Inputs**: `employee` resolved from the session.
- **Returns**: list of category dicts, ordered by category `sequence, name, id`, categories without
  eligible types omitted:

```python
[{
    'id': 3, 'name': 'Travel', 'description': 'Trips and visas', 'icon': 'fa-plane',
    'types': [{
        'id': 7, 'name': 'Business trip', 'short_description': 'Travel for work: ...',
        'icon': 'fa-plane', 'has_image': True,
        'image_url': '/my/ess/catalog/7/image',   # False when has_image is False
        'new_url': '/my/ess/catalog/7/new',
    }],
}]
```

- **Implementation**: one `sudo()` search (comment: "employee already resolved; employees have no
  ACL on request types") on `hr.portal.request.type` with domain `[('company_id', '=',
  employee.company_id.id), ('active', '=', True), ('category_id.active', '=', True)]`, ordered by
  `_order`; filter with `_hpe_is_eligible(employee)`; group by `category_id` keeping category
  order. `has_image = bool(type.image_128)`.
- **Raises**: nothing. **Side effects**: none.

### `_hpe_portal_type_values(self)`

- **Inputs**: one type (sudo allowed) that the caller already checked with `_hpe_is_eligible`.
- **Returns**:

```python
{
    'id': 7, 'name': 'Business trip', 'short_description': '...',
    'description': Markup('<p>...</p>'),     # sanitized Html field value, rendered with t-out
    'icon': 'fa-plane', 'has_image': True, 'image_url': '/my/ess/catalog/7/image',
    'category_name': 'Travel', 'behaviour': 'generic',
    'allow_past_dates': False, 'date_range_max_days': 30,
    'fields': [... see _hpe_portal_form_fields ...],
}
```

### `_hpe_portal_form_fields(self)`

- **Returns**: list of dicts, one per field whose mode is not `hidden`, in `FIELD_KEYS` order:

| `key` | `inputs` (HTML names) | extra keys |
|---|---|---|
| `date_range` | `['date_from', 'date_to']` | `allow_past_dates`, `max_days` |
| `single_date` | `['single_date']` | `allow_past_dates` |
| `amount` | `['amount', 'currency_id']` | `min`, `max`, `currencies: [{'id', 'name', 'symbol'}]`, `default_currency_id` |
| `quantity` | `['quantity']` | `min`, `max` |
| `item` | `['item_reference']` | `maxlength: 200` |
| `location` | `['location']` | `maxlength: 200` |
| `description` | `['description']` | `maxlength: 5000` |
| `attachment` | `['attachments']` | `max_count`, `max_size_mb`, `accept` (for example `'.pdf,.jpg,.jpeg,.png,.webp'`, plus `',.heic,.heif'` when HEIC is allowed) |

  Every dict also has `'key'`, `'label'` (override or translated default), `'required'`
  (`mode == 'required'`).

### `_hpe_field_label(self, key)`

- Returns the override `getattr(self, f'{key}_label')` or the translated default label of
  `data-model.md` §2.3. Raises `KeyError` for an unknown key (programming error).

### `_hpe_allowed_currencies(self)`

- Returns `self.currency_ids` if set, else `self.company_id.currency_id` (a `res.currency`
  recordset). Used by 013 to validate `currency_id`.

### `_hpe_allowed_mimetypes(self)`

- Returns `BASE_MIMETYPES | HEIC_MIMETYPES` when `attachment_allow_heic`, else `BASE_MIMETYPES`
  (frozensets of `data-model.md` §2). Passed to `validate_upload(...)` of spec 002 by 013.

### Standard ORM (`create`, `write`, `unlink`, `copy`)

- Callable over RPC by HR officers and ESS managers only (ACL). Constraints of `data-model.md` §2.6
  apply. `copy()` duplicates steps (`copy=True` on `step_ids`) and appends " (copy)" to the name
  (`copy_data` override with `default['name'] = _("%(name)s (copy)", name=self.name)`).

## `hr.portal.request.type.step`

### `_hpe_label(self)`

- Returns `self.name` or the translated label of `approver_kind`. Used by spec 014 to snapshot the
  step label on approval lines.

## `hr.portal.request.category`

No custom public method. `type_count` is computed for the list view.
