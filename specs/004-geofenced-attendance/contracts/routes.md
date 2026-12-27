# Contracts: HTTP routes (spec 004)

Controller: `addons/hr_portal_eg_attendance/controllers/portal.py`, class `HrPortalAttendance(HrPortal)` (import
`from odoo.addons.hr_portal_eg.controllers.portal import HrPortal`). Both routes: `type="http"`, `auth="user"`,
`website=True`. Employee only from `self._hpe_employee_or_redirect()`; no employee id exists in any parameter.

## R1. `GET /my/ess/attendance`

| Item | Value |
|---|---|
| Method name | `hpe_attendance(self, **kwargs)`, `@route("/my/ess/attendance", type="http", auth="user", methods=["GET"], website=True, readonly=True)` |
| Parameters | `month`, where only `previous` has an effect (spec 018, FR-048); `hpe_notice` is handled by `_hpe_render` |
| Ownership | the page shows only the session employee's data (`_hpe_attendance_page_values()` is pinned to the employee) |
| Success | HTTP 200, `self._hpe_render("hr_portal_eg_attendance.portal_hpe_attendance", {"employee": employee, "hpe_att": employee._hpe_attendance_page_values()}, "attendance")` |
| No employee (anonymous is redirected by `auth="user"`; customer or revoked) | redirect `/my?hpe_notice=no_access` (from `_hpe_employee_or_redirect`) |
| Other errors | none expected; a `UserError` is not raised by the page method |
| Template | `hr_portal_eg_attendance.portal_hpe_attendance` (page key `attendance`, breadcrumb title "Attendance") |

## R2. `POST /my/ess/attendance/check`

| Item | Value |
|---|---|
| Method name | `hpe_attendance_check(self, **kwargs)`, `@route("/my/ess/attendance/check", type="http", auth="user", methods=["POST"], website=True)` (CSRF stays enabled by default) |
| Parameters (allow-list, read with `kwargs.get`) | `action` (`check_in`/`check_out`), `latitude`, `longitude`, `accuracy`, `position_ts`. Every other parameter, including `employee_id`, `state`, `company_id`, `distance`, is ignored. `csrf_token` is consumed by Odoo. |
| Validation | none in the controller: the strings go unchanged to `employee._hpe_attendance_check(action, latitude, longitude, accuracy, position_ts, ip_address=request.geoip.ip, browser=request.httprequest.user_agent.browser)` (`ip` and `browser` come from the request, never from parameters) |
| Ownership | employee from the session |
| Success and business refusal | HTTP 200, JSON body `request.make_json_response(result)` with the dict of `contracts/methods.md` §3.2 (`ok`, `code`, `message`, `state`, `location_name`, `distance_m`) |
| No employee (customer, revoked, archived) | HTTP 200 JSON `{"ok": false, "code": "no_access", "message": "Your account does not have access to Employee Self-Service. Please contact HR.", "state": false, "location_name": false, "distance_m": false}`; nothing recorded (the redirect of `_hpe_employee_or_redirect` is not returned to an AJAX caller) |
| Missing or wrong CSRF token | Odoo answers HTTP 400 "Session expired (invalid CSRF token)" before the method runs; nothing recorded |
| Anonymous | redirected to login by `auth="user"` |
| Unexpected exception | `_logger.exception("Attendance check failed")` then HTTP 200 JSON with `code` `error` and message `Something went wrong. Please try again or contact HR.`; exceptions of class `psycopg2.OperationalError` are re-raised (Odoo retries the request, research D16) |
| GET | HTTP 405 (route is POST only) |
| Side effects | on `ok: true` one native attendance created or closed (see methods contract); never anything else |

### Message and code table (from `contracts/methods.md` §3.2)

`checked_in`, `checked_out`, `invalid_action`, `invalid_position`, `invalid_accuracy`, `invalid_timestamp`,
`stale_position`, `already_checked_in`, `not_checked_in`, `no_location`, `location_not_configured`, `low_accuracy`,
`outside`, `error`, plus `no_access` (controller only). Texts are fixed and translated; no exception text is ever
returned.

## Native systray routes of `hr_attendance` (guarded, `controllers/native_guard.py`)

`HrPortalAttendanceNativeGuard(HrAttendance)` overrides two native `type="jsonrpc"`, `auth="user"` routes. Without the
guard a portal employee could record an attendance with no position (FR-014).

| Route | Portal user (employee or customer) | Internal user |
|---|---|---|
| `/hr_attendance/systray_check_in_out` | 404, nothing recorded | native behaviour (gap G-L1-040) |
| `/hr_attendance/attendance_user_data` | 404 | native behaviour |

`ir.http.lazy_session_info()`, callable by RPC, returns the same data: the key `attendance_user_data` is removed for
portal users (`models/ir_http.py`).
**Not guarded: the native kiosk.** Its routes are `auth="public"` and need only the company's kiosk key, which is part of the
kiosk page address. Portal users cannot read the key in Odoo (`test_portal_user_cannot_read_kiosk_address`), but whoever copies
the address from the kiosk device can call `/hr_attendance/manual_selection` and record any employee of the company with
no position. The kiosk PIN is off by default. Accepted risk: gap G-L1-040.

## Browser-side messages (not routes; rendered by the template, see plan "Interaction")

| key | English text |
|---|---|
| `denied` | Location permission is blocked. Allow location access for this site in your browser settings and try again. |
| `unavailable` | Your location is not available right now. Move to an open area and try again. |
| `timeout` | Getting your location took too long. Please try again. |
| `unsupported` | This browser cannot share your location. Open this page in a modern browser. |
| `insecure` | Location needs a secure connection (HTTPS). Please open the HTTPS address of this site. |
| `network` | Could not reach the server. Check your connection and try again. |
| `sending` | Checking your location... |

## Notice codes

No `hpe_notice` codes are added by this spec (results are shown in place; the page reloads after success).
