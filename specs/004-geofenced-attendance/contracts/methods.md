# Contracts: Python methods (spec 004)

All methods of `hr.employee` below run on the NON-sudo employee returned by `_hpe_get_portal_employee()` and start
with `self.ensure_one()`; each read goes through `employee = self.sudo()  # sudo: ...` (decisions: a portal user has
no ACL on `hr.employee`). Controllers and templates never receive a sudo recordset.

## 1. Pure helpers: `addons/hr_portal_eg_attendance/tools/geo.py`

```python
EARTH_RADIUS_M = 6371008.8
MAX_POSITION_AGE_MS = 120_000      # position older than this -> stale_position
MAX_FUTURE_SKEW_MS = 60_000        # position newer than this ahead of the server -> invalid_timestamp

def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in metres between two points given in decimal degrees."""
```

Pure, no ORM. `haversine_m(a, b, a, b) == 0.0`. Raises nothing for finite inputs.

## 2. `hr.work.location` (`models/hr_work_location.py`)

| Method | Contract |
|---|---|
| `_hpe_is_usable(self)` | `ensure_one`. Returns `True` when `hpe_geofence_enabled` is false, or when it is true and `(hpe_latitude, hpe_longitude) != (0.0, 0.0)`. |
| `action_hpe_open_map(self)` | `ensure_one`. Returns `{"type": "ir.actions.act_url", "url": "https://www.openstreetmap.org/?mlat=<lat>&mlon=<lon>#map=17/<lat>/<lon>", "target": "new"}`; coordinates formatted `"%.7f"`. Raises `UserError(_("Set the latitude and longitude first."))` when both are 0. Callable by anyone who can read the form (button in the form view). |

## 3. `hr.employee` (`models/hr_employee.py`)

### 3.1 `_hpe_allowed_work_locations(self)` (internal, called under sudo by the other methods)

- Signature: `def _hpe_allowed_work_locations(self)`; `self` may already be sudo.
- Returns an `hr.work.location` recordset (sudo): `(self.work_location_id | self.hpe_extra_work_location_ids)` filtered to
  `active` and `company_id == self.company_id`. Ordered by `id`.
- Never raises. Empty recordset when none.

### 3.2 `_hpe_attendance_check(self, action, latitude, longitude, accuracy, position_ts, ip_address=False, browser=False)`

- `@api.model`: NO. Instance method on one employee. **Caller**: only `HrPortalAttendance.hpe_attendance_check`
  after `_hpe_employee_or_redirect()`; tests.
- Inputs (all raw values as received; strings or numbers; never trusted):
  `action` (`"check_in"` / `"check_out"`), `latitude`, `longitude`, `accuracy`, `position_ts` (ms since epoch, UTC),
  `ip_address` (str or False), `browser` (str or False; truncated to 255 chars by the method).
- Return value, always a dict, **never raises** to the caller for business reasons:

```python
{
    "ok": bool,
    "code": str,                 # reason code, see below
    "message": str,              # fixed, translated, user-facing
    "state": "checked_in" | "checked_out" | False,   # state AFTER the call; False if not read yet (input refused)
    "location_name": str | False,  # matched location on success, else False (nearest on "outside"); shown name, see below
    "distance_m": int | False,     # rounded distance to the matched/nearest geofenced location
}
```

- `location_name` and the names in the messages are the ones to show: since spec 018 `_hpe_local_name()`, so the Arabic
  name on an Arabic page when HR typed one. The name stored on the attendance stays the normal one.
- Codes and fixed messages (English source text; `%(...)s` placeholders filled with `self.env._`):

| code | ok | message |
|---|---|---|
| `checked_in` | True | `You are checked in at %(location)s.` |
| `checked_out` | True | `You are checked out.` |
| `invalid_action` | False | `This action is not valid.` |
| `invalid_position` | False | `Your location could not be read correctly. Please try again.` |
| `invalid_accuracy` | False | `The accuracy of your location is not valid. Please try again.` |
| `invalid_timestamp` | False | `The time of your device looks wrong. Please check the date and time of your device and try again.` |
| `stale_position` | False | `Your device sent an old reading of your location, so nothing was recorded. Please try again.` |
| `already_checked_in` | False | `You are already checked in.` |
| `not_checked_in` | False | `You are not checked in.` |
| `already_today`, `too_early`, `too_late`, `day_off`, `public_holiday`, `time_off`, `missed_check_out` | False | since spec 018, contracts/methods.md §12.3 |
| `no_location` | False | `No work location is set for you. Please contact HR.` |
| `location_not_configured` | False | `Your work location is not set up for check-in yet. Please contact HR.` |
| `low_accuracy` | False | `The reading of your location is weak and may be wrong by about %(accuracy)s m. At most %(max)s m is allowed. Move to an open area and try again.` |
| `outside` | False | `You are %(distance)s away from %(location)s. The allowed distance is %(radius)s m.` |
| `error` | False | `Something went wrong. Please try again or contact HR.` |

