# Spec 005 Review Report

Reviewed on 2026-12-24: branch `005-time-off` at `f20da06`, 42 commits on `main` (`f83c518`).
The brief named `e51edb0`. That commit is on no branch (finding F-05). Nothing was fixed.

## Decision

**Merge after these fixes**: F-01 to F-05. No blocker and no security hole was found.

## Fixes (2026-12-24, task T037)

The maintainer asked for F-01 to F-05. The rest of this report describes `f20da06`, before the fixes.

| ID | Fixed by | Proof |
|---|---|---|
| F-01 | `_hpe_leave_has_balance` takes each part of a request from the allocations valid on its days, as Odoo does | `test_balance_is_the_one_of_odoo` compares the answer with a real create, in 12 setups with up to 8 requests each; `test_balance_over_two_allocations`, `test_accrual_leaves_later_requests_out` |
| F-02 | A type is offered when an allocation is valid today or later. The preview also returns the balance on the first day, and the form shows it | `test_allocation_of_a_later_period`, `test_used_up_now_but_allocated_later`, `test_balance_is_the_one_of_the_first_day`, `test_balance_of_the_dates_replaces_the_one_of_today` |
| F-03 | The first day is at most 366 days before or after today | `test_first_day_too_far_away_refused`, `test_too_far_away_refused` |
| F-04 | Without a reason the portal gives Odoo the text "The employee gave no reason.", so Odoo tells the approvers | `test_approver_is_told_with_and_without_a_reason` |
| F-05 | `f20da06` stays the base; the good parts of `e51edb0` are copied: plan, security model, limits in `README.rst` and `CHANGELOG.md`, Odoo reference | read side by side |

F-07 is fixed on its own branch: an uploaded file is stored under a name without hidden characters that ends with the
extension of its content (`TestValidation.test_upload_filename_ends_with_its_type`).

F-10 and F-13 are fixed with them, F-08 and F-09 in part. Still open, all minor: F-06, F-08 (`security-model.md` §4.3 and
G-L1-062), F-09 (`HPE_LEAVE_HOUR_STEPS`), F-11, F-12.

## Findings

