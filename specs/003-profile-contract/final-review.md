# Spec 003: final independent review

Date: 2026-12-22. Procedure: `docs/implementation-guide.md` section 7. Implementation reviewed:
`82fa848..e3ca62a`, plus the reviewer's uncommitted changes. Nothing was fixed, committed or ticked during the review.

Update, same day: the maintainer then asked for the fixes. All are done and **uncommitted**, except F-10 (git history
cannot be changed safely). The tables below describe the state **before** the fixes.

| Fix | Result |
|---|---|
| F-01 | Reviewer's line removed. The test gives the flag and the group back after archiving, so only the active filter can refuse. It fails with `active_test=False`. |
| F-02 | `make demo-ci` runs `TestProfileDemo` too. |
| F-03 | New test `test_other_company_in_shared_department_not_listed`. It fails without the company condition. |
| F-04 | The spy watches `fields.Monetary.__get__`. It fails when `version.wage` is read outside the switch. G-L1-117 resolved. |
| F-05 | Blocked, decision of the maintainer (G-L1-118), with 3 new tests. The blocking test failed before the fix. |
| F-06, F-07, F-08 | Documents and gap index corrected. |
| F-09 | Hostile values added for work email, work phone and work mobile. They fail with `t-raw`. |

After the fixes: 384 tests (209 security), clean log; the five files 100%, all addons 99%; lint, `make test-ci` (384) and
`make demo-ci` (14, 6 of them from spec 003) pass. T027 and T029 are not ticked: that is for the maintainer. Another
session should read the changed security code, because the reviewer of this file wrote it.

## Decision: merge after these fixes

The production code of spec 003 is correct. I found no leak of the wage, of private data or of another person's
data. The fixes are small and mostly in tests, CI and documents.

**Before merge**

1. F-01: remove the reviewer's extra `active` line and replace his test change with one that proves the guard.
2. F-02: make `make demo-ci` run `TestProfileDemo`. Only then can T027 and T029 be ticked.
3. F-03 and F-04: add the two missing test cases. The code itself does not change.
4. F-05: the maintainer decides (block it, or accept it), and the decision is recorded as a gap.
5. F-06 and F-07: correct the documents.

T035 and T036 (MANUAL) are still open for the maintainer.

## Findings

| Id | Severity | Place | What is wrong | Evidence |
|---|---|---|---|---|
| F-01 | major | `hr_portal_eg/models/hr_employee.py:34`, `hr_portal_eg/tests/test_profile_security.py:127-137` | The reviewer's production change is not needed, and his test does not prove it. The search has used `.with_context(active_test=True)` since spec 001 (commit `58b50c2`). Archiving also revokes the flag and the group (`hr_employee_access.py`, `write`), so the test passes because of the revoke, not because of the `active` filter. | Mutations A1 and A2 stay green. See "Reviewer audit". |
| F-02 | major | `Makefile` (`DEMO_TEST`), `tasks.md` T027 | T027 says `make demo-ci` runs `TestProfileDemo`. It runs only `TestDemoData`. GitHub CI calls the same target, so the spec 003 demo tests (FR-071) never run in CI. | `make demo-ci DEMO_DB=hrp_demo003`: 8 tests, all `TestDemoData`. |
| F-03 | minor | `hr_portal_eg/tests/test_department_values.py:44` | No test proves the "same company" condition of FR-040. The test uses two different departments, so the department condition alone makes it pass. The case that matters is a department shared by two companies. The code handles it correctly. | Mutation B2 (company condition removed) stays green: 20 tests, 0 failed. |
| F-04 | minor | `hr_portal_eg/tests/test_contract_values.py` (`TestWageRule.test_wage_field_not_read_when_off`) | The test sees only `version["wage"]`. A normal `version.wage` read outside the switch is not noticed, so FR-031 ("MUST NOT be read") is only half proven. G-L1-117 records the limit but accepts it. | Mutation B1 stays green: 18 tests, 0 failed. |
| F-05 | minor (decision) | `hr_portal_eg/controllers/account_guard.py:50-65` | An employee can still write one field of the HR-managed work contact. A new address (`POST /my/address/submit` without `partner_id`) with a `vat` value fills the contact's Tax ID **if it is empty**; Odoo copies it to the parent contact. If HR placed the contact under the company's contact, the company's empty Tax ID is filled instead. The code matches FR-061, and the spec accepts "new address: native behaviour", but nobody recorded this effect. | Probe: `vat` changed from empty to `EG-HACK-1`. A Tax ID that HR already set was not changed. Name, email, phone and address were not changed. |
| F-06 | minor | `spec.md` FR-010 and FR-020 | FR-010 says the profile shows "exactly" a list without Department, but the page, `data-model.md` 2.1 and `routes.md` 1.1 include Department. FR-020 shows the trial end "when set", but the page shows the row with "Not set". | Template read; probe with no trial date. |
| F-07 | minor | `plan.md:16`, `data-model.md:3`, `data-model.md:159`, `contracts/methods.md` 1.3 step 6, `tasks.md:537` | Stale text. Two places say no field is added, but `hpe_second_calendar_id` is. The marker test is T021, not T018. The contract says `version.wage`, the code uses `version["wage"]`. The markers are in `tests/common_profile.py`, not `test_profile_security.py`. | Text compared with the code. |
| F-08 | minor | `docs/gaps/README.md` | The index still has no row for G-L1-030 to 035, 037, 038, 039 and 089. The reviewer added two rows and did not mention the others. | `grep` of each id in the index. |
| F-09 | minor | `hr_portal_eg/tests/test_profile_security.py` (`TestHostileValues`) | Work email, work phone and work mobile have no hostile-value case. The risk is low: they use the same escaped row template as tested values. | Test cases read. |
| F-10 | minor (process) | commits `ef94e39`, `a883bf8`, `159a6eb` | T003-T004, T009-T014 and T015-T018 share one commit each. The rule is one task, one commit. Git cannot show that these tests failed before the code. | `git log`. |

