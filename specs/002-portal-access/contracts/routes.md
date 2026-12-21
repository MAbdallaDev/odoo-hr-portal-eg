# Contract: HTTP routes of spec 002

Addon `hr_portal_eg`, controller `controllers/portal.py`, class `HrPortal(CustomerPortal)` (spec 001).
Spec 002 adds **one route** and changes the behaviour of `/my`. It adds no POST route, no JSON route and no
JavaScript.

## 1. Conventions every spec follows (fixed here)

| Topic | Rule |
|---|---|
| Prefix | all employee pages live under `/my/ess` (constant `HPE_URL_PREFIX`) |
| Auth | `auth="user"`, `website=True`; anonymous visitors are redirected to `/web/login?redirect=...` by Odoo |
| Employee | always `request.env["hr.employee"]._hpe_get_portal_employee()` (spec 001), never from a URL, form field or cookie |
| No employee | pages: HTTP 303 to `/my?hpe_notice=no_access` (`_hpe_redirect`); JSON routes: HTTP 200 with `{"ok": false, "code": "no_access", "message": "<fixed text>"}` |
| Record not owned or not found | HTTP 404 (`request.not_found()`), the same answer for both cases, no hint |
| Read-only GET | `readonly=True` in the decorator (F45) |
| Forms | POST with Odoo CSRF; success redirects with `?hpe_notice=<code>` (never a message in the URL) |
| JSON from forms | pattern for later specs (answers G-L1-106 without changing it): `type="http"`, `methods=["POST"]`, CSRF on, body parsed with `request.get_json_data()` or form fields, answer built with `request.make_json_response({...})` so that CSRF protection stays and no `type="json"` error envelope is needed |
| Caching | pages rendered by `_hpe_render` send `Cache-Control: no-store` |
| Errors | fixed, translated texts (`_hpe_generic_error`, `_hpe_error_message`); never `str(exception)` |

## 2. `GET /my/ess`

```python
@route("/my/ess", type="http", auth="user", website=True, readonly=True, methods=["GET"])
def hpe_dashboard(self, **kw): ...
```

| Item | Value |
|---|---|
| Method | GET only (other methods are not routed, never 200) |
| Query | none used; `hpe_notice=<code>` is read by `_hpe_render` (unknown codes ignored) |
| Auth | `user`; portal or internal users |
| Success | 200, template `hr_portal_eg.portal_hpe_dashboard`, `page_name` set by `_hpe_render`, `hpe_page_key = "dashboard"`, breadcrumbs `[Home > Employee Self-Service]` (the page title is the last, unlinked item) |
| Template values | `employee` (record), `header` (dict from `_hpe_portal_header_values()`), `hpe_cards` (list), `hpe_tiles` (list), plus values added by `_hpe_render` |
| No employee (Sara, Omar-without-flag, internal user without flag, revoked user) | 303, `Location: /my?hpe_notice=no_access` |
| Anonymous | 303 to the login page (Odoo) |
| Company B user | same page, values of his own employee only |
| Headers | `Cache-Control: no-store` |
| Data read | only `employee` and its header values; tiles and cards come from the extension methods |

Response structure (logical classes, ids used by tests):

```html
<div id="hpe_dashboard">
  <div class="o_hpe_welcome">... "Welcome, <name>" job title, department, company ...</div>
  <div class="o_hpe_cards row g-2 mb-3" t-if="hpe_cards">
    <div class="col-6"><a class="o_hpe_card o_hpe_card_{tone}"> title, value, subtitle </a></div>
  </div>
  <div class="o_hpe_tiles row g-2" t-if="hpe_tiles">
    <div class="col-4"><a class="o_hpe_tile" href="{url}"><i class="fa {icon}"/> title <span class="badge">badge</span></a></div>
  </div>
  <t t-else=""> empty state: "Nothing to show yet" / "No services are available for you yet. Please contact HR." / fa-info-circle </t>
</div>
```

Security notes: the route reads no parameter that selects a record; two users with different sessions get
different employees by construction (tests `test_dashboard_isolation`, `test_cache_header`).

## 3. `GET /my` (native route, behaviour added)

| Item | Value |
|---|---|
| Route | `home` of `CustomerPortal` (F42), not redeclared, only `_prepare_home_portal_values` is overridden |
| Added value | `hpe_has_access` boolean, computed from `_hpe_get_portal_employee()` on each page render |
| Template | `hr_portal_eg.portal_hpe_my_home_entry` (inherit of `portal.portal_my_home`) |
| Card | `id="portal_hpe_category"`, title "Employee Self-Service", url `/my/ess`; absent when `hpe_has_access` is false |
| Notice | spec 001's inherit shows the message of `?hpe_notice=no_access`, except for a user who now has access (the card is shown, so a stale link must not say the opposite) |
| `/my/counters` | unchanged: no key of ours is requested or returned |

## 4. Routes NOT added by this spec

| Not added | Reason |
|---|---|
| grant / revoke over HTTP | backend only, from the employee form |
| `/my/ess/<anything>` pages | specs 003 to 006 |
| any `type="json"` route | no AJAX in this spec |

## 5. Test obligations

| Test | Class | Check |
|---|---|---|
| anonymous redirect | `TestPortalShellSecurity` | 303 to login, no employee data |
| customer redirect | `TestPortalShellSecurity` | 303 `/my?hpe_notice=no_access` |
| mid-session revoke | `TestPortalShellSecurity` | 200 then 303 in one session |
| other employee isolation | `TestPortalShellSecurity` | Mona's page never contains Youssef's name |
| GET only | `TestPortalShell` | POST is not answered with 200 and changes nothing |
| `/my` card | `TestMyHomeEntry` | present for Mona, absent for Sara |