| ID | Severity | Location | What is wrong | Evidence |
|---|---|---|---|---|
| F-01 | Major | `hr_portal_eg_leave/models/hr_employee.py:561` (`_hpe_leave_check_rules`) | A request over the change of year is refused although Odoo accepts it. The portal compares the whole duration with the balance on the first day. Odoo gives each day to the allocation that covers it. `research.md:213` states the wrong rule. | Own probe: 5 days allocated for 2026 and 21 for 2027, request 2026-12-28 to 2027-01-07 (9 days). Portal: "You do not have enough balance for this time off type." Odoo `create()`: 9 days created. |
| F-02 | Major | `hr_portal_eg_leave/models/hr_employee.py:51` (`_hpe_offered_leave_types`) | A type is offered only when its allocation is valid **today**. In December an employee who used up this year's days, or who has only next year's allocation, cannot ask for January. The balance on the form is also today's. FR-005 says "a valid allocation for that employee". G-L1-061 is closed as resolved without naming this. | Own probe: request in January refused with "This time off type is not available."; Odoo `create()` accepted 3 days. The native form tests the allocation at the dates of the request (`hr_leave_views.xml:365-372`). A form balance of "15 days" was shown for a type with 3 days next year. |
| F-03 | Major | `hr_portal_eg_leave/models/hr_employee.py:425` (`_hpe_leave_check_dates`), `:457` (`_hpe_leave_check_hours`) | The date itself has no limit, only the length (G-L1-124). With an accrual plan, which the README and FR-024 recommend for authorizations, one far date keeps a worker busy, and a stored one slows the list page on every load. `CHANGELOG.md:68` reads as if this were solved. | One authorization, monthly plan: 0.26 s for 2027, 14.8 s for 2076, 28.5 s for 2126, 45.2 s for 2226. With a stored request in 2066, the list went from 0.04 s to 4.61 s. No test uses an accrual plan. |
| F-04 | Major | `hr_portal_eg_leave/models/hr_employee.py:689` (`_hpe_leave_cancel`) | An approved request cancelled **without** a reason tells no approver. User story 3 (`spec.md:133`) and `contracts/methods.md:193` say approvers are notified. The reason is optional on the page, so this is the usual path. It is Odoo's own behaviour, but no gap records it. | Own probe: with a reason the manager was notified, without one nobody was. `_force_cancel` does all of it inside `if reason:` (`hr_leave.py:1358-1400`). `test_reason_none_ok` checks only that no note exists. |
| F-05 | Major | branch `005-time-off` | There are two different close-outs. `f20da06` is the branch. `e51edb0` is detached, in the worktree `005-time-off-build-6-779eaf`, and forks at `e6b90ec`. Code is the same; 8 files differ (`CHANGELOG.md`, `L1.md`, `odoo19-reference.md`, `security-model.md`, `README.rst`, `test_time_off_controller.py`, `plan.md`, `tasks.md`). | `git branch -a --contains e51edb0` is empty. The branch says `test-ci` and `demo-ci` were NOT RUN; the detached commit has that evidence and the corrected F-08 lines. The branch has the "Resolved" lines of three gaps, the note on row locks and the stronger retry test. Choose one and copy the good parts of the other. |
| F-06 | Minor | `hr_portal_eg_leave/tests/test_leave_check.py:303` (`test_order_of_checks`) | FR-008 fixes an order of eight checks. The test proves only "overlap before balance", while the coverage table names it as the proof of the order. | Mutation `order`: the balance check was moved after the mandatory day and the document before both. All 316 tests of the addon stayed green. |
| F-07 | Minor | `hr_portal_eg/tools/validation.py:139` (`validate_upload`, spec 001, first used here) | The content is checked, the name is not. Files called `evil.html`, `run.exe` and a name with a right-to-left mark were stored with those names when the content starts as a PDF. An HTML file with `%PDF` in its first bytes passes. A 300-character name loses its extension. HR downloads these files. The stored type stays `application/pdf`. | Own HTTP probe. SVG and empty files are refused correctly. |
| F-08 | Minor | `specs/005-time-off/plan.md:99`, `docs/security-model.md:314`, `:320`, `docs/gaps/L1.md:467` | Stale text: plan says `README.rst` is not created; the sudo example names `_hpe_leave_detail_values` instead of `_hpe_find_own_leave`; §4.3 lets the portal cancel a `refuse` request, the code and spec do not; G-L1-062 still says UNVERIFIED although it is resolved. | Read against the code. The first two are correct in `e51edb0`. |
| F-09 | Minor | `hr_portal_eg_leave/models/hr_leave.py:17`, `:19` | `HPE_LEAVE_HOUR_STEPS` and `HPE_LEAVE_ACTIVE_STATES` are used nowhere. `data-model.md` §2 lists them as if they drive the form and the overlap check. | `grep -rn` finds only the definitions. |
| F-10 | Minor | `hr_portal_eg_leave/models/hr_employee.py:425` | `0001-01-01`, `1000-01-01` and `9999-12-31` are accepted as dates of a request. G-L1-064 allows the past, but not on purpose this far. The fix of F-03 can cover it. | Own HTTP probe: three requests created (303). |
| F-11 | Minor | `hr_portal_eg_leave/models/native_guard.py` (`res.partner.leave_date_to`) | The guard on the partner is not proved by a test, and is redundant: the value comes through the guarded user field. Not a hole. | Mutation `gpartner` stayed green. |
| F-12 | Minor | `specs/005-time-off/tasks.md:643` | The query count (31 and 32) is true only when this addon is installed without the attendance addon. With all addons it is 35 and 36. The table does not say which. The count does not grow in either case. | `HPE_TIME_OFF_QUERY_COUNT` in both runs. |
| F-13 | Minor | `hr_portal_eg_leave/models/hr_employee.py:561` | A type that allows a negative balance, without an allocation on that date, is refused with the general text instead of the balance text. Nothing wrong is created. | Own probe. |

## Runs

