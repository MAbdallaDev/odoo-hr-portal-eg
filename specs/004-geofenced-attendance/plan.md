# Implementation Plan: Work locations and geofenced attendance

**Branch**: `004-geofenced-attendance` | **Date**: 2026-12-09 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `specs/004-geofenced-attendance/spec.md`

## Summary

Add geofence fields to the native `hr.work.location`, extra allowed locations to `hr.employee`, portal fields to
`hr.attendance`, a company retention setting with a daily cleanup, and the portal page `/my/ess/attendance` with
one POST route. The browser reads the position only when the button is pressed (Interaction API); the server decides
everything in `hr.employee._hpe_attendance_check()` after locking the employee row, then calls the native
`_attendance_action_change()` and stores the matched location, distance and accuracy.

## Technical Context

**Language/Version**: Python 3.12, JavaScript ES modules (Odoo 19 Interaction API), QWeb, SCSS
**Primary Dependencies**: `hr_portal_eg` (002: `HrPortal`, layout, validation helpers, settings app, tests base), `hr_attendance`
**Storage**: PostgreSQL 16, fields on native models only (no new table except the Many2many relation)
**Testing**: `odoo.tests` `TransactionCase` and `HttpCase`, tags `post_install`, `-at_install`, `hpe_security`
**Target Platform**: Odoo 19.0 Community, mobile-first portal, WSL2 development
**Project Type**: Odoo addon (backend views + portal controller)
**Performance Goals**: page in < 1 s for 300 attendances; page query count independent of the number of rows
**Constraints**: no ACL for `group_hpe_employee`; location read only on a button press; no external JS library
**Scale/Scope**: 1 model-less addon, ~6 Python files, 1 controller, 1 Interaction, 1 template, ~9 test files

## Constitution Check

Against brief §6, §7 and §10 (no separate constitution text is needed beyond them).

| Rule | How this plan satisfies it |
|---|---|
| §6.2 no access for `base.group_portal` | the only ACL row names `group_hpe_officer`; none for portal or `group_hpe_employee` |
| §6.3 prefer no ACL, narrow sudo methods | all employee reads/writes happen in `_hpe_attendance_*` methods (sudo inventory below) |
| §6.4 employee from session | `_hpe_employee_or_redirect()`; no employee id in any parameter |
| §6.5 ids with owner | no id in any URL of this spec |
| §6.6 routes | `auth="user"`, POST + CSRF for the state change, allow-listed parameters |
| §6.7 sudo policy | only in model methods, after resolution, each with `# sudo:` comment, table below |
| §6.8 validation | numbers through `parse_float`/`parse_int`, ranges and freshness server-side |
| §6.12 fixed errors | message table in `contracts/methods.md`; `str(exception)` never returned |
| §6.13 security tests | `test_attendance_security.py` (other employee, customer, anonymous, call_kw, CSRF, cross-company) |
| §7 frontend | QWeb page, Interaction API only, logical Bootstrap classes, 360 px |
| §8 geofence | fields, nearest-location rule, Haversine, 120 s freshness, row lock |
| §10 tests | model, controller and security tests; coverage >= 90 %, log clean |

Gate result: pass; deviations: none.

## Project Structure

### Documentation

```text
specs/004-geofenced-attendance/
├── spec.md  plan.md  research.md  data-model.md  quickstart.md  tasks.md
├── contracts/routes.md  contracts/methods.md
└── checklists/requirements.md
```

### Source code (every file this spec creates (C) or changes (M))

```text
addons/hr_portal_eg_attendance/
├── __init__.py                                 (M) from . import controllers, models, tools   [skeleton by 001]
├── __manifest__.py                             (M) data, assets, demo lists (see below)
├── controllers/__init__.py                     (M) from . import native_guard, portal
├── controllers/native_guard.py                 (C) HrPortalAttendanceNativeGuard: native systray routes refuse portal users
├── controllers/portal.py                       (C) HrPortalAttendance
├── data/ir_cron_data.xml                       (C) cron ir_cron_hpe_clear_old_locations
├── demo/hr_portal_eg_attendance_demo.xml       (C)
├── models/__init__.py                          (M) imports below
├── models/hr_work_location.py                  (C) geofence fields, constraints, _hpe_is_usable, action_hpe_open_map
├── models/hr_employee.py                       (C) extra locations, check, page values, card, hooks
├── models/hr_attendance.py                     (C) in/out_mode selection_add, hpe_* fields, cron method
├── models/ir_http.py                           (C) no native attendance data in lazy_session_info for portal users
├── models/res_company.py                       (C) hpe_location_retention_days
├── models/res_config_settings.py               (C) related field
├── security/ir.model.access.csv                (C) one row (officer on hr.work.location)
├── static/src/interactions/attendance_punch.js (C) HpeAttendancePunch
├── static/src/scss/hpe_attendance.scss         (C)
├── tools/__init__.py                           (M) from . import geo
├── tools/geo.py                                (C) haversine_m + constants
├── views/hr_work_location_views.xml            (C) form + list inheritance
├── views/hr_employee_views.xml                 (C) extra locations on the employee form
├── views/hr_attendance_views.xml               (C) form groups + list columns
├── views/res_config_settings_views.xml         (C) block hpe_attendance_block
├── views/menus.xml                             (C) menu_hpe_work_locations
├── views/portal_templates.xml                  (C) portal_hpe_attendance
└── tests/
    ├── __init__.py                             (M)
    ├── common.py                               (C) HpeAttendanceMixin + HpeAttendanceCommon / HpeAttendanceHttpCommon
    ├── test_geo.py  test_work_location.py  test_allowed_locations.py
    ├── test_check_validation.py  test_check_decision.py  test_check_state.py
    ├── test_page_values.py  test_status_card.py  test_retention.py
    ├── test_attendance_controller.py  test_attendance_security.py  test_native_guard.py
    └── test_punch_script.py  attendance_punch_runner.js   (runs the Interaction in Node)
```

