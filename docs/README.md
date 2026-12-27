# Documentation index

The documents and specifications behind the addons. The three addons of level 1 are implemented; levels 2
and 3 are specifications only. Read in the order given in the root [README.md](../README.md#how-an-implementer-starts).

## Project-wide documents

| Document | What it holds | Read when |
|---|---|---|
| [project-brief.md](project-brief.md) | Binding decisions: scope, addons, naming, security rules, frontend, geofence, request catalog, extension points (section 12), demo personas (section 13). Wins over every other document. | First, always |
| [../.specify/memory/constitution.md](../.specify/memory/constitution.md) | Principles and security rules every spec, task and pull request must satisfy. | Before any spec or review |
| [architecture.md](architecture.md) | Addons and dependency graph, extension points with code skeletons, request flows, dashboard layout, multi-company, timezones, i18n and RTL. | Before designing or coding any addon |
| [security-model.md](security-model.md) | Groups, per-model access and record rules, `sudo()` policy, threat table, the test that proves each mitigation. | Before touching ACLs, rules, controllers, `sudo()` |
| [odoo19-reference.md](odoo19-reference.md) | Native Odoo 19 models, fields, methods, templates and JS modules used, each verified with `path:line`. | Before using any native Odoo element |
| [conventions.md](conventions.md) | Code style, file layout, XML ids, naming of fields and methods, test conventions, translation rules. | While coding |
| [implementation-guide.md](implementation-guide.md) | How to turn a spec into tested code, task by task; model-strength rules; release checklist. | When starting a task |
| [session-guide.md](session-guide.md) | The fixed shape of a Claude Code session: main and work sessions, opening message, closing checklist, review. | When opening or closing a session |
| [dev-environment.md](dev-environment.md) | WSL setup, `make` targets, ports, databases, geolocation testing, troubleshooting. | Before the first run |
| [roadmap.md](roadmap.md) | Milestones, levels 4-5 outline, risks. | Planning |
| [level-1-changes.md](level-1-changes.md) | Changes wanted after the first use of level 1, with their state (built by spec 018; dark mode and the menu by spec 019). | Before a new change of level 1 |
| [translation-glossary.md](translation-glossary.md) | English to Arabic terms for every screen and message. | While writing templates or `ar.po` |
| [gaps/README.md](gaps/README.md) | How open decisions are recorded, id scheme, index of all gaps. | Before a spec, and whenever a decision is missing |

Root files: [README.md](../README.md) (overview), [AGENTS.md](../AGENTS.md) (rules for AI coding
agents), [CLAUDE.md](../CLAUDE.md) (pointer to AGENTS.md).

## Gaps

| File | Level | Content |
|---|---|---|
| [gaps/general.md](gaps/general.md) | Project | Decisions about ownership, hosting, upgrade, tooling, privacy, future levels (`G-GEN-nnn`) |
| [gaps/L1.md](gaps/L1.md) | 1 | Specs 001-006 (`G-L1-nnn`) |
| [gaps/L2.md](gaps/L2.md) | 2 | Specs 007-011 (`G-L2-nnn`) |
| [gaps/L3.md](gaps/L3.md) | 3 | Specs 012-017 (`G-L3-nnn`) |

## Specifications

A **complete** folder holds `spec.md`, `plan.md`, `research.md`, `data-model.md`,
`contracts/routes.md`, `contracts/methods.md`, `quickstart.md`, `tasks.md` and
`checklists/requirements.md`. Only a complete folder may be handed to an implementing agent.

Status values: **complete** = all nine files written and reviewed; **partial** = some files
written, work was paused, do not implement from it yet; **template** = the Spec Kit placeholder
only, nothing written.

| Spec | Folder | Level | Addon(s) | Status |
|---|---|---|---|---|
| 001 | [001-project-foundation](../specs/001-project-foundation/) | 1 | all L1 skeletons, `hr_portal_eg` | complete |
| 002 | [002-portal-access](../specs/002-portal-access/) | 1 | `hr_portal_eg` | complete |
| 003 | [003-profile-contract](../specs/003-profile-contract/) | 1 | `hr_portal_eg` | complete |
| 004 | [004-geofenced-attendance](../specs/004-geofenced-attendance/) | 1 | `hr_portal_eg_attendance` | complete |
| 005 | [005-time-off](../specs/005-time-off/) | 1 | `hr_portal_eg_leave` | complete |
| 006 | [006-dashboard-release-1-0](../specs/006-dashboard-release-1-0/) | 1 | all L1 addons | complete |
| 018 | [018-level-1-changes](../specs/018-level-1-changes/) | 1 | `hr_portal_eg`, `hr_portal_eg_attendance` | complete |
| 007 | [007-my-requests-center](../specs/007-my-requests-center/) | 2 | `hr_portal_eg` + source addons | complete |
| 008 | [008-employee-chat](../specs/008-employee-chat/) | 2 | `hr_portal_eg` + source addons | template |
| 009 | [009-expenses](../specs/009-expenses/) | 2 | `hr_portal_eg_expense` | template |
| 010 | [010-equipment-maintenance](../specs/010-equipment-maintenance/) | 2 | `hr_portal_eg_equipment` | template |
| 011 | [011-release-1-1](../specs/011-release-1-1/) | 2 | all L1-L2 addons | template |
| 012 | [012-request-types](../specs/012-request-types/) | 3 | `hr_portal_eg_request` | complete |
| 013 | [013-request-submission](../specs/013-request-submission/) | 3 | `hr_portal_eg_request` | partial (no quickstart, no tasks) |
| 014 | [014-approval-engine](../specs/014-approval-engine/) | 3 | `hr_portal_eg_request` | partial (no plan, research, quickstart, tasks) |
| 015 | [015-fulfilment-tracking](../specs/015-fulfilment-tracking/) | 3 | `hr_portal_eg_request` | partial (spec, data model and checklist only) |
| 016 | [016-attendance-correction-overtime](../specs/016-attendance-correction-overtime/) | 3 | `hr_portal_eg_request_attendance` | partial (spec, data model and checklist only) |
| 017 | [017-borrow-items-release-1-2](../specs/017-borrow-items-release-1-2/) | 3 | `hr_portal_eg_request_equipment` | partial (no plan, quickstart, tasks) |

**Where work stands (2026-12-26).** **Level 1 is implemented.** Specs 001 to 006 are merged into `main`; 018 (login, header, Arabic
names, findings of the review) is built on its branch and waits for the check by hand (T030), the independent review (T031) and the merge.
The pictures and the last steps of release 1.0 (006 T019, T031, T034 to T037) come after it. The `tasks.md` of each spec holds the state of every task. Open decisions are in `gaps/L1.md`, `gaps/L1-part2.md` and
`gaps/general.md`. Three block publication only, not development: `G-L1-088`, `G-GEN-001` and `G-GEN-007` (nothing goes
to the Apps Store without the author's written approval). Levels 2 and 3 were paused on purpose so that level 1 could be finished first; their complete, partial and
template folders are kept as they were and are not ready to implement.

Spec Kit templates live in `.specify/templates/`, the Spec Kit skills in `.claude/skills/`.
