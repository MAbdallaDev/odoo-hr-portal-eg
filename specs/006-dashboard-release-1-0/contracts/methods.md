# Contracts: methods of spec 006

All methods are private (`_hpe_*`) model or controller methods; none is reachable by RPC. Cards
and tiles are plain dicts (see `data-model.md` §1). "Caller" is always a controller after the
employee was resolved by `_hpe_get_portal_employee()`.

Common rules: `self.ensure_one()`; reads under `sudo()` with a `# sudo:` comment and a domain
pinned to `self.id`; return plain values, never recordsets; contributors never raise (D4 of
`research.md`).

## 1. `hr.employee._hpe_dashboard_cards()` in `hr_portal_eg_attendance`

File `hr_portal_eg_attendance/models/hr_employee.py`. The override exists (spec 004); this spec adds the
isolation.

```python
def _hpe_dashboard_cards(self):
    cards = super()._hpe_dashboard_cards()
    try:
        cards.append(self._hpe_attendance_status_card())
    except psycopg2.Error:
        # The transaction is aborted: Odoo has to retry or fail the request.
        raise
    except Exception:
        # deliberate: a card must never break the portal
        _logger.exception("Attendance card failed for employee %s", self.id)
    return cards
```

| Item | Value |
|---|---|
| Inputs | none |
| Returns | `super()` list plus at most one card `attendance_status` |
| Raises | only `psycopg2.Error` |
| Caller | `HrPortal._hpe_dashboard_items` |

## 2. `hr.employee._hpe_attendance_status_card()` in `hr_portal_eg_attendance`

Defined by spec 004 (`contracts/methods.md` §3.4), and since spec 018 in every state of the working day (its contracts/methods.md §12.5). This spec
changes one value: not checked in, the `subtitle` is `self.env._("Tap to check in")` instead of `""` (approved
mockup, G-L1-083). Since spec 018 it is `""` for an employee without an allowed work location (G-L1-130). Checked in, it stays the name of `hpe_in_work_location_id` or `""`.

An open attendance of an earlier day is "Checked in since <date time>" while the check-out is still possible, afterwards a forgotten day (spec 018,
FR-045, FR-046). No coordinates, IP or distance ever appear in the card.

## 3. `hr.employee._hpe_dashboard_cards()` in `hr_portal_eg_leave`

File `addons/hr_portal_eg_leave/models/hr_employee_dashboard.py`. Appends `leave_balance` then
`pending_requests` (each from its helper, each only when the helper returns a dict). Each helper call has its own `try` as in
§1, so one failing card does not remove the other.

## 4. `hr.employee._hpe_leave_balance_card()` in `hr_portal_eg_leave`

```python
def _hpe_leave_balance_card(self):
    """Return the annual leave card dict, or None when the company has no usable type."""
```

1. `balance = self._hpe_annual_leave_balance()` (spec 005 `contracts/methods.md` 1.15: `None` or
   `{"remaining": float, "unit": "days" | "hours"}`; `None` when no annual type is configured, the
   type is archived, belongs to another company or needs no allocation). `None` -> return `None`.
   `remaining = balance["remaining"]`.
2. Value: `self._hpe_amount_text(remaining, "hour" if balance["unit"] == "hours" else "day")` (spec 005: "17 days",
   "2.50 hours", in the user's number format), so one Arabic entry serves the card and the time off page.
   `remaining` is rounded to 2 digits first.
3. Tone: `> 0` neutral, `== 0` warning, `< 0` danger (the rounded number).
4. Card: `{"key": "leave_balance", "sequence": 10, "title": "Annual leave balance", "value": ..., "subtitle": "Available", "url": "/my/ess/time-off", "tone": ...}`.

## 5. `hr.employee._hpe_pending_requests_card()` in `hr_portal_eg_leave`

```python
def _hpe_pending_requests_card(self):
    """Return the pending requests card dict."""
```

The count comes from `count = self._hpe_pending_leave_count()` (spec 005 `contracts/methods.md` 1.17, an
`int`: `search_count` of `[("employee_id", "=", self.id), ("state", "in", ("confirm", "validate1"))]`
under `sudo()`). This spec adds no second counting method and no `sudo()` of its own in the leave
addon (`TestSudoInventory` of spec 005 fails on a new one).

`_hpe_pending_requests_card()` returns `{"key": "pending_requests", "sequence": 20, "title": "Pending requests", "value": str(count), "subtitle": "Waiting for approval", "url": "/my/ess/time-off", "tone": "warning" if count else "neutral"}`.

## 6. `HrPortal._hpe_dashboard_items(employee)` (controller, spec 002 file, changed here)

```python
def _hpe_dashboard_items(self, employee):
    """Return (cards, tiles): cleaned, sorted lists of plain dicts."""
```

Exists since spec 002; this spec adds the first three helpers and the constant. None is a route.

| Name | Contract |
|---|---|
| `HPE_CARD_TONES` | `("neutral", "success", "warning", "danger")` |
| `_hpe_safe_hook(employee, name)` | calls the hook `name` on the employee; `psycopg2.Error` is raised again; any other exception is logged with the hook name and the employee id only, and gives `[]`. Since spec 018 a result that is not a `list` is logged with its type and gives `[]` too (G-L1-129). Used for the cards, the tiles **and** the navigation in `_hpe_render` |
| `_hpe_clean_cards(cards)` | copies; drops what is not a dict and a card whose `url` is missing or is not an own URL; `title`, `value`, `subtitle` become text (`None` -> `""`); an unknown `tone` becomes `neutral` |
| `_hpe_is_own_url(url)` | the rule of `_hpe_clean_tiles` (text, `/my/ess` or below, no `/../`), now shared by both cleaners. Since spec 018 also no backslash, control character, space at an end, `%2e` or part `..` in the path (G-L1-128) |

## 7. Release helpers

| Name | File | Contract |
|---|---|---|
| `scripts/check_reinstall.sh [DB]` | repository root `scripts/` | Creates the throw-away database `hrp_reinstall`, installs the three addons (no demo), uninstalls them in an Odoo shell (`button_immediate_uninstall`, dependants first), checks that no `ir.model.data` row and no `hpe_` table or column is left, installs again, runs `scripts/check_odoo_log.sh` on each log (`odoo-reinstall-1.log` to `-3.log`) and drops the database; prints `check_reinstall: OK` or exits 1. Accepts only a database name that begins with `hrp_reinstall`, so never `hrp_dev` or `hrp_demo`. |
| `make i18n ADDON=<addon>` | `Makefile` | fresh `$(I18N_DB)` without demo data, `i18n loadlang -l ar`, `i18n export <addon> -l pot ar`, then `scripts/finish_po.py` for the headers of `ar.po` and the texts that stay English; fails if a file is missing afterwards (research D7). |
| `make demo-test` | `Makefile` | the demo tests of `DEMO_TEST` on a fresh `$(TEST_DB)` with demo data, without Docker; `make demo-ci` is the same in Docker. |
| `make reinstall-check` | `Makefile` | runs `scripts/check_reinstall.sh` |
| `make release-apps` | `Makefile` (copied in 001) | unchanged; its `modules` list is the three release 1.0 addons (T032 verifies). |

## 8. Tests-only helpers

The tests patch the hooks on the registry class, `patch.object(type(self.env["hr.employee"]), "_hpe_dashboard_cards", ...)`,
as `hr_portal_eg/tests/test_portal_shell.py` does. `HpeTranslationMixin` (`hr_portal_eg/tests/translation_helpers.py`) holds the
catalog tests of the three addons.
