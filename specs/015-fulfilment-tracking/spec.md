# Feature Specification: Fulfilment, tracking and conversation for catalog requests

**Feature Branch**: `015-fulfilment-tracking`

**Created**: 2026-12-09

**Status**: Draft

**Input**: User description: "After the last approval, a request goes to a fulfilment team (IT,
admin, finance) that executes it and closes it with a public message to the employee, or sends it
back to HR when it cannot be done. Employees cancel their own requests while the type allows it.
The employee sees a detail page for each request with a step timeline and a conversation with HR.
Catalog requests appear in My Requests and on the dashboard, and the employee receives an email at
each important change."

Addon: `hr_portal_eg_request`. Builds on 012 (configuration), 013 (submission, detail page base) and
014 (approval engine). Uses the My Requests framework (007) and the employee-visible chatter
helpers (008).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Fulfil an approved request (Priority: P1)

Mona's "IT access request" is approved by Karim. The type has Omar as its fulfilment user. The
request moves to "In fulfilment" and Omar gets a to-do in the backend. He opens *Requests > To
Fulfil*, grants the access, taps "Mark done" and writes "Access granted, log out and in again."
The request becomes "Done", Mona receives an email and sees the message on her request page.

**Why this priority**: without fulfilment an approved request has no result.

**Independent Test**: approve a request of a type with a fulfilment team, act as a team member, and
check the state, the activity, the message and the email.

**Acceptance Scenarios**:

1. **Given** the final approval of a type with `fulfilment_mode = users`, **When** Karim approves,
   **Then** the state is "In fulfilment", `fulfilment_user_ids` holds the type's eligible users, and
   each of them has one open activity "Fulfil request" with a deadline of today plus the type's
   "Days to Decide".
2. **Given** a type with `fulfilment_mode = group` (HR officers), **When** the last approval
   happens, **Then** the team is the group's active internal users with access to the company,
   without the requester.
3. **Given** a request in fulfilment, **When** a team member taps "Mark done", writes a message and
   confirms, **Then** the state is "Done", the closing date is set, the member's activity is marked
   done, the activities of the other members are removed, and a public message with the text is
   posted to the employee.
4. **Given** the same request, **When** the message is empty or longer than 2,000 characters,
   **Then** the action is refused with a fixed message and nothing changes.
5. **Given** a user who is not in the team (even an HR officer or the approver), **When** he tries
   to mark the request done, **Then** he gets "You are not allowed to perform this action on this
   request." and nothing changes.
6. **Given** a type without fulfilment, **When** the last approval happens, **Then** the state is
   "Approved" (final), the closing date is set and no fulfilment activity exists.
7. **Given** the fulfilment team is empty after filtering, **When** the last approval happens,
   **Then** HR officers (minus the requester) are used and an internal note says so; if there is
   none, the approval is refused with "This request cannot be sent to fulfilment because no
   fulfilment user is available. Please contact HR." and rolled back.

---

### User Story 2 - Send a request back to HR when it cannot be fulfilled (Priority: P1)

Omar cannot grant the access because the system does not exist. He taps "Cannot fulfil", writes the
reason and confirms. The request stays "In fulfilment" but is flagged as blocked; HR officers get a
to-do; Mona sees nothing special (the request is still "being processed"). Hala reads the reason,
fixes the configuration or talks to Mona, then taps "Resume fulfilment" (or cancels the request).

**Why this priority**: otherwise a request that cannot be done stays silently on the team's list.

**Independent Test**: block a request as a member, check flags and activities, resume as an officer.

**Acceptance Scenarios**:

1. **Given** a request in fulfilment, **When** a member taps "Cannot fulfil" with a reason, **Then**
   `fulfilment_blocked` is true, the reason is stored in the internal field `fulfilment_issue`, the
   fulfilment activities are removed, each HR officer (minus the requester) gets an activity "Fulfilment blocked", and an internal note is logged.
2. **Given** a blocked request, **When** a member tries "Mark done", **Then** the message is "This
   request was sent back to HR. Wait until HR resumes it."
3. **Given** a blocked request, **When** an officer taps "Resume fulfilment", **Then** the team is
   resolved again, the blocked flag and the issue are cleared, the blocked activities are closed and new fulfilment activities are created.
4. **Given** a blocked request, **When** a user who is not an officer tries to resume it, **Then**
   he gets the permission message.
5. **Given** a blocked request, **When** the employee opens it, **Then** the page shows the same
   status as an unblocked one and never the reason or the word "blocked".

---

