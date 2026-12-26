# Roadmap

Levels 1-3 are specified in full and form one independent Community project. Levels 4-5 are an
outline only. Estimates are working days for one developer with an AI coding assistant, tests
included; they are planning numbers, not commitments.

## 1. Levels 1-3

### Level 1: release 1.0 (about 1 week)

| Spec | Title | Addon(s) | Estimate | Depends on |
|---|---|---|---|---|
| 001 | Project foundation: repository, tooling, addon skeletons, demo data | all L1 skeletons, `hr_portal_eg` | 1 day | - |
| 002 | Portal access, security groups, portal shell | `hr_portal_eg` | 1.5 days | 001 |
| 003 | Profile and contract summary | `hr_portal_eg` | 1 day | 002 |
| 004 | Work locations and geofenced attendance | `hr_portal_eg_attendance` | 1.5 days | 002 |
| 005 | Time off | `hr_portal_eg_leave` | 1.5 days | 002 |
| 006 | Dashboard, translations, demo data, release 1.0 | all L1 addons | 1 day | 003, 004, 005 |
| 018 | Level 1 changes after the first use, before the tag of 1.0 | all L1 addons | 4 work sessions | 006 |

Outcome: a portal employee checks in and out inside a geofence, requests and follows time off,
sees profile and contract summary, on a mobile-first dashboard in English and Arabic.

### Level 2: release 1.1 (about 2 weeks)

| Spec | Title | Addon(s) | Estimate | Depends on |
|---|---|---|---|---|
| 007 | My Requests center | `hr_portal_eg` + source addons | 2 days | 002, 005 |
| 008 | Employee-visible conversation with HR | `hr_portal_eg` + source addons | 2 days | 002, 005, 007 |
| 009 | Expenses | `hr_portal_eg_expense` | 2 days | 007, 008 |
| 010 | Equipment, custody acknowledgement, maintenance requests | `hr_portal_eg_equipment` | 2.5 days | 007, 008 |
| 011 | Release 1.1 | all L1-L2 addons | 1.5 days | 009, 010 |

Outcome: one list of everything the employee asked for, a safe conversation with HR on each
item, expenses with receipts, custody and repairs.

### Level 3: release 1.2 (about 2-3 weeks)

| Spec | Title | Addon(s) | Estimate | Depends on |
|---|---|---|---|---|
| 012 | Request types (catalog configuration) | `hr_portal_eg_request` | 2 days | 002 |
| 013 | Request submission from the portal catalog | `hr_portal_eg_request` | 2 days | 012, 007 |
| 014 | Multi-level approval engine | `hr_portal_eg_request` | 3 days | 013 |
| 015 | Fulfilment, tracking, conversation for catalog requests | `hr_portal_eg_request` | 2 days | 014, 008 |
| 016 | Attendance correction and overtime request types (overtime also before the work: note of 2026-12-26 in the spec) | `hr_portal_eg_request_attendance` | 2.5 days | 015, 004 |
| 017 | Borrow item request type, release 1.2 | `hr_portal_eg_request_equipment` | 2 days | 015, 010, 016 |

Outcome: HR configures request types with a fixed field set, ordered approval steps and an
optional fulfilment team, without Enterprise Approvals.

## 2. Dependency graph between specs

```mermaid
flowchart LR
    s001[001 foundation] --> s002[002 portal access]
    s002 --> s003[003 profile and contract]
    s002 --> s004[004 geofenced attendance]
    s002 --> s005[005 time off]
    s003 --> s006[006 dashboard, release 1.0]
    s004 --> s006
    s005 --> s006
    s006 -. release 1.0 .-> s007
    s002 --> s007[007 My Requests]
    s005 --> s007
    s007 --> s008[008 conversation]
    s007 --> s009[009 expenses]
    s008 --> s009
    s007 --> s010[010 equipment and maintenance]
    s008 --> s010
    s009 --> s011[011 release 1.1]
    s010 --> s011
    s011 -. release 1.1 .-> s012
    s002 --> s012[012 request types]
    s012 --> s013[013 submission]
    s007 --> s013
    s013 --> s014[014 approval engine]
    s014 --> s015[015 fulfilment and tracking]
    s008 --> s015
    s015 --> s016[016 attendance correction, overtime]
    s004 --> s016
    s015 --> s017[017 borrow item, release 1.2]
    s010 --> s017
    s016 --> s017
```

Solid arrows are technical dependencies (a spec uses code or extension points of the other).
Dotted arrows are release order: a level starts after the previous release is tagged, so that each
release is installable and usable on its own.

Parallel work inside a level: after 002, specs 003, 004 and 005 are independent; after 008,
specs 009 and 010 are independent; 016 and the non-release part of 017 can overlap once 015 is
done.

## 3. Milestones

| Milestone | Content | Exit criteria |
|---|---|---|
| M0: documentation baseline | Brief, constitution, architecture, security model, Odoo 19 reference, specs 001-017, gaps | This repository state; maintainer review of the gaps marked blocking |
| M1: foundation green | Spec 001 done | `make setup`, `make test`, `make lint`, `make demo` work; CI green on an empty-but-installable suite |
| M2: release 1.0 | Specs 002-006 | Implementation-guide §6.4; tag `v1.0.0`; Apps Store publication only after G-GEN-007 is resolved |
| M3: release 1.1 | Specs 007-011 | Same; tag `v1.1.0` |
| M4: release 1.2 | Specs 012-017 | Same; tag `v1.2.0` |
| M5: pilot | Install on a copy of a real Odoo 19 database | Depends on G-GEN-003 and G-GEN-004; a staging database on Odoo.sh or on-premise with HTTPS |

## 4. Levels 4-5 (future, not specified)

These levels are **not specified yet** (gap G-GEN-010). They will get their own brief update,
specs and gaps if an Odoo.sh environment becomes available. Levels 1-3 never depend on them,
and their addons must depend on level 1-3 addons, never the other way round.

### Level 4: Enterprise integrations

| Feature | Needs |
|---|---|
| Payslips on the portal (list and PDF of the employee's own payslips) | Odoo Enterprise `hr_payroll`; the PDF must check owner and state in the report code (S-10) |
| Employee documents (the mockup's "documents" card) | Enterprise `documents` (and `documents_hr`) |
| Signing documents from the portal | Enterprise `sign` |
| Optional bridge from the request catalog to the Enterprise Approvals app | Enterprise `approvals`; the native catalog of level 3 stays the default |
| Licensing check | Enterprise counts employees not linked to an internal user as "Light Users"; the company must accept the cost |

Requirements: Odoo.sh project (or Enterprise on-premise), a version 19 development branch,
Enterprise source access for verification, a separate repository or addon prefix for
Enterprise-dependent addons.

### Level 5: mobile and automation

| Feature | Needs |
|---|---|
| Install on phone (web app manifest, icons, offline page) and the bottom navigation bar | HTTPS on a real domain; testing on real devices |
| Automatic check-in when arriving at a work location | Background location is against the privacy principle of levels 1-3; needs explicit consent design, legal review and a native wrapper or a browser capability that does not exist today |
| Forgotten check-out safeguard | Odoo 19 already offers automatic check-out (`res.company.auto_check_out`); decide whether more is needed (G-GEN-016) |
| Notifications (push or WhatsApp/SMS) | A push service or a messaging provider, HTTPS, consent |

Requirements: production HTTPS domain, Odoo.sh or equivalent hosting, real-phone test devices,
the approval of each company that uses it for any background processing of location.
