# Feature Specification: Attendance correction and overtime request types

**Feature Branch**: `016-attendance-correction-overtime`

**Created**: 2026-12-09

**Status**: Draft

**Input**: User description: "Two request types of the catalog that have an effect on native
attendance data. Attendance correction: an employee asks to fix a wrong check-in or check-out, or to
add a forgotten attendance; when the last approver agrees, the approved times are applied to the
native attendance, and the original values are kept in a log. Overtime: an employee asks for
approval of extra hours worked on a day; the effect of the approval is decided from what the native
overtime feature of Odoo 19 offers. Both are delivered by a bridge addon that installs
automatically when the request catalog and the geofenced attendance addon are both installed."

Addon: `hr_portal_eg_request_attendance` (auto-install bridge of `hr_portal_eg_request` and
`hr_portal_eg_attendance`). Builds on spec 012 (type configuration), 013 (submission form), 014
(approval engine, hooks called at final approval) and 015 (detail page); uses the attendance data of
spec 004.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Correct a wrong attendance (Priority: P1)

Mona forgot to tap "Check out" yesterday; the system recorded her check-out at 22:40 (or an
automatic check-out). She opens the catalog, category "Attendance", card "Attendance correction". The
form lists her last completed attendance records (date, recorded times, worked hours). She selects
yesterday's record, enters the real check-in and check-out times and a reason, and submits. Karim
(direct manager) approves, then Hala (HR). When Hala approves, the native attendance of Mona gets the
new times, and the original times are kept in a correction log.

**Why this priority**: it is the main reason for the request type and the only one that changes
native data.

**Independent Test**: create a closed attendance, submit a correction request through the portal
form, approve it as the configured approvers, and compare the attendance with the log.

**Acceptance Scenarios**:

1. **Given** Mona has completed attendance records of the last 31 days, **When** she opens the form
   of "Attendance correction", **Then** she sees a list with only her own completed records (newest
   first, each with date, recorded check-in and check-out in her timezone and worked hours), fields
   "Check-in" and "Check-out" (date and time), and the configured reason field.
2. **Given** a valid selection, new times and a reason, **When** she submits, **Then** a request is
   created in state "Submitted", it shows the selected attendance, the original times and the
   requested times, and the approval starts (spec 014).
3. **Given** the last approver approves, **When** the approval is final, **Then** the native
   attendance has the requested check-in and check-out, the correction log has one entry with the
   original and the new times, the approver and the date, and the request becomes "Approved".
4. **Given** the corrected attendance had geofence data from the portal punch (spec 004), **When**
   the correction is applied, **Then** that data (location, distance, device information) is not
   changed; only the two times change.
5. **Given** an approval that would produce an overlap or a future time (for example because another
   attendance was added after the request was submitted), **When** the last approver approves,
   **Then** nothing is applied, the approver sees a clear message and can return or refuse the
   request, and the request stays "In approval".
6. **Given** the request is refused or returned by an approver, **When** the decision is saved,
   **Then** the attendance is not changed and no log entry exists.
7. **Given** a returned correction request, **When** Mona edits the times and resubmits, **Then**
   the checks are run again on the new values.

---

### User Story 2 - Add a forgotten attendance (Priority: P2)

Youssef worked from the Alexandria branch on Sunday but never tapped "Check in" or "Check out". He
opens "Attendance correction", leaves the attendance selection empty ("My attendance is missing"),
enters the date and both times and a reason. When the request is approved, a new native attendance is
created for him, marked as a manual record, and the creation is logged.

**Why this priority**: a missing day is as common as a wrong time; the same workflow covers it.

**Independent Test**: submit a request without selecting an attendance, approve it, and check that a
new attendance exists with the requested times and a log entry of kind "Created".

**Acceptance Scenarios**:

1. **Given** the type allows missing attendances (default), **When** Youssef leaves the selection
   empty and enters a date, a check-in and a check-out on that date, **Then** the request is created.
2. **Given** the check-in is not on the entered date (in his timezone), **When** he submits, **Then**
   the message is "The check-in must be on <date>."
3. **Given** the final approval, **When** the attendance is created, **Then** it belongs to
   Youssef, has the requested times, check-in and check-out mode "Manual", no geofence data, and the
   log entry has kind "Created" and empty original times.
4. **Given** the type does not allow missing attendances, **When** he leaves the selection empty,
   **Then** the message is "Adding a missing attendance is not allowed for this request type."

---

### User Story 3 - Refuse invalid times (Priority: P1)

The form and the server must refuse times that cannot be right, both when the request is saved or
submitted and again when it is applied.

**Why this priority**: the corrected data feeds worked hours and overtime; wrong data is worse than
no data.

**Independent Test**: submit each invalid input of the scenarios and check the message and that
nothing is created.

