# Feature Specification: Request submission from the portal catalog

**Feature Branch**: `013-request-submission`

**Created**: 2026-12-08

**Status**: Draft

**Input**: User description: "Employees open `/my/ess/catalog`, see the request types they are
allowed to use as cards grouped by category (icon or image, title, short description, 'New
request'), open `/my/ess/catalog/<type>/new`, fill a form built from the type configuration, and
save it as a draft or submit it. The server validates everything (required fields, date order,
finite amounts and quantities inside ranges, allowed currencies, attachments). Each request gets a
reference such as HPR/2026/00001. Returned requests can be edited and resubmitted. Eligibility is
checked again on submit."

Addon: `hr_portal_eg_request`. Builds on spec 012 (configuration); spec 014 executes the approval
after submission; spec 015 adds tracking, conversation and cancellation on the detail page.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Browse the catalog (Priority: P1)

Mona opens her portal, taps the "Requests" tile and sees the catalog: categories (Travel,
Purchasing, IT, HR letters) with cards. Each card shows the icon or image, the title, the one-line
description and a "New request" button. She only sees the types she is allowed to use in her
company.

**Why this priority**: the catalog is the entry point to every release 3.0 request.

**Independent Test**: log in as Mona and as Ahmed and compare the cards shown with the eligible
types of each.

**Acceptance Scenarios**:

1. **Given** the demo catalog, **When** Mona opens `/my/ess/catalog`, **Then** she sees the four
   Nile Heights Developments types grouped under their categories in the configured order, each with a "New
   request" button.
2. **Given** a type restricted to the Finance department, **When** Mona (Sales) opens the catalog,
   **Then** that type is not shown and opening its form URL directly returns "page not found".
3. **Given** Ahmed (Nile Heights KSA), **When** he opens the catalog, **Then** he sees no Nile Heights Developments
   type.
4. **Given** no type is available to an employee, **When** the catalog opens, **Then** the page
   says "No request types are available to you yet."
5. **Given** the employee dashboard, **When** Mona opens `/my/ess`, **Then** a "Requests" tile
   links to the catalog and shows a badge with the number of her returned requests when there is
   at least one.

---

### User Story 2 - Fill in and submit a request (Priority: P1)

Mona taps "New request" on "Business trip". The form shows the type's instructions and exactly the
fields configured for it, with their labels and required marks: dates, location, "Purpose of the
trip". She fills it in and taps "Submit". The request gets the reference HPR/2026/00001, she lands
on its page with the message "Your request was submitted.", and the approval starts (spec 014).

**Why this priority**: submitting is the main purpose of the catalog.

**Independent Test**: submit a request through the form and check the stored values, the
reference, the state and the redirect.

**Acceptance Scenarios**:

1. **Given** the Business trip form, **When** Mona submits valid dates, a location and a purpose,
   **Then** a request is created with a reference `HPR/<year>/<5 digits>`, state "Submitted", the
   values entered, and she is redirected to `/my/ess/requests/catalog/<id>` with "Your request was
   submitted."
2. **Given** a required field is empty, **When** she submits, **Then** nothing is created and the
   form is shown again with her values and the message "Please fill in: Purpose of the trip."
3. **Given** the end date is before the start date, **When** she submits, **Then** the message is
   "The end date cannot be before the start date."
4. **Given** the type does not allow past dates, **When** the start date is yesterday in her
   timezone, **Then** the message is "Dates in the past are not allowed for this request type."
5. **Given** a maximum of 30 days, **When** the range covers 31 days, **Then** the message is "The
   date range cannot be longer than 30 days."
6. **Given** the Purchase request form (amount 1-200,000, EGP or USD), **When** Mona enters
   `1e400`, `NaN`, `-5` or `250000`, **Then** the message is "Amount: enter a number between 1.00
   and 200,000.00."
7. **Given** the same form, **When** the posted currency is not EGP or USD (for example a tampered
   value), **Then** the message is "Choose one of the allowed currencies."
8. **Given** the quantity range 1-1,000, **When** she enters `0`, `2.5` or `5000`, **Then** the
   message is "Quantity: enter a whole number between 1 and 1000."
9. **Given** a field is hidden for the type, **When** a crafted form posts a value for it, **Then**
   the value is ignored (not stored).
10. **Given** a form posts an extra parameter such as `state=approved` or `employee_id=7`,
    **When** it is processed, **Then** the extra parameter is ignored.

---

### User Story 3 - Save as draft, view and continue later (Priority: P2)

Mona starts a Purchase request but does not have the quotation yet. She taps "Save as draft"; the
request is stored without checking required fields, with its reference, in state "Draft". Later she
opens it from its page, taps "Edit", completes it and submits.

**Why this priority**: long forms with attachments are often completed in several sittings.

**Independent Test**: save a draft with missing required fields, reopen, edit and submit.

**Acceptance Scenarios**:

1. **Given** the Purchase request form with only the description, **When** Mona taps "Save as
   draft", **Then** a draft is created and she lands on its page with "Your draft was saved."
2. **Given** a draft, **When** she opens `/my/ess/requests/catalog/<id>`, **Then** she sees the
   reference, the type, the state "Draft", the values entered, and the buttons "Edit" and "Submit".
3. **Given** a draft with a required field still empty, **When** she taps "Submit" on the page,
   **Then** the edit form is shown with "Please fill in: Quotation."
4. **Given** a draft, **When** she edits and submits it with all required values, **Then** the
   same record (same reference) becomes "Submitted".
5. **Given** a draft, **When** a value is out of range (for example amount 0), **Then** saving the
   draft is refused with the range message (formats and ranges are always checked, only
   "required" waits for submission).

---

### User Story 4 - Correct and resubmit a returned request (Priority: P2)

Karim returns Mona's Business trip with the comment "Please add the hotel city." (spec 014). Mona
opens the request (state "Returned"), taps "Edit", changes the location and resubmits. The approval
starts again from the first step (spec 014).

**Why this priority**: returning for correction avoids refusing and re-creating requests.

**Independent Test**: put a request in state `returned`, edit and resubmit through the portal.

**Acceptance Scenarios**:

1. **Given** a returned request, **When** Mona opens its page, **Then** "Edit" is shown and
   "Submit" is not (resubmission goes through the edit form).
2. **Given** the edit form of a returned request, **When** she submits valid values, **Then** the
   request keeps its reference, the values are updated, the state becomes "Submitted" and the
   submission date is updated.
3. **Given** a request in state "Submitted", **When** Mona opens its edit URL, **Then** "page not
   found" is returned (only drafts and returned requests are editable).

---

### User Story 5 - Attachments (Priority: P2)

For the Purchase request Mona attaches a PDF quotation. Files are checked on the server (type and
size); she can download her own files from the request page and remove them while the request is a
draft or returned.

**Why this priority**: many request types need supporting documents.

**Independent Test**: upload allowed and forbidden files, download them, remove them.

**Acceptance Scenarios**:

1. **Given** a type allowing 3 files of 5 MB, **When** Mona uploads a 1 MB PDF, **Then** it is
   stored, linked to the request, and listed on the request page with a download link.
2. **Given** the same type, **When** she uploads a 6 MB file, an `.exe` renamed to `.pdf`, or an
   SVG image, **Then** the request is not saved and the message of the upload check is shown.
3. **Given** 3 files already attached, **When** she adds a fourth, **Then** the message is "You can
   attach at most 3 files."
4. **Given** the attachment field is required, **When** she submits without a file, **Then** the
   message is "Please add at least one file: Quotation."
5. **Given** a draft with two files, **When** she ticks one under "Remove" and saves, **Then** that
   file is deleted and the other remains.
6. **Given** Youssef knows the id of Mona's attachment, **When** he opens
   `/my/ess/requests/catalog/<Mona's request>/attachments/<id>` or `/web/content/<id>`, **Then** he
   gets "page not found" (or an access error) and never the file.

---

### User Story 6 - Rules re-checked at submission (Priority: P3)

Between saving a draft and submitting it, HR archives the type or Mona moves to another department.
The submission is refused with a clear message, and the draft stays as it was.

**Why this priority**: protects the approval chain from stale or ineligible requests; rare in
practice.

**Independent Test**: change eligibility or archive the type after creating a draft, then submit.

**Acceptance Scenarios**:

1. **Given** a draft of a type that was archived, **When** Mona submits it, **Then** the message is
   "This request type is no longer available to you." and the draft is unchanged.
2. **Given** a draft and Mona no longer matches the type's departments, **When** she submits,
   **Then** the same message is shown.
3. **Given** a draft whose type has since become hidden for her, **When** she opens the draft page,
   **Then** she still sees it (it is hers) and can cancel it (spec 015), but cannot submit it.

### Edge Cases

- Double click on "Submit": two POSTs create two requests; the employee can cancel the duplicate
  (spec 015). Submitting the same draft twice (two tabs) is safe: the second submission finds the
  request already submitted and shows "This request has already been submitted." (row lock, then
  state check).
- The submission fails in the approval step (spec 014, no approver available): the whole
  submission is rolled back, nothing is created, and the form shows "This request cannot be
  submitted because no approver is available. Please contact HR."
- The employee's portal access is disabled between page load and POST: the POST redirects to
  `/my` (spec 002 behaviour), nothing is created.
- An employee of two companies: the catalog and the forms use the employee of the current company
  (brief §6.4).
- An attacker posts another employee's request id to the edit or submit route: HTTP 404, the same
  as a non-existing id.
- Very long text (description over 5,000 characters, location over 200): refused with "Description
  is too long (5000 characters maximum)." using the configured label.
- Dates more than two years ahead: refused with "Dates more than two years ahead are not allowed."
- Browser with JavaScript disabled: the form still works (plain HTML form, no script needed).
- Arabic interface: labels, messages and dates are translated; layout is right-to-left.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST show, at `/my/ess/catalog`, the active types the current employee is
  eligible for (spec 012 rules), grouped by category, as cards with icon or image, title, short
  description and a "New request" button, usable on a 360 px wide screen.
- **FR-002**: The system MUST add a "Requests" tile to the employee dashboard linking to the
  catalog, with a badge showing the number of the employee's returned requests (none when zero).
- **FR-003**: The system MUST serve a type's image only to employees eligible for the type.
- **FR-004**: The system MUST render the request form from the type configuration: instructions,
  visible fields in the fixed order, labels (override or default), required marks, limits.
- **FR-005**: The system MUST read only the allow-listed inputs of the form and ignore values of
  hidden fields and any other parameter.
- **FR-006**: The system MUST validate on the server: required fields (on submit only), date
  format, start before end, past dates when not allowed, maximum range length, dates at most two
  years ahead, amounts finite and inside the type range, currency in the allowed list, quantity a
  whole number inside the range, text lengths (item and location 200, description 5,000).
- **FR-007**: The system MUST validate uploads with the shared upload check (size per file, allowed
  file types detected from content: PDF, JPEG, PNG, WEBP, HEIC only when the type allows it) and the
  type's maximum number of files, and store them as attachments of the request.
- **FR-008**: The system MUST create the request with a unique reference `HPR/<year>/<5-digit
  number>`, the employee from the session, the employee's company and department, and state
  "Draft" or "Submitted" depending on the button used.
- **FR-009**: The system MUST let the employee view each of their own requests at
  `/my/ess/requests/catalog/<id>`: reference, type, state, submission date, entered values,
  attachments with download links, and the actions allowed in the current state.
- **FR-010**: The system MUST let the employee edit drafts and returned requests (values, add and
  remove attachments) and submit them; other states are not editable.
- **FR-011**: The system MUST re-check, at every submission, that the type is still active, in the
  employee's company, and that the employee is still eligible; otherwise refuse with "This request
  type is no longer available to you."
- **FR-012**: A failed submission MUST leave no trace (no new request, no new attachment, no state
  change).
- **FR-013**: The system MUST start the approval (spec 014) as part of the same submission.
- **FR-014**: Every request id, type id and attachment id received MUST be checked together with
  its owner or eligibility; failures MUST return the same "page not found" response.
- **FR-015**: Employees MUST have no direct access to request records (no access rule for them);
  all reading and writing happens through the portal pages.
- **FR-016**: The employee who submits MUST be subscribed to the request so that later public
  messages reach them by email (spec 015).
- **FR-017**: Protected request values (state, employee, type, company, reference, entered values,
  attachments, approval data) MUST only change through the request's own business methods, never by
  a direct write from the web client or RPC.
- **FR-018**: HR officers MUST see, on each request type, the number of requests of that type with
  a link to them, and MUST NOT be able to change the company of a type that already has requests.

### Key Entities

- **Request**: one employee's request of one type: reference, type, employee, company, department
  snapshot, state, entered values (dates, amount and currency, quantity, item, location,
  description), attachments, submission date.
- **Request attachment**: a file uploaded by the employee for the request (an Odoo attachment
  linked to the request and listed on it).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An employee can find a type and submit a three-field request in under 2 minutes on a
  phone.
- **SC-002**: 100 % of the invalid inputs listed in the acceptance scenarios are refused with the
  documented message and leave no record behind.
- **SC-003**: 0 requests, attachments or images of another employee are reachable by an employee or
  a portal customer through portal pages, generic download routes or RPC (automated tests).
- **SC-004**: Every submitted request has a unique reference; no two requests share one (database
  constraint).
- **SC-005**: The catalog page renders without horizontal scrolling at 360 px width in English and
  Arabic.

## Assumptions

- The approval start is spec 014; until 014 is implemented, submission only sets the state
  "Submitted" (the hook `_hpe_start_approval()` is empty).
- References are taken when the request is created (drafts included), so cancelled drafts leave
  holes in the numbering (G-L3-010).
- Request attachments uploaded by the employee are shown to the employee on the request page from
  the request's attachment list, not through the chatter; HR files posted later go through the
  chatter (spec 015). This is how brief §6 rule 9 is applied to request files (G-L3-009).
- The upload helper of spec 002 checks the size and detects the type from content; HEIC is accepted
  only when the type allows it.
- `parse_int` of spec 002 takes `(value, minimum, maximum)` like `parse_float` (G-L3-022).
- No duplicate-click protection beyond the redirect after POST (G-L3-018).

## Out of Scope

- Approval execution, notifications and activities (spec 014), cancellation, timeline and
  conversation (spec 015).
- Saving a draft automatically while typing; offline forms.
- Requests on behalf of another employee (HR creating requests for employees) (G-L3-019).
- File previews in the page (files are downloaded).

## Gaps

G-L3-009, G-L3-010, G-L3-018, G-L3-019, G-L3-022 in `docs/gaps/L3.md`.