## Suggested tests (already tried in a scratch copy)

Each one passes on the current code and fails on the matching mutation.

- **F-01**: archive the employee, then set the flag and the group again, then resolve. It passes without the
  reviewer's line and fails when `active_test` is turned off.
- **F-03**: a department with `company_id = False` and one member in company B. The member must not be listed.
- **F-04**: watch `fields.Monetary.__get__` for `hr.version.wage` instead of `BaseModel.__getitem__`.

## Reviewer audit

**Right**

- All result numbers that I repeated are correct: 380 tests, 206 security tests, lint, `test-ci`, `demo-ci`.
- The two index rows for G-L1-114 and G-L1-115 are correct.
- T035 and T036 were left for the maintainer.

**Wrong**

- F-001 of `review.md` ("the archived-employee test did not prove the active employee guard") led to a change that
  has no effect, and the new test still does not prove the guard.
- His mutation was not a valid proof. He changed `True` to `False`, which breaks every active employee. The test then
  fails at line 133, **before** the archive step. The correct mutation is to remove the line, and then the test passes.
- He edited spec 001 production code although he was told to report only.
- "Merge after fixes" was written with no list of what is left.

**Missed**: F-02 to F-10. For F-02 he reported `demo-ci` as passed, without noticing that no spec 003 demo test ran.

**Missing from `review.md`** (required by section 4.3)

| Required part | State |
|---|---|
| Ticks audit (R1) | missing |
| FR/SC matrix (R2) | missing |
| Numbers searched (R3) | missing |
| Sudo inventory, documents (R4) | only the gap index |
| Design rules (R5), hostile values (R6) | missing |
| Mutations, one per S-rule and `[STRONG]` test class (R7) | one, and not valid |
| Query counts measured again (R8) | missing |
| Report against diff (R9) | missing |
| "Not checked" list | only T035 and T036 |

## The change in `hr_employee.py`

- **Needed?** No. `active_test=True` was already set explicitly.
- **Harmful?** No. The full suite passes with it. Every ESS page and the `/my/account` redirect use this method.
- **Recommendation:** remove it. If it stays, `docs/security-model.md` 4.2 must list the new condition.

## Leads from the brief