**Acceptance Scenarios**:

1. **Given** a check-out earlier than or equal to the check-in, **When** Mona submits, **Then** the
   message is "The check-out must be after the check-in."
2. **Given** a time later than now (server time), **When** she submits, **Then** the message is
   "Times in the future are not allowed."
3. **Given** a span of more than 16 hours, **When** she submits, **Then** the message is "An
   attendance cannot be longer than 16 hours."
4. **Given** the new times overlap another attendance of hers (open or closed), **When** she
   submits, **Then** the message is "These times overlap another attendance record of yours."
5. **Given** a selected record older than the type maximum (default 31 days), **When** she submits,
   **Then** the message is "This attendance is older than 31 days and can no longer be corrected."
6. **Given** the new times equal the recorded ones, **When** she submits, **Then** the message is
   "The times are the same as the recorded ones."
7. **Given** an attendance that already has a pending correction request of hers, **When** she
   submits another one for it, **Then** the message is "You already have a correction request for
   this attendance."
8. **Given** an open attendance (no check-out), **When** its id is posted, **Then** the message is
   "Only completed attendance records can be corrected."
9. **Given** Youssef posts the id of an attendance of Mona (tampered form or script), **When** the
   server processes it, **Then** the message is "Choose one of your attendance records." (the same
   as for an id that does not exist), and nothing is created.
10. **Given** draft saving, **When** Mona saves a draft with a missing time, **Then** it is saved;
    formats, order, future, length and ownership are still checked, only "required" waits for
    submission.

---

### User Story 4 - Overtime request (Priority: P2)

Mona worked two extra hours on Thursday. She opens "Overtime request" (also reachable from the
"Overtime" tile of her dashboard), enters the date, the number of hours and the reason, and submits.
Karim approves. The approval records the decision and, if the native overtime of Odoo 19 has a line
waiting for approval for that employee and day, approves that native line too, so that the validated
extra hours of the employee are up to date.

**Why this priority**: gives employees one place to ask for overtime approval; value is lower than
corrections because Odoo already computes overtime from attendance.

**Independent Test**: submit an overtime request for a day that has a closed attendance, approve it,
and check the request result and the native overtime line status.

**Acceptance Scenarios**:

1. **Given** Mona has a completed attendance on the date, **When** she submits date, hours (0.25 to
   the type maximum, default 8) and a reason, **Then** the request is created and the approval starts.
2. **Given** a date without any completed attendance of hers, **When** she submits, **Then** the
   message is "You have no attendance record on this date."
3. **Given** hours above what she worked that day, **When** she submits, **Then** the message is "The
   requested hours exceed the hours you worked on that date."
4. **Given** a future date or a date older than the type maximum (default 31 days), **When** she
   submits, **Then** the messages are "Overtime requests cannot be made for a future date." and "This
   date is older than 31 days."
5. **Given** another overtime request of hers for the same date that is not refused, returned or
   cancelled, **When** she submits, **Then** the message is "You already have an overtime request for
   this date."
6. **Given** the company validates extra hours by manager and a native overtime line of Mona for the
   date is "To Approve", **When** the last approver approves, **Then** the native line becomes
   "Approved" and the request records "1 native overtime line approved (2.00 h)".
7. **Given** no native overtime line is waiting (extra hours automatically approved, or none
   computed), **When** the last approver approves, **Then** nothing changes in the native data and the
   request records that it was recorded only.
8. **Given** HR switched off "approve native overtime lines" on the type, **When** the request is
   approved, **Then** the native data is never touched.
9. **Given** the dashboard, **When** Mona opens `/my/ess`, **Then** an "Overtime" tile links to the
   form of the first overtime type she is eligible for; employees not eligible see no tile.

---

### User Story 5 - Configure the two types and keep data safe (Priority: P2)

HR officers configure the two types in the backend (steps, limits, fulfilment off). Every effect on
native data is logged, protected and visible to the right people only.

**Why this priority**: the effect on attendance is a sensitive operation.

**Independent Test**: security tests of the plan (RPC, ownership, protected fields, immutability).

**Acceptance Scenarios**:

1. **Given** HR opens a type with behaviour "Attendance correction", **When** it is displayed,
   **Then** a section shows "Maximum age (days)", "Allow missing attendances", and for overtime
   "Maximum age (days)", "Maximum hours per request" and "Approve native overtime lines".
2. **Given** an attendance type, **When** HR sets fulfilment other than "No fulfilment" or "Employee
   May Cancel" later than "Until final approval", **Then** saving is refused with the message that
   the effects are applied automatically.
3. **Given** an HR officer opens **Requests > Attendance Corrections**, **Then** they see the log of
   every correction with original and new times, kind, request, employee, approver and date; the log
   cannot be edited or deleted by anyone.
