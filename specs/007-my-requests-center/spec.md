# Feature Specification: My Requests center

**Feature Branch**: `007-my-requests-center`

**Created**: 2026-12-08

**Status**: Draft

**Input**: User description: "Release 1.1 of odoo-hr-portal-eg: one page where an employee
sees every request they made through the portal (time off now; expenses and maintenance requests
when those addons are installed; catalog requests in release 1.2), with filters by status, source and
date range, search by name, sorting, pagination, empty states and a mobile layout; a shared status
vocabulary mapped from each source; the time-off source; a dashboard card for pending requests;
bounded performance; tests."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See all my requests in one list (Priority: P1)

Mona, an employee with portal access, opens "My Requests" from the portal home or the service
tiles. She sees one list of every request she has made, newest first: the type of request
(source, for example "Time off"), its name (for example "Annual Leave"), a short summary (dates
and duration), the date she made it and a coloured status badge using one shared vocabulary
(Draft, Pending, Returned, Approved, Refused, Done, Cancelled) plus the exact status of the source
(for example "Waiting for second approval"). Each row opens the request's own page.

**Why this priority**: Employees today have to visit each service to know what is still waiting.
One list answers "what is pending and what was decided" in one place; it is the core value of
the feature and the base for every other story.

**Independent Test**: With only the core addon and the time-off addon installed, create three
time-off requests for Mona in different states and one for Youssef; log in as Mona, open the
page, and check that exactly Mona's three requests are listed with the right badges and links.

**Acceptance Scenarios**:

1. **Given** Mona has a pending, an approved and a refused time-off request, **When** she opens
   My Requests, **Then** she sees three rows, newest first, with badges Pending, Approved and
   Refused, and each row links to the page of that time-off request.
2. **Given** Youssef has time-off requests, **When** Mona opens My Requests, **Then** none of
   Youssef's requests appear anywhere on the page.
3. **Given** Mona has no request at all, **When** she opens My Requests, **Then** she sees the
   message "You have not made any request yet." and links to the services where she can make one.
4. **Given** Mona uses a phone (360 px wide screen), **When** she opens My Requests, **Then**
   each request is shown as a stacked card with name, source, date and badge, and the page has no
   horizontal scrolling.
5. **Given** Mona's portal language is Arabic, **When** she opens My Requests, **Then** all
   labels, badges and dates are in Arabic and the layout is right-to-left.

---

### User Story 2 - Find a request quickly (Priority: P2)

Mona narrows the list with filters: status (all or one of the seven statuses), source (all or
one of the sources she has requests in), a date range on the request date, and a text search on
the request name. She can sort by newest, oldest, name or status. The list is paginated (20 rows
per page) and the filters stay applied when she changes page. A "Clear filters" link resets
everything.

**Why this priority**: Once an employee has dozens of requests over the years, the list alone
is not enough; filtering is the second most valuable capability, but the list is usable without
it.

**Independent Test**: With 45 requests for Mona, open the page with `status=pending`, a date
range and a search term; check the rows, the page count and that page 2 keeps the filters.

**Acceptance Scenarios**:

1. **Given** Mona has 3 pending and 5 approved requests, **When** she filters on status
   "Pending", **Then** only the 3 pending requests are shown and the status filter shows
   "Pending" as selected.
2. **Given** Mona has requests from 1 to 31 December, **When** she sets the date range 10 to 20
   December, **Then** only requests made on those days (in her own timezone) are shown.
3. **Given** a search for "annual", **When** the list is filtered, **Then** only requests whose
   name contains "annual" in any letter case are shown; an Arabic search term works the same way.
4. **Given** 45 matching requests, **When** Mona opens the page, **Then** she sees 20 rows and a
   pager with 3 pages; page 2 shows rows 21-40 with the same filters.
5. **Given** filters that match nothing, **When** the page is shown, **Then** she sees "No
   request matches your filters." and a "Clear filters" link.
6. **Given** an invalid filter value in the address (unknown status, malformed date, a start date
   after the end date, an unknown sort key), **When** the page is opened, **Then** the page still
   loads, the invalid value is ignored and, for dates, the message "The date filter was ignored
   because it is not valid." is shown.

