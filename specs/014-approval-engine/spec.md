# Feature Specification: Multi-level approval engine

**Feature Branch**: `014-approval-engine`

**Created**: 2026-12-09

**Status**: Draft

**Input**: User description: "When an employee submits a catalog request, the system finds the
approvers of each approval step of the request type (direct manager, department manager, HR
officers, a named user or a group), asks them one after the other, and records every decision.
Approvers work in the Odoo backend: they see a 'To approve' menu and a to-do activity, and can
approve, refuse or return the request. Refusing or returning needs a comment. When the last step
is approved the request is approved (or goes to fulfilment). The state machine of brief section 9
is implemented completely. Two people deciding at the same time must never produce two decisions."

Addon: `hr_portal_eg_request`. Builds on spec 012 (steps are configured there) and spec 013 (the
request record and the submission that calls the engine). Spec 015 adds fulfilment, cancellation,
the portal timeline and the email notifications to the employee.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The right approvers are found at submission (Priority: P1)

When Mona submits a Business trip request (steps: direct manager, then HR officers), the system
works out who must decide each step: Karim for step 1 (Mona's manager), Hala for step 2. Karim gets
a to-do in Odoo; Hala does not yet. If Mona's manager is missing, archived, has no user, or is Mona
herself, fixed fallback rules apply so that no request is ever stuck without an approver.

**Why this priority**: without approvers nothing can be approved; wrong approvers are a security
problem (a requester must never approve their own request).

**Independent Test**: create requests for employees with a normal manager, no manager, an archived
manager, a manager without a user, and a manager equal to the employee; read the resulting approval
lines.

**Acceptance Scenarios**:

1. **Given** Business trip (direct manager, HR officers), **When** Mona submits, **Then** two
   approval lines exist: step 1 "pending" for Karim and step 2 "waiting" for the HR officers, the
   request is "Submitted", and Karim has one to-do "Approve request HPR/..." with a due date two
   days ahead (the type's "Days to Decide").
2. **Given** an employee without a manager, **When** the employee submits, **Then** the "Direct
   manager" line is decided by the HR officers instead, with the internal note "Fallback to HR
   officers: the employee has no manager."
3. **Given** a manager whose employee record is archived, or who has no user, or whose user is
   archived or not internal, or has no access to the request's company, **When** a request is
   submitted, **Then** the same fallback applies with the matching reason.
4. **Given** the department manager step and an employee whose department has no manager, **Then**
   the HR fallback applies with the reason "the department has no manager."
5. **Given** a "Specific group" step whose group has no eligible member, **Then** the HR fallback
   applies with the reason "the approver group has no eligible user."
6. **Given** a step whose only approver is the requester (for example Karim, the Sales department
   manager, submits a request with a "Department manager" step) and
   "Skip if approver is the requester" is on, **Then** that line is "skipped" with the note
   "Skipped: the approver is the requester."
7. **Given** the same situation but the option is off, **Then** the HR officers decide that step
   (Hala), never the requester.
8. **Given** the requester is an HR officer and the fallback is needed, **Then** the requester is
   removed from the officers; if no other officer remains, the submission is refused with "This
   request cannot be submitted because no approver is available. Please contact HR." and nothing is
   created or changed.
9. **Given** every step is skipped, **Then** the request is approved at once with the note "Approved
   automatically: every step was skipped." (G-L3-051).
10. **Given** a group step where the requester is a member, **Then** the requester is removed from
    the approvers of that step; the other members decide.

---

### User Story 2 - Approvers decide in order (Priority: P1)

Karim opens "Requests > To Approve", opens Mona's request, reads it, and clicks "Approve". The
request becomes "In approval" and Hala gets the next to-do. Hala approves; the request becomes
"Approved" (or "In fulfilment" when the type has a fulfilment team). Each decision is recorded with
who, when and an optional comment, and is logged in the chatter as an internal note.

**Why this priority**: this is the core of the engine.

**Independent Test**: submit a two-step request and approve as each approver; check states,
approval lines, activities and chatter after every step.

**Acceptance Scenarios**:

1. **Given** a submitted two-step request, **When** Karim approves, **Then** line 1 is "Approved"
   (Karim, now), line 2 is "Pending", the request is "In approval", Karim's to-do is done, Hala has a
   to-do.
2. **Given** line 2 pending, **When** Hala approves, **Then** the request is "Approved" (type
   without fulfilment) with `closed_date` set, and no activity remains.
3. **Given** a type with fulfilment, **When** the last step is approved, **Then** the request moves
   to "In fulfilment" (spec 015 starts the team work).
4. **Given** a single-step type, **When** the approver approves, **Then** the request goes straight
   from "Submitted" to "Approved".
5. **Given** Hala is not yet the pending approver, **When** Hala tries to approve step 2 while step
   1 is pending, **Then** she is refused ("You are not allowed to perform this action on this
   request.").
6. **Given** a group step (finance group, two members), **When** the first member approves, **Then**
   the step is approved by that member and the other member's to-do disappears.
7. **Given** Karim, who is also an HR officer, **When** a request has step 1 (Karim as manager) and
   step 2 (HR officers), **Then** Karim must approve both steps one after the other; one click never
   decides two steps.

---

### User Story 3 - Refuse or return with a comment (Priority: P1)

Karim opens a request and clicks "Refuse" or "Return to employee". A small window asks for a
comment (mandatory). Refusing ends the request. Returning sends it back to Mona so she can edit and
resubmit (spec 013); the approval then restarts from step 1 in a new round, keeping the old
decisions as history.

**Why this priority**: refusing without a reason, or losing history on a resubmission, makes the
approval process unusable.

**Independent Test**: refuse and return with and without a comment; resubmit a returned request and
check rounds.

**Acceptance Scenarios**:

1. **Given** a pending request, **When** Karim clicks "Refuse" and confirms an empty comment,
   **Then** nothing changes and the message "Please write a comment: the employee will see it."
   is shown.
2. **Given** a comment, **When** Karim confirms "Refuse", **Then** the request is "Refused",
   `closed_date` is set, remaining lines are "Cancelled", all to-dos are gone, the comment is stored
   on his line.
3. **Given** a comment, **When** Karim confirms "Return to employee", **Then** the request is
   "Returned" (no `closed_date`), remaining lines are "Cancelled", and Mona can edit it (spec 013).
4. **Given** a returned request, **When** Mona resubmits, **Then** `approval_round` becomes 2, new
   lines are created for round 2, round 1 lines are untouched, and step 1 is pending again.
5. **Given** a refused request, **When** anybody tries to approve, refuse or return it, **Then**
   "This request is no longer waiting for this action. Reload the page." is shown.

---

### User Story 4 - Approvers find their work (Priority: P2)

Karim opens "Requests > To Approve" and sees only requests waiting for his decision (list with
reference, employee, type, requested on, due date). HR officers also have "All Requests" with
filters. A plain approver never sees requests that do not involve them.

**Why this priority**: usability and privacy of the backend.

**Independent Test**: log in as Karim, Hala, Omar and compare the visible requests.

**Acceptance Scenarios**:

1. **Given** Mona's request pending on Karim, **When** Karim opens "To Approve", **Then** he sees
   it; Youssef's request pending on a different manager is not shown to him.
2. **Given** step 2 still waiting, **When** Hala opens "To Approve", **Then** the request is not
   listed yet; after Karim approves it is.
3. **Given** Karim already decided a request, **When** he opens its form from his to-do history or a
   link, **Then** he can still read it (he is involved) but sees no action buttons.
4. **Given** Omar (internal, not an approver of anything), **When** he opens the "All Requests" URL
   or searches the model by RPC, **Then** he gets no request.
5. **Given** an HR officer, **When** he opens "All Requests", **Then** he sees every request of his
   companies and can filter by state, type, employee, "My to approve".

---

### User Story 5 - HR reassigns a stuck approval (Priority: P3)

The pending approver is on leave or left. Hala (HR officer) opens the request and clicks "Reassign
approver", chooses another internal user and writes a reason. The pending line now belongs to the
new user, who gets the to-do; the old to-do is removed.

**Why this priority**: prevents stuck requests; delegation and out-of-office rules are out of scope
(G-L3-020).

**Independent Test**: reassign a pending line as an officer and as a normal approver.

**Acceptance Scenarios**:

1. **Given** a pending line for Karim, **When** Hala reassigns it to Omar with a reason, **Then**
   the line's approvers are Omar only, the line's `resolution_note` records "Reassigned by Hala
   Samir: <reason>", Karim's to-do is removed, Omar has one.
2. **Given** Karim (not an officer), **When** he calls the reassign action by RPC, **Then** he is
   refused.
3. **Given** a new approver who is the requester or not internal or without access to the company,
   **Then** the reassignment is refused with a fixed message.
4. **Given** a request that is not waiting for approval, **Then** the reassign button is not shown
   and the method refuses.

---

### Edge Cases

- Two approvers of a group step click "Approve" at the same moment: exactly one decision is
  recorded; the other gets "This request is being updated by someone else. Reload the page and try
  again." or, after reload, "This request is no longer waiting for this action. Reload the page."
  (row lock).
- The approver double-clicks "Approve": the second call finds that the user is no longer the
  pending approver and is refused; the request is never approved twice.
- The approver's user is archived after submission: the pending line keeps the archived user; the
  to-do stays; HR must reassign (G-L3-057). The engine never decides for anybody.
- The manager of the employee changes after submission: lines were resolved at submission and are
  not recomputed (G-L3-054). Resubmission after a return resolves again.
- The request type is edited (steps added, removed) after submission: running requests keep their
  lines (the line stores a snapshot of the step label); removing a step sets `step_id` to empty.
- The request type is archived while requests are pending: they continue; only new submissions are
  blocked (spec 013).
- A company is not part of the approver's allowed companies: the approver is not eligible
  (fallback), the record rule hides the request from them.
- Approval comments longer than 2,000 characters are refused.
- The decision wizard is opened and the request changes meanwhile (another approver decided): the
  confirm button re-checks and shows the state message.
- A bridge behaviour (spec 016/017) raises an error in its approved hook: the whole final approval
  is rolled back and the approver sees the fixed error of that behaviour; the request stays pending.
- Arabic interface: labels, statuses, activity texts and wizard buttons are translatable; the
  comment keeps the language typed.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST, when a request is submitted (including resubmission from "Returned"),
  start a new approval round and create one approval line per step of the type, in step order, each
  with a snapshot of the step label, kind and sequence.
- **FR-002**: The system MUST resolve the approvers of each line at submission by the kind of the
  step: direct manager, department manager, HR officers (group `group_hpe_officer` and groups that
  imply it), a specific user, a specific group; keeping only users that are active, internal and
  allowed in the request's company; and never the requester.
- **FR-003**: The system MUST apply, when a step has no eligible approver: skip the step if the only
  reason is that the approver is the requester and the step allows skipping; otherwise fall back to
  the eligible HR officers, with an internal note naming the reason; otherwise refuse the submission
  with a fixed message and leave no trace (FR-012 of spec 013).
- **FR-004**: The system MUST make exactly one line "pending" at a time: the first line that is not
  skipped. A line becomes pending only when the previous non-skipped line is approved.
- **FR-005**: The system MUST let any one eligible approver of the pending line decide it
  (approve, refuse, return); for group steps the first decision wins.
- **FR-006**: The system MUST require a non-empty comment (at most 2,000 characters) to refuse or
  return, and accept an optional comment to approve.
- **FR-007**: The system MUST implement every transition of the brief section 9 state machine for
  the approval phase through the methods listed in `contracts/methods.md`, each with its guards.
  Any call in a state where the transition is not allowed MUST fail with "This request is no
  longer waiting for this action. Reload the page." and change nothing.
- **FR-008**: The system MUST create one to-do (activity type "Request approval") per approver of
  the pending line, due in `approval_deadline_days` days, and MUST remove or complete every to-do of
  the request when a decision, cancellation or reassignment happens (the deciding user's to-do is
  marked done with the comment as feedback; the others are removed).
- **FR-009**: The system MUST, after the last approved step, run the behaviour hook
  `_hpe_behaviour_on_approved()` in the same transaction and then set "Approved" (no fulfilment) or
  call `_hpe_start_fulfilment()` (fulfilment configured). Until spec 015 is implemented
  `_hpe_start_fulfilment()` only sets "In fulfilment" (stub, see plan).
- **FR-010**: The system MUST lock the request row before any decision, re-read its state after the
  lock, and verify the decider is a pending approver of the current line; a lock that cannot be
  taken MUST produce the fixed message, never a technical error.
- **FR-011**: The system MUST record on every line: decider, decision time, status, public comment,
  and a system note (fallback, skip or reassignment reason).
- **FR-012**: The system MUST log every transition in the chatter as an internal note (author the
  acting user) and track `state`, `type_id` and `employee_id`; internal notes and tracking MUST
  never be visible to the employee (brief section 6 rule 9).
- **FR-013**: The system MUST provide, in the backend, a "To Approve" menu (requests where the
  current user is a pending approver), an "All Requests" menu for HR officers, request list/form/
  search views with a status bar, buttons Approve, Refuse, Return to employee, Reassign approver
  (officer), and the approval lines list on the form.
- **FR-014**: The system MUST allow an internal user to read only requests where they are an
  approver of a started step, a past decider, a fulfilment member (spec 015) or the requester; HR
  officers read all requests of their companies; nobody gets write access to requests or approval
  lines through ACL; portal users and `group_hpe_employee` get no access.
- **FR-015**: The system MUST allow an HR officer to reassign the pending line to another eligible
  internal user with a mandatory reason; the old to-dos are removed and the new approver gets one.
- **FR-016**: The system MUST NOT let a user decide their own request, whatever groups they hold,
  including HR officers and ESS managers.
- **FR-017**: The system MUST NOT expose engine methods to RPC except the buttons
  `action_approve`, `action_refuse`, `action_return`, `action_open_*_wizard` and
  `action_confirm` of the wizards, each of which re-checks permission itself.
- **FR-018**: The system MUST expose a hook `_hpe_on_decision(approval, decision)` (empty here)
  that spec 015 uses to notify the employee, and a method `_hpe_cancel_open_approvals(note)` that
  spec 015 uses when a request is cancelled.

### Key Entities

- **Approval line (`hr.portal.request.approval`)**: one step of one round of one request: step
  label, kind, sequence, round, the users allowed to decide, status (waiting, pending, approved,
  refused, returned, skipped, cancelled), decider, decision time, public comment, system note.
- **Approval round**: all lines created by one submission; a resubmission after "Returned" creates
  the next round. Older rounds stay as history.
- **Decision wizard / reassign wizard**: transient dialogs collecting the mandatory comment or the
  new approver and the reason.
- **Approval to-do**: an Odoo activity of type "Request approval" assigned to a pending approver.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An approver finds and decides a pending request in at most 3 clicks from the "To
  Approve" menu.
- **SC-002**: 100 % of the invalid transitions listed in the tests (decide in a wrong state,
  non-approver, own request, waiting step, repeated decision) are refused with the fixed message and
  leave the request, lines and activities unchanged.
- **SC-003**: 0 privilege escalations through RPC: a user who is not the pending approver cannot
  approve, refuse, return, write protected fields, create or edit approval lines, or read requests
  that do not involve them (automated tests).
- **SC-004**: In a concurrency test with two decisions on the same request, exactly one decision is
  stored (never two decided lines for one pending step).
- **SC-005**: Every request that reaches "Submitted" has at least one approver or has been
  approved automatically with a recorded reason; none is ever stuck without an approver at
  submission.
- **SC-006**: Every transition leaves an internal chatter note and a correct set of to-dos (0 for
  closed requests, one per approver for pending ones).

## Assumptions

- Approvers are internal users working in the backend; portal approval is out of scope (brief
  section 1).
- Approver resolution happens once, at submission, for all steps (G-L3-054 for later changes).
- When no approver is available for a step, the fallback is the HR officers; when even they are
  missing, submission is refused (G-L3-050, G-L3-052).
- A request whose steps are all skipped is approved automatically (G-L3-051).
- An HR officer or ESS manager has no special right to decide: they decide only as an approver, and
  can reassign (G-L3-053).
- No email beyond Odoo's standard to-do assignment notification is sent to approvers (G-L3-056); the
  employee notifications are spec 015.
- No escalation when the due date passes (G-L3-058); no delegation (G-L3-020); group approval is
  "first member wins" (G-L3-006).
- Until spec 015 is implemented, a type with fulfilment reaches "In fulfilment" without activities
  for the team; the task list of 015 replaces the stub.
- Comments entered by approvers on refuse/return are public (the employee sees them from spec 015
  on); the comment on approve and system notes are internal.

## Out of Scope

- Fulfilment work, "Mark done", cancellation by the employee or officer, portal timeline and
  employee notifications (spec 015).
- Portal pages and routes of any kind (this spec has none).
- Parallel steps, unanimous or majority approval, delegation, escalation, approval by amount rules,
  approval from email links.
- Enterprise Approvals integration (level 4).

## Gaps

G-L3-005, G-L3-006, G-L3-008, G-L3-020 (existing) and G-L3-050 to G-L3-058 (new) in
`docs/gaps/L3.md`.
