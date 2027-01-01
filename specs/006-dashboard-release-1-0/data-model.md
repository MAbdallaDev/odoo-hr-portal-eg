# Data model: Dashboard, translations, demo data and release 1.0

This spec adds **no model, no field, no ACL row and no record rule**. It defines plain value
shapes, the translation catalogs, the demo record ids that must exist, the files of the release,
and the constants it introduces. Fields and models of other specs are referenced, not redefined.

## 1. Plain value shapes (never database records)

### 1.1 Dashboard card (brief §12, architecture §4.4)

Returned by `hr.employee._hpe_dashboard_cards()` as a list of dicts. Keys are fixed; a contributor
may add keys, never remove or rename.

| Key | Type | Rule |
|---|---|---|
| `key` | str | Unique, lowercase, snake case: `leave_balance`, `attendance_status`, `pending_requests` |
| `sequence` | int | Sort key (ascending); then `key` |
| `title` | str | Translated, short (at most 30 characters in English) |
| `value` | str | Already formatted for the user's language (numbers, times); **never** a monetary amount, wage or another person's data (FR-008) |
| `subtitle` | str | Translated, may be empty `""` |
| `url` | str | Starts with `/my/ess`; must be a route that returns 200 for the employee (FR-007) |
| `tone` | str | One of `neutral`, `success`, `warning`, `danger` |

Release 1.0 cards:

| `key` | `sequence` | Addon | `title` | `value` | `subtitle` | `url` | `tone` |
|---|---|---|---|---|---|---|---|
| `leave_balance` | 10 | `hr_portal_eg_leave` | "Annual leave balance" | "19 days" (or "12 hours") | "Available" | `/my/ess/time-off` | `neutral` (> 0), `warning` (0), `danger` (< 0) |
| `pending_requests` | 20 | `hr_portal_eg_leave` | "Pending requests" | "2" | "Waiting for approval" | `/my/ess/time-off` | `neutral` (0), `warning` (> 0) |
| `attendance_status` | 30 | `hr_portal_eg_attendance` | "Attendance" | "Checked in since 08:57" (with date when not today) or "Not checked in" | location name when checked in and known, else `""`; "Tap to check in" when not checked in, `""` without an allowed work location (spec 018) | `/my/ess/attendance` | `success` / `neutral` |

CSS: the template adds the class `o_hpe_card_<tone>`; the tone-to-colour mapping lives in
`static/src/scss/hpe_portal.scss` (since spec 002). Allowed tones are asserted in the core test.

### 1.2 Service tile (brief §12, architecture §4.3)

`{key, sequence, title, url, icon, badge}`; `icon` is a Font Awesome 4 class (`fa-...`), `badge` an
int or `False`. Release 1.0 tiles (owners in other specs):

| `key` | `sequence` | Spec | `url` | `icon` |
|---|---|---|---|---|
| `contract` | 10 | 003 | `/my/ess/contract` | `fa-file-text-o` |
| `department` | 20 | 003 | `/my/ess/department` | `fa-sitemap` |
| `profile` | 30 | 003 | `/my/ess/profile` | `fa-user` |
| `attendance` | 40 | 004 | `/my/ess/attendance` | `fa-clock-o` |
| `time_off` | 50 | 005 | `/my/ess/time-off` | `fa-calendar` |

### 1.3 Constants introduced

| Name | Where | Value | Meaning |
|---|---|---|---|
| `HPE_DASHBOARD_MAX_QUERIES` | `hr_portal_eg/tests/test_dashboard.py` (module constant) | `80` | upper bound of SQL queries for `GET /my/ess` with all release 1.0 addons (G-L1-089) |
| `HPE_CARD_TONES` | `hr_portal_eg/controllers/portal.py` (module constant, tuple) | `("neutral", "success", "warning", "danger")` | tones the controller accepts; an unknown tone is replaced by `neutral` |
| `HPE_ARABIC_LANG` | test files | `"ar_001"` | language code used by the translation tests |

## 2. Fields of other specs that this spec reads (no change)

| Model.field | Spec | Used for |
|---|---|---|
| `hr.employee.last_attendance_id`, `last_check_in`, `last_check_out`, `attendance_state` (native) | native | attendance card (read under `sudo()`) |
| `hr.attendance.hpe_in_work_location_id` | 004 | card subtitle |
| `res.company.hpe_annual_leave_type_id` | 005 | annual card (through `_hpe_annual_leave_balance()`) |
| `hr.leave.state` (`confirm`, `validate1`) | native | pending card count |
| `res.company.hpe_show_wage` | 002 | asserted **not** to leak into cards |

## 3. Translation catalogs

