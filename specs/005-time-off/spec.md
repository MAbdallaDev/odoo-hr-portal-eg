# Feature Specification: Time off

**Feature Branch**: `005-time-off`

**Created**: 2026-12-09

**Status**: Draft

**Input**: User description: "Time off on the employee portal (addon `hr_portal_eg_leave`): a
`/my/ess/time-off` page with the employee's balances and requests, a request form with a
server-side duration preview, submission through a narrow method, withdraw and cancel only in the
states Odoo itself allows, list and detail pages with a clear status, approval stays native in the
backend Time Off app. Tests for overlap, insufficient balance, type not allowed, another employee's
request id and cancel after approval."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See my balances and my requests (Priority: P1)

Mona (portal employee of Nile Tech) opens "Time Off" from the Employee Self-Service dashboard. She
sees, for each time off type she may request that needs an allocation, how many days (or hours)
are still available, and below it the list of her own time off requests, newest first, with type,
dates, duration and a status in plain words (Pending, Approved, Refused, Cancelled). She opens one
request and sees its details.

**Why this priority**: An employee must first be able to see what she has and what she asked for;
this page is also the landing page of the other stories and the source of the dashboard balance
card (spec 006).

**Independent Test**: With an approved 21-day allocation and two requests for Mona created in the
backend, log in as Mona, open `/my/ess/time-off` and `/my/ess/time-off/<id>`; nothing else of
this spec is needed.

**Acceptance Scenarios**:

1. **Given** Mona has an approved allocation of 21 days of "Paid Time Off" and an approved request
   of 2 days, **When** she opens the Time Off page, **Then** she sees "Paid Time Off" with 19 days
   available and the approved request with status "Approved".
2. **Given** Mona has a request waiting for her manager, **When** she opens the page, **Then** the
   request shows status "Pending" and the native state name is visible on the detail page.
3. **Given** Mona has 25 requests, **When** she opens the page, **Then** she sees 20 requests and a
   pager to the second page.
4. **Given** Mona has no request, **When** she opens the page, **Then** she sees an empty state with
   a "Request time off" button.
5. **Given** Youssef has a request with id 42, **When** Mona opens `/my/ess/time-off/42`, **Then**
   she gets the standard "page not found" (HTTP 404), the same as for an id that does not exist.

---

### User Story 2 - Request time off (Priority: P1)

Mona presses "Request time off", chooses a type from the types she is allowed to use, picks the
start and end dates (or a half day, or hours when the type is counted that way), optionally writes
a description, attaches a supporting document when the type requires one, and sees the computed
duration before she sends. After sending she lands on the request's detail page with the message
"Your time off request was submitted." and the request is waiting for approval in the backend.

**Why this priority**: Submitting a request is the main value of the page and the reason the
employee needs no internal user.

**Independent Test**: Log in as Mona, submit a 2-day "Paid Time Off" request for next week; check
in the backend (as Karim, her time off approver) that a request in state "To Approve" exists for
Mona with the same dates and that Karim got the native approval activity.

**Acceptance Scenarios**:

1. **Given** Mona has 21 days available, **When** she requests 2 working days next week, **Then** a
   native time off request is created for her, in the first state of its approval flow, and she is
   redirected to its detail page with the success notice.
2. **Given** Mona fills the form, **When** she changes the dates, **Then** the form shows the
   duration computed by the server from her working schedule (for example "2 days" for Sunday and
   Monday, "1 day" when one of the two days is a non-working day); without JavaScript the
   duration appears on the detail page after submission.
3. **Given** Mona already has a pending or approved request overlapping the chosen dates, **When**
   she submits, **Then** nothing is created and she sees "You already have time off on some of
   these days."
4. **Given** Mona has 1 day left of "Paid Time Off", **When** she requests 3 days of that type,
   **Then** nothing is created and she sees "You do not have enough balance for this time off
   type."
5. **Given** the chosen dates include a mandatory day of her company, **When** she submits,
   **Then** nothing is created and she sees "These dates include a mandatory working day."
6. **Given** the type requires a supporting document, **When** she submits without a file or with
   a file that is too large or of a forbidden type, **Then** nothing is created and she sees the
   fixed upload message.
7. **Given** a type that HR has hidden from the portal, a type of another company, or a type that
   needs an allocation she does not have, **When** she posts its id in the form (manipulated
   request), **Then** nothing is created and she sees "This time off type is not available."
