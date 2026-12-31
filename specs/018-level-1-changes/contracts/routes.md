# Contracts: routes of spec 018

This spec adds **one route**, the PDF of section 5 (third round). It changes where three native routes send a portal employee, and what the header and `/my` show.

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
| Change | every portal user: the cards that open `/my/addresses` and `/my/security` are not in the page (`groups="base.group_user"`) |
| Not changed | entry card "Employee Self-Service", notice (only for employees without access), cards of other addons, internal users |

## 3. Header of every page with `portal.frontend_layout`

| Case | Response |
|---|---|
| Logged in, company with its own logo | `<a class="navbar-brand">` with `img.o_hpe_brand_logo` (`/logo.png?company=<id>`, `alt=""`) and `bdi.o_hpe_brand_name` |
| Logged in, company without a logo | `span.o_hpe_brand_mark` with the initials (`aria-hidden="true"`) and `bdi.o_hpe_brand_name` |
| Portal employee with access | one menu: "My Profile" `/my/ess/profile`, "Password" `/my/security`, "Log out" `/web/session/logout?redirect=/` |
| Other portal users (Omar, Sara) | Odoo's menu with every entry of other addons, and before its divider "Addresses" `/my/addresses` and "Connection & Security" `/my/security`; My Account `/my/home` and Logout are Odoo's |
| Internal user | Odoo's menu, unchanged |
| Visitor without a login | Odoo's logo, unchanged |

The page "not found" (HTTP 404) has the same header.

## 4. Routes that must not change

| Route | Guard | Proof |
|---|---|---|
| `/my/account` | redirect to the profile (spec 003) | `TestAccountGuard.*` stays green |
| `/my/address/submit` | refused for the own contact (spec 003) | the same |
| `/my/addresses` | opens as before; only the card is gone (FR-011) | T010 |
| `/my/security` | Odoo's own checks of the password (FR-009) | `TestAccountGuard.test_password_change_still_works`, T010 |
| `/my/ess/attendance/check` | same decision, same codes; only the shown name of the location follows the language | T015 |

## 5. `GET /my/ess/contract/pdf` (third round, C-16)

`HrPortalProfile.hpe_contract_pdf(self, **kw)`: `type="http", auth="user", website=True, readonly=True, methods=["GET"]`. It takes no id and reads no value of
the request.

| Case | Answer |
|---|---|
| Employee with access and a contract version | 200, `application/pdf`, `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, `Content-Disposition: attachment; filename=contract-details-<YYYY-MM-DD>.pdf` |
| Employee with access, no contract version | 303 to `/my/ess/contract` (empty state) |
| wkhtmltopdf missing, failed, or no PDF came back | 303 to `/my/ess/contract?hpe_notice=contract_pdf_failed`; the page shows "The PDF could not be created. Please try again later or contact HR." |
| Employee without access, customer, internal user without the portal | 303 to `/my?hpe_notice=no_access`, as the page |
| Visitor | redirect to `/web/login` |
| Any value in the address (`employee_id`, `docids`, `context`, `report_type`) | no effect |
| `/report/html/...`, `/report/pdf/...`, `/report/text/...` and `/report/download` with a name of this feature, with or without ids | no contract for anybody: there is no such report (research D18) |

## 6. Attendance (fourth round, C-24 to C-28)

| Route | Change |
|---|---|
| `GET /my/ess/attendance` | reads one value, `month`; only `previous` has an effect (FR-048). Everything else, also an employee, a date or a company, is ignored. Opening the page writes nothing |
| `POST /my/ess/attendance/check` | the same five values. New codes: `already_today`, `too_early`, `too_late`, `day_off`, `public_holiday`, `time_off`, `missed_check_out` (contracts/methods.md §12.3), all with HTTP 200 and `ok: false` |

The page: the dialog `.o_hpe_confirm` (title, "Check out", "Cancel") is there only when `confirm_check_out` is true; the script asks only when it is there.
