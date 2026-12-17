# Feature Specification: Request types (catalog configuration)

**Feature Branch**: `012-request-types`

**Created**: 2026-12-08

**Status**: Draft

**Input**: User description: "Level 3, release 1.2. Replace the Enterprise Approvals app on
Community with a configurable request catalog. HR officers define request categories and request
types (name, short description, icon or image, company, eligibility, a fixed set of fields each set
to required / optional / hidden with overridable labels, attachment rules, ordered approval steps,
an optional fulfilment team and a cancel policy). Employees never get access to the configuration;
the portal reads it through narrow methods. Demo types for the brief §13 personas."

Addon: `hr_portal_eg_request` (new, level 3). Related specs: 013 (submission), 014 (approval
engine), 015 (fulfilment), 016 and 017 (behaviour types). Gaps: `docs/gaps/L3.md`.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Define a request type and its form (Priority: P1)

Hala, an HR officer of Nile Heights Developments, opens *Requests > Configuration > Request Types* in the backend
and creates "Business trip" in the category "Travel". She writes a one-line card text, picks an
icon, and sets which of the eight standard fields the employee form shows: the date range and the
location are required, the description is required with the label "Purpose of the trip", the other
fields are hidden. She saves, and the type is ready for the catalog.

**Why this priority**: without request types there is no catalog; every other level 3 story
depends on this configuration.

**Independent Test**: create a type with mixed field modes and label overrides as an HR officer,
reopen it, and check that the stored configuration and the form description returned for the portal
(list of visible fields with their labels and required flags) match what was entered.

**Acceptance Scenarios**:

1. **Given** Hala is an HR officer, **When** she creates a type "Business trip" with date range
   `required`, location `required`, description `required` labelled "Purpose of the trip" and all
   other fields `hidden`, **Then** the type is saved and its portal form description lists exactly
   three fields in the fixed order (dates, location, description) with those labels and required
   flags.
2. **Given** a type whose amount field is `optional`, **When** Hala sets the minimum amount higher
   than the maximum, **Then** saving is refused with the message "The minimum amount cannot be
   greater than the maximum amount."
3. **Given** a type with a translated name, **When** the backend language is Arabic, **Then** the
   name, short description, description and label overrides can be entered in Arabic separately
   from English.
4. **Given** Hala enters an icon value that is not a Font Awesome class (for example
   `<script>`), **When** she saves, **Then** saving is refused with "The icon must be a Font Awesome
   class such as fa-plane."

---

### User Story 2 - Define ordered approval steps (Priority: P1)

For "Purchase request" Hala adds two approval steps: first the employee's direct manager, then the
"Finance approvers" group (any member may decide). She keeps "Skip if the approver is the requester"
ticked on the manager step so that a manager's own request does not wait for himself.

**Why this priority**: multi-level approval is the core value of the catalog (spec 014 executes
these steps).

**Independent Test**: create a type with steps of each approver kind, reorder them, and verify the
stored order, the validation errors for incomplete steps, and that an active type without steps
cannot be saved.

**Acceptance Scenarios**:

1. **Given** a new active type, **When** Hala saves it without any approval step, **Then** saving
   is refused with "An active request type needs at least one approval step."
2. **Given** a step with approver kind "Specific user", **When** no user is selected, **Then**
   saving is refused with "Select the approver user of each 'Specific user' step."
3. **Given** a step with approver kind "Specific group", **When** no group is selected, **Then**
   saving is refused with "Select the approver group of each 'Specific group' step."
4. **Given** a step "Specific user" set to Omar, **When** Omar has no access to the type's company,
   **Then** saving is refused with "The approver Omar Nabil has no access to the company of this
   request type."
