# Routes: Request submission from the portal catalog

Controllers (addon `hr_portal_eg_request`), both subclass
`odoo.addons.hr_portal_eg.controllers.portal.HrPortal`:

- `controllers/portal_catalog.py`: `HrPortalCatalog(HrPortal)`: catalog, type image, new form.
- `controllers/portal_request.py`: `HrPortalRequestDetail(HrPortal)`: detail, edit, submit,
  attachment download (specs 015 and 017 add `cancel` and `return-item` to this class).

Common rules for every route below (brief §6):

- `type='http'`, `auth='user'`, `website=True` (same as the core ESS routes), `methods=['GET']` or
  `['POST']`. POST routes keep the default CSRF check (`csrf_token` parameter, `odoo/odoo/http.py:
  2568-2578`); never `csrf=False`.
- First statement: `employee = self._hpe_employee_or_redirect()`; if it is not a record, return it
  (redirect to `/my?hpe_notice=no_access`). Anonymous users never reach the body: `auth='user'`
  redirects them to `/web/login?redirect=<path>`.
- **Not found rule**: a type that is not visible for the employee, a request that is not the
  employee's own, an attachment that is not linked to that request, a non-editable request on the
  edit route: all return `request.not_found()` (HTTP 404, identical body). No 403, no different
  message, whether the id exists or not.
- Lookups use `sudo()` with the owner in the domain, each with a comment:
  `request.env['hr.portal.request'].sudo().search([('id', '=', request_id), ('employee_id', '=',
  employee.id)], limit=1)` and `request.env['hr.portal.request.type'].sudo().browse(type_id)
  .exists()` followed by `type._hpe_is_eligible(employee)`.
- Only these inputs are read (allow-list, constant `FORM_INPUTS` in the controller module):
  `date_from`, `date_to`, `single_date`, `amount`, `currency_id`, `quantity`, `item_reference`,
  `location`, `description`, `action`, plus the files `attachments` (`request.httprequest.files
  .getlist('attachments')`) and, on edit only, `remove_attachment_ids` (`request.httprequest.form
  .getlist(...)`). Bridge addons add their inputs through `_hpe_behaviour_form_inputs()` on the
  controller (a method returning a tuple, overridden with `super()`; 016 and 017 list theirs).
  Everything else in the request (for example `state`, `employee_id`, `type_id`, `name`,
  `company_id`) is ignored: nothing is passed on as `**kw`.
- Values of fields that the type hides are ignored (parser rule, methods.md §2).
- Errors in forms: re-render the same form with HTTP 200, the posted values and a red alert with the
  fixed message of the `UserError` (only `UserError` is caught; any other exception is a normal
  500 and is logged by Odoo; the user never sees `str(exception)` of unexpected errors).
- Flash messages: successful POST redirects (HTTP 303) to the detail page with `?message=<code>`,
  codes `saved` and `submitted` (spec 015 adds `cancelled`; 017 adds `return_requested`). The
  template maps the code to a fixed string; unknown codes show nothing.
- Page keys for `_hpe_render`: `'catalog'` for catalog and forms, `'requests'` for the detail page.

## 1. `GET /my/ess/catalog`

- **Method** `HrPortalCatalog.hpe_catalog(self, **kw)`. Parameters: none read.
- **Flow**: employee -> `catalog = request.env['hr.portal.request.type']._hpe_portal_catalog(
  employee)` -> `_hpe_render('hr_portal_eg_request.portal_hpe_catalog', {'employee': employee,
  'hpe_catalog': catalog}, 'catalog')`.
- **Response**: 200 HTML; one `<section>` per category (icon, name, description), a Bootstrap
  `row row-cols-1 row-cols-sm-2 row-cols-lg-3 g-3` grid of cards; card = image (`image_url`) or
  icon (`fa` class), title, short description, button "New request" (`new_url`). Empty catalog:
  text "No request types are available to you yet."
- **Errors**: none specific.

## 2. `GET /my/ess/catalog/<int:type_id>/image`

