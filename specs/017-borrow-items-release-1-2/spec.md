# Feature Specification: Borrow item request type and release 1.2

**Feature Branch**: `017-borrow-items-release-1-2`

**Created**: 2026-12-08

**Status**: Draft

**Input**: User description: "Employees borrow equipment from a pool (a laptop, a camera, a projector)
through the request catalog. The request goes through approval and fulfilment (specs 012-015). When the
fulfilment team hands the item over, the item is assigned to the employee in the native equipment
records with an expected return date. The employee can ask to return it from the portal, the team
confirms the return in the backend, and a daily reminder warns about overdue items. Then release 1.2:
Arabic translations, demo data, an upgrade test from 1.1, documentation, screenshots, changelog and the
`v1.2.0` tag."

Addon: `hr_portal_eg_request_equipment` (auto-install bridge of `hr_portal_eg_request` and
`hr_portal_eg_equipment`). The release part touches every addon of level 3 and the repository root.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask to borrow an available item (Priority: P1)

Mona opens the catalog, chooses "Borrow an item", picks a laptop from the list of items that are free
today, enters the period she needs it ("Borrow period", from and to dates) and a reason, and submits.
The list shows only items that are in stock, in the categories HR allows for lending, and not already
requested by someone else.

**Why this priority**: it is the entry point of the whole feature.

**Independent Test**: log in as Mona, open the type form, check the item list, submit, and check the
request holds the item.

**Acceptance Scenarios**:

1. **Given** the demo pool (two laptops and one projector in the allowed category, one laptop already
   assigned to Youssef, one camera in a category that is not allowed), **When** Mona opens the form,
   **Then** the list contains exactly the free laptop and the free projector, grouped by category, with
   no serial numbers or costs shown.
2. **Given** the form, **When** Mona submits with the free laptop, dates in the future and a reason,
   **Then** a request is created in state "Submitted" with the item stored, and the laptop disappears
   from the list of other employees until the request ends.
3. **Given** a crafted post with the id of the camera (category not allowed), an assigned laptop or a
   non-existing id, **When** Mona submits, **Then** nothing is created and the message is "Choose one of
   the available items."
4. **Given** the form without an item, **When** Mona submits, **Then** the message is "Please fill in:
   Item." (draft saving without an item is allowed).
5. **Given** the end date is before today, **When** Mona submits, **Then** the message is "The return
   date cannot be in the past."
6. **Given** two employees open the form at the same time and both choose the last free laptop,
   **When** both submit, **Then** exactly one request is created and the other gets "This item was just
   requested by someone else. Choose another item."
7. **Given** a borrow type without equipment categories, **When** an employee opens its form, **Then**
   the item list is empty and the form says "No items are available to borrow right now." and
   submission is refused.

---

### User Story 2 - Hand over the item on fulfilment (Priority: P1)

After the manager approves, Omar (IT) sees the request in "To Fulfil", gives the laptop to Mona, and
presses "Mark done". The laptop is assigned to Mona in the native equipment record with the date, and the
request records the return date she promised.

**Why this priority**: this is the effect that makes the type a real borrow, not a note.

**Independent Test**: advance a borrow request to fulfilment and mark it done as Omar; check the
equipment.

**Acceptance Scenarios**:

1. **Given** a borrow request in fulfilment, **When** Omar marks it done with a message, **Then** the
   equipment is assigned to Mona (employee, today as assigned date), the request is "Done", the borrow
   status is "With the employee" and the expected return date is the end date of the period.
2. **Given** the item was assigned to someone else in the backend after the request was submitted,
   **When** Omar marks done, **Then** nothing changes and the message is "This item is no longer
   available. Use 'Cannot fulfil' to send the request back to HR."
3. **Given** two fulfilment users press "Mark done" on the same request at the same time, **When** both
   transactions run, **Then** the item is assigned once and the second user is told the request was
   already processed.
4. **Given** the request is refused or cancelled before fulfilment, **When** it ends, **Then** the item
   becomes available again and was never assigned.