### User Story 3 - Track my request on its page (Priority: P1)

Mona opens a request from My Requests. She sees the reference, type, status, her entered values,
a timeline (submitted, each approval step with its status and the comment of the decision,
fulfilment), the result message when done, and a conversation with HR where she can write.

**Why this priority**: the employee must know where the request stands without asking.

**Independent Test**: open the page in each state and compare the timeline with the approval lines.

**Acceptance Scenarios**:

1. **Given** a request in approval with two steps (step 1 approved, step 2 pending), **When** Mona
   opens it, **Then** the timeline shows "Submitted", step 1 "Approved" with decision date, the
   decider's name and the comment, step 2 "In review" without any approver name, and "Fulfilment" "Waiting" if the type has fulfilment.
2. **Given** a returned request, **When** Mona opens it, **Then** the step that returned it shows "Returned for correction" with the comment, and the "Edit" button is shown (013).
3. **Given** a request that was resubmitted, **When** she opens it, **Then** earlier rounds are shown under "Earlier rounds" and the current round on top.
4. **Given** a request in `done`, **When** she opens it, **Then** the result message (resolution) is shown in a highlighted block.
5. **Given** internal notes, tracking messages, the fulfilment issue and approval resolution notes (for
   example "Fallback to HR officers"), **When** she opens the page, **Then** none of them appear.
6. **Given** HR replies with "Send message" in the backend, **When** Mona opens the page, **Then** the reply appears in the conversation; a "Log note" never does.
7. **Given** Mona writes a message with an attachment, **When** she submits it, **Then** it appears in the conversation and is visible to HR in the backend chatter.
8. **Given** Youssef knows the id of Mona's request, **When** he opens its page, its messages or posts a message, **Then** he gets "page not found".
9. **Given** a draft, **When** Mona opens it, **Then** no conversation block is shown (the conversation starts at submission).

---

### User Story 4 - Cancel my request (Priority: P2)

Mona changes her mind. On the request page she taps "Cancel request" and confirms. The type's
setting "Employee May Cancel" decides until when this is possible. Pending approvals and
activities disappear and the request shows "Cancelled".

**Why this priority**: avoids work for approvers on requests that are no longer needed.

**Independent Test**: cancel in each state for each policy value.

**Acceptance Scenarios**:

1. **Given** a draft or returned request, **When** Mona cancels it, **Then** it is cancelled whatever the policy.
2. **Given** `allow_cancel_until = never`, **When** the request is submitted, **Then** no cancel button is shown and a direct POST is refused with "This request can no longer be cancelled."
3. **Given** `before_decision`, **When** the state is `submitted`, **Then** cancel works; once a first approval is done (`in_approval`) it does not.
4. **Given** `before_final_approval`, **When** the state is `submitted` or `in_approval`, **Then** cancel works; from `approved` or `in_fulfilment` it does not.
5. **Given** `before_done`, **When** the state is `approved` or `in_fulfilment`, **Then** cancel works; from `done`, `refused` or `cancelled` it never does.
6. **Given** a cancelled request that had a pending approval for Karim, **When** it is cancelled, **Then** the pending and waiting lines become "Cancelled", Karim's activity is removed, and Karim's "To approve" list no longer shows it.
7. **Given** Youssef posts a cancel for Mona's request, **When** processed, **Then** "page not found" and nothing changes.
8. **Given** a cancel POST without the CSRF token, **When** processed, **Then** it is rejected by the framework and nothing changes.
9. **Given** two simultaneous actions (Mona cancels while Karim approves), **When** both run, **Then** the second one finds the state changed and fails with "This request is no longer waiting for this action. Reload the page." (row lock).

---

### User Story 5 - Officers cancel a request (Priority: P3)

Hala cancels a request that cannot proceed (employee left, duplicate). She writes a reason; the
employee is told.

**Independent Test**: cancel as officer in each cancellable state, as non-officer (refused).

**Acceptance Scenarios**:

1. **Given** a request in `submitted`, `in_approval`, `returned` or `in_fulfilment`, **When** an officer cancels it with a reason, **Then** the state is "Cancelled", activities are removed, lines are cancelled, and the employee receives the reason.
2. **Given** a draft, done, refused or cancelled request, **When** an officer tries, **Then** the state message is shown.
3. **Given** an empty reason, **When** confirmed, **Then** "Write the reason for cancelling."
4. **Given** a user without the officer group, **When** he calls the method, **Then** the permission message is shown.

---

### User Story 6 - My Requests, dashboard and emails (Priority: P2)