- **Method** `hpe_catalog_type_image(self, type_id, **kw)`.
- **Ownership**: employee resolved; type exists and `_hpe_is_eligible(employee)`; the type has an
  image (`image_128`). Otherwise 404.
- **Response**: `request.env['ir.binary']._get_image_stream_from(type_sudo, 'image_128')
  .get_response()` (a placeholder is never returned: no image gives 404). `Cache-Control` is set by
  Odoo (private because the route is `auth='user'`).
- **Why a custom route**: employees have no ACL on the type, so `/web/image` would not serve it.

## 3. `GET /my/ess/catalog/<int:type_id>/new`

- **Method** `hpe_catalog_new(self, type_id, **kw)`.
- **Ownership**: type visible (as above) else 404.
- **Response**: 200 HTML form `portal_hpe_catalog_form` built from `type._hpe_portal_type_values()`
  merged with `request.env['hr.portal.request']._hpe_behaviour_form_values(type, employee)`; empty
  prefill; form `action="/my/ess/catalog/<id>/new"`, `method="post"`, `enctype="multipart/
  form-data"`, hidden `csrf_token`, buttons `name="action"` `value="draft"` (label "Save as draft",
  `formnovalidate`) and `value="submit"` (label "Submit").

## 4. `POST /my/ess/catalog/<int:type_id>/new`

- **Method** `hpe_catalog_create(self, type_id, **kw)`.
- **Inputs**: allow-listed form inputs; `action` must be exactly `draft` or `submit`, any other
  value is treated as `draft` (never an error, never a state).
- **Flow**: visible type else 404 -> `post` = allow-list dict -> files: for each non-empty file of
  `files.getlist('attachments')`, `validate_upload(file, max_bytes=type.attachment_max_size_mb *
  1024 * 1024, allowed_mimetypes=type._hpe_allowed_mimetypes())` (spec 002; raises `UserError`) ->
  `request.env['hr.portal.request']._hpe_portal_create(employee, type, post, uploaded, submit=
  (action == 'submit'))`.
- **Success**: 303 to `/my/ess/requests/catalog/<new id>?message=saved` (draft) or
  `?message=submitted`.
- **Errors**: `UserError` -> the form is shown again (HTTP 200) with the posted values, nothing is
  created. Messages: see methods.md §8.

## 5. `GET /my/ess/requests/catalog/<int:request_id>`

- **Method** `HrPortalRequestDetail.hpe_request_detail(self, request_id, **kw)`.
- **Query**: `message` (optional, allow-list `saved`, `submitted`, others ignored).
- **Ownership**: request of the employee else 404 (the request may belong to a type that is no
  longer visible: still shown, buttons Edit and Submit hidden).
- **Response**: 200 HTML `portal_hpe_request_detail`: header with reference and state badge, type
  and category, submission date, table of entered values, attachment list (download links), buttons:
  "Edit" (`can_edit`), "Submit" (`can_submit`, a POST form to `/submit` with CSRF). Sections for
  timeline, conversation and cancel are added by spec 015.

## 6. `GET /my/ess/requests/catalog/<int:request_id>/edit`

- **Method** `hpe_request_edit(self, request_id, **kw)`.
- **Ownership**: owned request, `state in ('draft', 'returned')`, and the type is visible for the
  employee; otherwise 404.
- **Response**: form of route 3 prefilled from `_hpe_portal_form_prefill()`, `action` =
  `/my/ess/requests/catalog/<id>/edit`, existing attachments with a "Remove" checkbox
  (`name="remove_attachment_ids"`, value = attachment id), the returned comment is shown by spec 014
  (not here).

## 7. `POST /my/ess/requests/catalog/<int:request_id>/edit`

- **Method** `hpe_request_update(self, request_id, **kw)`.
- **Inputs**: as route 4 plus `remove_attachment_ids` (list; each value parsed with
  `parse_int(value, 1, 2**31 - 1)`; an unparsable value or an id that is not an attachment of this
  request returns **404**, the same as an unowned id).
- **Flow**: same visibility checks as route 6 -> `request._hpe_portal_update(employee, post,
  uploaded, remove_ids, submit=(action == 'submit'))`.
