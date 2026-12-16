# Specification Quality Checklist: Portal access, security model and portal shell

**Purpose**: Validate specification completeness and quality before implementation
**Created**: 2026-12-12
**Feature**: [spec.md](../spec.md)

## Content Quality

- [x] No unresolved template placeholders in any file of the spec folder
- [x] Written for HR officers, administrators and employees; technical names are confined to the plan, data model and contracts
- [x] All mandatory sections completed (user scenarios, requirements, success criteria, assumptions, out of scope)
- [x] Language is English; fixed user-facing messages are listed once in `data-model.md` §5.6

## Requirement Completeness

- [x] No open clarification markers; open questions are recorded as gaps G-L1-020 to G-L1-029
- [x] Every functional requirement (FR-001 to FR-043) is testable and mapped to a task in `tasks.md`
- [x] Success criteria are measurable (counts, 100% refusals, row and rule counts, coverage)
- [x] Acceptance scenarios cover grant, refusal, idempotence, revoke, archive, mid-session revoke, isolation, RPC
- [x] Edge cases identified (email case, shared contact, mail failure, cached counters, missing tile keys, RTL)
- [x] Scope is bounded (out-of-scope list names specs 003 to 006 and G-GEN items)
- [x] Dependencies and assumptions identified (spec 001 names, template user, paths)

## Security Review (project rules)

- [x] No access row or record rule for `base.group_portal` or `group_hpe_employee` (FR-030, FR-031, T003)
- [x] Employee resolved from the session only; not-owned answers 404; no route takes an id
- [x] Grant and revoke checks are inside model methods and reachable by RPC tests (T010, T017)
- [x] Every `sudo()` is listed in the plan inventory and justified
- [x] G-L1-008 closed with an exact field list, message and RPC test (T004 to T006); sentinel for Odoo upgrades
- [x] Negative tests: other employee, other company, customer, anonymous, plain internal user, revoked user (T023, T036)
- [x] Revocation effect is immediate and tested in a live session (T023)

## Feature Readiness

- [x] Names reused from spec 001 and consumed by specs 004 to 006 are unchanged and listed in `contracts/methods.md` §6
- [x] Odoo facts verified against commit `64caf95d` with `path:line` in `research.md`; unverified items marked UNVERIFIED with a fallback
- [x] `tasks.md` has tests before implementation, `[STRONG]` flags and a Definition of done
- [x] `docs/gaps/L1.md` updated: G-L1-008 and G-L1-009 resolved, G-L1-020 to G-L1-029 added, header note fixed

## Notes

- Items marked incomplete require spec updates before implementation. All items pass at the date above.