5. **Given** Mona is the assigned employee, **When** she opens "My Assets" (spec 010), **Then** the item
   is listed like any other asset in her custody, with the custody acknowledgement of spec 010 (G-L3-043).

---

### User Story 3 - Return the item (Priority: P1)

Weeks later Mona taps "Return this item" on the request page. IT gets a to-do, receives the laptop, and
presses "Confirm return" in the backend. The laptop is unassigned and available again, and Mona is told
the return was recorded.

**Why this priority**: without a return the pool empties.

**Independent Test**: from a done borrow request, request the return through the portal and confirm it
as the fulfilment user.

**Acceptance Scenarios**:

1. **Given** a done request with the item with Mona, **When** she taps "Return this item", **Then** the
   request shows "Return requested", each fulfilment user gets an activity "Collect the borrowed item",
   and the message "Your return request was sent." is shown (flash code `return_requested`).
2. **Given** the return was requested, **When** she taps again (second tab), **Then** the message is
   "A return was already requested for this item." and no second activity is created.
3. **Given** Omar opens the request, **When** he presses "Confirm return" (with or without a prior
   employee request), **Then** the equipment is unassigned (no employee, no assigned date), the borrow
   status is "Returned", the date and the user are stored, open activities are closed, and Mona gets a
   public message "Your return of <item> was recorded. Thank you."
4. **Given** the equipment was reassigned to someone else meanwhile, **When** Omar confirms the return,
   **Then** the request becomes "Returned", the equipment is left untouched, and an internal note says
   so.
5. **Given** Youssef posts the return route with Mona's request id, **When** it is processed, **Then**
   he gets "page not found" and nothing changes.
6. **Given** a user who is neither a fulfilment member nor an officer, **When** they call the confirm
   method through RPC, **Then** an access error is raised.

---

### User Story 4 - Overdue reminders (Priority: P2)

Every morning a scheduled job looks for borrowed items whose return date has passed. The employee gets an
email message, the fulfilment team gets a to-do, and the same item is not reminded again for three days.

**Why this priority**: it protects the pool without anyone checking dates by hand.

**Independent Test**: set the expected return date in the past, run the job twice, and count messages and
activities.

**Acceptance Scenarios**:

1. **Given** an item with the status "With the employee" and a return date yesterday, **When** the job
   runs, **Then** the employee gets the public message "The item <name> was due back on <date>. Please
   return it as soon as possible." and each fulfilment user gets one activity "Borrowed item overdue".
2. **Given** the job just ran, **When** it runs again the same day, **Then** nothing new is sent
   (idempotent).
3. **Given** three days passed, **When** the job runs, **Then** a new reminder is sent but no second
   open activity is created for the same user.
4. **Given** the employee already requested the return, or the item was returned, **When** the job runs,
   **Then** no reminder is sent.
5. **Given** 250 overdue items, **When** the job runs, **Then** it works in batches of 100 and commits
   between batches; one failing item does not stop the others.

---

### User Story 5 - Configure the lending pool (Priority: P2)

Hala opens the "Borrow an item" type and chooses which equipment categories may be lent ("Loan pool").
She cannot save the type as active without a category, with the date range required, with the generic
item field visible, or without a fulfilment team.

**Why this priority**: the configuration decides what the portal exposes.

**Independent Test**: save invalid configurations and check the messages.

**Acceptance Scenarios**:

1. **Given** a type with behaviour "Borrow item", **When** Hala saves it active without categories,
   **Then** the message is "Select at least one equipment category to lend."
2. **Given** the same type, **When** the date range is not "Required", **Then** the message is "A borrow
   item type needs the date range to be required (it is the borrow period)."
3. **Given** the same type with fulfilment "No fulfilment", **Then** the message is "A borrow item type
   needs a fulfilment team: the team hands the item over."
4. **Given** the type, **When** the generic "Item" field is not hidden, **Then** the message is "The
   generic item field must be hidden: the borrow item list replaces it."
5. **Given** the addon is uninstalled, **When** types with this behaviour exist, **Then** they fall back
   to "Generic" and keep working as plain requests.

