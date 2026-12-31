# Implementation Plan: Changes after the first use

**Branch**: `018-level-1-changes` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

## Summary

Change what the maintainer met in the first use of release 1.0, before the pictures and the tag of release 1.0: (1) a portal employee lands on
`/my/ess` after every kind of login, and an employee without access gets the message at once; (2) every portal page of an employee shows the
logo and the name of the company, and one menu with My Profile, Password and Log out replaces two cards on `/my`; (3) names, jobs,
departments and work locations are Arabic on Arabic pages; (4) three findings of the review of spec 006 are closed. No new page, no new
model, no new access row.

## Technical Context

**Language/Version**: Python 3.12, Odoo 19.0 Community, QWeb, SCSS; no new JavaScript
**Primary Dependencies**: `hr`, `portal` (native: `web`, `auth_signup`, `auth_totp` classes of the login); the three addons of release 1.0
**Storage**: two optional text fields, `hpe_name_ar` on `hr.employee` and `hr.work.location` (data-model §1)
**Testing**: `TransactionCase`, `HttpCase`; tags `post_install`, `-at_install`, `hpe_security`, `hpe_release`; demo tests with `make demo-test`
**Target Platform**: Odoo portal on a 360 px phone and on a desktop, English and Arabic (right to left)
**Project Type**: addon suite; two addons change (`hr_portal_eg`, `hr_portal_eg_attendance`), the leave addon only runs its tests
**Performance Goals**: `GET /my/ess` at most 80 queries, no growth with colleagues or records (SC-004)
**Constraints**: no new `sudo()` in a controller; nothing from the request chooses the employee; no version change; the native protection of
the contact data stays
**Scale/Scope**: 1 new controller class, 3 templates, 2 fields, 3 pure helpers, 19 Arabic demo texts and 8 time off types

## Constitution Check (v1.0.1)

| Rule | Status |
|---|---|
| S-01 to S-03 groups, no access row for portal | PASS: no group, access row or record rule is added; T012 proves who reads the new field |
| S-04 employee from the session | PASS: `_hpe_landing` and the header take no value of the request (T002, T003, T005) |
| S-05, S-06 ownership, guarded routes | PASS: no route with an id; `/my/ess` still checks by itself after the redirect |
| S-07 `sudo()` policy | PASS: two model methods, listed below; one `sudo()` leaves a controller |
| S-08 to S-10 input, CSRF, files | PASS: no form, no file, no input; a target of the browser goes to Odoo's own checks |
| S-11 wage | PASS: untouched; `TestWageExposure`, `TestReleaseDashboardWage` stay green |
| S-12 fixed messages, no secrets in logs | PASS: the existing "no access" text; the new log line has a type and an id only |
| S-13 security tests | PASS: T003, T005, T010, T012, T016, T028 |
| Native first, extension by inheritance | PASS: `super()` everywhere, `inherit_id` for templates, Odoo's own translation for job and department |
| Mobile first, right to left | PASS: logical properties only (`TestLogicalProperties`); the look is MANUAL T030 |
| Tests first, coverage at least 90 % | PASS: every task starts with a red test; T029 measures |
| Public texts neutral | PASS: demo names only |

Checked again after the design (contracts): no violation, so no "Complexity" table.

## Sudo inventory (security-model §4.2)