| Command | Result |
|---|---|
| `make coverage` (all addons, so also `make test`) | 913 tests, 0 failed, clean log. `hr_portal_eg_leave`: every file 100 %, 545 statements |
| Security tests of `hr_portal_eg_leave` | 185 tests, 0 failed, clean log |
| Security tests of the other two addons | 246 tests, 0 failed, clean log (431 together) |
| `make lint` | passed |
| `make demo` | clean log, 1 min 28 s |
| `make test-ci` (Docker, on `f20da06`) | 913 tests, 0 failed, clean log |
| `make demo-ci` (Docker, on `f20da06`) | 17 tests, 0 failed, clean log, `TestTimeOffDemo` included |

## Ticks audited (R1)

- 36 tasks. 35 ticked, 35 with an evidence line and a date, 0 false ticks. T029 is `[MANUAL]` and open, which is correct.
- Re-run: every automated test, through the full suite, plus lint, coverage, demo and both Docker runs.
- 17 tasks are `[STRONG]`. By `implementation-guide.md` §7 the spec needs a final independent review after the fixes.
- Many evidence lines report an update run, not the exact `Test:` command. The results are the same.
- T033 says `test-ci` and `demo-ci` were not run. That was honest; this review ran them.
- Every task has a commit that names it. T022 and T023 share one, as planned.

## Requirement matrix (R2)

"Yes" means the test asserts the requirement, not only that the page loads.

| Requirement | Task | Test | Asserted? |
|---|---|---|---|
| FR-001 | T021 | `test_tile_shape`, `test_dashboard_page_links_to_time_off` | Yes |
| FR-002 | T006, T016 | `TestBalances.*`, `test_list_shows_balance_and_status` | Yes |
| FR-003 | T009, T016 | `test_rows_of_other_employee_excluded`, `test_order_start_date_desc`, `test_pagination`, `test_row_shape` | Yes |
| FR-004 | T008, T010 | `TestStatusMapping.*`, `test_detail_shows_fields` | Yes |
| FR-005 | T005 | `TestOfferedTypes.*` | Partly: only allocations valid today (F-02) |
| FR-006 | T012, T022, T023 | `TestLeaveCheckInput.*`, `test_balance_not_in_type_label`, `test_post_ignores_extra_parameters` | Yes |
| FR-007 | T017, T025, T035 | `test_preview_creates_nothing`, `TestPreviewScript.*` | Yes |
| FR-008 | T012, T013 | `TestLeaveCheckRules.*` | Each check yes, the order only in part (F-06); wrong at the change of year (F-01) |
| FR-009 | T014, T015 | `TestLeaveCreate.*`, `test_post_native_error_shows_fixed_text` | Yes |
| FR-010 | T013, T014 | `test_document_required_missing`, `test_optional_document_checked_for_every_type`, `test_attachment_linked_server_side` | Yes; see F-07 for names |
| FR-011 | T018, T024 | `test_can_withdraw_matrix`, `TestWithdraw.*` | Yes |
| FR-012 | T019, T024 | `test_can_cancel_matrix`, `TestCancel.*` | Yes |
| FR-013 | T034 | `TestNativeLeaveGuard.*` | Yes |
| FR-014 | T007, T026 | `TestFindOwnLeave.*`, `test_not_found_and_not_owned_are_indistinguishable` | Yes |
| FR-015 | T026 | `test_post_without_csrf_400_all_post_routes`, `test_get_routes_change_nothing` | Yes |
| FR-016 | T003, T005 | `TestLeaveTypeField.*`, `test_hidden_flag_removes_type` | Yes |
| FR-017 | T004 | `TestAnnualLeaveSetting.*`, `TestAuthorizationSetting.*` | Yes |
| FR-018 | T020 | `TestAnnualBalance.*` | Yes |
| FR-019 | T026, T034 | `TestTimeOffSecurity.*`, `TestNativeLeaveGuard.*` | Yes |
| FR-020 | T026, T036 | `test_error_text_is_fixed` | Yes for fixed texts; the catalog comes with spec 006 |
| FR-021 | T028 | `TestTimeOffDemo.*` | Yes |
| FR-022 | T031, T032 | `test_type_from_setting`, `test_posted_type_ignored`, `test_button_only_with_type` | Yes |
| FR-023 | T031, T032 | `test_length_limits`, `test_outside_schedule_refused`, `test_across_break_refused`, `test_bad_hours` | Yes |
| FR-024 | T031 | `test_no_allocation_no_limit`, `test_balance_with_allocation` | Partly: a plain allocation, never an accrual plan (F-03) |
| FR-025 | T012, T031 | `test_authorization_type_refused_in_time_off_form`, `test_hours_ignored` | Yes |
| SC-001 | T029 | none | Manual, for the maintainer |
| SC-002 | T026, T034 | the security classes | Yes |
| SC-003 | T006 | `test_equals_native_dashboard_value` | Partly: compared with one pending request, not with an approved one. The function is the one Odoo's dashboard uses |
| SC-004 | T017, T031 | `test_preview_equals_created_duration`, `test_preview_equals_created_hours` | Yes |
| SC-005 | T015, T023, T026 | `test_error_text_is_fixed` | Yes |
| SC-006 | T027, T029 | `TestQueryCount.*` | Growth yes. No test for the second; measured here: 0.13 to 0.17 s with 20 requests |
| SC-007 | T030 | `make coverage` | Yes, 100 % |