---

### User Story 6 - Release 1.2 (Priority: P1)

The author publishes release 1.2: all level 3 strings exist in Arabic, the demo database shows the whole
catalog, an existing 1.1 installation upgrades without data loss, the documentation and screenshots are
current, the changelog is written, the tag `v1.2.0` exists. Publishing to the Odoo Apps Store happens only
when the author approves it.

**Why this priority**: a release that cannot be installed, upgraded or understood is not a release.

**Independent Test**: run the release checklist of `tasks.md` (phase 9) on a clean clone.

**Acceptance Scenarios**:

1. **Given** a database with release 1.1 installed and data entered, **When** the 1.2 code is deployed
   and the database is upgraded and the level 3 addons installed, **Then** no error or warning appears and
   the 1.1 data is unchanged (counts and key values asserted by `make upgrade-test`).
2. **Given** the Arabic language loaded, **When** every level 3 portal page and backend form is opened,
   **Then** no English string remains except proper names, and the layout is right to left.
3. **Given** a clean clone, **When** `make demo` runs, **Then** it ends with a clean log and the quickstart
   of specs 012-017 can be followed with the demo personas.
4. **Given** the release is ready, **When** the tag `v1.2.0` is created, **Then** it points at a commit
   where `make lint`, `make test` and `make coverage` (at least 90 % per addon) are green.
5. **Given** no explicit approval from the author, **When** the release tasks are done, **Then** nothing
   is pushed to or scanned by the Odoo Apps Store.

### Edge Cases

- The same item is requested in a draft by two employees: drafts do not hold items; the hold starts on
  submission (G-L3-042).
- A request is returned for correction (state "Returned"): its hold is released and the item can be taken
  by someone else; on resubmission the availability is checked again.
- The item is archived or scrapped between submission and fulfilment: handover fails with the
  "no longer available" message.
- The borrowed item is scrapped or archived while with the employee: return confirmation still works
  (the unassign is done on the stored record, archived included).
- The employee leaves the company while holding an item: the item stays assigned until the team confirms
  the return in the backend (no automatic action).
- The type's company differs from the item's company: such items are never offered.
- Equipment of "Used by: Department" or "Other" is never offered, even when it has no department.
- Return date earlier than the start date: refused by the generic date order check of spec 013.
- JavaScript disabled: the item list is a plain select; the return button is a plain form.
- Arabic interface: item names are shown as stored (translatable equipment names follow the user
  language).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST add the behaviour "Borrow item" (`borrow_item`) to request types and a
  configuration field "Lendable categories" (`borrow_category_ids`) on the type.
- **FR-002**: The system MUST offer in the portal form only equipment that is active, not scrapped, of
  the type's company, in one of the lendable categories, "Used by: Employee" without an assigned employee
  or department, and not held by another open borrow request. An empty category list offers nothing.
- **FR-003**: The portal form MUST receive only plain values (id, name, model, category name) of the
  offered items; serial numbers, costs, vendors and notes are never sent.
- **FR-004**: The system MUST validate the posted item against the offered list on every save and every
  submission, and re-check availability under a row lock on the equipment at submission.
- **FR-005**: The system MUST guarantee at database level that one item cannot be held by two open
  requests, nor lent by two requests at the same time.
- **FR-006**: The system MUST NOT assign any equipment before fulfilment; assignment happens in the
  "Mark done" transaction of spec 015 through a narrow method that locks the equipment, checks it is still
  free and writes only the assignment fields.
- **FR-007**: The expected return date MUST be the end date of the borrow period and the return date MUST
  NOT be in the past at submission.
- **FR-008**: The employee MUST be able to request the return from the request page while the item is with
  them; the request MUST create one to-do per fulfilment user; repeating the request MUST NOT duplicate
  it.
- **FR-009**: Fulfilment members and HR officers MUST be able to confirm a return from the backend form;
  confirming MUST unassign the item (only when it is still assigned to the same employee), store date and
  user, close open to-dos, and inform the employee with a public message.