8. **Given** the end date is before the start date, **When** she submits, **Then** she sees "The end
   date must be on or after the start date."

---

### User Story 3 - Withdraw or cancel my request (Priority: P2)

Mona changes her plans. A request still waiting for its first approval and not yet started can be
withdrawn (it disappears, as in the native Time Off app for employees). An approved request (or
one waiting for the second approval) that has not started yet can be cancelled with an optional
reason; it stays in her list as "Cancelled" and the approvers are notified by Odoo. Requests that
started in the past, refused or cancelled requests offer no button, and a forged POST is refused.

**Why this priority**: Without it, every change of plan needs HR; but the employee can still work
with P1 alone by asking HR.

**Independent Test**: As Mona, withdraw a pending future request and cancel an approved future
request; check in the backend that the first no longer exists and the second is in state
"Cancelled" with the reason in its chatter.

**Acceptance Scenarios**:

1. **Given** a request of Mona in state "To Approve" starting tomorrow, **When** she presses
   "Withdraw" and confirms, **Then** the request is deleted and she sees "Your time off request was
   withdrawn."
2. **Given** an approved request of Mona starting next week, **When** she presses "Cancel request"
   with the reason "Trip moved", **Then** the request becomes "Cancelled", the reason is logged as
   an internal note on the request, and she sees "Your time off request was cancelled."
3. **Given** an approved request that started yesterday, **When** Mona opens it, **Then** no cancel
   button is shown, and a forged POST to the cancel route returns the message "This request can no
   longer be changed from the portal. Please contact HR." without any change.
4. **Given** a request of Mona in state "To Approve", **When** she posts to the cancel route,
   **Then** nothing changes and she sees the same fixed message (pending requests are withdrawn,
   not cancelled).
5. **Given** an approved request, **When** she posts to the withdraw route, **Then** nothing changes
   and she sees the same fixed message.
6. **Given** a request of Youssef, **When** Mona posts to its withdraw or cancel route, **Then** she
   gets HTTP 404 and nothing changes.

---

### User Story 4 - HR controls which types appear on the portal (Priority: P3)

A Time Off administrator (the native Time Off "Administrator" role, which opens the Time Off Types
menu; in the demo the Odoo administrator) can hide a time off type from the portal (for example
"Compensatory Days" that HR records itself) with one checkbox on the native time off type form, and an administrator
chooses which type is the company's "annual leave" type shown on the dashboard balance card.

**Why this priority**: Defaults (all natively requestable types, Paid Time Off as annual type in the
demo) work without configuration.

**Independent Test**: As an administrator, untick "Available on Employee Portal" on "Compensatory
Days" and set the annual leave type in Settings > Employee Portal; as Mona check that the type
disappears from the form and that the balance method returns the chosen type's balance.

**Acceptance Scenarios**:

1. **Given** "Compensatory Days" is unticked, **When** Mona opens the request form, **Then** the type
   is not listed and posting its id is refused.
2. **Given** the company's annual leave type is "Paid Time Off", **When** the dashboard asks for the
   annual balance of Mona, **Then** it gets her remaining days of that type.
3. **Given** no annual leave type is set, **When** the dashboard asks for it, **Then** it gets
   "no value" and the card is not shown (spec 006).
4. **Given** an administrator chooses a type that belongs to another company, **When** saving the
   settings, **Then** Odoo refuses with "The annual leave type must be shared or belong to this
   company."

### Edge Cases

- Employee without working schedule: the native computation uses the company schedule; the preview
  shows what Odoo computes. A duration of 0 (only non-working days) is refused with "The selected
  dates contain no working time."