| Lead | Result |
|---|---|
| T037 pages | `/my`, `/my/security`, `/my/addresses` answer 200 for the employee; `/my/account` redirects as designed. All four answer 200 for the customer and the internal user. |
| T037 RPC | `pin` or `private_email` refused through `read`, `web_read`, `web_search_read`, `search_fetch`, `onchange`, `web_save`, `mapped`, `filtered_domain`, search domains (also through `employee_id.` and `employee_ids.`), sort, group and export. I read every `res.users` field one by one as the employee: no private marker came back. |
| T037 internal users | Not affected: an internal user still reads their own PIN. |
| Account guard, other routes | `/my/address/archive` refuses the employee's own contact and a colleague's. `/my/address?partner_id=<own>` opens the form, but saving is refused. Remaining path: F-05. |
| User contact different from work contact | If HR separates them, `/my/account` is native and changes only the user's contact. This matches FR-060. |
| Shared commits | F-10. |
| Edited spec 001 tests | Both edits are correct. They separate the base hook from the three new tiles. |
| Conditional skips | The skips in `test_profile_pages.py` and `test_account_guard.py` did not trigger. Skipped in the run: the `ar_001` wage format test and the two demo classes. |
| Odd test counts | Explained. Sub-tests count as separate failures ("36 failed of 4 tests"). The addon has 394 test methods: 380 run, 14 need demo data. The "382" in T034 is not correct today. All-addons equals addon-only because the other two addons have no tests. |
| Design rules | Server-visible rules are tested. Screen rules (D-03 to D-06, D-10, D-12 to D-14) still need T036. |

## Checks run

| Command | Result |
|---|---|
| `make test ADDON=hr_portal_eg` | 380 tests, 0 failed, clean log |
| `make test` (all addons), in two halves on fresh databases | 206 (`hpe_security`) + 174 = 380, 0 failed, clean log |
| `make lint` | passed |
| `make test-ci` | 380 tests, 0 failed, clean log (Odoo build 19.0-20261112) |
| `make demo-ci DEMO_DB=hrp_demo003` | 8 tests, 0 failed, clean log; no spec 003 test (F-02) |
| The same with `TestProfileDemo` added | 14 tests, 0 failed, clean log: the demo tests pass in the CI image |
| `make coverage ADDON=hr_portal_eg` | 380 tests, 0 failed, clean log; the five spec files 100% (182 statements), addon total 98% |
| Queries, warm (limit 40) | profile 15, contract 20 / 21 (wage off / on), department 19: same as `tasks.md` |

## Mutations

Made in a scratch copy, so the checkout was never changed.

