# Contracts: methods of spec 006

All methods are private (`_hpe_*`) model or controller methods; none is reachable by RPC. Cards
and tiles are plain dicts (see `data-model.md` §1). "Caller" is always a controller after the
employee was resolved by `_hpe_get_portal_employee()`.

Common rules: `self.ensure_one()`; reads under `sudo()` with a `# sudo:` comment and a domain
pinned to `self.id`; return plain values, never recordsets; contributors never raise (D4 of
`research.md`).

## 1. `hr.employee._hpe_dashboard_cards()` in `hr_portal_eg_attendance`

File `addons/hr_portal_eg_attendance/models/hr_employee_dashboard.py`.

```python
def _hpe_dashboard_cards(self):
    cards = super()._hpe_dashboard_cards()
    card = self._hpe_attendance_card()
    if card:
        cards.append(card)
    return cards
```

| Item | Value |
|---|---|
| Inputs | none |
| Returns | `super()` list plus at most one card `attendance_status` |
| Raises | never (the card helper catches `Exception`, logs, returns `None`) |
| Caller | `HrPortal._hpe_dashboard_items` |

## 2. `hr.employee._hpe_attendance_card()` in `hr_portal_eg_attendance`

```python
def _hpe_attendance_card(self):
    """Return the attendance card dict, or None when it cannot be computed."""
```

Algorithm:

1. `employee = self.sudo()  # sudo: portal employee has no ACL on hr.employee; self.id is the session employee`.
2. `attendance = employee.last_attendance_id`; open = `attendance and not attendance.check_out`.
3. `tz = employee._get_tz()`.
4. Open: `check_in` (naive UTC) -> local datetime with `pytz`; time text =
   `format_time(self.env, check_in, tz=tz, time_format="short")`; when the local date differs from
   `self._hpe_today()`, text = `format_datetime(self.env, check_in, tz=tz, dt_format="short")`.
   `value = self.env._("Checked in since %(time)s", time=text)`; `tone = "success"`;
   `subtitle` = name of `attendance.hpe_in_work_location_id` or `""`.
5. Not open: `value = self.env._("Not checked in")`, `tone = "neutral"`,
   `subtitle = self.env._("Tap to check in")`.
6. Card: `{"key": "attendance_status", "sequence": 20, "title": self.env._("Attendance"), "value": ..., "subtitle": ..., "url": "/my/ess/attendance", "tone": ...}`.

An open attendance of an earlier day is still "Checked in since <date time>" (edge case of the
spec). No coordinates, IP or distance ever appear in the card.

## 3. `hr.employee._hpe_dashboard_cards()` in `hr_portal_eg_leave`

File `addons/hr_portal_eg_leave/models/hr_employee_dashboard.py`. Appends `leave_balance` then
`pending_requests` (each from its helper, each only when the helper returns a dict).

## 4. `hr.employee._hpe_leave_balance_card()` in `hr_portal_eg_leave`

```python
def _hpe_leave_balance_card(self):
    """Return the annual leave card dict or None (no type configured, archived, other company, error)."""
```

1. `balance = self._hpe_annual_leave_balance()` (spec 005 `contracts/methods.md` 1.15: `None` or
   `{"remaining": float, "unit": "days" | "hours"}`; `None` when no annual type is configured, the
   type is archived, belongs to another company or needs no allocation). `None` -> return `None`.
   `remaining = balance["remaining"]`.
2. Unit text: `balance["unit"] == "hours"` -> `self.env._("%(amount)s hours", amount=text)`, else
   `self.env._("%(amount)s days", amount=text)` (the same two translatable strings spec 005 uses for
   the type balances, so one Arabic entry serves both). `text = formatLang(self.env, remaining,
   digits=0 if float(remaining).is_integer() else 2)` (`odoo.tools.misc.formatLang`, so the number
   follows the user's language).
3. Tone: `> 0` neutral, `== 0` warning, `< 0` danger (compare after rounding to 2 digits).
4. Card: `{"key": "leave_balance", "sequence": 10, "title": "Annual leave balance", "value": ..., "subtitle": "Available", "url": "/my/ess/time-off", "tone": ...}`.

## 5. `hr.employee._hpe_pending_requests_card()` in `hr_portal_eg_leave`

```python
def _hpe_pending_requests_card(self):
    """Return the pending requests card dict or None on error."""
```

The count comes from `count = self._hpe_pending_leave_count()` (spec 005 `contracts/methods.md` 1.17, an
`int`: `search_count` of `[("employee_id", "=", self.id), ("state", "in", ("confirm", "validate1"))]`
under `sudo()`). This spec adds no second counting method and no `sudo()` of its own in the leave
addon (T005 checks with `grep`).

`_hpe_pending_requests_card()` returns `{"key": "pending_requests", "sequence": 30, "title": "Pending requests", "value": str(count), "subtitle": "Waiting for approval", "url": "/my/ess/time-off", "tone": "warning" if count else "neutral"}`; wrapped in try/except like the others.

## 6. `HrPortal._hpe_dashboard_items(employee)` (controller, spec 002 file, changed here)

```python
def _hpe_dashboard_items(self, employee):
    """Return (cards, tiles): sorted lists of plain dicts, never raises."""
```

See `routes.md`. Uses `self._hpe_sort_items` and `HPE_CARD_TONES`. Not a route.

## 7. Release helpers

| Name | File | Contract |
|---|---|---|
| `scripts/check_reinstall.sh [DB]` | repository root `scripts/` | Creates throw-away database `hrp_reinstall`, installs the three addons (no demo), then uninstalls them (Odoo shell: `button_immediate_uninstall` on the three modules), installs again, and runs `scripts/check_odoo_log.sh` on each log; prints `check_reinstall: OK` or exits 1. Never touches `hrp_dev` or `hrp_demo`. |
| `make i18n ADDON=<addon>` | `Makefile` | `i18n loadlang -l ar_001` on `$(DB)`, then `i18n export -l pot ar <addon>`; fails if either file is missing afterwards. |
| `make reinstall-check` | `Makefile` | runs `scripts/check_reinstall.sh` |
| `make release-apps` | `Makefile` (copied in 001) | unchanged; its `modules` list is the three level 1 addons (T032 verifies). |

## 8. Tests-only helpers

`hr_portal_eg/tests/test_dashboard.py` defines `_patched_cards(cards)` and `_patched_tiles(tiles)`
context managers using `unittest.mock.patch.object(type(self.env["hr.employee"]), "_hpe_dashboard_cards", lambda self: list(cards))`.
They exist only in tests.