| Scenario | Test | Asserted? |
|---|---|---|
| US1.1, US1.2 | `test_status_labels`, `test_pending_request_reduces_balance`, `test_demo_allocations_and_requests` | Yes |
| US1.3 | `test_pagination`, `test_pager_second_page` | Yes |
| US1.4 | `test_list_empty_state` | Yes |
| US1.5 | `test_employee_a_cannot_open_b_leave`, `test_detail_foreign_404_same_as_unknown` | Yes |
| US2.1 | `test_post_new_success_redirects_to_detail`, `test_creates_confirm_leave_for_session_employee` | Yes |
| US2.2 | `test_full_days`, `test_range_with_weekend_counts_working_days_only`, `test_request_fields` | Yes |
| US2.3 | `test_overlap_with_pending`, `test_overlap_with_approved`, `test_post_overlap_shows_fixed_message_and_refills_form` | Yes |
| US2.4 | `test_balance_not_enough`, `test_post_balance_message` | Yes |
| US2.5 | `test_mandatory_day`, `test_post_mandatory_day_message` | Yes |
| US2.6 | `test_post_missing_document_message`, `test_post_upload_too_big_message` | Yes |
| US2.7 | `test_type_not_offered`, `test_post_hidden_type_message` | Yes |
| US2.8 | `test_end_before_start`, `test_post_end_before_start_message` | Yes |
| US2.9 | `test_half_day_leave_created`, `test_half_day_refused_on_day_type` | Yes |
| US3.1 | `test_withdraw_success_redirect`, `test_withdraw_confirm_future_deletes` | Yes |
| US3.2 | `test_cancel_success_redirect`, `test_cancel_with_reason_note` | Yes; the story's "approvers are notified" has no test (F-04) |
| US3.3 | `test_detail_no_buttons_for_past_or_refused`, `test_cancel_started_locked_notice` | Yes |
| US3.4, US3.5 | `test_cancel_pending_locked_notice`, `test_withdraw_approved_locked_notice` | Yes |
| US3.6 | `test_foreign_404_and_unchanged` | Yes |
| US4.1 | `test_hidden_flag_removes_type`, `test_post_hidden_type_message` | Yes |
| US4.2, US4.3 | `test_balance_of_configured_type`, `test_none_when_no_type_configured` | Yes |
| US4.4 | `test_other_company_type_refused` | Yes |
| US5.1 | `test_create_two_hours`, `test_post_success_redirects_to_detail` | Yes |
| US5.2 | `test_length_limits` | Yes |
| US5.3 | `test_second_schedule_not_considered` | Yes |
| US5.4 | `test_button_only_with_type`, `test_form_without_type_redirects` | Yes |
| US5.5 | `test_balance_with_allocation` | Partly: no monthly plan in the test |

## Security and concurrency

