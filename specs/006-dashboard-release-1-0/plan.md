# Implementation Plan: Dashboard, translations, demo data and release 1.0

**Branch**: `006-dashboard-release-1-0` | **Date**: 2026-12-09 | **Spec**: [spec.md](spec.md)

## Summary

Make the Employee Self-Service home a real "day at a glance" page and ship release 1.0. Spec 002
already builds the dashboard template and the two empty hooks; this spec (1) adds the three card
contributors (attendance status, annual leave balance, pending time off) in the two source addons
through the `super()` pattern, (2) isolates contributor failures so a card can never break the
page, (3) proves ordering, tones, empty states, security and a query budget with tests, (4) adds
the right-to-left and polish SCSS, (5) delivers the Arabic translation of the three addons with
JavaScript messages (needs an `ir.http` override per addon, research D6), (6) cross-checks the demo
data of every persona, and (7) prepares the release: README, Apps Store pages, icons, screenshots,
CHANGELOG, reinstall check, coverage, local tag `v1.0.0`, dry run of `make release-apps`.

## Technical Context

**Language/Version**: Python 3.12, Odoo 19.0 Community, JavaScript ES modules (Interaction API, only
in the attendance addon), SCSS (Bootstrap 5)
**Primary Dependencies**: `hr_portal_eg` (002), `hr_portal_eg_attendance` (004), `hr_portal_eg_leave`
(005); native `hr_attendance`, `hr_holidays`
**Storage**: none new (no model, no field)
**Testing**: `TransactionCase`, `HttpCase`, tags `post_install`, `-at_install`; extra tags
`hpe_security`, `hpe_release`; coverage via `make coverage`
**Target Platform**: Odoo portal on a 360 px phone and desktop, English and Arabic (RTL)
**Project Type**: addon suite (three addons)
**Performance Goals**: `GET /my/ess` under 2 s on the demo database; query count independent of the
number of attendances and leaves (bound 80, G-L1-089)
**Constraints**: cards never contain money or another person's data; no `if module installed`; no
JavaScript outside the Interaction API; logical CSS classes only
**Scale/Scope**: 3 cards, 5 tiles, 3 translation catalogs, 3 README/index pages, 1 release

## Constitution Check (brief §6, §7, §10)

| Rule | Status |
|---|---|
| §6.1-6.3 groups, no ACL for portal | PASS: no ACL, no model; test `test_no_acl_for_employee_group` |
| §6.4 employee from session | PASS: card methods run on the employee resolved by the controller |
| §6.7 `sudo()` policy | PASS: reads under `sudo()` inside model methods, domain pinned to `self.id`, comments (inventory below) |
| §6.11 wage never on dashboard | PASS: tests `test_wage_never_on_dashboard`, card shape has no money |
| §6.12 fixed messages | PASS: card helpers log, never show `str(e)` |
| §6.13 security tests | PASS: anonymous, Sara, Ahmed, call_kw (T003) |
| §7 frontend (QWeb, Interaction, mobile-first, RTL logical classes) | PASS: SCSS with `ms-*`, `text-start`; no new JS except the translation hook (Python) |
| §10 tests, coverage >= 90 %, CI green | PASS by tasks T001-T008 (dashboard), T012-T016 (translations), T017 (demo), T028-T031 (release) |
| Brief §4: no dependency on higher level, no module-installed checks | PASS: tests may `skipTest`, production code does not |

## Sudo inventory (security-model §4.2)

| File | Method | Why sudo | Bound by |
|---|---|---|---|
| `hr_portal_eg_attendance/models/hr_employee_dashboard.py` | `_hpe_attendance_card` | portal employee cannot read `hr.employee`/`hr.attendance` | `self.sudo()` on the session employee; reads only `last_attendance_id` of that record |
| `hr_portal_eg_leave/models/hr_employee_dashboard.py` | `_hpe_pending_requests_card` | none of its own: the count comes from 005 `_hpe_pending_leave_count()` (its sudo is in the 005 plan inventory) | delegated |
| `hr_portal_eg_leave/models/hr_employee_dashboard.py` | `_hpe_leave_balance_card` | balance computed by 005 helper under its own sudo | delegated to `_hpe_annual_leave_balance()` (listed in plan 005) |

## Project Structure

### Documentation (this feature)

```text
specs/006-dashboard-release-1-0/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md, tasks.md
├── checklists/requirements.md
└── contracts/routes.md, contracts/methods.md
```

### Source code (files created or changed by this spec)

