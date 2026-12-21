# Specification Quality Checklist: Employee profile, job and contract summary

**Purpose**: Validate specification completeness and quality before implementation
**Created**: 2026-12-12
**Feature**: [spec.md](../spec.md)

## Content Quality

- [x] No unresolved template placeholders in any file of the spec folder
- [x] Written for employees, HR officers and administrators; technical names are confined to the FR list, the plan, the data model and the contracts
- [x] All mandatory sections completed (user scenarios, requirements, success criteria, assumptions, out of scope)
- [x] Language is English; fixed user-facing messages are listed once in `data-model.md` section 8

## Requirement Completeness

- [x] No open clarification markers; open questions are recorded as gaps G-L1-030 to G-L1-039 and G-L1-023 is resolved
- [x] Every functional requirement (FR-001 to FR-072) and success criterion (SC-001 to SC-008) is mapped to tasks and named tests in the "Requirement coverage" table of `tasks.md`
- [x] Success criteria are measurable (counts of markers, occurrences of the wage, redirects, query bound, coverage)
- [x] Acceptance scenarios cover current version selection, statuses, schedule, wage on and off, department, lock-out variants, account guard
- [x] Edge cases identified (future-only version, version context key, shared work contact, lunch periods, two-week calendars, RTL, archived manager)
- [x] Scope is bounded (out-of-scope list names editing, private data, documents, history, shell and translations)
- [x] Dependencies and assumptions identified (specs 001 and 002 names, `hr.version` instead of `hr.contract`, wage field, paths)

## Security Review (project rules)

- [x] No access row or record rule added; `base.group_portal` and `group_hpe_employee` keep zero model access (FR-051, T020)
- [x] Employee resolved from the session only; no route takes an id; ids in paths answer 404 (FR-002, T020)
- [x] The current version is read through `current_version_id`; other versions and the context key `version_id` are ignored (FR-021, T009)
- [x] Wage rule defined in one place; hidden by default; field not read, key absent, row absent; never on dashboard, JSON or logs (FR-030 to FR-032, T011, T012, T022)
- [x] Never-exposed list is explicit (48 markers: 42 strings and 6 dates) with a sentinel test per item (`data-model.md` section 6, T021)
- [x] Every `sudo()` is listed in the plan and data model inventory and justified (data-model 5.4)
- [x] G-L1-023 decided (option B) with exact routes, messages and tests; deactivation guard added (G-L1-030) (T025, T026)
- [x] Negative tests: other employee, other company, customer, Omar, internal user, anonymous, revoked, archived, RPC, wage (T020 to T023)
- [x] `res.users` self-read risk recorded and tested (G-L1-036, T023)

## Feature Readiness

- [x] Names consumed by spec 006 exist with the same values: tiles `contract` 10, `department` 20, `profile` 30, urls, icons, `/my/ess/contract`, `hpe_show_wage` ("Show Wage" of spec 002)
- [x] Odoo facts verified against commit `64caf95d` with `path:line` in `research.md`; unverified items marked UNVERIFIED with a fallback
- [x] `tasks.md` has tests before implementation, `[STRONG]` flags, an Evidence line per task, `[MANUAL]` tasks that only the maintainer ticks, a design rules checklist, a numbers register and a Definition of done
- [x] `docs/gaps/L1.md` updated: G-L1-023 resolved, G-L1-030 to G-L1-039 added, header note fixed

## Notes

- Items marked incomplete require spec updates before implementation. All items pass at the date above.
- Cross-spec findings recorded as G-L1-037 (spec 002 tuple-unpacking example, spec 001 `home` override decoration).
