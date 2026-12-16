# Routes: Request types (catalog configuration)

This spec adds **no HTTP route**. The configuration is edited in the standard backend (web client
views, menus `menu_hpe_request_config`, `menu_hpe_request_type`, `menu_hpe_request_category`) and is
protected by the ACL rows and record rules of `data-model.md` §5-§6.

Routes that consume this configuration are defined by spec 013:

| Method | Path | Uses from this spec |
|---|---|---|
| GET | `/my/ess/catalog` | `hr.portal.request.type._hpe_portal_catalog(employee)` |
| GET | `/my/ess/catalog/<int:type_id>/image` | `_hpe_is_eligible(employee)`, `image_128` |
| GET/POST | `/my/ess/catalog/<int:type_id>/new` | `_hpe_is_eligible(employee)`, `_hpe_portal_type_values()` |

Generic Odoo routes and why they give employees nothing from this spec:

| Route | Result for a portal user (employee or customer) |
|---|---|
| `/web/dataset/call_kw/hr.portal.request.type/search_read` (and any other ORM method on the three models) | `AccessError` (no ACL row for portal groups) |
| `/web/image/hr.portal.request.type/<id>/image_128` | placeholder image, never the stored image (access check fails in `ir.binary`) |
| `/web/content/...` on these models | 404/403 through the same access check |

Tests: `TestRequestTypeSecurity.test_rpc_employee_cannot_read_types`,
`test_rpc_customer_cannot_read_categories`, `test_web_image_does_not_leak_type_image`.