Manifest additions (order binding, extending the skeleton of spec 001):

```python
"data": [
    "security/ir.model.access.csv",
    "data/ir_cron_data.xml",
    "views/hr_work_location_views.xml",
    "views/hr_employee_views.xml",
    "views/hr_attendance_views.xml",
    "views/res_config_settings_views.xml",
    "views/menus.xml",
    "views/portal_templates.xml",
],
"demo": ["demo/hr_portal_eg_attendance_demo.xml"],
"assets": {"web.assets_frontend": [
    "hr_portal_eg_attendance/static/src/interactions/**/*",
    "hr_portal_eg_attendance/static/src/scss/**/*",
]},
```

## Design decisions (details in research.md)

1. Extend native models only (D1). 2. `hpe_geofence_enabled` computed, editable (D2). 3. `0, 0` = not configured (D3).
4. Server decides; nearest geofenced location, geofence-disabled location as fallback (D4, D15). 5. Order of checks and
reason codes (D5). 6. Freshness 120 s back / 60 s forward (D6). 7. Waiting row lock; retry on serialization failure (D7,
D16). 8. Native `_attendance_action_change` with mode `hpe_portal` (D8). 9. Rejections not stored; retention cron (D9).
10. JSON answer from a POST route with CSRF (D10). 11. Dates in the employee timezone (D11). 12. Device tracking
setting ignored (D12). 13. Browser texts rendered by QWeb (D13). 14. Validation inside the model method (D14). 15. The native systray routes answer 404 to portal users (D18).

### Template `hr_portal_eg_attendance.portal_hpe_attendance` (views/portal_templates.xml)

`<template id="portal_hpe_attendance" name="ESS: Attendance">` calling `hr_portal_eg.portal_hpe_layout`. Structure
(logical classes only, `o_hpe_` prefix):

- `<section class="o_hpe_page o_hpe_attendance" t-att-data-hpe-state="hpe_att['state']">`
- status block: `h2` "Attendance"; if `checked_in`: "Checked in since" `hpe_att['since']` and `hpe_att['since_location']`; else "Not checked in".
- the status block above is always shown, also without an allowed location (FR-006).
- if `not hpe_att['can_punch']`: empty state (`portal_hpe_empty_state` with title "No work location", text "No work location is set for you. Please contact HR.") and no button.
- else the button `<button type="button" class="btn btn-primary btn-lg w-100 o_hpe_punch" t-att-data-action="'check_out' if hpe_att['state'] == 'checked_in' else 'check_in'">` with `fa fa-map-marker me-2` and text "Check in" / "Check out".
- result area `<div class="alert d-none o_hpe_result" role="status" aria-live="polite"/>`.
- information lines: "Your location is read only when you press the button." and "A GPS position can be faked, so this check reduces mistakes but is not proof of presence." and, when `location_names`, "Allowed locations: ..." (joined with `, `).
- summary (since spec 018 the month in place of the four weeks, its contracts/methods.md §12.4): "Today" total, "This week" total; table (`portal_table` classes `table table-sm`) for today rows; "Last 4 weeks" as four Bootstrap tabs (`o_hpe_weeks`, `role="tablist"`, `data-bs-toggle="tab"`, first tab active), one per `weeks[*]` with `dates`, `total` and its days; markup and CSS from `docs/design/portal-level-1.html`; empty state when there are no attendances at all ("You have no attendance yet. Press Check in to start.").
- hidden browser messages: `<div class="d-none"><span class="o_hpe_msg" data-key="denied">...</span> ...</div>` for the seven keys of `contracts/routes.md`.

### Interaction `static/src/interactions/attendance_punch.js` (final code)