5. **Given** three steps, **When** Hala drags the third step to the top, **Then** the stored
   sequence order is the new order and the step labels default to the approver kind ("Direct
   manager", "Department manager", "HR officers", "Specific user", "Specific group") when no custom
   label is entered.

---

### User Story 3 - Limit who can request a type (Priority: P2)

Hala restricts "IT access request" to the Sales department (including its sub-departments) and the
job position "Account Manager". Types belong to one company, so the KSA company has its own types.

**Why this priority**: companies need different catalogs per department, job and company; without
eligibility every employee sees every type.

**Independent Test**: configure eligibility and call the eligibility check for employees inside and
outside the department, job and company.

**Acceptance Scenarios**:

1. **Given** a type with no department and no job restriction, **When** any employee of the type's
   company is checked, **Then** the employee is eligible.
2. **Given** a type restricted to "Sales", **When** an employee of "Sales / Cairo" (a
   sub-department) is checked, **Then** the employee is eligible; an employee of "Finance" is not.
3. **Given** a type restricted to "Sales" and to the job "Account Manager", **When** an employee of
   Sales with another job is checked, **Then** the employee is not eligible (both conditions apply).
4. **Given** a type of Nile Heights Developments, **When** Ahmed, an employee of Nile Heights KSA, is
   checked, **Then** he is not eligible, whatever the department and job.
5. **Given** an archived type, **When** the catalog for Mona is built, **Then** the type does not
   appear.

---

### User Story 4 - Fulfilment team, cancel policy and attachment rules (Priority: P2)

For "IT access request" Hala sets the fulfilment team to the user Omar; for "Salary/employment
certificate letter" she sets the fulfilment team to the HR officers group. For "Business trip" she
allows the employee to cancel until final approval. For "Purchase request" she requires an
attachment, allows up to 3 files of at most 5 MB each, and allows EGP and USD amounts between 1 and
200,000.

**Why this priority**: these settings drive specs 013 (validation), 014 (approval) and 015
(fulfilment and cancel), but a type works without them (defaults apply).

**Independent Test**: set each option and check the stored values, the defaults and the
constraints.

**Acceptance Scenarios**:

1. **Given** fulfilment mode "Specific users", **When** no user is selected, **Then** saving is
   refused with "Select at least one fulfilment user."
2. **Given** fulfilment mode "User group", **When** no group is selected, **Then** saving is
   refused with "Select the fulfilment group."
3. **Given** a new type, **When** nothing is changed, **Then** the defaults are: fulfilment "No
   fulfilment", cancel "Until final approval", 5 attachments of 10 MB, HEIC not allowed, amount
   0-1,000,000, quantity 1-1,000, past dates not allowed, no date range limit, activity deadline 2
   days.
4. **Given** attachment count 0 or 11, or attachment size 0 or 26 MB, **When** saving, **Then**
   saving is refused with "Attachments: allow between 1 and 10 files of 1 to 25 MB each."
5. **Given** no allowed currency is selected, **When** the portal form is built, **Then** only the
   company currency is offered.

---

### User Story 5 - Categories, images and ordering of the catalog (Priority: P3)

Hala creates the categories "Travel", "Purchasing", "IT" and "HR letters", orders them, gives each
type an image or an icon, and archives a type the company no longer uses.

**Why this priority**: improves the catalog's look and order (the screenshot of the Approvals app
with cards: icon, title, short description, "New request"); the catalog still works with defaults.

**Independent Test**: create categories and types with sequences, images and icons and compare
the catalog structure returned for an employee with the expected order and content.

**Acceptance Scenarios**:

1. **Given** categories with sequences 10 (Travel) and 20 (IT), **When** the catalog structure is
   built, **Then** Travel comes first and, inside a category, types are ordered by sequence then
   name.
2. **Given** a category whose types are all archived or not eligible, **When** the catalog is
   built, **Then** the category is not listed.
