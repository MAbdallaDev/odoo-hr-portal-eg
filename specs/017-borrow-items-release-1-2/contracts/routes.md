# Routes: Borrow item request type

File `addons/hr_portal_eg_request_equipment/controllers/portal.py`, class `HrPortalBorrow(HrPortal)`
(`HrPortal` from `odoo.addons.hr_portal_eg.controllers.portal`, spec 002). One route is added; the item
list and the form field of the generic routes of spec 013 are extended through hooks, not new routes.

## `POST /my/ess/requests/catalog/<int:request_id>/return-item`

| Item | Value |
|---|---|
| Decorator | `@http.route('/my/ess/requests/catalog/<int:request_id>/return-item', type='http', auth='user', website=True, methods=['POST'])` (CSRF enabled, the default) |
| Method name | `hpe_request_return_item(self, request_id, **kw)` (`kw` ignored; the form posts only `csrf_token`) |
| Employee | `employee = self._hpe_employee_or_redirect()`; a redirect result is returned unchanged |
| Ownership | `req = request.env['hr.portal.request'].sudo().search([('id', '=', request_id), ('employee_id', '=', employee.id)], limit=1)` (comment: "employees have no ACL on requests; ownership is in the domain"); empty, or `req.behaviour != 'borrow_item'`: `request.not_found()` |
| Action | `req._hpe_borrow_request_return(employee)` inside `try/except UserError as e` |
| Success | `request.redirect('/my/ess/requests/catalog/%d?message=return_requested' % req.id)` |
| Flash code | `return_requested` -> "Your return request was sent." (template of spec 013/015 maps codes; this addon adds the code through the `portal_hpe_borrow_detail_actions` template when the map is not extensible, see G-L3-045) |

### Parameters

| Name | Source | Validation | On invalid |
|---|---|---|---|
| `request_id` | URL converter | integer, owned (above) | 404 |
| `csrf_token` | form | Odoo CSRF check | HTTP 400 (framework) |
| anything else | form/query | ignored | ignored |

### Errors

| Case | Response |
|---|---|
| Anonymous | redirect to login (`auth='user'`) |
| Not an employee (customer Sara, portal without `group_hpe_employee`) | redirect to `/my` with the fixed message of spec 002 |
| Request of another employee, non-existing id, not a borrow request | HTTP 404, same body |
| State not `done` or `borrow_state` not `with_employee` | redirect to the request page `?error=return_not_possible` (text "A return cannot be requested for this item.") |
| Return already requested | redirect to `?error=return_already_requested` (text "A return was already requested for this item.") |
| Row locked by another transaction | redirect to `?error=request_busy` (text "This request is being updated by someone else. Reload the page and try again.") |

The error texts are passed with the redirect as a fixed code `?error=<code>` where code is one of
`return_not_possible`, `return_already_requested`, `request_busy`; the page template maps each code to
its fixed translated text (never the exception string, brief §6 rule 12).

## Extension of the generic routes (no new route)

| Route (spec 013) | What this addon adds |
|---|---|
| `GET /my/ess/catalog/<int:type_id>/new`, `GET .../requests/catalog/<id>/edit` | the controller calls `Request._hpe_behaviour_form_values(request_type, employee)` (hook of spec 013); this addon returns `borrow_groups` and `borrow_has_items`; the template `portal_hpe_borrow_form_fields` renders the select in `<div id="hpe_behaviour_fields"/>` |
| `POST /my/ess/catalog/<int:type_id>/new`, `POST .../edit`, `POST .../submit` | `_hpe_behaviour_parse` reads the allow-listed input `borrow_equipment_id`; `_hpe_behaviour_check_submit` re-checks under lock; their error handling re-renders the form with the fixed `UserError` text |
| `GET /my/ess/requests/catalog/<int:request_id>` | rows from `_hpe_behaviour_detail_rows`; the button of `portal_hpe_borrow_detail_actions` in `<div id="hpe_behaviour_actions"/>` using `detail.borrow_can_request_return` |

Allow-listed form input added by this addon: `borrow_equipment_id` (integer id of an offered item).

## Templates

File `addons/hr_portal_eg_request_equipment/views/portal_borrow_templates.xml`.

### `portal_hpe_borrow_form_fields`

`inherit_id="hr_portal_eg_request.portal_hpe_catalog_form"`, `<xpath expr="//div[@id='hpe_behaviour_fields']"
position="inside">`. Variables read (names are the contract of spec 013 templates, G-L3-045):
`type_values['behaviour']`, `form_values['borrow_groups']`, `form_values['borrow_has_items']`,
`post.get('borrow_equipment_id')` (the posted value when the form is re-rendered after an error).

```xml
<t t-if="type_values['behaviour'] == 'borrow_item'">
  <div class="mb-3">
    <label for="borrow_equipment_id" class="form-label">Item <span class="text-danger">*</span></label>
    <t t-if="form_values['borrow_has_items']">
      <select id="borrow_equipment_id" name="borrow_equipment_id" class="form-select">
        <option value="">Choose an item</option>
        <t t-foreach="form_values['borrow_groups']" t-as="group">
          <optgroup t-att-label="group['category_name']">
            <t t-foreach="group['items']" t-as="item">
              <option t-att-value="item['id']"
                      t-att-selected="str(item['id']) == str(post.get('borrow_equipment_id', ''))"
                      t-out="item['name'] + (' (' + item['model'] + ')' if item['model'] else '')"/>
            </t>
          </optgroup>
        </t>
      </select>
    </t>
    <p t-else="" class="text-muted">No items are available to borrow right now.</p>
  </div>
</t>
```

### `portal_hpe_borrow_detail_actions`

`inherit_id="hr_portal_eg_request.portal_hpe_request_detail"`, position `inside` of
`//div[@id='hpe_behaviour_actions']`. Reads `detail['borrow_can_request_return']`,
`detail['borrow_return_requested']`, `detail['borrow_overdue']`, `request_id` (plain int):

- `borrow_overdue`: `<div class="alert alert-warning">` "This item is overdue. Please return it."
- `borrow_can_request_return`: `<form method="post" t-attf-action="/my/ess/requests/catalog/#{request_id}/return-item">`
  with the CSRF input `<input type="hidden" name="csrf_token" t-att-value="request.csrf_token()"/>` and a
  button "Return this item" (class `btn btn-primary`).
- `borrow_return_requested`: `<p class="text-muted">Return requested. The team will confirm it.</p>`.

No hard-coded `left`/`right`; labels and texts are translatable template strings.

## Not routes

The backend button "Confirm Return" is a Python action (`action_borrow_confirm_return`), the cron is
`ir.cron` `ir_cron_hpe_borrow_overdue`; neither is reachable from the portal.
