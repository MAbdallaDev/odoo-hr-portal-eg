# Contract: Routes (spec 001)

## 1. `GET /my/ess` (`hpe_dashboard`)

| Item | Value |
|---|---|
| Decorator | `@route("/my/ess", type="http", auth="user", website=True, methods=["GET"])` |
| Session | `auth="user"`: anonymous users are redirected to `/web/login?redirect=/my/ess` by Odoo |
| Success | `200`, template `hr_portal_eg.portal_hpe_dashboard` through `_hpe_render(..., page_key="dashboard")` |
| No employee | `303` to `/my?hpe_notice=no_access` (`_hpe_employee_or_redirect`) |
| Headers | `Cache-Control: no-store` |
| Content | the employee's name, job, department and company (on this page only, not in the layout), empty state "Nothing here yet." (spec 002 replaces with tiles) |

## 2. `GET /my` (override of `home`)

| Item | Value |
|---|---|
| Added behaviour | query `hpe_notice=<code>`: if the code is in `_hpe_notice_messages()` the text is added to `response.qcontext["hpe_notice"]` and shown as an alert with the tone of `_hpe_notice_tones()` (`warning` by default); unknown code: nothing |
| Other behaviour | unchanged |
| Decorator | the override MUST carry a bare `@route()` above `def home(self, **kw)`. An overridden route that is not re-decorated makes Odoo log a warning and keeps the parent's routing (`odoo/http.py:757-760,924-929`). The install log check of T001 fails on that warning. Same rule for every route override in specs 002 and 003 (gap G-L1-037). |

## 3. Notice codes (core)

| Code | Text |
|---|---|
| `no_access` | "Your account does not have access to Employee Self-Service. Please contact HR." |

Spec 003/004/005 add codes with `super()`. Spec 005 quotes the same text.

## 4. Redirect and error rules

- Redirects after POST use HTTP `303` through `HrPortal._hpe_redirect`.
- Missing and foreign records answer the same `404` (`request.not_found()`), defined for later specs.
- Generic failure message: "Something went wrong. Please try again or contact HR."