3. **Given** a type with an uploaded image, **When** the catalog is built, **Then** the card entry
   says an image exists (the image is served by spec 013's image route); without an image the
   card uses the type icon.
4. **Given** a category that still has types, **When** Hala tries to delete it, **Then** deletion
   is refused (the category of a type is restricted); she can archive it instead.

---

### User Story 6 - Demo catalog for the personas (Priority: P3)

With demo data, the catalog contains: Business trip (date range, location, description; direct
manager then HR officers), Purchase request (amount, quantity, description, attachment; direct
manager then the Finance approvers demo group), IT access request (description; direct manager,
fulfilment by Omar), Salary/employment certificate letter (description; HR officers, fulfilment by
HR), plus Attendance correction and Overtime (spec 016) and Borrow item (spec 017).

**Why this priority**: needed for the quickstarts, screenshots and the release demo, not for
production.

**Independent Test**: `make demo` installs the addon with demo data and the four core demo types
exist with the configuration above.

**Acceptance Scenarios**:

1. **Given** `make demo`, **When** Hala opens Request Types, **Then** the four core types exist in
   Nile Heights Developments, each with the steps and fulfilment listed above.
2. **Given** the demo data, **When** the installation log is checked, **Then** it has no warning
   or error.

### Edge Cases

- A type is archived while employees still have requests of that type: existing requests keep
  working (specs 013-015), the type disappears from the catalog and new submissions are refused.
- An approver user of a "Specific user" step is archived later: configuration stays valid; spec
  014 falls back to HR officers at submission.
- A group of a "Specific group" step has no member in the type's company: allowed in configuration
  (membership changes over time); spec 014 falls back to HR officers.
- An officer of company A edits types of company B: impossible, types are filtered by the user's
  allowed companies (record rule).
- A type is duplicated: its steps are copied; its requests are not.
- A department in the eligibility list is archived: the restriction still applies to employees of
  that department and its children.
- A label override is left empty: the default label (translated) is used.
- The company of a type is changed after requests exist: refused by the multi-company checks of
  the request (spec 013 checks the request's type company equals the employee company); the type
  company field is read-only once the type has requests.
- A type uses the "item" field: in this addon it is free text (no link to products); the equipment
  link is a behaviour of spec 017 (gap G-L3-001).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST provide request categories with a translatable name, a translatable
  one-line description, an icon, a display order and an archive flag.
- **FR-002**: The system MUST provide request types with: translatable name, translatable short
  card text (at most 160 characters), translatable rich description (instructions shown on the
  form), category, display order, archive flag, company, icon, optional image.
- **FR-003**: Each type MUST configure eight fixed fields, each `required`, `optional` or `hidden`:
  date range, single date, amount with currency, quantity, item reference, location, description,
  attachments. Defaults: description `optional`, all others `hidden`.
- **FR-004**: Each of the eight fields MUST have an optional translatable label override; an empty
  override means the standard translated label.
- **FR-005**: Types MUST store validation rules: past dates allowed or not, maximum date range
  length in days (0 = unlimited), minimum and maximum amount, allowed currencies (none selected =
  company currency only), minimum and maximum quantity, maximum number of attachments (1-10),
  maximum size per attachment in MB (1-25), HEIC images allowed or not.
- **FR-006**: The system MUST refuse inconsistent rules with fixed messages (minimum above maximum,
  negative amounts, quantity minimum below 1, attachment limits out of range, negative day limits).
- **FR-007**: Types MUST define ordered approval steps; each step has an approver kind (direct
  manager, department manager, HR officers, specific user, specific group), an optional
  translatable label, the specific user or group when the kind needs one, and a "skip if the
  approver is the requester" option (default on).
- **FR-008**: An active type MUST have at least one approval step.
- **FR-009**: A "specific user" step MUST name an internal user who has access to the type's
  company; a "specific group" step MUST name a group.
- **FR-010**: Types MUST define eligibility by departments (sub-departments included) and by job
  positions; no selection means every employee of the company; when both are set, both must match.
- **FR-011**: A type MUST belong to exactly one company; an employee is eligible only for active
  types of the employee's company.
- **FR-012**: Types MUST define an optional fulfilment team: none, specific internal users, or one
  user group.
- **FR-013**: Types MUST define until when the employee may cancel: never after submission, until
  the first decision, until final approval (default), or until the request is done.
- **FR-014**: Types MUST define the number of days given to approvers before their to-do is due
  (0-30, default 2).
- **FR-015**: Types MUST have a "behaviour" (default "Generic") that bridge addons extend (attendance
  correction, overtime, borrow item); removing a bridge resets its types to "Generic".
- **FR-016**: The system MUST provide, for the portal, a catalog description of the active,
  eligible types of an employee grouped by active category, in display order, as plain values
  (no database records), and a form description per type (visible fields, labels, required flags,
  limits, allowed currencies, accepted file types).
- **FR-017**: Only HR officers (`group_hpe_officer`) and ESS managers MUST be able to create, edit,
  archive or delete categories, types and steps, limited to their allowed companies.
- **FR-018**: Internal users MUST be able to read categories, types and steps (approvers see the
  type of the requests they decide) but not change them.
- **FR-019**: Portal users, including linked employees, MUST have no access at all to categories,
  types and steps (no access rule row for them); RPC calls by them on these models MUST fail with
  an access error.
- **FR-020**: Deleting a category or a type that is used MUST be refused; archiving is the way to
  retire them.
- **FR-021**: The backend MUST offer list, form, kanban and search views for types (filters: active,
  archived, by category, by company, by behaviour; group by category) and list and form views for
  categories, under a "Requests" menu with a "Configuration" submenu visible to HR officers.
- **FR-022**: The type form MUST show a smart button with the number of requests of the type and
  open them (requests come from spec 013).
- **FR-023**: Demo data MUST provide the four core demo types of User Story 6 with their categories
  and a demo "Finance approvers (demo)" group, referencing personas by login.
- **FR-024**: Every user-visible string MUST be translatable; the Arabic translation is delivered by
  spec 017.

### Key Entities

- **Request category**: a label that groups types in the catalog (Travel, Purchasing, IT, HR
  letters). Shared by all companies.
- **Request type**: one kind of request in one company: card content, field configuration,
  validation rules, eligibility, approval steps, fulfilment team, cancel policy, behaviour.
- **Approval step**: one ordered step of a type: who approves (kind plus user or group), label and
  the skip-if-requester option.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An HR officer can configure a new request type with three fields and two approval
  steps in under 5 minutes without technical help.
- **SC-002**: 100 % of the invalid configurations listed in the acceptance scenarios are refused
  with the documented message.
- **SC-003**: Employees and portal customers obtain zero records of the configuration models through
  any channel (pages, RPC), proven by automated tests.
- **SC-004**: The catalog description for an employee contains exactly the active, eligible types of
  the employee's company, in the configured order, in 100 % of the eligibility test cases.
- **SC-005**: The demo database shows at least six request types across at least four categories
  (with specs 016 and 017 installed).

## Assumptions

- The field set is fixed (brief §9, no form builder). Behaviour types (specs 016, 017) add their
  own fields through bridge addons.
- "Item reference" is free text in this addon because `hr_portal_eg_request` depends only on
  `hr_portal_eg` (no `product` dependency); see G-L3-001.
- Categories are shared across companies (labels only); types carry the company.
- "Any member of the group may decide" is the only group behaviour; unanimous group approval is out
  of scope (G-L3-006).
- The brief §13 personas have no finance user; the demo "Finance approvers (demo)" group contains
  Hala (G-L3-002).
- The backend menu is a new root menu "Requests" because approvers who are not HR officers must
  reach it; integrating it under a core portal menu is G-L3-004.
- Types of the KSA demo company are not part of the demo catalog in 1.2 because no approver persona
  of that company is defined (G-L3-003).

## Out of Scope

- A drag-and-drop form builder, custom fields per type, conditional fields.
- Approval rules based on amounts (for example "above 10,000 add the CFO"): a type with a different
  configuration is used instead (G-L3-008).
- Unanimous or majority group approval, parallel steps, delegation (G-L3-006, G-L3-020).
- Linking the item field to products (G-L3-001).
- Any Enterprise Approvals integration (level 4).

## Gaps

G-L3-001, G-L3-002, G-L3-003, G-L3-004, G-L3-006, G-L3-008 in `docs/gaps/L3.md`.