| File | Method | Why sudo | Bound by |
|---|---|---|---|
| `hr_portal_eg/models/hr_employee.py` | `_hpe_user_is_employee` (new) | portal users cannot read `hr.employee` | domain `user_id = env.user.id`, active only, `limit=1`; returns a bool |
| `hr_portal_eg/models/hr_employee.py` | `_hpe_account_header_values` (new) | the same | the record of `_hpe_get_portal_employee()` only; reads `name` and `hpe_name_ar` |
| `hr_portal_eg/controllers/account_guard.py` | `_hpe_user_has_employee` | **removed**: calls `_hpe_user_is_employee` | - |
| `hr_portal_eg/models/hr_employee.py` | `_hpe_get_portal_employee`, `_hpe_today`, `_hpe_portal_header_values` | unchanged (spec 002) | unchanged; the last one also reads `hpe_name_ar` and the job |
| `hr_portal_eg/models/hr_employee_profile.py` | the three `_hpe_*_values` | unchanged (spec 003) | the same records; one more field, `hpe_name_ar` |
| `hr_portal_eg_attendance/models/hr_employee.py` | the four methods of spec 004 | unchanged | the same records; one more field, `hpe_name_ar` of the location |
| `hr_portal_eg_attendance/models/hr_employee_shifts.py` | `_hpe_attendance_shifts` (new, fourth round) | portal users cannot read schedules, companies and absences | the employee itself: its version of today, its company, the lines of its resource and the holidays of its company |
| `hr_portal_eg_attendance/models/hr_employee_shifts.py` | `_hpe_attendance_status` (new, fourth round) | portal users cannot read `hr.attendance` | domain `employee_id = self.id`; reads only |
| `hr_portal_eg_attendance/models/hr_employee_shifts.py` | `_hpe_attendance_end_left_open` (new, fourth round) | portal users cannot write `hr.attendance` | the open attendance that `_hpe_attendance_status` found for `self`; two fixed values and a note, called only by step 8 of the check |

`_hpe_local_name`, `_hpe_job_title_text` and `HpeHome` hold no `sudo()`.

Second round: `_hpe_account_header_values` no longer calls `_hpe_user_is_employee`; it searches the active employee of `env.user` in `env.company`
(`limit=1`) and reads the same two names. No other new `sudo()`: `_hpe_leave_conflicts` works on the record that `_hpe_leave_check` already holds under
`sudo()`, with the employee in its domain.

Third round, in `hr_portal_eg/models/hr_employee_profile.py`:

| Method | Why sudo | Bound by |
|---|---|---|
| `_hpe_contract_sheet_values` | portal users cannot read `hr.employee` | `self`, the employee of the session: own name and own company |
| `_hpe_contract_logo` | the same | logo of the company of `self` |
| `_hpe_contract_pdf` | portal users cannot read the paper format (`base/security/ir.model.access.csv:121`) | an empty `ir.actions.report` record; the HTML is ready before, drawn without this `sudo()` |

Fourth round, in `hr_portal_eg_attendance/models/hr_employee_shifts.py` (new):

| Method | Why sudo | Bound by |
|---|---|---|
| `_hpe_attendance_shifts` | portal users cannot read schedules, time off lines and settings of the company | `self`: own version, own resource, own company |
| `_hpe_attendance_status` | the same, and `hr.attendance` | domain `employee_id = self.id` |
| `_hpe_attendance_end_left_open` | the same | one open attendance of `self`, found by the method above; only inside an accepted check-in |

Fifth round, in `hr_portal_eg_leave/models/hr_employee.py`:

| Method | Why sudo | Bound by |
|---|---|---|
| `_hpe_authorization_left` | portal users cannot read allocations and time off | `self`; the authorization type of its company, or the type of an own request |

`HrPortal.home` calls `_hpe_account_header_values`; no new `sudo()` in the core addon.

## Project Structure

### Documentation (this feature)

```text
specs/018-first-use-changes/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md, tasks.md
├── checklists/requirements.md
└── contracts/routes.md, contracts/methods.md
```

### Source code (files created or changed by this spec)

```text
hr_portal_eg/
├── __manifest__.py                          (C) the new view file
├── controllers/web.py                       (N) HpeHome: login, / and /odoo
├── controllers/{__init__,account_guard,portal}.py   (C) import; guard calls the model; link rule, hook rule, hpe_own_menu
├── models/hr_employee.py                    (C) hpe_name_ar, _hpe_user_is_employee, _hpe_account_header_values, _hpe_local_name
├── models/hr_employee_profile.py            (C) names and job title through the helpers
├── models/hr_work_location.py               (N)
├── tools/profile.py                         (C) local_name, job_title_text, company_initials
├── views/portal_templates.xml               (C) three templates
├── views/hr_employee_views.xml              (C) Arabic name
├── views/hr_work_location_views.xml         (N) Arabic name
├── static/src/scss/hpe_portal.scss          (C) header rules for every page with our brand
├── data/hpe_demo_{companies,employees}.xml  (C) Arabic texts
├── i18n/hr_portal_eg.pot, ar.po             (C)
└── tests/test_login_landing.py, test_header.py, test_arabic_names.py, test_arabic_demo.py   (N), and the tests of research §2 (C)

hr_portal_eg_attendance/
├── models/hr_employee.py                    (C) shown names of locations; card without a location
├── i18n/                                    (C) only if a text changes
└── tests/test_arabic_locations.py           (N); test_status_card.py, test_attendance_demo.py, test_release_dashboard.py (C)

Makefile                                     (C) demo loads Arabic with loadlang; DEMO_TEST
CHANGELOG.md, docs/                          (C) T020, T024, T027
```

