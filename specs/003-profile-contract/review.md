# Spec 003 Review Report

> History: this is the first review, as written. `final-review.md` corrects it. In particular, the explicit `active`
> condition of F-001 was removed again (finding F-01 there), because `active_test=True` already does this.

## Summary

The implementation passed the local addon suite, all-addon suite, security-tagged suite,
Docker CI suite, Docker demo, coverage, and lint. Two review findings were fixed after
the initial report.

## Findings

| ID | Severity | Location | Finding | Evidence |
|---|---|---|---|---|
| F-001 | Major | `hr_portal_eg/tests/test_profile_security.py:127` | The archived-employee test did not prove the active employee guard. | A direct resolution assertion was added. Reversing `active=True` to `active=False` caused the test to fail; restoring `active=True` made it pass. |
| F-002 | Minor | `docs/gaps/README.md:84` | G-L1-114 and G-L1-115 had gap entries but no index rows. | Both rows were added to the gaps index. |

## Fixes

### Archived employee guard

`hr.employee._hpe_get_portal_employee()` now includes an explicit
`("active", "=", True)` domain.

`TestProfileAccess.test_archived_employee_redirected` now:

1. Resolves the employee before archiving and verifies that it exists.
2. Archives the employee.
3. Resolves the employee again and verifies that resolution fails.
4. Verifies that all three ESS routes redirect with `no_access`.

Mutation evidence:

- Reversed guard: `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestProfileAccess.test_archived_employee_redirected TEST_DB=hrp_test003 ARGS="--http-port=8021"` -> 1 failed.
- Restored guard: the same command -> 0 failed, 0 errors.

### Gap index

Added G-L1-114 and G-L1-115 to `docs/gaps/README.md`.

## Verification

| Command | Result |
|---|---|
| `make test ADDON=hr_portal_eg TEST_DB=hrp_test003 ARGS="--http-port=8021"` | 380 tests passed, clean log |
| `make test TEST_DB=hrp_test003 ARGS="--http-port=8021"` | 380 tests passed, clean log |
| `make test TEST_DB=hrp_test003 TEST_TAGS=hpe_security ARGS="--http-port=8021"` | 206 tests passed, clean log |
| `make coverage ADDON=hr_portal_eg TEST_DB=hrp_test003 ARGS="--http-port=8021"` | Passed; addon total 98%; spec files 100% |
| `make lint` | Passed |
| `make test-ci` | 380 tests passed, clean log |
| `make demo-ci DEMO_DB=hrp_demo003` | Passed, clean log |
| Archived employee targeted test after restoration | 0 failed, 0 errors |

## Pending Manual Checks

- T035: maintainer quickstart in English and Arabic.
- T036: maintainer visual check at 360 px and 992 px in English and Arabic.

## Verdict

Merge after fixes. The two review findings were fixed and the worktree contains only the
pending report and fix changes.