- **FR-010**: A scheduled job MUST send overdue reminders to the employee and the fulfilment team, at most
  once every three days per item, in batches of 100, idempotently, skipping returned items and items with
  a pending return request.
- **FR-011**: Borrow fields (item, status, dates, reminder date) MUST be protected: they change only
  through the methods of this addon.
- **FR-012**: The portal request page MUST show the item name, the borrow status, the return date, and the
  "Return this item" button only to the owner and only in the status "With the employee".
- **FR-013**: The type configuration MUST be validated: active borrow types need at least one category, a
  required date range, a hidden generic item field and a fulfilment team.
- **FR-014**: Uninstalling the addon MUST NOT delete requests; borrow types fall back to "Generic".
- **FR-015**: Release 1.2 MUST deliver: Arabic translations of the three level 3 addons, completed demo
  data, an automated upgrade test from tag `v1.1.0`, updated documentation, screenshots, changelog, version
  bumps, the tag `v1.2.0`, and a documented Apps Store procedure that is executed only with the author's
  written approval.

### Key Entities

- **Borrow request**: a catalog request of a borrow type, extended with the item, the borrow status
  (requested, with the employee, return requested, returned), the expected return date, assignment and
  return dates, and the date of the last reminder.
- **Lendable category**: an equipment category HR allows to be lent through a given type.
- **Equipment (native)**: the item; its assignment fields are written only by the narrow methods.
- **Reminder**: a public message to the employee and a to-do for the fulfilment team.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An employee can request a borrow in under 2 minutes on a phone.
- **SC-002**: 0 items are offered outside the lendable categories, the company, or while assigned or held
  (automated tests, including crafted posts).
- **SC-003**: With 10 concurrent submissions for one free item, exactly 1 request is created and 9 get the
  fixed message (automated concurrency test with two cursors).
- **SC-004**: With 250 overdue items, the cron finishes with all items reminded and at most 100 records
  per transaction.
- **SC-005**: The upgrade test from `v1.1.0` shows 0 differences in the asserted 1.1 data.
- **SC-006**: Coverage of each level 3 addon is at least 90 %, `make lint` is clean, CI is green on the
  release commit.
- **SC-007**: 100 % of the level 3 strings have an Arabic translation (checked by a script that counts
  empty `msgstr`).

## Assumptions

- Spec 010 delivered `hr_portal_eg_equipment`, which depends on `hr_maintenance`, and its portal page
  lists `maintenance.equipment` records with `employee_id = employee`. Its custody-acknowledgement field
  names are not known when this spec is written; this spec never writes them (G-L3-043).
- Items are lent one employee at a time for the whole period; there is no calendar booking of future
  periods and no reservation before fulfilment other than the soft hold (G-L3-042).
- The borrow status lives in fields of the request, not in new request states, so the state machine of
  brief §9 stays unchanged; a handed-over item makes the request "Done" while the item is still out
  (G-L3-040).
- Empty lendable categories means "nothing is lendable" (G-L3-041).
- The fulfilment user cannot swap the item (G-L3-044).
- The reminder interval (3 days) and batch size (100) are constants (G-L3-046).
- Templates of spec 013/015 expose the placeholders and variables named in `contracts/routes.md`
  (G-L3-045).
- Release 1.2 upgrades from 1.1 only; level 3 addons are new, so the upgrade test installs them on a 1.1
  database (G-L3-049).

## Out of Scope

- Calendar booking of future periods, waiting lists, quantities greater than one, consumables.
- QR or barcode scanning of items, handover signatures, damage reports (maintenance requests of spec 010
  exist for repairs).
- Automatic recovery of items when an employee leaves.
- Escalation of overdue items to the manager (G-L3-046).
- Publishing to the Odoo Apps Store without the author's approval (G-L3-047).

## Gaps

G-L3-040 to G-L3-049 in `docs/gaps/L3.md` (file `agent-tmp/level3/gaps-017.md` until merged); relied-on
gaps: G-L3-001, G-L3-019, G-L3-023, G-GEN-007, G-GEN-011.