4. **Given** a portal employee or a portal customer, **When** they call the model methods that apply
   a correction through JSON-RPC (`/web/dataset/call_kw`), **Then** the call is refused.
5. **Given** an employee, **When** they try to write native attendances or the log through RPC,
   **Then** the call is refused (no access rights).
6. **Given** the bridge addon is uninstalled, **Then** the types fall back to "Generic" (no error),
   native attendances stay as they are, and the log table is dropped with the addon (README tells HR
   to export it first).

### Edge Cases

- Two requests for the same attendance submitted at the same time (two tabs): the employee row is
  locked while the duplicate check runs, so the second submission is refused with the "already a
  correction request" message.
- The attendance is deleted by HR, or changed natively between submission and approval: at approval
  the apply step re-reads it; if it is missing or open, the approver gets "The attendance can no
  longer be corrected: it no longer exists. Return or refuse this request." (or the matching reason).
- Another attendance is added between submission and approval and now overlaps: refused at apply
  time with the overlap reason; nothing is changed.
- The employee checks in again today while a correction is pending: only completed records and
  non-overlapping slots are accepted, so the open attendance never blocks a correction for past days;
  a correction whose new times would overlap the open attendance is refused.
- The corrected attendance crosses midnight (check-out the next day): allowed up to 16 hours; the
  "date" of the attendance follows the check-in in the employee timezone (native rule).
- Daylight saving time or timezone change: times are entered in the employee timezone and stored in
  UTC by the shared helper; the check "check-in on the entered date" uses the same timezone.
- Native overtime recalculation: changing an attendance recalculates native overtime lines of that
  day (native behaviour). Approvals given earlier to native lines can be lost (gap G-L3-034).
- The request type is archived while requests are pending: pending requests continue; new ones
  cannot be created (spec 012/013 rules).
- A manager approves a request of an employee whose attendance officer (native `attendance_manager_id`)
  is someone else: allowed; the workflow steps decide who approves, not the native officer (gap
  G-L3-036).
- Employee has no `hr.version` ruleset or the company has no overtime rules: overtime requests are
  recorded only; no error.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST add two request behaviours, "Attendance correction" and "Overtime
  request", selectable on a request type, without changing the fixed field set of spec 012.
- **FR-002**: The form of an attendance correction MUST list only completed attendance records of the
  current employee from the last N days (type setting, default 31, 1 to 365), newest first, with
  recorded times in the employee timezone and worked hours.
- **FR-003**: The server MUST accept an attendance id only if the attendance belongs to the current
  employee, is completed and is not older than N days; any other id gets the same message as a
  non-existing id.
- **FR-004**: The server MUST read the check-in and check-out as local date-times of the employee
  timezone and store UTC; the form fields use the browser's native date-time inputs (no script).
- **FR-005**: The server MUST refuse: check-out not after check-in, any time in the future, a span
  over 16 hours, overlap with any other attendance of the employee (open ones included), identical
  times, a check-in not on the entered date (missing-attendance mode), and a second active correction
  request for the same attendance or for overlapping times.
- **FR-006**: The server MUST run the validations of FR-005 on draft save (except "required"), at
  every submission, and again at the moment the correction is applied.
- **FR-007**: At final approval of an attendance correction, the system MUST update the native
  attendance (check-in, check-out) or create it (missing mode, modes "Manual") through one narrow
  method running with elevated rights, in the same transaction as the approval, after taking the
  employee row lock used by the portal check-in/out of spec 004.