Catalog requests show in My Requests next to time off and expenses, with a status mapped to the
common statuses. The dashboard warns about requests returned for correction. The employee receives
an email when the request is submitted, returned, refused, approved, sent to fulfilment, done or
cancelled by HR.

**Independent Test**: collect rows for an employee with requests in every state; read the mail
queue after each transition.

**Acceptance Scenarios**:

1. **Given** requests in all nine states, **When** `_hpe_collect_requests()` runs, **Then** each appears once with `source_key = 'catalog'`, source label "Request", the mapped `portal_status` and url `/my/ess/requests/catalog/<id>`; requests of other employees never appear.
2. **Given** one returned request, **When** the dashboard loads, **Then** a card "Requests to correct" with value 1 and tone "danger" links to `/my/ess/requests?status=returned`; with none, no card.
3. **Given** the final approval, **When** it completes, **Then** one email "approved" is queued to the employee (language of the employee), without approver names or internal notes.
4. **Given** a refusal with the comment "Not in budget", **When** it completes, **Then** the email and the conversation contain the comment.
5. **Given** a type with fulfilment, **When** HR blocks and resumes it, **Then** the employee receives no email for either action.
6. **Given** an employee with an Arabic language, **When** a notification is created, **Then** its text is the Arabic translation (once the translation exists).
7. **Given** a message of the employee in the conversation, **When** it is posted, **Then** the fulfilment team members and the deciders (who follow the request with the "Discussions" subtype only) receive the native notification.

### Edge Cases