- Algorithm (order is binding; stop at the first failure; no record is written before step 8):
  1. `action` not in the two values -> `invalid_action`.
  2. `latitude = parse_float(latitude, -90, 90)`, `longitude = parse_float(longitude, -180, 180)`; `UserError` ->
     `invalid_position`. `accuracy = parse_float(accuracy, 0, 100000)`; `UserError` -> `invalid_accuracy`.
     (`parse_float` rejects `NaN`, `Infinity`, text, `None`.)
  3. `position_ts = parse_int(position_ts, 0, 4102444800000)`; `UserError` -> `invalid_timestamp`. Server now (ms, UTC)
     from `fields.Datetime.now()`. `age = now - position_ts`: `age > MAX_POSITION_AGE_MS` -> `stale_position`;
     `age < -MAX_FUTURE_SKEW_MS` -> `invalid_timestamp`.
  4. Lock: `self.env.cr.execute(SQL("SELECT id FROM hr_employee WHERE id = %s FOR UPDATE", employee.id))`
     (waiting lock, `# sudo:` not needed, raw SQL through `odoo.tools.SQL`). Then
     `employee.invalidate_recordset(["last_attendance_id", "attendance_state"])`.
  5. `status = employee._hpe_attendance_status()` (spec 018, §12.2). `action == "check_in"`: state `checked_in` -> `already_checked_in`, else the
     refusal of the status when there is one. `action == "check_out"`: an open attendance of an earlier day -> `missed_check_out`, nothing
     open -> `not_checked_in`. `state` in the result is the unchanged state.
  6. `locations = employee._hpe_allowed_work_locations()`; empty -> `no_location`. `usable = locations.filtered(_hpe_is_usable)`;
     empty -> `location_not_configured`.
  7. Decision: `geofenced = usable.filtered("hpe_geofence_enabled")` with `haversine_m(...)` distance each, sorted by
     distance then id; `open_locations = usable - geofenced`. If `geofenced`: `nearest = geofenced[0]`,
     `distance = round(d)`; `accuracy_ok = accuracy <= nearest.hpe_max_accuracy_m`; `inside = distance <= nearest.hpe_radius_m`;
     accepted when both. Else if `open_locations`: accepted with `open_locations[0]`, `distance = 0`
     (accuracy not checked). Else refusal: `low_accuracy` if not `accuracy_ok` and the distance is at most the radius plus the accuracy, so the employee can be at the location (placeholders `accuracy` rounded, `max`) else `outside`
     (placeholders `distance`, `location`, `radius`). For `low_accuracy` and `outside` the result carries the nearest
     `location_name` and `distance_m`.
  8. Write inside `with self.env.cr.savepoint():` (a check-in first ends a forgotten attendance, `_hpe_attendance_end_left_open`, spec 018)
     `attendance = employee._attendance_action_change({"mode": "hpe_portal", "location": matched.name, "latitude": latitude, "longitude": longitude, "ip_address": ip_address if isinstance(ip_address, str) else False, "browser": browser[:255] if isinstance(browser, str) else False})`
     then `attendance.write({"hpe_in_work_location_id": matched.id, "hpe_in_distance_m": distance, "hpe_in_accuracy_m": round(accuracy)})`
     for check-in, or the `hpe_out_*` equivalents for check-out. `ValidationError`/`UserError` from the native code ->
     `_logger.warning(...)` without coordinates, result `error`. `# sudo:` comment on the `self.sudo()` of step 0:
     "no ACL on hr.employee/hr.attendance for portal employees; bounded by self.id and the checks above".
  9. Success result as in the table; `state` is the new state.
- Side effects: one `hr.attendance` created or closed on success; nothing else. Never logs coordinates.
- Idempotence: a repeated call with the same action answers `already_checked_in` / `not_checked_in`.
- Test proof: see `tasks.md` (`TestAttendanceCheck*`).

### 3.3 `_hpe_attendance_page_values(self)`