---

### User Story 3 - Know at a glance what is waiting (Priority: P2)

On the ESS dashboard Mona sees a summary card "Pending requests" with the number of her requests
that are waiting for a decision, and the "My Requests" service tile shows the same number as a
badge. Clicking the card opens My Requests filtered on Pending.

**Why this priority**: It turns the list into a prompt on the first page the employee sees, but
depends on User Story 1.

**Independent Test**: Give Mona two pending requests and one approved; open the dashboard; the
card shows 2 with a warning tone and links to the filtered list.

**Acceptance Scenarios**:

1. **Given** Mona has 2 pending requests, **When** she opens the dashboard, **Then** the card
   "Pending requests" shows 2, with the warning tone, and links to My Requests filtered on
   Pending.
2. **Given** Mona has no pending request, **When** she opens the dashboard, **Then** the card
   shows 0 with the neutral tone and the tile shows no badge.

---

### User Story 4 - New services appear in the list automatically (Priority: P3)

When the expenses addon (spec 009) or the equipment addon (spec 010) is installed, Mona's
expenses and maintenance requests appear in the same list, with their own source label and the
same status vocabulary, without any change to the core. When one of those addons is not
installed, the page works exactly the same with the remaining sources.

**Why this priority**: It protects the design for releases 1.1 and 1.2, but each source is delivered by
its own spec.

**Independent Test**: Install only the core and the time-off addon: the page works with one
source. Install the expenses addon: expense rows appear with source "Expenses".

**Acceptance Scenarios**:

1. **Given** only the time-off source is installed, **When** Mona opens My Requests, **Then** the
   source filter lists only "Time off" (or is hidden when there is a single source).
2. **Given** a source returns a malformed row (unknown status or a link outside the employee
   portal), **When** the page is built, **Then** that row is left out and the rest of the page is
   shown normally.

---

### Edge Cases

- A logged-in user without a linked, enabled employee (for example the customer
  `sara.customer`) opens My Requests: they are redirected to `/my` with the fixed message of the
  portal shell and see no request.
- An anonymous visitor opens My Requests: they are redirected to the login page.
- A user linked to employees in two companies sees only the requests of the employee of the
  current company.
- An employee has more than 500 requests in one source: only the 500 most recent of that source
  are listed unless a date range narrows the search (gap G-L2-006).
- The date range is evaluated in the employee's timezone: a request made at 23:30 Cairo time on
  10 December belongs to 10 December even though it is 21:30 UTC.
- A page number beyond the last page shows the last page.
- The search term is longer than 100 characters: it is cut to 100 characters.
- A time-off type is archived or renamed after the request: the row shows the current name of the
  type.
- A request's status changes while the employee is reading the list: the next page load shows the
  new status; nothing is cached.
- The release 1.2 status "Returned" exists in the vocabulary but no release 1.1 source produces it.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The portal MUST offer a "My Requests" page under the employee self-service area,
  reachable from the service tiles and from the dashboard card.
- **FR-002**: The page MUST list only requests of the employee resolved from the logged-in user
  (active, enabled for the portal, in the current company); no request of any other employee may
  appear.
