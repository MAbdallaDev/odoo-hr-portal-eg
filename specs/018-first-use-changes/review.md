# Spec 018 Review Report: rounds two to five (T044)

Reviewed on 2026-12-27: branch `018-level-1-changes`, `git diff dcc1204..ca51122` (tasks T032 to T043, T045 to T068), apart
from the work that wrote the code. The first round was reviewed in T031. Nothing was fixed here.

## Decision

**Merge after these fixes**: F-01 and F-02. No blocker and no security hole was found.

F-03 to F-06 are decisions or small fixes; each can be a gap instead.

## Findings

| ID | Severity | Location | What happens | How it was proved | Smallest fix |
|---|---|---|---|---|---|
| F-01 | Major | `hr_portal_eg_attendance/models/hr_employee_shifts.py:117`, `:122` (`_hpe_is_current`) | **An employee cannot check out of a shift that is still running, and the day counts 0 hours.** After midnight an attendance is "left open" when it is older than 16 hours or when the next window has opened, also while its own shift goes on. This hits shifts of about 16 hours or more, 24-hour duty, and every fixed schedule whose days touch. The schedule "Demo: every day, any time" is one of these, and the quickstart (part 7) tells the maintainer to use it at night. The mark for HR is there, so the loss is visible, but the page tells a person at work "You did not check out". | Frozen clock, `_hpe_attendance_check`. (a) Shift 17:00 to 09:00, check-in 16:45: at 08:50 the page says "already checked in and out today", at 09:00 the check-out is refused (`missed_check_out`). (b) 08:00 to 08:00, check-in 08:00: refused. (c) Demo schedule, check-in 23:50: at 00:01 the check-out is refused, and the check-in offered instead ends the first record with 0 hours. | An attendance stays current while the shift it belongs to has not ended; the two limits count only after that end. Schedules around the clock have no end between two days: for them use the rule of a flexible schedule (16 hours only). Tests for (a), (b), (c). |
| F-02 | Major | `hr_portal_eg_attendance/models/hr_employee_shifts.py:114` (`_hpe_is_current`) | **A forgotten check-out can become 24 hours of work without a mark.** On the working day the attendance is always current. A shift that starts at 00:00 opens at 23:00 of the evening before, still on the working day of the last shift. The employee who forgot to check out sees only "Check out" at 23:05, and pressing it stores the whole day as work. Until midnight the new check-in is refused. The same happens for every start earlier than the minutes before work (with 720 minutes: a start before 12:00). | Schedule 00:00 to 08:00 every day. Check-in Saturday 23:10, no check-out. Sunday 23:05: check-in refused (`already_checked_in`), check-out accepted: `worked_hours` 23.92, modes `hpe_portal`, not in the filter "Missing check-out". Only Odoo's own red colour for more than 16 hours hints at it. At 00:05 the same case is right: 0 hours and a mark. | Test the opening of the next shift before the line `day >= today`, so that it also ends the attendance of today. Together with F-01: only when the own shift has ended. |
| F-03 | Minor | `hr_portal_eg_attendance/tools/shifts.py` (`work_days`) | A record that HR types outside every window uses up the shift of that date. A night worker with two hours of training on Monday at noon cannot check in on Monday at 21:50. This follows the words of FR-037 ("without a shift it is the date of the check-in"), but the person is locked out of a shift nobody worked. A punch on Odoo's kiosk counts in the same way (read, not run). | Night schedule. HR record Monday 12:00 to 14:00; portal check-in Monday 21:50: `already_today`. Also: HR record 05:00 to 06:00, day shift at 08:00: refused. | A decision of the maintainer: a record that no window holds does not use the shift, or a gap that names it. |
| F-04 | Minor | `hr_portal_eg_attendance/models/hr_employee_shifts.py:196` (`_hpe_absences`) | Odoo stores time off in the timezone of the **employee** (`hr_leave.py:1663`, `_to_utc`); the window uses the timezone of the **schedule**. When they differ, a full day of approved time off does not cover the day: the portal offers a check-in and does not say "time off" (FR-041). Odoo fills the field from the user who creates the employee, so it can differ without anybody noticing. The demo data is right. | Schedule Cairo 08:00 to 16:00, one approved day. Employee in Cairo: refused with the right text. Riyadh: "Check-in opens at 02:00 PM", and open at 14:30. UTC or London: open from 07:00 to 10:00. | A gap and one line in the README ("the timezone of the employee and of the schedule must be the same"), or a warning on the employee form. |
| F-05 | Minor | `hr_portal_eg_attendance/models/hr_employee_shifts.py:262` (`_hpe_fixed_windows`) | A day off and a shift over midnight. Odoo takes away only the hours of the date. (a) Off on Sunday: the rest of the Sunday night shift stays open, with "Check-in opens at 10:59 PM" instead of "time off". (b) Off on Monday: whoever comes at 00:30 for the shift of Sunday is refused. (a) is written in D23 for holidays only; (b) is not written. The time 10:59 PM comes from an end at 23:59:59.999999. | Real `hr.leave`, approved, night schedule Sunday to Thursday, employee and schedule in Cairo; page values at 21:30, 23:30 and 00:30. | Name both in D23 and in a gap; round the opening to the minute. |
| F-06 | Minor | `hr_portal_eg_leave/models/hr_employee.py:151`, `:167` (`_hpe_authorization_left`) | With an accrual plan other than the monthly one of the README the number promises more than the check allows, and the words are wrong: every accrual plan is called "this month". | Weekly plan of 2 hours: the form shows "Left this month: 6:51 hours", 3 hours on the next day are refused with "You do not have enough balance". Yearly plan of 96 hours: "Left this month: 96 hours." | One line in the README: only a monthly plan is supported. |
| F-07 | Minor | same method, and Odoo's accrual | HR refuses an approved authorization of a past month: its hours come back on top of the full quota of the new month, above the cap of 8. This is Odoo's way, but G-L1-146 names only two other limits. | 6 hours approved in January, quota refilled on 1 February (8), then one request of 3 hours refused: "Left this month: 11 hours." | One more line in G-L1-146. |
| F-08 | Minor | `hr_portal_eg_attendance/models/hr_employee.py:326` | HR adds a closed record that starts after an open one of the same day. The page says "checked in", but the check-out answers "Something went wrong": Odoo's own state follows the later record and tries a new check-in. By reading: the next check-in ends the attendance with 0 hours and a mark, so nothing is lost silently. | Check-in 08:00, HR record 09:00 to 10:00, check-out 16:00: code `error`. | Write the check-out on the open attendance found by `_hpe_attendance_status`, or a gap. |
| F-09 | Minor | `hr_portal_eg_leave/demo/hr_portal_eg_leave_demo.xml` | Updating a database that has the demo data of `main` gives half of the new demo: the records are created, the `<function>` calls do not run. The 12 new allocations wait for approval, the old types stay on the portal beside the new ones, and "Authorization" has no quota. Real data is not touched. | `main` (`9a51caf`) installed with demo data, then updated to `ca51122`: log clean; Mona is offered 14 types; authorizations without allocation. | One line in `CHANGELOG.md`: use `make demo` for a new demo database. |
| F-10 | Minor | `hr_portal_eg/tests/test_contract_sheet.py:289`, `hr_portal_eg_leave/tests/test_authorization_quota.py`, `hr_portal_eg/tests/test_header.py`, `hr_portal_eg_attendance/tests/test_left_open.py` | Five rules have no test that notices when they are broken: no SVG logo in the PDF; only allocations valid on the day count for "left"; only the three codes of an authorization add the number to a notice; the entry "Connection & Security" is hidden from internal users in Odoo's menu; attendances are read in order of time, not of id. The code is right in all five. | Mutations `c_svg`, `l_valid`, `l_notice`, `c_menu_groups`, `a_order`: every test of the addon stays green. | One more case in an existing test for each. |
| F-11 | Minor | `hr_portal_eg_attendance/tests/test_left_open.py` | FR-045 has tests for the borders, but none with a shift longer than 15 hours or with days that touch; `test_round_the_clock_schedule` looks only at the windows and never checks out. This is why F-01 and F-02 stayed unseen. | Read, and F-01, F-02. | Comes with the fixes. |