- **Ownership**: ids of another employee, another company, 0, negative, 2^31, 2^63 and 200 digits all give the same 404 on view, withdraw and cancel. A 5000-digit id gives 500 from Odoo's own route converter, without data.
- **Direct RPC**, as Mona, Youssef and the customer Sara: 12 time off and employee models with four generic methods each, and 26 other calls. No time off data of anybody else came back. Mona sees only her own calendar event.
- **Real simultaneous requests** against a running server: three rounds of 4 submits for the same day gave 1 request and 3 overlap messages each time. 4 withdrawals gave 1 success and 3 answers 404. PostgreSQL refused the later transactions and Odoo ran them again, as D9 says.
- **An approval at the same moment** is covered by the project's own tests with real transactions; they were re-run, not repeated by hand.
- **`native_guard.py`**: internal users keep the native values, also in the avatar card and the store.
- **`sudo()`**: 18 calls, all in `models/`, all in the plan's inventory, all with a comment. The controller has none. Templates get plain values only.
- **Hostile values** in type name, description and file name are escaped on list, form and detail.
- **Same as Odoo**: half days, a public holiday inside the range, a range with no working day, an authorization on a holiday.

## Mutations (R7)

Each guard was broken in a copy of the addons. Thirteen independent ones ran in two groups; there the name of the failed test shows which guard it proves. The two that survived ran against the whole addon suite.

| Mutation | Test failed? |
|---|---|
| own request found by company, not by employee | Yes, 6 |
| total of the list counts everybody | Yes |
| pending count without the employee | Yes |
| employee row locked after the check | Yes |
| retry after a serialization failure removed | Yes |
| no savepoint around create and file | Yes |
| native error text shown | Yes, 2 |
| withdraw also in second approval | Yes, 3 |
| withdraw of a started request | Yes |
| cancel of a refused request | Yes |
| cancel of a started request | Yes |
| length of the reason not checked | Yes |
| hidden types offered | Yes |
| authorization type accepted in the time off form | Yes |
| half day accepted on a day type | Yes |
| length limit of 1096 days removed | Yes |
| authorization length not checked | Yes |
| balance not checked | Yes, 5 |
| balance of today, not of the first day | Yes |
| negative cap ignored | Yes |
| overlap not checked | Yes |
| mandatory day not checked | Yes |
| no working time accepted | Yes |
| required document not checked | Yes |
| company upload limit ignored | Yes, 3 |
| CSRF off on withdraw | Yes, 3 |
| preview route public | Yes |
| file in place of text | Yes |
| file id given to the page | Yes |
| one more query per row | Yes, 3 |
| annual type of another company | Yes |
| mandatory days open to portal users | Yes, 4 |
| "on leave" of a colleague shown | Yes |
| type name not escaped on list and detail, balance card, select | Yes, 3 mutations |
| return date through the partner | **No** (F-11, redundant guard) |
| order of the checks changed | **No**, full addon suite (F-06) |

## Numbers and close-out files (R3, R4, R8)

- Searched: 20, 1096, 1000, 500, 1 and 3 hours, 24, 23.5, 10 MB, 50, 300, 21, five notice codes, 316, 913, 396, 431, 545. The copies agree.
- 316, 913, 545 and 100 % were measured again and are right. So is 431 for the security tests of all three addons. The 396 in the brief is `hr_portal_eg` plus `hr_portal_eg_leave`, without attendance.
- `CHANGELOG.md`, manifest, imports, gap index and the `Status` line are in place. What is stale is in F-08.
- Gaps G-L1-123, 125 and 126 match the code. G-L1-124 promises more than it does (F-03).
- `README.rst` is correct but does not mention F-01, F-02 or F-04.

## Design rules (R5)

Checked by reading and by `TestTimeOffDesign`: no hex colour, logical properties, `<bdi>`, hidden icons, one primary button, empty state with a button. For the maintainer in T029: 44 px targets, 360 px, Arabic, "Choose a time" cut off, one balance card filling half of the row.

## Not checked

- T029: quickstart, phone, Arabic. It is manual.
- A date in the year 9999 with an accrual plan: it would block a worker. The trend up to 2226 is measured.
- An employee whose schedule changes in the middle of a request.
- GitHub CI: there is no pull request. The same Docker image was run here.
