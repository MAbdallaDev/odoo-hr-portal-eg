# Contract: HTTP routes of `hr_portal_eg_leave`

Controller: `addons/hr_portal_eg_leave/controllers/portal.py`, class `HrPortalLeave(HrPortal)` (import
`from odoo.addons.hr_portal_eg.controllers.portal import HrPortal`).

Common to every route (security-model, brief §6): `type='http'`, `auth='user'`, `website=True`; GET routes have
`methods=['GET']`, `readonly=True`; POST routes have `methods=['POST']` and keep CSRF enabled (the `csrf_token` form field).
Every route starts with `employee = self._hpe_employee_or_redirect()`; when it is not a recordset the redirect is returned
(for the JSON route see §2.4). No route reads an employee id, state, company or user id from the request. Only the
parameters listed are read; any other parameter is ignored. All user-visible texts are in §3.
Anonymous visitors are redirected to `/web/login` by `auth='user'`.

## 1. Page routes

### 1.1 `GET /my/ess/time-off` (method `hpe_time_off`)

| Item | Value |
|---|---|
| Parameters | `page` (query, optional): `parse_int(page, 1, 100000)`; on `UserError` use `1` |
| Calls | `employee._hpe_time_off_page_values(page=page)`; `pager = portal_pager(url="/my/ess/time-off", total=values["total"], page=page, step=20)` (import `pager as portal_pager` from `odoo.addons.portal.controllers.portal`) |
| Render | `self._hpe_render("hr_portal_eg_leave.portal_hpe_time_off", {"employee": employee, **values, "pager": pager}, "time_off")` |
| Template content | balances block (empty -> no block), request list (table on `md+`, cards below), button "Request time off" (`/my/ess/time-off/new`), empty state "You have no time off requests yet." with the button, pager (`portal.pager`) |
| Success | HTTP 200 |
| Errors | no employee -> redirect `/my?hpe_notice=no_access` |

### 1.2 `GET /my/ess/time-off/new` (method `hpe_time_off_new`)

| Item | Value |
|---|---|
| Parameters | none |
| Calls | `employee._hpe_leave_form_values()` |
| Render | `portal_hpe_time_off_new` with `{"employee", **form_values, "hpe_error": False, "form": {}}` (`form` = the posted values to refill after an error), page key `time_off` |
| Content | form `POST /my/ess/time-off/new`, `enctype="multipart/form-data"`, hidden `csrf_token`; fields in §2.1; a `.o_hpe_duration` area |

### 1.3 `GET /my/ess/time-off/<int:leave_id>` (method `hpe_time_off_detail`)

| Item | Value |
|---|---|
| Parameters | `leave_id` (path, int) |
| Calls | `employee._hpe_leave_detail_values(leave_id)` |
| Not found or not owned | `raise request.not_found()` (HTTP 404, identical body for both cases) |
| Render | `portal_hpe_time_off_detail`, page key `time_off`; shows type, dates, period or hours, duration, portal status, native state label, description, attachment names, and buttons: "Withdraw" (form POST to `/withdraw`, with `confirm` text) when `can_withdraw`; "Cancel request" (form POST to `/cancel` with an optional reason textarea) when `can_cancel`; no button otherwise |
| Notices | `?hpe_notice=` codes of §3.3 are shown by `_hpe_render` |

## 2. Action routes

### 2.1 `POST /my/ess/time-off/new` (method `hpe_time_off_submit`)

Parameters (allow-list; all strings; missing = `None`):

| Name | Source | Rule (validated in `_hpe_leave_check`) |
|---|---|---|
| `csrf_token` | form | framework; failure = HTTP 400, nothing created |
| `holiday_status_id` | form | integer, must be in the offered types |
| `request_date_from`, `request_date_to` | form | ISO date `YYYY-MM-DD`, end >= start |
| `request_date_from_period`, `request_date_to_period` | form | `am` or `pm`; used only for half-day types |
| `request_hour_from`, `request_hour_to` | form | float 0..23.5, multiple of 0.5, end > start; used only for hour types |
| `name` | form | text, stripped, maximum 1000 characters |
| `attachment` | multipart file (`request.httprequest.files.get("attachment")`) | empty file name = no file; validated by `validate_upload` (10 MB, PDF/JPEG/PNG/WEBP sniffed) only when the type requires a document |

Flow: `values = {key: request.params.get(key) for key in ALLOWED_KEYS}`; `upload = files.get("attachment")` (treated as
`None` when `not upload or not upload.filename`); `try: leave_id = employee._hpe_leave_create(values, upload)`;
`except UserError as error:` re-render the form page (HTTP 200) with `hpe_error = error.args[0]` (the fixed message;
allowed because every `UserError` that reaches here is raised by `_hpe_leave_check` or `_hpe_leave_create` with a literal
translated string, never built from `str(exception)`) and `form = values`;
`except Exception:` `_logger.exception("time off submit failed")` and render the form with `self._hpe_generic_error()`.

| Outcome | Response |
|---|---|
| Success | `self._hpe_redirect("/my/ess/time-off/%d" % leave_id, notice="time_off_submitted")` (HTTP 303) |
| Validation failure | HTTP 200, form page with the fixed message in an alert and the values refilled; no record created |
| Unexpected error | HTTP 200, form page with "Something went wrong. Please try again or contact HR." |
| No employee | redirect `/my?hpe_notice=no_access` |

