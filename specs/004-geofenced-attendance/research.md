# Research: Work locations and geofenced attendance

Odoo source: Odoo 19.0 Community at commit `64caf95d` (see `docs/odoo19-reference.md`, gap
G-GEN-011). Paths are relative to `odoo-src/odoo/`. Facts already listed in
`docs/odoo19-reference.md` §5 are repeated here when this spec depends on them.

## Decisions

### D1. Extend `hr.work.location`, no new location model

- **Decision**: add `hpe_geofence_enabled`, `hpe_latitude`, `hpe_longitude`, `hpe_radius_m`,
  `hpe_max_accuracy_m` to the native model.
- **Rationale**: brief §8; the employee's work location already lives on the contract version
  (`hr.version.work_location_id`), so no second link has to be maintained. Avoids two parallel
  geofence systems that could disagree.
- **Alternatives**: a `hr.portal.geofence` model linked to locations (rejected: duplicates data,
  two places to configure); polygons (rejected: needs a map editor, no JS library allowed).

### D2. Geofence enabled computed from the location type, but editable

- **Decision**: stored compute `location_type != 'home'`, `readonly=False`, `precompute=True`.
- **Rationale**: brief §8 says Home locations accept any position; HR may still turn a Home
  geofence on (for an employee's registered home address) or turn off a location temporarily.
- **Alternatives**: plain Boolean default True (Home would be geofenced by mistake); hard rule
  "home never geofenced" (too rigid).

### D3. `0, 0` means "not configured"

- **Decision**: a geofence-enabled location with latitude and longitude both 0 is not usable and
  answers `location_not_configured` when it is the only candidate.
- **Rationale**: Float fields cannot be empty in Odoo (they read 0.0); `0, 0` is in the Gulf of
  Guinea and never an office. Avoids an extra "configured" Boolean that could disagree with the
  coordinates.
- **Alternatives**: separate Boolean `hpe_configured` (rejected: redundant state).

### D4. Server-side decision only, nearest configured location decides

- **Decision**: the browser sends raw latitude, longitude, accuracy and timestamp; the server
  computes the Haversine distance (mean Earth radius 6 371 008.8 m) to each usable allowed
  location, takes the nearest, checks the accuracy against that location's maximum, then the
  distance against its radius.
- **Rationale**: brief §8 wording ("picks the nearest, and accepts only if distance <= radius").
  Haversine error at office scale is far below GPS accuracy.
- **Alternatives**: accept if inside any geofence (better for overlapping geofences of different
  sizes; recorded as gap G-L1-047); `distance + accuracy <= radius` (too strict indoors, where
  accuracy is often 20-40 m).

### D5. Validation order and reason codes

- **Decision**: action → numbers → freshness → lock → state vs action → allowed locations →
  usable locations → accuracy → distance. Reason codes: `checked_in`, `checked_out`,
  `invalid_action`, `invalid_position`, `invalid_accuracy`, `invalid_timestamp`, `stale_position`,
  `low_accuracy`, `no_location`, `location_not_configured`, `outside`, `already_checked_in`,
  `not_checked_in`, plus `no_access` (controller, no employee) and `error` (controller, unexpected
  exception).
- **Rationale**: cheap input checks first, before the row lock, so invalid requests never hold a
  lock; the state check comes right after the lock so a double tap answers "already checked in"
  even when the second position would be outside.
- **Alternatives**: state check before the numbers (would reveal state to malformed requests; no
  value).

### D6. Freshness window 120 s back, 60 s forward

- **Decision**: `position_ts` is milliseconds since epoch; age = server now − timestamp. Age
  > 120 s → `stale_position`; age < −60 s → `invalid_timestamp`.
- **Rationale**: brief §8 fixes 120 s; architecture §9 asks for a small tolerance for phone clocks
  that run ahead. 60 s covers normal NTP drift.
- **Alternatives**: trust the server receive time only (a cached old position could be replayed
  by the page); compare with a server-issued nonce time (needs an extra request; gap G-L1-042).

### D7. Concurrency: waiting row lock on the employee

- **Decision**: `self.env.cr.execute(SQL("SELECT id FROM hr_employee WHERE id = %s FOR UPDATE",
  self.id))`, then invalidate the cached `last_attendance_id` and read `attendance_state`.
- **Rationale**: brief §8 asks for `SELECT ... FOR UPDATE`. `lock_for_update()` uses `SKIP LOCKED`
  and raises `LockError` (odoo19-reference §1), which would need its own message. With a waiting
  lock, a second concurrent request blocks until the first commits; because the first transaction
  updated the same `hr_employee` row (the stored `last_attendance_id`, `last_check_in`), the
  second request, running in REPEATABLE READ, gets a serialization failure when its lock is
  granted. Odoo retries HTTP requests on serialization failures (up to 5 tries); the retry starts
  a new snapshot, sees the open attendance and answers `already_checked_in`. Automated tests run
  in one transaction, so they prove the sequential double submit; the true concurrent case is a
  manual check (quickstart) and gap G-L1-046.
- **Alternatives**: `FOR UPDATE NOWAIT` (immediate `LockNotAvailable`, also retried, but more
  retries under load); a unique partial index on open attendances (native `_check_validity`
  already refuses overlapping attendances, but only after the second insert, with a technical
  message).

### D8. Use the native check-in/out method with a portal mode

- **Decision**: call `employee.sudo()._attendance_action_change(geo_information)` with keys
  `latitude`, `longitude`, `ip_address`, `browser`, `mode`, `location`; then write the `hpe_*`
  fields on the returned attendance. Add selection value `('hpe_portal', 'Employee Portal')` to
  `in_mode` and `out_mode` with `ondelete='set default'`.
- **Rationale**: constitution III (native records, native methods); the native method builds the
  `in_*`/`out_*` keys itself. A dedicated mode lets HR filter and audit portal punches; the native
  values `kiosk`, `systray`, `manual`, `technical` mean other channels.
- **Alternatives**: reuse `systray` (hides the origin); create `hr.attendance` directly (skips the
  native close logic and its error for a missing check-in).

### D9. Positions on accepted punches only; retention per company

- **Decision**: refused attempts are not stored. `res.company.hpe_location_retention_days`
  (0 = keep, 0..3650); daily cron `hr.attendance._cron_hpe_clear_old_locations()` clears
  `in/out_latitude`, `in/out_longitude`, `in/out_location`, `in/out_ip_address`,
  `hpe_in/out_accuracy_m` on attendances whose `check_in` is older than the setting, at most 5000
  records per company per run. Times, mode, browser, matched location and distance are kept as
  business evidence.
- **Rationale**: constitution VII (retention configurable per company, default keep).
- **Alternatives**: delete attendances (loses working time data); store refused attempts for HR
  (gap G-L1-043).

### D10. JSON answer from a `type='http'` POST

- **Decision**: `POST /my/ess/attendance/check` with `FormData` including `csrf_token`; the route
  returns `request.make_json_response(result)`; the Interaction shows the message and reloads the
  page on success.
- **Rationale**: odoo19-reference §11 (state changes as `type='http'` POST with CSRF, JSON answer);
  a full form post cannot carry the position without JavaScript anyway.
- **Alternatives**: `type='jsonrpc'` route (CSRF is not checked on JSON-RPC routes; constitution
  S-06 requires POST + CSRF).

### D11. "Today" and "this week" in the employee's timezone

- **Decision**: today = `datetime.now(tz).date()` with `tz = employee._get_tz()`; attendances are
  grouped by the native stored `hr.attendance.date` (already computed in the employee's timezone);
  week start from `res.lang.week_start` of the user's language; history = four calendar weeks, `date >=
  week start − 21 days` (design review of 2026-12-17; before: last 30 days). Since spec 018 (D27): the weeks of the current or the
  previous month.
- **Rationale**: architecture §9; reuse of the native `date` avoids a second timezone conversion.

### D12. Geofence ignores the native "Device & Location Tracking" company setting

- **Decision**: the portal always stores the position, IP and browser of accepted punches, even
  when `res.company.attendance_device_tracking` is off.
- **Rationale**: the position is the proof of the geofence decision; the retention setting covers
  privacy. Recorded as gap G-L1-049 for HR confirmation.

### D13. Browser messages are rendered by QWeb, not by `_t()`

- **Decision**: the page template contains hidden `<span class="o_hpe_msg" data-key="denied">...</span>` elements with
  the browser-error texts; the Interaction reads their `textContent`. No `_t()` is needed for these texts.
- **Rationale**: QWeb text nodes are translated on the server in the page language, so the Arabic text reaches the
  browser without relying on the frontend translation bundle (spec 006 FR-014).
- **Alternatives**: `_t()` in the JS file (loading of translations on portal pages not verified).

### D14. Validation inside the model method, raw request strings in

- **Decision**: the controller passes the allow-listed request strings unchanged to
  `hr.employee._hpe_attendance_check()`, which parses them with `tools.validation.parse_float/parse_int` and maps
  failures to reason codes. One code path for the controller and the tests.
- **Alternatives**: parse in the controller (two places to keep in sync).

### D15. Nearest geofenced location decides; a geofence-disabled location is the fallback

- **Decision**: usable geofenced locations are sorted by distance; the nearest must pass accuracy, then radius. If it
  fails and the employee has a usable location with the geofence disabled, that location accepts the punch (distance
  stored as 0). Otherwise the answer is `low_accuracy` when the employee can still be inside (distance up to the radius plus the accuracy), else `outside`. The distance is rounded to the
  metre before comparing (`round(distance) <= radius`).
- **Rationale**: spec scenarios US1.4 and US1.5, brief §8.

### D16. Only `OperationalError` may escape the check route

- **Decision**: the route catches `UserError`/`ValidationError` (fixed message) and every other `Exception` except
  `psycopg2.OperationalError`, which is re-raised so that Odoo's request retry works after a serialization failure
  caused by the row lock (see D7; `odoo/service/model.py:28-30,160-174`).

### D17. Hours shown are the native `worked_hours`

- **Decision**: totals sum the stored native `worked_hours` (calendar-aware), formatted with `format_duration` without the leading zero of the hours ("8:06", gap G-L1-121); an open
  attendance counts 0 (`worked_hours` is `False` while `check_out` is empty).

### D18. The native systray routes refuse portal users

- **Decision**: `/hr_attendance/systray_check_in_out` and `/hr_attendance/attendance_user_data` answer 404 when the user is not
  internal, and `ir.http.lazy_session_info()` drops `attendance_user_data` for them. Internal users keep the native
  behaviour (gap G-L1-040).
- **Rationale**: both routes are `auth='user'` and use `request.env.user`, which is a sudo record, so no access right stops a
  portal employee: the review of 2026-12-22 recorded an attendance without a position this way (FR-014).
- **Alternatives**: refuse in `_attendance_action_change` (also used by the kiosk and by our own check); switch off the
  "Attendances from backend" company setting (it only hides the button).
- **Not covered**: the native kiosk routes. They are public and need only the kiosk key (gap G-L1-040).

## Verified Odoo 19 facts

| Fact | Source |
|---|---|
| `hr.work.location` fields `active`, `name`, `company_id` (required, default env.company), `location_type` selection `home`/`office`/`other` default `office`, `address_id` required | `addons/hr/models/hr_work_location.py:12-20` |
| Work location backend views and action ids `hr_work_location_tree_view`, `hr_work_location_form_view`, `hr_work_location_action` | `addons/hr/views/hr_work_location_views.xml:4,17,40` |
| Native menu `menu_hr_work_location_tree` under HR configuration | `addons/hr/views/hr_views.xml:66-67` |
| ACL on `hr.work.location`: read for `base.group_user`, full for `hr.group_hr_manager` | `addons/hr/security/ir.model.access.csv:16-17` |
| `work_location_id` is a field of `hr.version` (employee reads it through `_inherits`) | `addons/hr/models/hr_version.py:142` |
| `check_company=True` is enforced on write and create only when the model sets `_check_company_auto = True` (default `False`); `hr.employee` does not set it, so `hpe_extra_work_location_ids` needs its own `@api.constrains` (T006) | `odoo/orm/models.py:451,4522,4749`; `grep _check_company_auto addons/hr/models` finds nothing |
| `hr.employee._get_tz()`: calendar tz, then employee tz, then company calendar tz, then UTC | `addons/hr/models/hr_employee.py:1580-1585` |
| Native `jsonrpc` routes `/hr_attendance/systray_check_in_out` and `/hr_attendance/attendance_user_data`, `auth="user"`, no group check | `addons/hr_attendance/controllers/main.py:241-254` |
| `ir.http.lazy_session_info()` adds `attendance_user_data` for any user with an employee | `addons/hr_attendance/models/ir_http.py:10-16` |
| Kiosk routes are `auth="public"` and need only `res.company.attendance_kiosk_key` (field limited to `hr_attendance.group_hr_attendance_user`); `/hr_attendance/manual_selection` asks for the PIN only when `attendance_kiosk_use_pin` is on (default off) | `addons/hr_attendance/controllers/main.py:139-211`, `models/res_company.py:32-34` |
| `hr.attendance.in_mode` selection `kiosk`, `systray`, `manual`, `technical`, default `manual`; `out_mode` adds `auto_check_out` | `addons/hr_attendance/models/hr_attendance.py:65-83` |
| Native position fields `in_latitude`, `in_longitude` (digits (10,7)), `in_location`, `in_ip_address`, `in_browser` and `out_*` equivalents | `addons/hr_attendance/models/hr_attendance.py:60-76` |
| `check_in` required, default now; `check_out`; `date` stored compute, `worked_hours` stored compute | `addons/hr_attendance/models/hr_attendance.py:50-53` |
| `date` computed from `check_in` in `employee._get_tz()` | `addons/hr_attendance/models/hr_attendance.py:88-96` |
| `get_google_maps_url(latitude, longitude)` returns `https://maps.google.com?q=lat,lon` | `addons/hr_attendance/models/hr_attendance.py:27-28` |
| `hr.attendance.write` refuses changing `employee_id` to another employee unless attendance manager | `addons/hr_attendance/models/hr_attendance.py:385-390` |
| `_check_validity` refuses overlapping attendances of one employee | `addons/hr_attendance/models/hr_attendance.py:210-218` |
| `hr.employee._attendance_action_change(geo_information=None)`: creates `hr.attendance` with `in_<key>` values when checked out; otherwise writes `check_out` and `out_<key>` values on the open attendance; raises `UserError` when no open attendance is found | `addons/hr_attendance/models/hr_employee.py:208-245` |
| `attendance_state` computed from `last_attendance_id` (stored on `hr_employee`), `last_check_in`/`last_check_out` stored related | `addons/hr_attendance/models/hr_employee.py:21-30, 203-206` |
| Native geo dict built by the controller: keys `mode`, `location`, `latitude`, `longitude`, `ip_address`, `browser` (`request.httprequest.user_agent.browser`, `request.geoip.ip`) | `addons/hr_attendance/controllers/main.py:57-75` |
| `res.company.attendance_device_tracking` (Device & Location Tracking), default False | `addons/hr_attendance/models/res_company.py:43` |
| ACL `hr.attendance` only for attendance groups; own reader group read-only; rule `employee_id.user_id = user.id` for own reader | `addons/hr_attendance/security/ir.model.access.csv:2-5`, `addons/hr_attendance/security/hr_attendance_security.xml:78-88` |
| Groups `group_hr_attendance_own_reader`, `_officer`, `_user`, `_manager` | `addons/hr_attendance/security/hr_attendance_security.xml:9-32` |
| Native crons pattern (`ir.cron`, `state` code, `model._cron_...()`, interval) and native auto check-out cron | `addons/hr_attendance/data/hr_attendance_data.xml:4-20` |
| `hr_attendance` depends on `hr`, `barcodes`, `base_geolocalize` | `addons/hr_attendance/__manifest__.py:18` |
| `request.make_json_response(data, headers=None, cookies=None, status=200)` | `odoo/http.py:2150` |
| Concurrency errors retried: `LockNotAvailable`, `SerializationFailure`, `DeadlockDetected`, max 5 tries; HTTP dispatch wrapped in `service.model.retrying` | `odoo/service/model.py:28-30, 160-174`; `odoo/http.py:39-43` |
| `SQL` wrapper for raw queries | `odoo/tools/sql.py:46` |
| `lock_for_update()` uses `SKIP LOCKED` and raises `LockError` | `docs/odoo19-reference.md` §1 (`odoo/orm/models.py:5583-5608`) |
| `res.lang.week_start` selection (`'1'` Monday .. `'7'` Sunday) | `odoo/addons/base/models/res_lang.py:91` |
| Interaction API helpers `waitFor()` and `locked(fn, useLoadingAnimation=false)` | `addons/web/static/src/public/interaction.js:192, 345` |
| `web_tour` is `auto_install` with only `web` as dependency; `HttpCase.start_tour(url_path, tour_name, ...)` | `addons/web_tour/__manifest__.py:13, 70`; `odoo/tests/common.py:2590` |
| `models.Constraint` declaration of SQL constraints in Odoo 19 | `docs/odoo19-reference.md` §1 |
| Font Awesome 4 icon `fa-clock-o`, `fa-map-marker` shipped with Odoo | `addons/web/static/src/libs/fontawesome/css/font-awesome.css` |
| `_attendance_action_change` reads `self.attendance_state`, so the lock and the cache invalidation of `last_attendance_id` / `attendance_state` must come first | `addons/hr_attendance/models/hr_employee.py:196-212` |
| `worked_hours` is `False` when `check_out` is empty, otherwise `_get_worked_hours_in_range` | `addons/hr_attendance/models/hr_attendance.py:166-175` |
| Native attendance form groups `check_in_group` / `check_out_group` (xpath anchors); native GPS and IP fields hidden unless `in_mode != 'manual'` and the company tracks devices | `addons/hr_attendance/views/hr_attendance_view.xml:139-190` |
| Native attendance list view contains `in_mode` (anchor for added columns) | `addons/hr_attendance/views/hr_attendance_view.xml:27` |
| Employee form: `work_location_id` inside the group "Location" (anchor for the extra locations field) | `addons/hr/views/hr_employee_views.xml:165-172` |
| Work location form: first group holds `name`, `address_id`, `location_type`; list view `hr_work_location_tree_view` | `addons/hr/views/hr_work_location_views.xml:4,17-36` |
| `format_date(env, value, lang_code=None, date_format=False)`, `format_datetime(env, value, tz=False, dt_format='medium')`, `format_time(env, value, tz=False, time_format='medium')`, `format_duration(value)` | `odoo/tools/misc.py:1417,1480,1531,1659` |
| `dt_format="short"` / `time_format="short"` remove `:%S` from the language `time_format` (12- or 24-hour clock follows `res.lang`); `format_duration` pads hours to two digits ("08:06") | `odoo/tools/misc.py:1520-1523,1572-1573,1659-1670` |
| `hr.employee._get_tz()` reads the working calendar timezone before the employee `tz`; the native `hr.attendance.date` uses it | `addons/hr/models/hr_employee.py:1580-1585`, `addons/hr_attendance/models/hr_attendance.py:88-95` |
| `res.lang._lang_get(code)` returns the active language record | `odoo/addons/base/models/res_lang.py:309` |
| `request.geoip.ip` is the remote address (`GeoIP(httprequest.remote_addr)`) | `odoo/http.py:1346-1374,1881` |
| `ir.cron` data record pattern: `model_id`, `state=code`, `code`, `interval_number`, `interval_type` | `addons/hr_attendance/data/hr_attendance_data.xml:4-10` |
| `selection_add` accepts `ondelete={'value': 'set default'}`; `set default` needs a field default (`in_mode` and `out_mode` default `manual`) | `odoo/orm/fields_selection.py:51,139-162`; `addons/hr_attendance/models/hr_attendance.py:65-83` |
| Test CSRF token on an `HttpCase`: `Request.csrf_token(self)` | `addons/portal/tests/test_addresses.py:85` |
| `hr.work.location` list/form/action ids and menu are reused for the officer menu | `addons/hr/views/hr_work_location_views.xml:4,17,40` |
| Project fact: `parse_float` / `parse_int` read strings only (`_text()` gives `""` for numbers, so a Python `float` or `int` is refused); `_hpe_attendance_check` turns `int` and `float` into text first (`format(Decimal(repr(x)), "f")`, because `str(0.00001)` is `"1e-05"`); `NaN`, infinity, `True` and `False` still give text the parsers refuse (T012) | `hr_portal_eg/tools/validation.py:46-89` |
| `fields.Datetime.now()` is `datetime.now()` without microseconds (naive UTC), so the server time in ms can be up to 999 ms early | `odoo/orm/fields_temporal.py:197-203`; process TZ forced to UTC in `odoo/_monkeypatches/__init__.py:57-59` |
| `env._(source)` with no arguments returns the translated text without formatting, so `%(...)s` placeholders survive for a later `%` | `odoo/orm/environments.py:315-348`; `odoo/tools/translate.py:419-430` |
| `/web/dataset/call_kw` refuses any method whose name starts with `_` (or is `@api.private`) with `AccessError` before the model runs; tests can lift this check for a guard run by patching `odoo.service.model.get_public_method` | `odoo/service/model.py:45-79` |
| RPC test on `hr.employee`: `work_location_id` is stored on `hr.version` (`hr.employee` reads it through the current version), so `search_read` of it fails on `hr.version` even if `hr.employee` were readable; read `name` to test the `hr.employee` ACL itself. Without read access, `hr.employee.search_fetch` falls back to `hr.employee.public` | `addons/hr/models/hr_version.py:142`; `addons/hr/models/hr_employee.py:1122-1137` |
| RPC test on `hr.attendance`: a `write` of `check_out` also recomputes overtime (`_update_overtime`, model `hr.attendance.overtime.line`), which raises on its own for a portal user; write `in_mode` to test the `hr.attendance` ACL itself. A portal user matches only the global company rule `hr_attendance_rule_employee_company` | `addons/hr_attendance/models/hr_attendance.py:326,385-402`; `addons/hr_attendance/security/hr_attendance_security.xml:43-47` |
| `from odoo.fields import Domain`: `Domain(field, operator, value)`, `&` and `\|` between domains and `Domain.OR(list)` build the cron search domain (T029); a numeric field is tested with `> 0` or `< 0`, which excludes `NULL` rows | `odoo/fields/__init__.py:20`; `odoo/orm/domains.py:196,308,318,324` |
| Project fact: the OCA lint (`oca-checks-odoo-module`, `xml-deprecated-data-node`) refuses `<odoo><data noupdate="1">`; data files use `<odoo noupdate="1">` (T029) | `make lint` output of 2026-12-22 |
| XML `eval` context of data files: `Command`, `time`, `DateTime`/`datetime`, `timedelta`, `relativedelta`, `ref`, `pytz`; the demo attendances pick the previous Sun-Thu days and convert 08:55/17:05 Cairo time to UTC with `pytz` (T030) | `odoo/tools/convert.py:43-55` |

## Browser facts (W3C Geolocation API, not Odoo)

- `navigator.geolocation.getCurrentPosition(success, error, {enableHighAccuracy, timeout,
  maximumAge})`; `GeolocationPositionError.code` 1 = `PERMISSION_DENIED`, 2 =
  `POSITION_UNAVAILABLE`, 3 = `TIMEOUT`; `position.timestamp` in milliseconds since the epoch;
  `coords.accuracy` in metres (95% confidence radius).
- Available only in secure contexts (HTTPS or `localhost`); Chrome DevTools "Sensors" panel can
  override the location for manual tests.