- **FR-008**: The system MUST keep a log entry per applied correction (model "attendance
  correction") with request, employee, attendance, kind (updated or created), original times, new
  times, applying user and date. The log MUST be read-only for everyone, including administrators
  using the interface.
- **FR-009**: If applying fails, the approval MUST NOT complete; the approver gets a fixed message
  and the request stays as it was.
- **FR-010**: An overtime request MUST require a date (not in the future, not older than N days,
  default 31), hours between 0.25 and the type maximum (default 8, up to 16), a completed attendance
  of the employee on that date, hours not above the hours worked that day, and no other non-closed
  overtime request of the employee for the date.
- **FR-011**: At final approval of an overtime request the system MUST record the decision on the
  request and, when the type setting "approve native overtime lines" is on (default), approve the
  native overtime lines of the employee for that date that are waiting for approval; it MUST NOT
  change durations, rules or other lines (gap G-L3-031).
- **FR-012**: Both behaviours MUST be forced to "No fulfilment" and to a cancellation policy that
  ends at final approval ("Never after submission", "Until the first decision" or "Until final
  approval"), by a type constraint.
- **FR-013**: The employee detail page (spec 015) MUST show the behaviour values (attendance,
  original and requested times, or date and hours) as plain text.
- **FR-014**: The bridge MUST add no ACL, rule or field access for `group_hpe_employee` or
  `base.group_portal`; the employee never reads or writes native attendances through the portal
  except through the existing pages of spec 004.
- **FR-015**: The bridge MUST add an "Overtime" tile to the dashboard for employees eligible for an
  overtime type, and nothing otherwise.
- **FR-016**: Protected values of the two behaviours (attendance link, times, date, hours, result)
  MUST only change through the request business methods, never by a direct write from the web client.
- **FR-017**: Uninstalling the bridge MUST turn its types into "Generic" and never block or corrupt
  other addons (`set default` policy).
- **FR-018**: All messages MUST be fixed translated strings; no exception text is shown.

### Key Entities

- **Attendance correction request**: a catalog request of behaviour "attendance_correction" with the
  selected attendance (optional), the requested check-in and check-out, the original times seen at
  submission, and the local date.
- **Overtime request**: a catalog request of behaviour "overtime" with a date and a number of hours,
  and a result text set at approval.
- **Attendance correction log** (`hr.portal.attendance.correction`): immutable record of an applied
  correction: kind, original and new times, attendance, employee, request, applying user, date.
- **Type settings of the bridge**: maximum age (days) for corrections and for overtime, allow
  missing attendances, maximum overtime hours, approve native overtime lines.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An employee can submit an attendance correction in under 2 minutes on a phone.
- **SC-002**: 100 % of the invalid inputs listed in the acceptance scenarios are refused with the
  documented message and leave no record behind (automated tests).
- **SC-003**: 0 attendance records of another employee can be selected, read or changed through the
  form, a crafted request or RPC (automated tests).
- **SC-004**: 100 % of applied corrections have exactly one log entry whose original times equal the
  attendance values before the change (automated test and quickstart).
- **SC-005**: A correction never creates overlapping attendances: the native overlap validation
  never fires in the tests because the checks run first (automated test).
- **SC-006**: Uninstalling the bridge on a database with requests of both types completes without
  error (automated test of the selection policy).

## Assumptions

- Overtime in Odoo 19 is computed from attendance by rules; there is no native "overtime request"
  record. The only native approval is the status of the overtime line (`to_approve`, `approved`,
  `refused`), set automatically to "Approved" unless the company validates extra hours by manager.
  Details and sources are in `research.md` (decision D5). The default effect of approval is therefore:
  record on the request, and approve waiting native lines of that day (gap G-L3-031).
- The effect is applied at final approval (not at "Mark done") because these types have no
  fulfilment step; see `research.md` D1.
- Correction and overtime are requested after the fact: the date is today or in the past
  (G-L3-032; the maintainer wants a request before the work too, see "Wanted by the maintainer").
- Only completed attendance records can be corrected; a forgotten check-out of an open record is
  handled by the native automatic check-out and then a correction (G-L3-033).
- Default limits: 31 days back, 16 hours per attendance, 8 hours of overtime per request (G-L3-037).
- A missing attendance can be added by default (G-L3-038).
- The correction does not recompute or fake location data: the corrected attendance keeps the data of
  the original punch; a created attendance has none (G-L3-039).
- Dates and times typed by the employee are in the employee timezone (`_get_tz`), as required by
  brief §6.8.
- The form fragment of the bridge reads the posted values (on error) and the record values (on edit)
  from the `form_values` mapping provided by the form of spec 013 (G-L3-030).
- A wrongly applied correction is not undone by the system; HR edits the attendance natively and the
  log keeps the original values (G-L3-035).

## Wanted by the maintainer (2026-12-26)

Not worked out yet: do it before the plan of this spec is written, or updated.

- **Overtime request before the work.** The employee asks in advance, with the date, the expected hours and the reason: "I will stay until
  20:00 tomorrow" or "I will work on Friday". The request after the work (User Story 4) stays. This changes scenario 4 of User Story 4, FR-010
  and G-L3-032, which allow only today and past dates.
- An approved request can open the check-in on a day off, which rule C-25 of the maintainer's list of notes closes.
- To decide: how the approved hours and the hours really worked are compared, and what happens when the employee works more, less or not at all.

## Out of Scope

- Compensatory time off from overtime, overtime pay (payroll is
  later).
- Correcting open attendances (forgotten check-out) directly; geofence re-validation of corrected
  times.
- Undoing an applied correction automatically.
- Corrections for other employees entered by HR (spec 013 G-L3-019).
- Reports on corrections beyond the log list and its filters.

## Gaps

G-L3-030 to G-L3-039 in `docs/gaps/L3.md` (also relied on: G-L3-005, G-L3-019, G-L3-022, G-GEN-011,
G-GEN-016, G-L1-043).