### 2.2 `POST /my/ess/time-off/<int:leave_id>/withdraw` (method `hpe_time_off_withdraw`)

Parameters: `leave_id` (path), `csrf_token`. No other parameter is read.

| Outcome | Response |
|---|---|
| Deleted | redirect `/my/ess/time-off?hpe_notice=time_off_withdrawn` |
| Not found or not owned | `request.not_found()` (404), nothing changed |
| Found but not allowed (state or date) | redirect `/my/ess/time-off/<leave_id>?hpe_notice=time_off_locked`, nothing changed |
| Missing CSRF | HTTP 400 |

### 2.3 `POST /my/ess/time-off/<int:leave_id>/cancel` (method `hpe_time_off_cancel`)

Parameters: `leave_id` (path), `csrf_token`, `reason` (optional form text, stripped, maximum 500 characters; longer ->
redirect to the detail page with notice `time_off_reason_too_long`).

| Outcome | Response |
|---|---|
| Cancelled | redirect `/my/ess/time-off/<leave_id>?hpe_notice=time_off_cancelled` |
| Not found or not owned | 404 |
| Not allowed | redirect `/my/ess/time-off/<leave_id>?hpe_notice=time_off_locked` |
| Missing CSRF | HTTP 400 |

### 2.4 `POST /my/ess/time-off/preview` (method `hpe_time_off_preview`) - JSON

Route declared before the `<int:leave_id>` routes (no clash: `preview` is not an int). Parameters: `csrf_token` and the same
allow-listed fields as 2.1 except `attachment` and `name`. Returns `request.make_json_response(result)`.

| Outcome | Body | Status |
|---|---|---|
| Duration computed | `{"ok": true, "display": "2 days", "days": 2.0, "hours": 16.0}` | 200 |
| Fixed validation message (type, dates, period, hours, no working time) | `{"ok": false, "message": "<fixed text>"}` | 200 |
| Unexpected error | `{"ok": false, "message": "The duration could not be calculated."}` | 200 |
| No employee | `{"ok": false, "message": "Your account does not have access to Employee Self-Service. Please contact HR."}` | 403 |
| Missing CSRF | framework error | 400 |

The preview never runs the overlap, balance, mandatory-day or document checks (`full=False`); it creates nothing.

## 3. Fixed messages (all translatable)

### 3.1 Form and preview messages (`UserError` of `_hpe_leave_check`)

| Code | Text |
|---|---|
| type | "This time off type is not available." |
| date format | "Please enter a valid date." |
| date order | "The end date must be on or after the start date." |
| period | "The selected period is not valid." |
| hours | "Please choose a start and end time. The end must be after the start." |
| description length | "The description is too long. The maximum is 1000 characters." |
| no working time | "The selected dates contain no working time." |
| overlap | "You already have time off on some of these days." |
| balance | "You do not have enough balance for this time off type." |
| mandatory day | "These dates include a mandatory working day." |
| document missing | "Please attach a supporting document for this time off type." |
| document invalid | the messages of `validate_upload`: "The file is too large. The maximum size is 10 MB.", "This file type is not allowed. Allowed types: PDF, JPEG, PNG, WEBP.", "The file is empty." |
| native refusal at create | "Your time off request could not be submitted. Please check the dates and try again." |
| preview failure | "The duration could not be calculated." |

### 3.2 Action messages

| Code | Text |
|---|---|
| locked | "This request can no longer be changed from the portal. Please contact HR." |
| reason too long | "The reason is too long. The maximum is 500 characters." |
| generic | "Something went wrong. Please try again or contact HR." (`HrPortal._hpe_generic_error()`) |
| no access | "Your account does not have access to Employee Self-Service. Please contact HR." (core notice `no_access`) |

### 3.3 Notice codes added to `_hpe_notice_messages()` (override with `super()`)

| Code | Text |
|---|---|
| `time_off_submitted` | "Your time off request was submitted." |
| `time_off_withdrawn` | "Your time off request was withdrawn." |
| `time_off_cancelled` | "Your time off request was cancelled." |
| `time_off_locked` | "This request can no longer be changed from the portal. Please contact HR." |
| `time_off_reason_too_long` | "The reason is too long. The maximum is 500 characters." |

Only these codes are accepted from `?hpe_notice=`; anything else is ignored. No free text ever travels in a URL.

### 3.4 Labels

Portal statuses: "Pending", "Approved", "Refused", "Cancelled". Period labels: "Morning", "Afternoon". Page texts: see the
templates (tasks T016, T022), all in English in source and translated in spec 006.

## 4. Route-level security matrix (to be proven by `TestTimeOffSecurity`)

| Case | Expected |
|---|---|
| Anonymous on any route | redirect to `/web/login` |
| Sara (portal customer, no employee group) | GET -> redirect `/my?hpe_notice=no_access`; POST preview -> 403 JSON; no record created |
| Mona on Youssef's id (detail, withdraw, cancel) | 404, same body as an unknown id, nothing changed |
| POST without `csrf_token` | HTTP 400, nothing created or changed |
| POST with extra `employee_id`, `state`, `company_id`, `user_id`, `date_from` | ignored; leave belongs to the session employee, state `confirm` |
| Ahmed (company B) on Mona's id | 404 |
| `call_kw` on `hr.leave`, `hr.leave.type`, `hr.leave.allocation` as Mona or Sara | access error (`JsonRpcException`) |
| `/web/content/<attachment of own leave>` as Mona | denied (no read access on the record) |