## How the findings were closed (T069 to T071, 2026-12-27)

The fixes were made after this review, not during it.

| ID | Closed by |
|---|---|
| F-01, F-02 | Code. An attendance is current until its own shift has ended; the opening of the next shift counts only after that end, and then also on the same working day (FR-045, D24). 4 hours of overtime after a long shift are ours. The rest that hours cannot tell apart is G-L1-150 |
| F-03 | Code, decision of 2026-12-27: a record outside the hours of a shift does not use it up. One that reaches into them does, for example a check-in that HR moved to 06:50 (FR-037, D22) |
| F-04 | G-L1-147 and the README of the attendance addon |
| F-05 | The opening is a full minute (code); both cases in D23, G-L1-148 and the README |
| F-06 | README of the leave addon and G-L1-146: only a monthly plan |
| F-07 | G-L1-146 |
| F-08 | G-L1-149. The proposed fix does not work: Odoo allows no attendances that overlap, so it refuses the check-out on the open record too |
| F-09 | `CHANGELOG.md` |
| F-10 | One more case each in `test_contract_sheet.py`, `test_header.py`, `test_authorization_quota.py` (two) and `test_check_window.py`; all five mutations are red now |
| F-11 | Eight tests in `TestLeftOpen`: 16, 20 and 24 hours, around the clock, start at 00:00, an early opening, a break under an hour |

## Mutations

Each one in a throw-away copy of the addons, with the test classes of its area. What stayed green ran again with every test of the addon.