```javascript
import { Interaction } from "@web/public/interaction";
import { registry } from "@web/core/registry";

const TIMEOUT_MS = 15000;

export class HpeAttendancePunch extends Interaction {
    static selector = ".o_hpe_attendance";
    dynamicContent = {
        ".o_hpe_punch": { "t-on-click": this.locked(this.onPunch, true) },
    };

    msg(key) {
        const node = this.el.querySelector(`.o_hpe_msg[data-key="${key}"]`);
        return node ? node.textContent.trim() : "";
    }

    async onPunch(ev) {
        const action = ev.currentTarget.dataset.action;
        if (!window.isSecureContext) {
            return this.showResult(this.msg("insecure"), "danger");
        }
        if (!navigator.geolocation) {
            return this.showResult(this.msg("unsupported"), "danger");
        }
        this.showResult(this.msg("sending"), "info");
        let position;
        try {
            position = await this.waitFor(this.readPosition());
        } catch (error) {
            const keys = { 1: "denied", 2: "unavailable", 3: "timeout" };
            return this.showResult(this.msg(keys[error && error.code] || "unavailable"), "danger");
        }
        const body = new FormData();
        body.append("csrf_token", odoo.csrf_token);
        body.append("action", action);
        body.append("latitude", position.coords.latitude);
        body.append("longitude", position.coords.longitude);
        body.append("accuracy", position.coords.accuracy);
        body.append("position_ts", Math.round(position.timestamp));
        let result;
        try {
            const response = await this.waitFor(
                fetch("/my/ess/attendance/check", { method: "POST", body, credentials: "same-origin" })
            );
            result = await this.waitFor(response.json());
        } catch {
            return this.showResult(this.msg("network"), "danger");
        }
        this.showResult(result.message, result.ok ? "success" : "danger");
        if (result.ok) {
            window.location.reload();
        }
    }

    readPosition() {
        return new Promise((resolve, reject) => {
            navigator.geolocation.getCurrentPosition(resolve, reject, {
                enableHighAccuracy: true,
                timeout: TIMEOUT_MS,
                maximumAge: 0,
            });
        });
    }

    showResult(text, tone) {
        const el = this.el.querySelector(".o_hpe_result");
        el.textContent = text;
        el.className = `alert alert-${tone} o_hpe_result`;
    }
}

registry
    .category("public.interactions")
    .add("hr_portal_eg_attendance.punch", HpeAttendancePunch);
```

(`odoo.csrf_token` is the page global of `web.layout`, `addons/web/views/webclient_templates.xml:26`.) The server
message of a result is already translated; the reload shows the new status. No `console.log`, no `_t`.

### XML of the backend views (anchors verified in research.md)

- `hr_work_location_view_form_hpe`: inherits `hr.hr_work_location_form_view`; `<xpath expr="//sheet" position="inside">`
  adds `<group string="Geofence" name="hpe_geofence">` with fields `hpe_geofence_enabled`, `hpe_latitude`,
  `hpe_longitude`, `hpe_radius_m`, `hpe_max_accuracy_m` (the last four `invisible="not hpe_geofence_enabled"`) and a button
  `name="action_hpe_open_map" type="object" string="Open in map" class="btn btn-link" invisible="not hpe_geofence_enabled or (not hpe_latitude and not hpe_longitude)"`.
- `hr_work_location_view_list_hpe`: inherits `hr.hr_work_location_tree_view`; after `name` add `hpe_geofence_enabled`
  and optional `hpe_radius_m`.
- `hr_employee_view_form_hpe`: inherits `hr.view_employee_form`; `<xpath expr="//field[@name='work_location_id']" position="after">` the field `hpe_extra_work_location_ids` (`widget="many2many_tags"`, `groups="hr.group_hr_user"`).
- `hr_attendance_view_form_hpe`: inherits `hr_attendance.hr_attendance_view_form`; after `//group[@name='check_in_group']`
  a `<group name="hpe_in_group" string="Portal check-in" invisible="in_mode != 'hpe_portal'">` with the three `hpe_in_*`
  fields; after `//group[@name='check_out_group']` the `hpe_out_*` group (`invisible="out_mode != 'hpe_portal'"`).
- `hr_attendance_view_list_hpe`: inherits `hr_attendance.view_attendance_tree`; after `in_mode` the optional hidden columns `hpe_in_work_location_id`, `hpe_in_distance_m`.
- `res_config_settings_view_form_hpe`: inherits `hr_portal_eg.res_config_settings_view_form`; `<xpath expr="//app[@name='hr_portal_eg']" position="inside">` a `<block title="Attendance" name="hpe_attendance_block">` with `<setting id="hpe_location_retention_setting" string="Location retention" help="Clear the stored coordinates and IP address of attendances older than this number of days. 0 keeps them.">` holding `<field name="hpe_location_retention_days"/>`.
- `menu_hpe_work_locations`: parent `hr_portal_eg.menu_hpe_root`, name "Work Locations", action `hr.hr_work_location_action`, groups `hr_portal_eg.group_hpe_officer`, sequence 10.