(N) = new, (C) = changed.

Second round (T032 to T044): `views/portal_templates.xml`, `models/hr_employee.py`, `models/hr_employee_profile.py`, `controllers/portal.py`,
`tools/profile.py`, `static/img/hpe_demo_logo.png` (N) and the demo files of the core addon; the demo file of the attendance addon;
`models/hr_employee.py`, `tools/duration.py` (N) and the demo file of the leave addon; `scripts/make_addon_images.py`.

Fourth round (T050 to T062), `hr_portal_eg_attendance`: `tools/shifts.py` (N), `models/hr_employee_shifts.py` (N), `models/hr_employee.py`, `models/res_company.py`,
`models/res_config_settings.py`, `controllers/portal.py`, `views/portal_templates.xml`, `views/hr_attendance_views.xml`, `views/res_config_settings_views.xml`, the script, the styles,
the demo file, `tests/test_shifts.py`, `test_check_window.py`, `test_left_open.py`, `test_attendance_rules_security.py` (N) and the tests of research §2. Core addon:
`models/resource_calendar.py`, `models/hr_employee_profile.py`.

## Design decisions

1. The landing is decided in `_login_redirect`, `index` and `web_client` (research D1): the first alone misses the most common way.
2. `HpeHome` extends the class of `web`, so it runs before `portal` and `website` (D2).
3. One question, one method: `/my/ess`, the login, the header and the guard of spec 003 use the same two model methods (D4).
4. The brand template has priority 5, because `website` replaces the brand link (D5).
5. Internal users keep Odoo's menu and cards; the brand is for every employee (D6, G-L1-136).
6. A second field for Arabic names, not a translatable `name` (D7); the job title follows the job unless it is custom (D8).
7. Texts that Odoo stores keep the normal name; the language decides only what a page shows (D7).
8. `make demo` loads Arabic with `i18n loadlang` (D9).
9. Second round: research D12 to D17.
10. Third round: research D18 to D20; the PDF has no report record, so no generic route can print it.
12. Fifth round: research D28 to D30. The quota is Odoo's accrual plan; the portal shows and enforces Odoo's number of the last day of the month.
11. Fourth round: research D21 to D27. One method decides for server, page and card; a forgotten check-out is stored in Odoo's own way, with no hours and no new field.

## Risks

| Risk | Mitigation |
|---|---|
| A mistake in the login locks people out or loops | T002, T003 follow each redirect to the end, for four kinds of users; `/my` never redirects |
| Another addon that changes the login runs before ours | the leaf order of D2; `website` was tried, and T029 repeats its installation |
| The header reads the employee on every page | at most 2 queries (D11), bound in T010 and T026 |
| A private name reaches a customer or a colleague page of another company | T012, T016 and the existing isolation tests |
| `hpe_name_ar` holds HTML | shown with `t-out` only; T016 has a hostile name in each place |
| A wrong limit keeps a person from recording work (pay) | T051 to T053: every edge to the second, two timezones, daylight saving; HR can always record in Odoo |
| A forgotten day counts no hours | mark, filter, note and message until HR corrects it (D24) |
| Many pages change shortly before the tag | the pictures and hand checks of spec 006 (T019, T031, T034 to T037 there) come after this spec |

## Dependencies on other specs

| Needs | From |
|---|---|
| `_hpe_get_portal_employee`, `HrPortal`, notice, entry card, header templates, demo base | 002 |
| profile, contract and department values; guard of the contact data | 003 |
| `_hpe_allowed_work_locations`, attendance page, check, card | 004 |
| `_hpe_safe_hook`, `_hpe_is_own_url`, translation tests, `make i18n`, `make demo-test`, `hpe_release` tests | 006 |

After this spec: T019, T031 and T034 to T037 of `specs/006-dashboard-release-1-0/tasks.md`, then spec 007.