```text
addons/hr_portal_eg/
├── controllers/portal.py                    (C) _hpe_dashboard_items, HPE_CARD_TONES (change of 002 file)
├── static/src/scss/hpe_portal.scss          (C) polish: card tones, tile grid, RTL checks (extends 002 file)
├── views/portal_templates.xml               (C) empty-state texts of the dashboard (change of 002 file)
├── i18n/hr_portal_eg.pot, ar.po             (N)
├── tests/test_dashboard.py                  (N) ordering, tones, empty states, security, query bound
├── tests/test_translations.py               (N) ar.po completeness, placeholders (shared helper)
├── tests/test_demo_data.py                  (N) persona cross-check, runs only with demo data
├── README.rst                               (N)
└── static/description/{icon.png,cover.png,index.html,screenshot_*.png}   (N)

addons/hr_portal_eg_attendance/
├── models/hr_employee_dashboard.py          (N) _hpe_dashboard_cards, _hpe_attendance_card
├── models/ir_http.py                        (M) frontend translation module hook (file created by 004)
├── models/__init__.py                       (C) import both
├── i18n/hr_portal_eg_attendance.pot, ar.po  (N)
├── tests/test_dashboard_card.py             (N)
├── tests/test_translations.py               (N)
├── tests/test_release_dashboard.py          (N) all level 1 addons together (tag hpe_release)
├── README.rst, static/description/{icon.png,cover.png,index.html,screenshot_*.png,checkin.gif}   (N)

addons/hr_portal_eg_leave/
├── models/hr_employee_dashboard.py          (N) _hpe_dashboard_cards, balance and pending cards
├── models/ir_http.py                        (N) only if 005 ships JavaScript (T011 decides)
├── models/__init__.py                       (C)
├── i18n/hr_portal_eg_leave.pot, ar.po       (N)
├── tests/test_dashboard_card.py, tests/test_translations.py   (N)
├── README.rst, static/description/{icon.png,cover.png,index.html,screenshot_*.png}   (N)

scripts/check_reinstall.sh                   (N)
Makefile                                     (C) targets i18n, reinstall-check
CHANGELOG.md                                 (C) section 1.0.0
README.md                                    (C) release status, screenshots links
docs/translation-glossary.md                 (exists; terms added only through the glossary file)
```

(N) = new, (C) = changed.

## Design decisions

1. **Template in 002, behaviour in 006** (research D1). A task of this spec edits `controllers/portal.py`
   and `portal_templates.xml` of 002 only for failure isolation and the empty-state texts.
2. **Separate model file per addon** for card code (D2).
3. **Self-protecting contributors plus a protected caller** (D4): the page survives any single failure.
4. **Query budget by counter difference** (D8), documented bound 80.
5. **JavaScript translations need `ir.http` override** (D6); the quickstart proves it in a browser.
6. **Demo ownership**: 004 and 005 own their demo files; this spec owns the cross-check test and the
   screenshot list; missing records are fixed in the owning spec's file with a task here that only
   adds what the test finds missing (T018).
7. **Release is local** (D10): tag and dry run only.
8. **Glossary** is `docs/translation-glossary.md` (already written); `ar.po` follows it; a new term
   is added to the glossary in the same change.

## Risks

| Risk | Mitigation |
|---|---|
| `rtlcss` missing (G-GEN-012): Arabic tests log a warning and fail `check_odoo_log.sh` | translation tests read `.po` files without loading Arabic assets; RTL visual check is manual (quickstart) until the gap is resolved |
| Another addon's contributor breaks the chain | D4 isolation; test patches a contributor to raise |
| 005 does not define `_hpe_annual_leave_balance()` / `_hpe_pending_leave_count()` with this meaning | T005 starts with a check of 005's contracts; mismatch -> record gap and adapt only the call |
| Screenshots/GIF need a browser tool | G-L1-086; tasks produce the list and shots script-less, the author records |
| Apps Store text promises GPS proof | README/index lines are fixed in T023 and T026; a test checks that the attendance README and index.html contain the words "can be faked" and "HTTPS" |

## Dependencies on other specs

| Needs | From |
|---|---|
| `_hpe_dashboard_cards()`, `_hpe_service_tiles()`, `HrPortal._hpe_sort_items`, `portal_hpe_dashboard`, SCSS file, `HpeTestCommon`/`HpeHttpCommon`, demo base | 002 |
| Profile/contract/department pages and tiles (links must return 200) | 003 |
| `hr.attendance.hpe_in_work_location_id`, attendance tile, `/my/ess/attendance`, attendance demo | 004 |
| `_hpe_annual_leave_balance()`, `_hpe_pending_leave_count()`, `res.company.hpe_annual_leave_type_id`, time off tile and page, leave demo | 005 |
| Makefile, `scripts/check_odoo_log.sh`, `scripts/release_apps.sh`, CI, `.coveragerc` | 001 |