| Broken | Result |
|---|---|
| Both writes of a forgotten check-out outside the savepoint | red: `test_failure_undoes_both` |
| No row lock | red: `test_lock_statement_executed` |
| Odoo's absence records count as a check-in | red: `test_absence_record_of_odoo_does_not_count` |
| Absences of every employee; holidays of every company | red: `test_time_off_of_a_colleague_ignored`, `test_holiday_of_another_schedule_or_company_ignored` |
| Setting taken from the company of the session | red: `test_settings_of_another_company_have_no_effect` |
| Company setting without its group | red: `test_settings_not_readable_or_writable_by_rpc` |
| Schedule of the record, not of today's version | red: `test_version_of_today` |
| Shifts of exactly 24 hours joined; second schedule after an afternoon off | red: `test_group_shifts`, `test_afternoon_off_with_second_schedule` |
| Forgotten day on the page; list of forgotten days; language of the note | red: `test_missed_day_has_no_hours`, `test_message_shows_three_days`, `test_note_for_hr` |
| Owner check of the contract PDF | red: `test_model_refuses_other_employees` |
| Text of the error in the log; no `no-store` | red: `test_nothing_in_logs`, `test_headers_and_file_name` |
| Name in the header from another company; "Edit information" for everyone | red: `test_name_of_the_session_company_only`, `test_no_edit_link_for_portal_users` |
| Hours left: day instead of the end of the month; past month; no check; negative balance (two) | red: `TestAuthorizationQuota.*` |
| Conflicts of a colleague named | red: `test_colleague_never_named` |
| SVG logo; allocations of other days; number in every notice; menu entry for internal users; order by id | **green with every test of the addon** (F-10) |

## Runs

| Command | Result |
|---|---|
| All tests, one fresh database for each addon, the three addons installed | 567 + 355 + 392 = 1314 tests, 0 failed, logs clean |
| Installation with demo data; installation of `website` over it; update from `main` | clean logs |

## Checked and found right

**Attendance**
- Six real requests at once on a server of its own, after a forgotten check-out: one check-in, five times `already_checked_in`; the old
  record ended once. Six check-outs: one accepted. The same with several check-ins a day. Never two open attendances.
- Daylight saving in Cairo, 2027-04-30 and 2027-10-28: windows of night shifts and of shifts that start or end at midnight are right, and
  a night shift over each change can check in and out.
- Shifts 22:00 to 06:00, 16:00 to 24:00 and 20:00 to 08:00 with a late check-out; the flexible schedule; a new day after a forgotten one.
- A refused check-in writes nothing, and both writes are in one savepoint (mutation).

**Access**
- By RPC, as an employee and as a user without access: the two company settings cannot be read, searched, sorted or grouped, also not
  through `res.users` and `res.partner`. The new private methods, allocations, accrual plans and the PDF engine are refused.
- Every new `sudo()` was read against the inventory in `plan.md`: each starts from `self`, the employee of the session.
- `/my/ess/time-off/<id>` with an unknown, zero or very large id: 404 for page, withdraw and cancel.

**Contract PDF**
- Parameters in the address change nothing; without access: back to `/my`; a visitor: login. `/report/pdf`, `/report/html`, `/report/text` and
  `/report/download` with the name of the template give an error and no content. Names are escaped, `no-store` is set, the log holds only the kind of an error.

**Authorizations**
- Six requests of 3 hours at once with a quota of 8: two created, four refused with "2 hours" left.
- Pending requests, later requests of the month, December, the next year, an allocation that ends in the month, one beside the quota, and
  one without a plan: the number shown is the number that refuses.
- The number in the notice is counted when the page is drawn; the address only chooses the sentence.

**Templates**
- With `website` installed: employee, customer, user without access, HR and administrator open `/`, `/my` and the pages of the portal without an error.
  Customers find addresses and security in the menu, internal users keep "Edit information", the cards and the way to the backend.
- A name of an employee and of a company with HTML in it is escaped on every page that was opened.

**Data and update**
- Queries do not grow: attendance status 11, card 13, page 15 with 3 records and 16 with 60. "Hours left" 9, form 18,
  balances 31 and preview 27 at most, with 2 and with 40 requests.
- Update of a database of `main`: clean log, 60 minutes and "once a day" for every existing company, `noupdate` data unchanged.

## Not checked

- The look: 360 px, colours, Arabic texts, the dialog in a real browser with a keyboard, a phone (T030, MANUAL).
- A real update of a large database with old attendances; only the demo data of `main` was updated.
- Odoo's kiosk and the check-in button of the backend beside the portal: read only.
- The documents were read where a claim mattered, not line by line; the Arabic catalogs were not read.
- `make lint`, Docker (`test-ci`, `demo-ci`), `make demo-test` and `make reinstall-check` were not run again.
- `hpe_location_retention_days` (spec 004) could be read by portal users by RPC. It is one number and older than this diff. Fixed on 2026-12-31 (T039 of spec 019).