- The employee's user has no email: the message is still posted and visible on the portal; no email can be sent.
- An approver who is also in the fulfilment team approves and then marks done: allowed (different roles), except for the requester who is never in the team (G-L3-064 for other segregation rules).
- A fulfilment user is archived after the activity was created: the activity stays; he cannot act (not active); HR cancels or the request is blocked by another member; an officer can use "Resume fulfilment" only on blocked requests, so unblocked requests of archived members need an officer cancel (G-L3-062).
- The type is archived or its fulfilment configuration changes while a request is in fulfilment: the request keeps the team resolved at start (`fulfilment_user_ids`).
- Cancelling a request whose type has a behaviour with effects (attendance correction already applied): bridge specs set the cancel policy so that this cannot happen (016, 017); the core does not undo effects (G-L3-063).
- A request is cancelled while a fulfilment user has the "Mark done" wizard open: the wizard confirm fails with the state message.
- Employee posts a message on a cancelled, refused or done request: allowed (G-L3-068).
- Resolution or comment contains HTML: escaped everywhere (plain text to Markup with escaping).
- An employee with no portal access (disabled) cannot open pages (002 behaviour).
- Two requests are done at the same time by two members: each row is locked separately; no shared state.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: On the final approval of a type with `fulfilment_mode` other than `none`, the system MUST move the request to "In fulfilment", resolve the fulfilment team into `fulfilment_user_ids` (active internal users with access to the company, requester excluded, group members through the group's implied users) and create one activity per member.
- **FR-002**: If the resolved team is empty, the system MUST fall back to HR officers (requester excluded) with an internal note, and refuse the final approval with a fixed message when no officer exists.
- **FR-003**: Only users in `fulfilment_user_ids` MUST be able to mark a request done or blocked; the check MUST be inside the model methods, not only in views or wizards.
- **FR-004**: "Mark done" MUST require a public message (1 to 2,000 characters), set the state to "Done", store the message in `resolution`, set the closing date, close the activities and post the message to the employee.
- **FR-005**: "Cannot fulfil" MUST require a reason (1 to 2,000 characters), set `fulfilment_blocked`, store the reason in an internal field, replace the team activities by activities for HR officers and log an internal note; it MUST NOT notify the employee.
- **FR-006**: Officers MUST be able to resume a blocked request, which re-resolves the team and recreates the activities.
- **FR-007**: The system MUST decide whether the employee may cancel from the type's `allow_cancel_until` and the state, MUST re-check on the server, and MUST cancel only requests owned by the employee in the session.
- **FR-008**: Cancelling MUST set the state to "Cancelled", the closing date, mark pending and waiting approval lines as "Cancelled", remove open activities of the request, and log a note.
- **FR-009**: Officers MUST be able to cancel a request in `submitted`, `in_approval`, `returned` or `in_fulfilment` with a mandatory reason that is sent to the employee.
- **FR-010**: The system MUST set `closed_date` when a request enters `approved`, `done`, `refused` or `cancelled`, whichever method moved it.
- **FR-011**: The detail page `/my/ess/requests/catalog/<int:request_id>` MUST show the timeline (submission, approval lines of the current round with status, decision date, decider name after the decision and the public comment, earlier rounds, fulfilment step), the result message when done, the action buttons allowed in the state and the conversation.
- **FR-012**: The timeline MUST NOT show names of approvers who have not decided, names of fulfilment members, internal resolution notes, the fulfilment issue or the blocked state (G-L3-060).
- **FR-013**: The conversation MUST use the 008 helpers: the employee sees only comments with subtype `mail.mt_comment` that are not internal, and attachments of those messages; the source key is `catalog`.
- **FR-014**: The system MUST add catalog requests to My Requests (`source_key = 'catalog'`) with the status mapping `draft` to draft; `submitted`, `in_approval` to pending; `returned` to returned; `approved`, `in_fulfilment` to approved; `done` to done; `refused` to refused; `cancelled` to cancelled.
- **FR-015**: The system MUST add a dashboard card "Requests to correct" when the employee has returned requests.
- **FR-016**: The system MUST post a public message with an email notification to the employee when a request is submitted, returned, refused, approved, sent to fulfilment, done, or cancelled by an officer; texts are fixed translated strings plus the public comment; the language is the employee's.
- **FR-017**: Fulfilment team members and deciders MUST be subscribed to the request with the "Discussions" subtype only, so they receive the employee's messages and no internal traffic.
- **FR-018**: The system MUST provide the backend menu "To Fulfil" listing requests in fulfilment where the current user is a member (officers: all), with buttons "Mark done", "Cannot fulfil", "Resume fulfilment" and "Cancel request" shown by state and permission.
- **FR-019**: All transitions of this spec MUST lock the request row first and re-check the state afterwards.
- **FR-020**: Members of the fulfilment team MUST keep read access to the requests they were assigned (record rule), and nothing else.

### Key Entities

- **Request** (extended): fulfilment team, blocked flag, internal issue text, public resolution, closing date, portal status.
- **Approval line** (read): provides the timeline.
- **Activity**: to-do for members (fulfilment) or officers (blocked).
- **Public message**: a comment posted on the request that the employee can read and answer.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A fulfilment member completes a request (open, "Mark done", message, confirm) in under 1 minute.
- **SC-002**: 100 % of transitions of this spec lock the row and re-check the state (a test runs each method twice in a row; the second call fails with the state message).
- **SC-003**: 0 internal notes, tracking values, fulfilment issues or resolution notes are visible to an employee in the page, the conversation list or the emails (automated tests).
- **SC-004**: 0 requests of another employee are listed, opened, cancelled, answered or downloaded by an employee or a portal customer (automated tests).
- **SC-005**: Every email notification of FR-016 is created in a single transaction with its transition: when the transition rolls back, no message exists (test).
- **SC-006**: The detail page of a request with 20 messages and 10 approval lines renders with at most 15 SQL queries.

## Assumptions

- The approval engine (014) calls `_hpe_start_fulfilment()` from `_hpe_finalize_approval()` when `fulfilment_mode != 'none'`; this spec implements the method and the fields it needs.
- The decision wizard and the "To approve" views belong to 014; this spec adds its decisions `fulfil_done`, `fulfil_blocked`, `officer_cancel` to the dispatch and its buttons to the same form view.
- The deadline of fulfilment activities is today plus the type's `approval_deadline_days` (G-L3-066 for reminders).
- Notification texts are fixed strings in code, not editable mail templates (G-L3-065); they are sent as public comments through the native mail system.
- The author of automatic notifications is the company partner, not the person who acted (G-L3-060).
- The employee conversation is available in every state except `draft` (G-L3-068).
- The chatter block of spec 008 is reused (template `hr_portal_eg.portal_hpe_chatter`, G-L3-068).
- `closed_date` is maintained by `write()` when the state changes (G-L3-061).

## Out of Scope

- Reminders and escalation of overdue fulfilment (G-L3-066), SLA reports.
- Employee confirmation or rating after "Done", reopening a done request (G-L3-067).
- Undoing the effects of behaviour types on cancel (G-L3-063).
- Editable mail templates for notifications (G-L3-065).
- Fulfilment by several people in sequence or parallel tasks.
- Push or SMS notifications (level 5).

## Gaps

G-L3-060 to G-L3-068 in `docs/gaps/L3.md` (file `agent-tmp/level3/gaps-015.md` until merged); also
G-L3-004, G-L3-006, G-L3-020 (inherited).