- **Success**: 303 to the detail page with `?message=saved` or `?message=submitted`.
- **Errors**: `UserError` -> form re-rendered (HTTP 200) with the posted values, the request is
  unchanged (FR-012); a failed submission also keeps the draft as saved before.

## 8. `POST /my/ess/requests/catalog/<int:request_id>/submit`

- **Method** `hpe_request_submit(self, request_id, **kw)`. No input besides `csrf_token`.
- **Ownership**: owned request else 404. State `returned` is redirected (303) to the edit page
  (resubmission goes through the edit form, US4); any other state except `draft` goes to the error
  case below.
- **Flow**: `with request.env.cr.savepoint(): record._hpe_submit()`.
- **Success**: 303 to the detail page `?message=submitted`.
- **Errors**: `UserError`: when the request is still editable (`draft`/`returned`) and its type is
  visible, the edit form is rendered (HTTP 200) with the message (US3 scenario 3: "Please fill in:
  Quotation."); otherwise the detail page is rendered (HTTP 200) with the message as alert (for
  example "This request has already been submitted." or "This request type is no longer available
  to you.").

## 9. `GET /my/ess/requests/catalog/<int:request_id>/attachments/<int:attachment_id>`

- **Method** `hpe_request_attachment(self, request_id, attachment_id, **kw)`.
- **Ownership**: request owned by the employee **and** `attachment_id in request.attachment_ids.ids`
  (the attachment is looked up through the request, never by id alone); else 404.
- **Response**: `request.env['ir.binary']._get_stream_from(attachment_sudo, 'raw').get_response(
  as_attachment=True)`; the filename is the stored name; response header `X-Content-Type-Options:
  nosniff` is added; the default content security policy of the stream (`default-src 'none'`)
  stays.
- **Why not `/web/content`**: employees have no read access on the request, so the generic route
  refuses them; this route is the only way and checks the owner.

## 10. Generic Odoo routes and why they give employees nothing

| Route | Result for an employee or a customer (portal user) |
|---|---|
| `/web/dataset/call_kw/hr.portal.request/search_read`, `read`, `create`, `write`, `unlink`, `action_view_requests` | `AccessError` (no ACL row for portal groups; no create or write permission for anybody) |
| `/web/dataset/call_kw/hr.portal.request/_hpe_portal_create` (private method) | rejected: methods starting with `_` are not callable (`odoo/odoo/service/model.py:45-68`) |
| `/web/content/<attachment id>` for an attachment of a request | 404/403: `ir.attachment._check_access` requires read access on the linked request (`ir_attachment.py:515-575`) |
| `/web/image/hr.portal.request.type/<id>/image_128` | placeholder (no ACL on the type) |
| `/mail/thread/messages` and chatter RPC on `hr.portal.request` | access error (no read access); the employee conversation is spec 008's route |

## 11. Route summary

| Method | Path | Method name | Success |
|---|---|---|---|
| GET | `/my/ess/catalog` | `hpe_catalog` | 200 |
| GET | `/my/ess/catalog/<int:type_id>/image` | `hpe_catalog_type_image` | 200 image |
| GET | `/my/ess/catalog/<int:type_id>/new` | `hpe_catalog_new` | 200 |
| POST | `/my/ess/catalog/<int:type_id>/new` | `hpe_catalog_create` | 303 |
| GET | `/my/ess/requests/catalog/<int:request_id>` | `hpe_request_detail` | 200 |
| GET | `/my/ess/requests/catalog/<int:request_id>/edit` | `hpe_request_edit` | 200 |
| POST | `/my/ess/requests/catalog/<int:request_id>/edit` | `hpe_request_update` | 303 |
| POST | `/my/ess/requests/catalog/<int:request_id>/submit` | `hpe_request_submit` | 303 |
| GET | `/my/ess/requests/catalog/<int:request_id>/attachments/<int:attachment_id>` | `hpe_request_attachment` | 200 file |

Tests: `TestCatalogController`, `TestRequestController`, `TestRequestSecurity` (see tasks.md).