Returns a plain dict for the template (no recordsets, all strings already formatted in the employee's timezone and
the user's language):

```python
{
    "state": "checked_in" | "checked_out",
    "since": str | False,          # "08:57" today, else the language date and the time (format_time / format_datetime short, G-L1-121)
    "since_location": str | False, # hpe_in_work_location_id name of the open attendance (Arabic on an Arabic page, spec 018)
    "can_punch": bool,             # True when at least one allowed location exists
    "location_names": [str],       # names of the allowed locations, for the info line (the same)
    "today_rows": [row],
    "has_history": bool,
    "can_check_in": bool, "refusal": str | False, "missed": [str], "confirm_check_out": bool,  # these: spec 018 §12.4
    "weeks": [{"label": str, "dates": str, "total": str,  # hours as "H:MM", without the leading zero (G-L1-121)
               "days": [{"date": str, "total": str | False, "rows": [row],
               "status": str | False, "tone": "off" | "free" | "absent" | False, "absences": [str]}]}],
    # whole weeks, newest first, back to the one with the first day of last month (spec 019, decision 23); every day up to
    # today, newest first, but a day off only with rows; without rows "status" says why: time off or holiday by name, not checked in, no attendance
}
row = {"check_in": "08:57", "check_out": "17:03" | False, "hours": "8:06" | False, "location": str | False, "missed": bool}
```

- Source: `hr.attendance` of `employee_id = self.id`, `date` in the weeks and months that are shown, `order="check_in desc, id desc"`, `limit=700`, read
  under sudo (`# sudo: no ACL for portal employees; domain pinned to self.id`). `today = self._hpe_today()`. Grouping by
  the native stored `date`. Hours = native `worked_hours` (open attendance = 0).
- Never raises for an employee without attendances (no rows, week totals `"0:00"`).

### 3.4 `_hpe_attendance_status_card(self)`

Returns the dashboard card dict (spec 006 contract), never contains money. It may raise: the hook of
§3.5 isolates it (spec 006).

```python
{"key": "attendance_status", "sequence": 30, "title": <"Attendance">, "value": <str>, "subtitle": <str|"">,
 "url": "/my/ess/attendance", "tone": "success" | "warning" | "neutral"}
```

`value` = `"Checked in since %(time)s"` (time only when the check-in date is today in the employee's timezone, otherwise
`"%(date)s %(time)s"`) with tone `success`; `"Not checked in"` with tone `neutral`. `subtitle` = the matched check-in
location name or `""`; not checked in, `"Tap to check in"` (spec 006, G-L1-083), or `""` when the employee has no
allowed work location (spec 018, G-L1-130). State and reason come from `_hpe_attendance_status()`; texts of every state: spec 018,
contracts/methods.md §12.5.

### 3.5 Hook overrides (called by the core; contract of brief §12)

```python
def _hpe_service_tiles(self):
    tiles = super()._hpe_service_tiles()
    tiles.append({"key": "attendance", "sequence": 40, "title": self.env._("Attendance"),
                  "url": "/my/ess/attendance", "icon": "fa-clock-o", "badge": False})
    return tiles

def _hpe_dashboard_cards(self):
    cards = super()._hpe_dashboard_cards()
    try:  # isolation added by spec 006 (contracts/methods.md §1 there)
        cards.append(self._hpe_attendance_status_card())
    except psycopg2.Error:
        raise
    except Exception:
        _logger.exception("Attendance card failed for employee %s", self.id)
    return cards
```

Spec 006 relies on the card key `attendance_status`, sequence 30.

## 4. `hr.attendance` (`models/hr_attendance.py`)

### `_cron_hpe_clear_old_locations(self)`

- `@api.model`. Called only by the cron `ir_cron_hpe_clear_old_locations` (daily, runs as OdooBot/superuser).
- For each company with `hpe_location_retention_days > 0`: cutoff = `fields.Datetime.now() - timedelta(days=N)`; search
  (sudo, no user data) attendances with `employee_id.company_id = company`, `check_in < cutoff` and any of
  `in_latitude`, `in_longitude`, `out_latitude`, `out_longitude` non-zero or `in_location`, `out_location`,
  `in_ip_address`, `out_ip_address` set or `hpe_in_accuracy_m`, `hpe_out_accuracy_m` non-zero; `limit=5000` per company;
  write `{in_latitude: 0.0, in_longitude: 0.0, out_latitude: 0.0, out_longitude: 0.0, in_location: False,
  out_location: False, in_ip_address: False, out_ip_address: False, hpe_in_accuracy_m: 0, hpe_out_accuracy_m: 0}`.
  Times, mode, browser, matched location and distance are kept.
- Returns `True`. Companies with 0 are skipped.
- `# sudo:` comment: "scheduled cleanup, no user context; bounded by company and cutoff date".

## 5. Who may call what

| Method | Callers |
|---|---|
| `_hpe_attendance_check`, `_hpe_attendance_page_values`, `_hpe_attendance_status_card` | `HrPortalAttendance` controller, dashboard hook, tests |
| `_hpe_allowed_work_locations` | the three methods above |
| `action_hpe_open_map` | backend form button |
| `_cron_hpe_clear_old_locations` | the cron only |
