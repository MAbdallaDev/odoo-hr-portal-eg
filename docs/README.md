# Documentation index

The documents and specifications behind the addons. Release 1.0 is built; releases 2.0 and 3.0 are
partly specified. For a first look, read [architecture.md](architecture.md) and
[security-model.md](security-model.md).

## Project-wide documents

| Document | What it holds | Read when |
|---|---|---|
| [project-brief.md](project-brief.md) | Binding decisions: scope, addons, naming, security rules, frontend, geofence, request catalog, extension points (section 12), demo personas (section 13). | First |
| [../.specify/memory/constitution.md](../.specify/memory/constitution.md) | Principles and security rules every spec, task and pull request must satisfy. | Before any spec or review |
| [architecture.md](architecture.md) | Addons and dependency graph, extension points with code skeletons, request flows, dashboard layout, multi-company, timezones, i18n and RTL. | Before designing or coding any addon |
| [security-model.md](security-model.md) | Groups, per-model access and record rules, `sudo()` policy, threat table, the test that proves each mitigation. | Before touching access, controllers or `sudo()` |
| [odoo19-reference.md](odoo19-reference.md) | Native Odoo 19 models, fields, methods, templates and JS modules used, each verified with `path:line`. | Before using any native Odoo element |
| [conventions.md](conventions.md) | Code style, file layout, naming, tests, commits, versions, translation rules. | While coding |
| [implementation-guide.md](implementation-guide.md) | How to turn a spec into tested code, the review checklist, the release checklist. | When starting a task |
| [dev-environment.md](dev-environment.md) | Setup, `make` targets, databases, testing the location, troubleshooting. | Before the first run |
| [design/design-guide.md](design/design-guide.md) | Colours, sizes, buttons, icons, right-to-left. | Before changing a page |
| [roadmap.md](roadmap.md) | Releases, order of the specs, later ideas. | Planning |
| [translation-glossary.md](translation-glossary.md) | English to Arabic terms for every screen and message. | While writing templates or `ar.po` |
| [gaps/README.md](gaps/README.md) | Open questions and decisions: what was not clear, the options, the choice made. | Before a spec, and whenever a decision is missing |

Root files: [README.md](../README.md) (overview), [CHANGELOG.md](../CHANGELOG.md) (what each version
contains), [AGENTS.md](../AGENTS.md) (rules for AI coding agents).

## Specifications

A **complete** folder holds `spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/`,
`quickstart.md`, `tasks.md` and `checklists/requirements.md`. **Partial** means that some of them are
missing: do not build from it yet.

| Spec | Folder | Release | Addon(s) | Status |
|---|---|---|---|---|
| 001 | [001-project-foundation](../specs/001-project-foundation/) | 1.0 | all, `hr_portal_eg` | built |
| 002 | [002-portal-access](../specs/002-portal-access/) | 1.0 | `hr_portal_eg` | built |
| 003 | [003-profile-contract](../specs/003-profile-contract/) | 1.0 | `hr_portal_eg` | built |
| 004 | [004-geofenced-attendance](../specs/004-geofenced-attendance/) | 1.0 | `hr_portal_eg_attendance` | built |
| 005 | [005-time-off](../specs/005-time-off/) | 1.0 | `hr_portal_eg_leave` | built |
| 006 | [006-dashboard-release-1-0](../specs/006-dashboard-release-1-0/) | 1.0 | all | built; released 2027-01-01 (`v1.0.0`) |
| 018 | [018-first-use-changes](../specs/018-first-use-changes/) | 1.0 | all | built |
| 019 | [019-dark-mode](../specs/019-dark-mode/) | 1.0 | all | built |
| 007 | [007-my-requests-center](../specs/007-my-requests-center/) | 2.0 | `hr_portal_eg` + source addons | complete |
| 008 | Employee-visible conversation with HR | 2.0 | `hr_portal_eg` + source addons | not written yet |
| 009 | Expenses | 2.0 | `hr_portal_eg_expense` | not written yet |
| 010 | Equipment, custody and maintenance requests | 2.0 | `hr_portal_eg_equipment` | not written yet |
| 011 | Release 2.0 | 2.0 | all of 1.0 and 2.0 | not written yet |
| 012 | [012-request-types](../specs/012-request-types/) | 3.0 | `hr_portal_eg_request` | complete |
| 013 | [013-request-submission](../specs/013-request-submission/) | 3.0 | `hr_portal_eg_request` | partial |
| 014 | [014-approval-engine](../specs/014-approval-engine/) | 3.0 | `hr_portal_eg_request` | partial |
| 015 | [015-fulfilment-tracking](../specs/015-fulfilment-tracking/) | 3.0 | `hr_portal_eg_request` | partial |
| 016 | [016-attendance-correction-overtime](../specs/016-attendance-correction-overtime/) | 3.0 | `hr_portal_eg_request_attendance` | partial |
| 017 | [017-borrow-items-release-3-0](../specs/017-borrow-items-release-3-0/) | 3.0 | `hr_portal_eg_request_equipment` | partial |

The numbers are only the order in which the folders were made: 018 and 019 were added after the first
use of release 1.0 and belong to it. The complete specs of releases 2.0 and 3.0 are older than the
last changes of 1.0, so each one is checked again before it is built.

In the text of the specs, `C-nn` is the number of a note of the maintainer after using the portal by
hand; the decision it led to is in the spec. `G-…` is an entry in [gaps/](gaps/README.md).