| Addon | Template | Arabic | Covers |
|---|---|---|---|
| `hr_portal_eg` | `addons/hr_portal_eg/i18n/hr_portal_eg.pot` | `addons/hr_portal_eg/i18n/ar.po` | Python messages, QWeb templates, backend views, wizard, groups/privilege names, menus, settings, `data` and `demo` translatable fields |
| `hr_portal_eg_attendance` | `.../hr_portal_eg_attendance.pot` | `.../ar.po` | same; the browser messages are template texts (research D6) |
| `hr_portal_eg_leave` | `.../hr_portal_eg_leave.pot` | `.../ar.po` | same |

Rules: header `Language: ar`, `Plural-Forms` for Arabic (six forms); no empty `msgstr` (tests of T012 to T015);
placeholders (`%(name)s`, `%s`) identical to the source; terms from `docs/translation-glossary.md`.
Demo data: the catalogs are exported from a database without demo data, so names of demo records
are not in them and stay in English.

## 4. Demo records that must exist after `make demo` (cross-check list)

Ids are `hr_portal_eg.<id>` unless another addon is named. Created by the specs shown; this spec
checks what no test checked before (T017); `TestDemoData`, `TestProfileDemo` and `TestTimeOffDemo` exist.

| Group | Ids | Spec |
|---|---|---|
| Companies | `hpe_company_nile_heights`, `hpe_company_nile_heights_ksa` | 001 |
| Calendars | `hpe_calendar_cairo`, `hpe_calendar_riyadh`; `hpe_calendar_cairo_second` (second schedule of Cairo) | 001; 003 |
| Departments, jobs | `hpe_department_sales`, `hpe_department_hr`, `hpe_department_it`; `hpe_job_sales_rep`, `hpe_job_sales_manager`, `hpe_job_hr_officer`, `hpe_job_it_support` | 001 |
| Work locations | `hpe_work_location_cairo_hq`, `hpe_work_location_alexandria`, `hpe_work_location_riyadh`, `hpe_work_location_home` | 001 (coordinates by 004) |
| Users | `hpe_user_mona`, `hpe_user_youssef`, `hpe_user_mostafa`, `hpe_user_karim`, `hpe_user_hala`, `hpe_user_omar`, `hpe_user_ahmed`, `hpe_user_sara_customer` | 001/002 |
| Employees | `hpe_employee_mona`, `hpe_employee_youssef`, `hpe_employee_mostafa`, `hpe_employee_karim`, `hpe_employee_hala`, `hpe_employee_omar`, `hpe_employee_ahmed` | 001/002 |
| Attendance history | 3 closed attendances each for Mona and Youssef, on the three previous working days; none for Ahmed; no open attendance (card "Not checked in") | 004 (`hr_portal_eg_attendance/demo/hr_portal_eg_attendance_demo.xml`) |
| Time off | allocations of 14 days "Annual leave" and 7 days "Casual leave" for Mona, Youssef, Mostafa and Ahmed (spec 018); Mona: 1 approved (2 days, past or future) + 1 pending (future); annual type and `hr_portal_eg_leave.hpe_leave_type_authorization` set on both companies | 005 (`hr_portal_eg_leave/demo/hr_portal_eg_leave_demo.xml`) |

Stability rule (FR-018): ids are never renamed after release 1.0; later releases add records with new
ids. The demo files of the core are `hr_portal_eg/data/hpe_demo_*.xml` (G-L1-020). Demo files are `noupdate="1"` and listed under `demo` in the manifests, never under `data`.

## 5. Release files (per addon, all under `addons/<addon>/`)

| File | Content |
|---|---|
| `README.rst` | OCA-style: summary, Installation, Configuration, Usage, Known issues (GPS can be faked, HTTPS), Credits, License; screenshots referenced from `static/description/` |
| `static/description/index.html` | Apps Store page (self-contained HTML + inline CSS, images from the same folder, ASCII only: `&ndash;`, `&rsquo;`) |
| `static/description/icon.png` | 128 x 128 PNG |
| `static/description/cover.png` | 1200 x 630 PNG, listing cover (manifest `images`) |
| `static/description/screenshot_*.png` | at least two per addon, English; Arabic variants named `*_ar.png` |
| `static/description/checkin.gif` | attendance addon and the app `hr_portal_eg_suite`, 10 to 15 s, under 3 MB (G-L1-086) |

Repository root: `CHANGELOG.md` (Keep a Changelog; section `[1.0.0] - <release date>`), tag `v1.0.0`.

## 6. Security data

No ACL rows, no record rules. Checks that nothing was added: test `test_no_access_for_employee_group`
(T003) scans `ir.model.access` and `ir.rule` of the three addons for `base.group_portal` and
`hr_portal_eg.group_hpe_employee` and expects none.
