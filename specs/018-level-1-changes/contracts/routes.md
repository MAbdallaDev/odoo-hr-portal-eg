# Contracts: routes of spec 018

This spec adds **no new route**. It changes where three native routes send a portal employee, and what the header and `/my` show.

## 1. `HpeHome` in `hr_portal_eg/controllers/web.py` (new file)

```python
class HpeHome(Home):  # odoo.addons.web.controllers.home.Home, see research.md D2
```

| Route | Method | Change |
|---|---|---|
| `/web/login`, `/web/login/totp`, `/web/signup` | `_login_redirect(self, uid, redirect=None)` | no target: `_hpe_landing(uid)`; then always `super()` |
| `/` | `index(self, *args, **kw)`, `@route()` | logged in and `_hpe_landing` gives a path: redirect to it; else `super()` |
| `/odoo`, `/web` and below | `web_client(self, s_action=None, **kw)`, `@route()` | the same |

`@route()` stays empty: address, `auth` and methods are Odoo's.

### Answers

| Person | Login without a target | Login form with `redirect=/odoo?` (site address typed, or after "Log out") | Target `/my/ess/time-off` | Target `/my` |
|---|---|---|---|---|
| Mona, access | `/my/ess` | `/odoo`, then `/my/ess` | kept | kept |
| Omar, employee without access | `/my?hpe_notice=no_access` | `/odoo`, then `/my?hpe_notice=no_access` | kept; the page itself sends to `/my` with the message | kept, no message |
| Sara, customer | `/my` | `/odoo`, then `/my` | kept; as today | kept |
| Karim, internal | `/odoo` | `/odoo` | kept; as today | kept |

- A target given by the browser is passed to `super()` unchanged: Odoo's own checks decide (FR-002).
- `login_success`, `uid`, `employee_id`, `company_id` or `hpe_notice` in the request never change the result: `_hpe_landing` reads only the
  user of the session (FR-005).
- `/my/ess` checks the access again. The landing page gives no right.

## 2. `GET /my`

| Item | Value |
|---|---|
| Change | portal user with access: the cards that open `/my/addresses` and `/my/security` are not in the page |
| Value | `hpe_own_menu` (bool), set beside `hpe_has_access` in `_prepare_home_portal_values`, page only and not for `/my/counters` |
| Not changed | entry card "Employee Self-Service", notice, cards of other addons, everyone else |

## 3. Header of every page with `portal.frontend_layout`

| Case | Response |
|---|---|
| Employee, company with its own logo | `<a class="navbar-brand">` with `img.o_hpe_brand_logo` (`/logo.png?company=<id>`, `alt=""`) and `bdi.o_hpe_brand_name` |
| Employee, company without a logo | `span.o_hpe_brand_mark` with the initials (`aria-hidden="true"`) and `bdi.o_hpe_brand_name` |
| Portal employee with access | one menu: "My Profile" `/my/ess/profile`, "Password" `/my/security`, "Log out" `/web/session/logout?redirect=/` |
| Everyone else | Odoo's logo and Odoo's menu, unchanged |

The page "not found" (HTTP 404) has the same header.

## 4. Routes that must not change

| Route | Guard | Proof |
|---|---|---|
| `/my/account` | redirect to the profile (spec 003) | `TestAccountGuard.*` stays green |
| `/my/address/submit` | refused for the own contact (spec 003) | the same |
| `/my/addresses` | opens as before; only the card is gone (FR-011) | T010 |
| `/my/security` | Odoo's own checks of the password (FR-009) | `TestAccountGuard.test_password_change_still_works`, T010 |
| `/my/ess/attendance/check` | same decision, same codes; only the shown name of the location follows the language | T015 |