### SCSS (`hpe_attendance.scss`)

Only `.o_hpe_attendance .o_hpe_punch { min-height: 4rem; font-size: 1.25rem; }` and a `.o_hpe_result` margin using
`margin-top`; no `left`/`right`.

## sudo inventory (security-model §4.2)

| File | Method | Why sudo | Bound by |
|---|---|---|---|
| `models/hr_employee.py` | `_hpe_attendance_check` | portal employees have no ACL on `hr.employee`, `hr.attendance`, `hr.work.location` | `self.id`, row lock, allowed-location check, state/action check |
| `models/hr_employee.py` | `_hpe_allowed_work_locations` | read work locations without ACL | the employee's own `work_location_id`, extra locations and company |
| `models/hr_employee.py` | `_hpe_attendance_page_values` | read own attendances | domain `employee_id = self.id`, `date` of the month that is shown or today (spec 018) |
| `models/hr_attendance.py` | `_cron_hpe_clear_old_locations` | scheduled cleanup without user | company retention setting and cutoff date |

`grep -rn "sudo(" addons/hr_portal_eg_attendance` must list exactly these four methods and the three of `models/hr_employee_shifts.py` (sudo inventory of spec 018); the card has none of its own since spec 018.

## Test fixtures

`tests/common.py`:

- `HpeAttendanceMixin` (plain mixin) with `_hpe_attendance_setup(cls)`: calls `cls._hpe_setup_base()`, then creates in
  `cls.company_a` the locations `cls.loc_cairo` (name "Cairo HQ Test", `location_type` office, `address_id` the company
  partner, `hpe_latitude=30.0712`, `hpe_longitude=31.0175`, `hpe_radius_m=150`, `hpe_max_accuracy_m=50`),
  `cls.loc_alex` ("Alexandria Test", 31.2001, 29.9187, radius 200), `cls.loc_home` ("Home Test", `location_type` home,
  geofence off), and in `cls.company_b` `cls.loc_riyadh` (24.7136, 46.6753); sets `cls.employee_a.work_location_id =
  cls.loc_cairo`, `cls.employee_b.work_location_id = cls.loc_alex`, `cls.employee_c.work_location_id = cls.loc_riyadh`.
- Helper `_hpe_offset_lat(cls_or_self, lat, metres)` returns `lat + metres / 111194.9` (north offset).
- Helper `_hpe_check(self, employee, action="check_in", lat=None, lon=None, accuracy=10, age_s=1, **extra)`: defaults to
  the Cairo centre, `position_ts = int(time.time() * 1000) - age_s * 1000`, calls
  `employee._hpe_attendance_check(action, lat, lon, accuracy, position_ts, "10.0.0.1", "chrome")`.
- `HpeAttendanceCommon(HpeAttendanceMixin, HpeTestCommon)` and `HpeAttendanceHttpCommon(HpeAttendanceMixin, HpeHttpCommon)`
  each with `setUpClass` calling `super().setUpClass()` then `cls._hpe_attendance_setup()`.
- Tests never use demo data and never rely on the real clock except through `age_s`.

## Risks

| Risk | Mitigation |
|---|---|
| Real concurrency cannot be proven in one test transaction | sequential double-submit tests; manual two-tab check in quickstart; gap G-L1-046 |
| `selection_add` with `set default` on uninstall of the addon | tested by `test_check_decision` selection test; both fields have default `manual` |
| Native `_attendance_action_change` signature changes in a newer Odoo commit | research row and a test that fails loudly (`test_check_in_inside_creates_attendance`) |
| Desktop browsers give poor accuracy (Wi-Fi location, 50-1000 m) | documented in quickstart; HR may raise `hpe_max_accuracy_m` |
| Phone clock drift | tolerance 120 s / 60 s; clear message; gap G-L1-042 |
| Translations of Arabic JS texts | texts live in the template (research D13) |

## Dependencies on other specs

| Spec | What this spec needs |
|---|---|
| 001 | addon skeleton `hr_portal_eg_attendance` (manifest with depends, empty `models`, `controllers`, `tools`, `tests` packages), demo companies and locations |
| 002 | `HrPortal`, `_hpe_employee_or_redirect`, `_hpe_render`, `portal_hpe_layout`, `portal_hpe_empty_state`, `tools.validation.parse_float/parse_int`, settings app `hr_portal_eg`, `menu_hpe_root`, `HpeTestCommon`/`HpeHttpCommon`, `_hpe_today()`, `_hpe_service_tiles`/`_hpe_dashboard_cards` base hooks |
| 006 | consumes the card `attendance_status` and the tile `attendance` |