- Requests for past dates are allowed only if Odoo allows them for an employee (native behaviour is
  kept; the employee's manager decides); the portal adds no extra rule (gap G-L1-064).
- Hour-based types: hours are chosen from a list of half-hour steps between 00:00 and 23:30; the
  end must be after the start.
- Half-day: only for types counted in half days; the period of each end is "Morning" or "Afternoon".
- Types with "Allows negative cap": the balance pre-check uses the native allowed excess.
- Double submission of the same form (double tap): the second submission meets the first request
  and is refused as an overlap; no duplicate is created.
- Archived employee or revoked portal access between two pages: every route redirects to `/my`
  with the "no access" notice.
- Ahmed (Nile Tech KSA) sees only types shared with all companies or belonging to Nile Tech KSA,
  and only his own requests.
- Uploaded file name contains path parts or non-Latin characters: only the base name is kept; the
  content type is detected from the bytes.
- The native message that the employee "does not have a valid allocation" contains employee
  names; the portal never shows native messages, only its fixed ones.
- Notification emails sent by Odoo to the employee contain links to the backend record that a
  portal user cannot open (gap G-L1-068).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST add a service tile "Time Off" (key `time_off`, sequence 50, icon
  `fa-calendar`, URL `/my/ess/time-off`) for every portal employee when `hr_portal_eg_leave` is
  installed.
- **FR-002**: The Time Off page MUST show, for each offered type that requires an allocation, the
  available amount (`virtual_remaining_leaves`) and its unit (days or hours), computed by Odoo for
  the acting employee only.
- **FR-003**: The page MUST list only the acting employee's own requests, 20 per page, ordered by
  start date descending, each with type name, start and end dates, duration as Odoo displays it,
  and the portal status.
- **FR-004**: The portal status MUST map native states as: `confirm` and `validate1` → Pending,
  `validate` → Approved, `refuse` → Refused, `cancel` → Cancelled; the detail page MUST also show
  the native state label.
- **FR-005**: The types offered in the form MUST be the intersection of: types Odoo lets the
  employee select (no allocation required, or a valid allocation for that employee), types with
  "Available on Employee Portal" ticked, and types visible to the employee's company under the
  native multi-company rule (company is the employee's company, or no company and a country that is
  empty or the employee company's country).
- **FR-006**: The request form MUST accept only: type, start date, end date, the morning/afternoon
  period of the first and last day (used only when the chosen type is counted in half days), the
  start and end hour (used only when the chosen type is counted in hours), description (maximum
  1000 characters) and one file. There is no half-day or hour checkbox: the type decides which inputs
  apply (research D2). Any other submitted parameter MUST be ignored.
- **FR-007**: The system MUST show a duration preview computed on the server from the same values
  and the employee's working schedule, without creating any record.
- **FR-008**: On submission the system MUST check, in this order, and stop at the first failure
  with its fixed message: type offered; dates valid and ordered; periods and hours are read only if the
  type's unit allows them; duration greater than zero; no overlap with the employee's pending or
  approved requests; enough balance for allocation types; no mandatory day; supporting document
  present and valid when the type requires one.
- **FR-009**: The system MUST create the request as a native time off record for the acting
  employee only, keeping Odoo's own computations, constraints, approval activities and
  notifications; any native validation error MUST be shown as the fixed message "Your time off
  request could not be submitted. Please check the dates and try again."
- **FR-010**: The supporting document MUST be validated (maximum 10 MB, PDF, JPEG, PNG or WEBP
  detected from the content) and stored as an attachment of the new request, linked by the server.
- **FR-011**: The employee MUST be able to withdraw (delete) her own request only when it is in
  state `confirm` and its start date is today or later in her timezone.
- **FR-012**: The employee MUST be able to cancel her own request only when it is in state
  `validate1` or `validate` and its start date is today or later in her timezone; the optional
  reason (maximum 500 characters) MUST be logged by Odoo's cancellation as an internal note.
- **FR-013**: Approval, refusal and second approval MUST stay in the native Time Off app; the
  portal MUST offer no approval action.
- **FR-014**: Every request id in a URL MUST be looked up together with the acting employee;
  not found and not owned MUST both answer HTTP 404.
- **FR-015**: Every state change (submit, withdraw, cancel, preview) MUST be a POST with a valid
  CSRF token; GET routes MUST change nothing.
- **FR-016**: A Time Off administrator MUST be able to hide a type from the portal with a field "Available on
  Employee Portal" (default ticked) on the native time off type form (the field follows the native
  access of the type: HR officers can read it but not change it, gap G-L1-102).
- **FR-017**: An administrator MUST be able to set one annual leave type per company in the
  "Employee Portal" settings; the type MUST be shared or belong to that company.
- **FR-018**: The addon MUST provide the annual leave remaining days and the number of pending
  requests of the acting employee as model methods for the dashboard (spec 006).
- **FR-019**: A portal user without the employee group, an anonymous visitor, an archived
  employee and an employee without portal access MUST get no time off data (redirect to `/my` or
  to the login page) and MUST NOT be able to read or write `hr.leave`, `hr.leave.type` or
  `hr.leave.allocation` through JSON-RPC.
- **FR-020**: All user-facing texts of this addon MUST be translatable; messages MUST be the fixed
  texts of `contracts/routes.md`.
- **FR-021**: Demo data MUST give Mona, Youssef and Ahmed an approved 21-day "Paid Time Off"
  allocation for the current year, give Mona one approved and one pending request, give Hala the
  Time Off officer role and the second approval of "Paid Time Off", and set "Paid Time Off" as annual leave type of both demo companies.

### Key Entities

- **Time off request** (native `hr.leave`): one employee, one type, request dates, period or
  hours, duration, state, description, attachments, chatter. Created by the portal, approved in the
  backend.
- **Time off type** (native `hr.leave.type`): name, unit (day, half day, hour), requires
  allocation, validation type, supporting document flag, company and country; new flag "Available
  on Employee Portal".
- **Allocation** (native `hr.leave.allocation`): days or hours granted to an employee for a type;
  read only through Odoo's balance computation.
- **Company setting**: annual leave type per company (`res.company`), shown in the "Employee
  Portal" settings block.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A portal employee submits a valid 2-day request in under 1 minute on a 360 px wide
  phone screen, without help.
- **SC-002**: 100 % of the security tests of this spec pass: no access to another employee's
  request (404 on detail, withdraw, cancel), no data for a customer portal user, redirect for an
  anonymous visitor, and access errors for JSON-RPC on the three time off models.
- **SC-003**: The balance shown on the portal equals the "available" amount of the native Time Off
  dashboard for the same employee and type in 100 % of the tested cases (allocation only, allocation
  with approved and pending requests).
- **SC-004**: The duration preview equals the duration stored on the created request in 100 % of
  the tested cases (full days, half day, hours, non-working days inside the range).
- **SC-005**: No portal response ever contains a native error text or exception text (tested by
  forcing a native validation error).
- **SC-006**: The time off page with 20 requests renders in under 1 second on the development
  machine, and its number of SQL queries does not grow with the number of requests on the page.
- **SC-007**: Test coverage of `hr_portal_eg_leave` is at least 90 %.

## Assumptions

- The acting employee is resolved by `_hpe_get_portal_employee()` (spec 002); the portal shell,
  layout, notices, validation helpers and the "Employee Portal" settings app come from spec 002.
- "Withdraw" of a pending request deletes it, as the native rule allows an employee to delete own
  `confirm`/`validate1` requests that are not in the past (`hr_leave.py:1020-1034`); the portal
  limits withdraw to `confirm` and uses cancel for `validate1` (gap G-L1-063).
- The "today" used for the past check is the date in the employee's timezone, compared with the
  request's start date (`request_date_from`); Odoo compares the UTC date of `date_from` with the
  server date. The two can differ by one day around midnight (gap G-L1-065).
- Refused requests offer no action in the portal (native allows cancelling them, which has no
  practical value for the employee).
- A description entered by the employee is stored in the native description field and shown back
  only to her and to the backend users Odoo allows.
- Supporting documents are uploaded only at submission (one file); adding a document later and
  downloading it from the portal are out of scope (gap G-L1-066).
- Allocation requests by the employee are out of scope (gap G-L1-067).

## Out of Scope

- Approving, refusing or validating requests in the portal (managers use the backend).
- Allocation requests, accrual plan display, public holiday calendars, team calendar.
- Editing a submitted request (withdraw and submit again).
- Conversation with HR on a request (spec 008) and the unified My Requests list (spec 007).
- Dashboard cards rendering (spec 006 uses the methods of FR-018).

## Gaps

G-L1-060 (support document not enforced natively), G-L1-061 (types offered when native
selectability depends on context), G-L1-062 (balance pre-check vs native), G-L1-063 (withdraw
deletes instead of cancel), G-L1-064 (requests in the past), G-L1-065 (timezone of the past check),
G-L1-066 (documents after submission and download), G-L1-067 (allocation requests), G-L1-068
(notification links to backend), G-L1-069 (internal users with both native and portal time off).
See [docs/gaps/L1.md](../../docs/gaps/L1.md). Gaps found while completing the documents: G-L1-101 to
G-L1-110 in [docs/gaps/L1-part2.md](../../docs/gaps/L1-part2.md).