- **FR-003**: Each row MUST show the source label, the request name, an optional short summary,
  the request date (shown in the employee's timezone), a badge with the shared status and the
  source-specific status label, and MUST link to the request's own portal page.
- **FR-004**: The shared status vocabulary MUST be exactly: Draft, Pending, Returned, Approved,
  Refused, Done, Cancelled. Each source MUST map every one of its native states to one of these.
- **FR-005**: The time-off source MUST map every Odoo 19 time-off state: "To Approve" and "Second
  Approval" to Pending, "Approved" to Approved, "Refused" to Refused, "Cancelled" to Cancelled.
- **FR-006**: The default order MUST be newest request first; the employee MUST be able to sort by
  newest, oldest, name (A to Z, ignoring letter case) and status (in vocabulary order, then
  newest).
- **FR-007**: The employee MUST be able to filter by status, by source and by a request-date range
  (start and end inclusive, in the employee's timezone), and search by name (case-insensitive
  substring).
- **FR-008**: The list MUST be paginated at 20 rows per page; filters and sort MUST be kept when
  changing page.
- **FR-009**: Invalid filter values MUST never cause an error page: unknown values fall back to
  the default, invalid dates are ignored with a fixed message.
- **FR-010**: The page MUST show distinct empty states for "no request at all" and "no request
  matches the filters".
- **FR-011**: On small screens the list MUST be shown as stacked cards; on medium and larger
  screens as a table. No horizontal scrolling at 360 px width.
- **FR-012**: The dashboard MUST show a "Pending requests" card with the number of the employee's
  Pending requests (warning tone when above zero, neutral otherwise) linking to the list filtered
  on Pending; the "My Requests" tile MUST show the same number as a badge when above zero.
- **FR-013**: Sources MUST be pluggable: each source addon contributes its rows; installing or
  removing a source addon MUST NOT require any change to the core and MUST NOT break the page.
- **FR-014**: A row that does not respect the row contract (unknown status, missing key, link
  outside `/my/ess/`) MUST be dropped and logged as a warning, never shown.
- **FR-015**: Each source MUST read its data with a bounded number of database queries that does
  not grow with the number of the employee's requests, and MUST return at most 500 rows (the most
  recent first), honouring the date range when given.
- **FR-016**: All texts, labels and messages MUST be translatable and translated to Arabic for
  the release; the layout MUST follow the language direction.
- **FR-017**: The page MUST be read-only: it changes no data.

### Key Entities

- **Request row**: a read-only summary of one request made by the employee, coming from one
  source: source key and label, model and record reference, name, request date, shared status,
  source status label, link to the request page, optional summary.
- **Request source**: a service that contributes rows (time off in this spec; expenses in 009;
  maintenance requests in 010; catalog requests in release 1.2).
- **Shared status**: the seven-value vocabulary used for badges, filters and the dashboard
  count.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An employee finds whether a given request is still pending in under 10 seconds from
  the portal home (two clicks: tile or card, then the row).
- **SC-002**: In security tests, 0 rows belonging to another employee are ever returned, for every
  combination of filters.
- **SC-003**: The page shows a complete first page in under 2 seconds for an employee with 500
  requests in each installed source, on the development machine.
- **SC-004**: The number of database queries used to build the list is identical for an employee
  with 2 requests and for one with 50 requests per source.
- **SC-005**: 100 % of the time-off states of Odoo 19 are mapped to a shared status (checked by a
  test that enumerates the native selection).
- **SC-006**: The page is usable at 360 px width in English and Arabic without horizontal
  scrolling (checked by hand in the quickstart).

## Assumptions

- The specs of release 1.0 deliver the employee resolution, the portal shell, the service tiles and the
  dashboard card framework of brief §12; this spec only adds to them.
- The request date shown and filtered on is the moment the request was created in Odoo (not the
  dates of the leave or of the expense); the time-off period is shown in the summary.
- The time-off row name is the time-off type name, not the free-text description (the description
  may be private and is shown on the request page instead).
- A per-source cap of 500 most recent rows is enough for one employee; filtering, sorting and
  pagination are done after merging the sources (gap G-L2-006).
- Time-off requests link to the time-off request page `/my/ess/time-off/<id>`,
  defined by spec 005.
- The status vocabulary is fixed by brief §12; release 1.1 never produces "Returned".

## Out of Scope

- Creating, editing or cancelling requests from this page (each service page does that).
- Exporting the list (CSV, PDF).
- Requests of other employees (manager or HR views): approvers use the backend.
- Notifications or real-time refresh of the list.
- A company selector for users linked to employees in several companies (release 1.0 gap).

## Related gaps

- G-L2-006 (per-source cap and in-memory filtering),
  G-L2-013 (shared test fixtures), G-L2-016 (maintenance status mapping), G-L2-024 (tile badge
  and card value types). See `docs/gaps/L2.md`.
