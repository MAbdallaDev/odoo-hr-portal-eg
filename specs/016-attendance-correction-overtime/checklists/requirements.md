# Specification Quality Checklist: Attendance correction and overtime request types

**Purpose**: Validate specification completeness and quality before proceeding to planning
**Created**: 2026-12-09
**Feature**: [spec.md](../spec.md)

## Content Quality

- [x] No implementation details (languages, frameworks, APIs) beyond the exceptions listed in Notes
- [x] Focused on user value and business needs
- [x] Written for non-technical stakeholders
- [x] All mandatory sections completed

## Requirement Completeness

- [x] No [NEEDS CLARIFICATION] markers remain
- [x] Requirements are testable and unambiguous
- [x] Success criteria are measurable
- [x] Success criteria are technology-agnostic (no implementation details)
- [x] All acceptance scenarios are defined
- [x] Edge cases are identified
- [x] Scope is clearly bounded
- [x] Dependencies and assumptions identified

## Feature Readiness

- [x] All functional requirements have clear acceptance criteria
- [x] User scenarios cover primary flows
- [x] Feature meets measurable outcomes defined in Success Criteria
- [ ] No implementation details leak into specification (see Notes: three small exceptions)

## Notes

- Exceptions to "no implementation details": the log model name `hr.portal.attendance.correction`
  (Key Entities), the timezone method `_get_tz` and the `form_values` mapping (Assumptions). They
  are the cross-spec contract with 013 and the brief naming rules, kept so the implementing agent
  does not guess; everything else is in plan, data model and contracts.
- Messages are part of the requirements (brief §6 rule 12: fixed messages).
- The overtime effect rests on verified Odoo 19 facts (`research.md` D5); the business decision it
  hides is recorded as G-L3-031 with a configurable default.
- Decisions taken without the user: G-L3-030 (form values contract with 013), G-L3-031 (overtime
  effect), G-L3-032 (no future overtime), G-L3-033 (open attendances), G-L3-034 (native recompute),
  G-L3-035 (no undo), G-L3-036 (who approves vs native attendance officer), G-L3-037 (limits),
  G-L3-038 (missing attendance allowed), G-L3-039 (no geofence data on corrected records).
- No `[NEEDS CLARIFICATION]` marker remains; every open question has a default and a gap.