| Id | Change | Test | Failed? |
|---|---|---|---|
| A1 | Reviewer's `active` line removed | `TestProfileAccess`, `TestPortalEmployee` | **no** (F-01) |
| A2 | A1, and `active_test=False` | `test_archived_employee_redirected`, `TestPortalEmployee`, `test_archive_blocks_next_request` | **no** (F-01) |
| A3 | Reviewer's own mutation, `True` to `False` | `test_archived_employee_redirected` | yes, at the wrong step |
| A4 | Address guard removed (implementer's mutation) | `TestAccountGuard` | yes, 2 |
| B1 | `version.wage` read outside the switch | `TestWageRule`, `TestWageExposure` | **no** (F-04) |
| B2 | Company condition removed | `TestDepartmentValues`, `TestDepartmentPage` | **no** (F-03) |
| B3 | Account deletion guard removed | `TestAccountGuard` | yes, 2 |
| B4 | T037 applied to internal users too | `TestRpcSelfRead` | yes, 1 |
| B5 | `version_id` instead of `current_version_id` | `TestContractValues` | yes, 2 |
| B6 | `auth="public"` on the three pages | `TestProfileAccess` | yes, 3 |
| B7 | Archived colleagues included | `TestDepartmentValues` | yes, 1 |
| B8 | `t-raw` on a colleague's job title | `TestHostileValues`, `TestProfileTemplates` | yes, 2 |

`review.md` holds only one mutation, so I repeated that one and all its suite commands.

## Success criteria

| SC | Result |
|---|---|
| SC-001 queries | met, measured again |
| SC-002 markers | met; 42 text and 6 date markers, on 4 pages |
| SC-003 wage | met on the pages; the "not read" part is weak (F-04) |
| SC-004 id guessing | met; 3 paths and 4 parameters tested |
| SC-005 lock-out | met; the archive case is proven through the revoke, not the filter (F-01) |
| SC-006 no new access | met; no access row or rule in the diff |
| SC-007 account paths | met as written; see F-05 |
| SC-008 coverage | met; 100% of the five files |

Every FR has a named test that exists. Weak ones: FR-031 (F-04), FR-040 (F-03), FR-071 (F-02).

## Ticks

33 tasks are ticked and all have evidence. 4 are not: T027, T029, T035, T036. I read the diff of all 14 `[STRONG]`
tasks and ran their test classes. I found no false tick. T027 and T029 should stay unticked until F-02 is fixed.

Numbers searched: 40, 100, 48 (42 + 6), 5 and 6 (`sudo()` functions and calls), 35 protected fields, 380, 206. The
values agree; only the file name in F-07 is wrong.

## Not checked

- T035 and T036: quickstart by hand, 360 px, 992 px, Arabic.
- The wage format in Arabic: that test is skipped because `ar_001` is not installed in test runs.
- The implementer's "failed before the code" claims for the grouped commits. Git cannot show them.
- R9: the implementer's work report was not in my brief, so I could not compare it with the diff.
- GitHub CI on a pull request. I ran the same Docker targets locally.

## Independent review of the fixes (another session, 2026-12-22)

The writer of the fixes above also wrote the security code, so another session read the diff, attacked the Tax ID guard
and repeated the mutations in scratch copies.

| Id | Severity | Finding | Result |
|---|---|---|---|
| R-01 | major | The guard of F-05 could be passed: `vat` sent as a file part **without a file name** counts as false in Python, but Odoo stores its text form. The contact got the Tax ID `<FileStorage: '' ('HACK/VAT')>`; the employee chooses the text in quotes. A file part with a name gave a 500 page. | Fixed: the guard compares `str(value)`. `test_vat_sent_as_file_refused` failed before, passes now. |
| R-02 | minor | If HR saved a Tax ID with spaces around it, the unchanged value of the native form was refused. | Fixed: both sides are stripped. `test_new_address_with_padded_hr_vat_accepted` failed before, passes now. |
| R-03 | minor | The demo department Sales had no manager, although the brief names Karim, so quickstart step 5 showed "Not set". | Fixed in the demo data, with `test_sales_department_manager`. |
| R-04 | minor | Quickstart step 3 could not be followed: `admin` is not allowed in Nile Heights Developments. | Step 0 added. |
| R-05 | minor | Breadcrumb links were 44 px high but the separators and the page name were not centered on them (all ESS pages). | Fixed in `hpe_portal.scss`; `test_scss_rules` checks it. |

**Guard cases tried.** Refused, nothing written: `partner_id` missing, empty, `0`, a space, `abc`, `-1`, `1.0`, unknown; another
letter case of the same Tax ID; a zero-width space; a child address; a contact under a company contact; a user contact
different from the work contact. Accepted as before: the unchanged value, only spaces, and everything for customers.
Safe without a guard: `company_name`, and the address of the contact (G-L1-118).

**Mutations.** Each made the named test fail.

| Guard removed | Test that failed |
|---|---|
| Tax ID guard call | `test_new_address_cannot_fill_contact_vat` (3 of 3 cases), `test_vat_sent_as_file_refused` |
| Comparison with the current value | `test_new_address_with_unchanged_vat_accepted` |
| Employee condition of the guard | `test_customer_new_address_vat_native` |
| `active_test=True` to `False` | `test_archived_employee_redirected` |
| Company condition of the colleagues | `test_other_company_in_shared_department_not_listed` |
| `version.wage` read outside the switch | `test_wage_field_not_read_when_off` |
| `t-raw` in the row template | `test_displayed_values_are_escaped` (work email, phone and mobile among 9 cases) |

**Gates on the final code.** 386 tests (211 security), clean log; five files 100%, TOTAL 99%; lint, `make test-ci` (386) and
`make demo-ci` (15) pass. T027 and T029 are ticked. T035 and T036 stay open for the maintainer.

**Not checked.** A real phone, Safari and Firefox. The shop's own address route (`/shop/address/submit` of `website_sale`) is
not guarded; that module is not a dependency of this addon.
