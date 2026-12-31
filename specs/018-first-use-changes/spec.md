# Feature Specification: Changes after the first use

**Feature Branch**: `018-level-1-changes`

**Created**: 2026-12-25

**Status**: Rounds one to five implemented (US9 to US11: attendance rules; US12: C-29 to C-33); review (T044) and manual checks (T030) pending

**Input**: The maintainer used release 1.0 by hand and wrote down what must change before the release 1.0 pictures and tag:
the maintainer's list of notes (`C-nn` is the number of a note), rows C-01 and C-03 to C-13. After trying the result on 2026-12-26 the maintainer added C-14, C-15 and C-17 to C-23: the
second round. The contract page (C-16) is the third round, the attendance rules (C-24 to C-28) are the fourth. Dark mode (C-02) is not part of it.

The number 018 only means "the next free number": 007 to 017 belong to releases 1.1 and 1.2. This spec is built before 007.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Land on my page after login (Priority: P1)

Mona logs in and sees her dashboard at once. Today she lands on Odoo's page `/my` and has to press "Employee Self-Service". Omar is an
employee without portal access: he is told so at once, not only when he opens `/my/ess`.

**Why this priority**: every employee meets it at every login.

**Independent Test**: log in as Mona, Omar, Sara and Karim, and look at the first page.

**Acceptance Scenarios**:

1. **Given** Mona has portal access, **When** she logs in without a target page, **Then** the first page is `/my/ess`.
2. **Given** Mona opened `/my/ess/time-off` while logged out, **When** she logs in, **Then** she lands on that page, not on the dashboard.
3. **Given** Omar is linked to an employee without portal access, **When** he logs in, **Then** he lands on `/my` with "Your account does not
   have access to Employee Self-Service. Please contact HR."
4. **Given** Sara is a customer and not an employee, **When** she logs in, **Then** she sees Odoo's normal `/my` without that message.
5. **Given** Karim is an internal user, **When** he logs in, **Then** he lands in the Odoo backend as before.
6. **Given** HR revoked Mona's access, **When** she logs in again, **Then** scenario 3 applies to her.

---

### User Story 2 - A header with my company, and one account menu (Priority: P1)

On every portal page every portal user sees the logo and the name of the company, as in the approved mockup. "Addresses" and "Connection &
Security" are no longer cards on a page: what a person needs is in the menu under the name.

**Why this priority**: it is the first thing people notice, and "Your logo" looks unfinished.

**Independent Test**: open the dashboard, an inner page and `/my/security` with a company with a logo and a company without one.

**Acceptance Scenarios**:

1. **Given** the company has a logo, **When** Mona opens a portal page, **Then** the header shows the logo and the company name.
2. **Given** the company has no logo, **When** she opens a page, **Then** the header shows the initials and the name of the company, and
   nowhere the text "Your logo".
3. **Given** Mona opens the menu under her name, **Then** it offers My Profile, Password and Log out, in this order.
4. **Given** she presses Password, **Then** the page opens where she can change her password, with the same header.
5. **Given** Mona opens `/my`, **Then** the cards "Addresses" and "Connection & Security" are not there.
6. **Given** Sara (customer) or Omar (employee without access) opens `/my`, **Then** neither card is there, and the menu under the name holds My
   Account, Addresses, Connection & Security and Logout, next to every entry that another addon added to Odoo's menu.
7. **Given** Sara opens a portal page, **Then** the header shows the logo or the initials and the name of the company, as for Mona.
8. **Given** Omar has an Arabic name, **When** the page is Arabic, **Then** the name in the header is the Arabic one.
9. **Given** a 360 px wide phone and a long company name, **Then** the name is cut or wrapped and the page does not scroll sideways.

---

### User Story 3 - My data in Arabic (Priority: P2)

When Mona uses Arabic, her name, job, department and work location are Arabic too, not only the labels around them.

**Why this priority**: the pages work without it, but a page in two languages looks half translated.

**Independent Test**: open the dashboard, profile, contract, department and attendance pages as Mona in Arabic and in English.

**Acceptance Scenarios**:

1. **Given** HR filled in the Arabic name of Mona, **When** she opens a page in Arabic, **Then** the welcome line, the profile and the list
   of colleagues show the Arabic name; in English they show the normal name.
2. **Given** the Arabic name is empty, **When** the page is Arabic, **Then** the normal name is shown, never an empty place.
3. **Given** the job and the department have an Arabic translation in Odoo, **When** the page is Arabic, **Then** both are shown in Arabic.
4. **Given** HR wrote a custom job title for one employee, **Then** exactly that title is shown in both languages.
5. **Given** HR filled in the Arabic name of a work location, **When** Mona checks in with an Arabic page, **Then** the card, the message and
   the history name the location in Arabic.
6. **Given** a fresh demo, **Then** every persona, job, department and work location of the demo has its Arabic text.

---

### User Story 4 - Findings of the review (Priority: P3)

The three findings left open by the review of spec 006 are closed, and two documents name a menu correctly.

**Independent Test**: the tests named in the tasks, each seen red first.

**Acceptance Scenarios**:

1. **Given** a card or tile whose link is `/my/ess/..`, holds `%2e` or a backslash, **Then** it is dropped (G-L1-128).
2. **Given** an addon returns something that is not a list of cards, **Then** the failure is logged and the page still opens (G-L1-129).
3. **Given** an employee without an allowed work location, **Then** the attendance card does not say "Tap to check in" and shows no
   second line (option B of G-L1-130).

### User Story 5 - Clear words on time off (Priority: P1, second round)

Mostafa reads durations in correct Arabic, and a refused request tells him which of his own requests is in the way.

**Independent Test**: list, detail page, form and preview in both languages; a request on a day with an authorization and on a day with time off.

**Acceptance Scenarios**:

1. **Given** requests of half a day, 1, 2, 3 and 11 days, **When** the page is Arabic, **Then** it says نصف يوم, يوم واحد, يومان, 3 أيام, 11 يومًا,
   whatever the language was when the request was made; the same rule holds for hours and for balances.
2. **Given** a pending authorization on Sunday from 09:00 to 11:00, **When** he asks for that Sunday, **Then** the message says that an authorization
   is in the way, with its date, its hours and "Pending".
3. **Given** an approved annual leave from Sunday to Tuesday, **When** he asks for Monday, **Then** the message names the type, both dates and "Approved".
4. **Given** several requests are in the way, **Then** the first by date is named, and the message says that there are more.
5. **Given** a request of a colleague on the same days, **Then** it is never named and does not block.

---

### User Story 6 - Small corrections on two pages (Priority: P2, second round)

**Acceptance Scenarios**:

1. **Given** the dashboard, **Then** job and department stand in one line and the company in a line of its own.
2. **Given** a schedule from Sunday to Thursday, **When** the contract page is English or Arabic, **Then** Sunday is the first row.

---

### User Story 7 - A demo that looks like an Egyptian company (Priority: P2, second round)

**Acceptance Scenarios**:

1. **Given** a fresh demo, **When** Mostafa opens the request form, **Then** it offers annual, casual, sick, unpaid, maternity, Hajj and bereavement
   leave and nothing else; the authorization has its own form. Since decision 38 of spec 019 maternity and Hajj leave need an allocation.
2. **Then** Mona, Youssef, Mostafa and Ahmed have a balance for annual and for casual leave.
3. **Then** both demo companies show the wave logo of the mockup; a company without a logo still shows its initials.
4. **Then** Mostafa may check in at Cairo HQ and at Minya.

### User Story 8 - My contract as one sheet and as a PDF (Priority: P2, third round)

As an employee I want to read my contract details as one document and download it, to keep it or to show it to somebody.

**Acceptance Scenarios**:

1. **Given** Mona has a contract, **When** she opens My Contract, **Then** she sees one sheet: logo and name of the company, date of issue, the title, the
   parties, the job, the contract period, the working hours as a table, and a note that this does not replace the signed contract.
2. **Given** `hpe_show_wage` is on and a wage is recorded, **Then** the wage is part 5. **Given** it is off, **Then** the sheet ends with part 4: no
   heading, no number and no word about a wage.
3. **When** she presses "Download PDF", **Then** she gets the same sheet as a PDF, in the language of the page.
4. **Given** the PDF cannot be made, **Then** she is back on the page with a clear message.
5. **Given** an employee without a contract version, **Then** the page says so and has no button; the address of the PDF leads to the page.
6. **Given** another employee, an employee without access, a customer or a visitor, **Then** no address gives them Mona's contract, and Odoo's own
   report addresses give nobody one, not even the own.

### User Story 9 - One check-in a day, in working time (Priority: P1, fourth round, C-24, C-25, C-28)

**Independent Test**: with a clock that is set by the test, press the button before, inside and after the working time, and a second time on the same day.

1. **Given** work from 08:00 to 16:00 and 60 minutes before work, **When** the employee checks in at 06:59:59, **Then** the answer is "Check-in opens at
   07:00." and nothing is recorded. At 07:00:00, at 11:30 (late) and at 16:00:00 it is recorded. At 16:00:01 the answer is "Check-in closed at 16:00.
   Please contact HR."
2. **Given** the day also has the second schedule 10:00 to 18:00, **Then** check-in is possible from 07:00 until 18:00.
3. **Given** a day off, a public holiday or an approved time off for the whole day, **Then** the answer names which of the three it is.
4. **Given** the employee checked in and out today, **When** they check in again, **Then** "You already checked in and out today. If this is a mistake, please
   contact HR." With the company setting for several a day, it is recorded.
5. **Given** the employee is checked in, **When** they press "Check out", **Then** a question comes first: "Check out now? You cannot check in again today."
   "Cancel", Escape and closing send nothing and read no location. With several a day there is no question.
6. **Given** overtime, **When** they check out at 21:00, **Then** it is recorded. Check-out has no limit on the same working day.
7. **Given** an approved authorization from 11:00 to 13:00, **Then** nothing changes: no check-out is needed. **Given** time off in the morning, **Then**
   check-in opens 60 minutes before the work that is left.
8. **Given** two requests at the same moment, **Then** one attendance exists and the second answer is a normal refusal.

### User Story 10 - The history of a month (Priority: P2, fourth round, C-26)

1. **Given** it is Wednesday 16 December, **When** the employee opens the page, **Then** they see the three weeks of December that have started, each with
   dates and total, and the total of December.
2. **When** they press "Previous month", **Then** they see all weeks of November and its total, and a button "This month".
3. **Given** any other value in the address, **Then** the current month is shown.

### User Story 11 - A forgotten check-out (Priority: P1, fourth round, C-27)

1. **Given** Mona did not check out on Sunday, **When** she opens the page on Monday, **Then** she reads "You did not check out on <date>. Please contact HR."
   and the button says "Check in".
2. **When** she checks in, **Then** Monday starts normally, and Sunday counts 0 hours, is marked in Odoo and can be found by HR with one filter.
3. **When** HR types the real time, **Then** the mark and the message are gone.
4. **When** an old page still sends "check out" on Monday morning, **Then** nothing is recorded and she reads the same message.

### User Story 12 - Authorizations with a quota, and a clean account block (Priority: P2, fifth round, C-29, C-30, C-32, C-33)

1. **Given** Omar (employee without access) or Sara (customer), **When** they open `/my`, **Then** the block with their data has no "Edit information" link, Omar's
   name is Arabic on the Arabic page, and "Addresses" in the menu under the name still works for Sara.
2. **Given** a quota of 8 hours a month, **When** Mona sends an authorization of 3 hours, **Then** she reads "Your authorization request was submitted. Left this month:
   5 hours.", and the form and the page of the request say the same number.
3. **Given** 1 hour is left, **When** she asks for 2 hours, **Then** nothing is created, she reads how much is left and that she can request time off instead.
4. **Given** a request for a later month, **Then** the text names that month and its number.
5. **Given** a new month, **Then** 8 hours are there again, never more, however many were unused.
6. **Given** a company without a quota, **Then** no number is shown and nothing changes.

### Edge Cases

- A customer in a database with several companies sees the company of her session (Decisions, 4).
- A request that Odoo allows on top of others (`allow_request_on_top`), a refused and a cancelled one are not in the way and are not named.

- A login link with a target outside the site keeps Odoo's own protection; this spec adds no new rule for targets.
- An employee with access who also has invoices or quotations still opens `/my` by its address; only the two cards are gone.
- An employee in two companies: the company of the session decides the header, as it decides the employee today.
- A name typed with spaces only counts as empty.
- The person who loses access while logged in is handled as in spec 002: the next `/my/ess` request goes to `/my` with the message.
- Sorting of colleagues stays by the normal name in both languages.

## Requirements *(mandatory)*

### Functional Requirements

**Login and navigation**

- **FR-001**: After a login without a target page, a portal user with portal access MUST land on `/my/ess`.
- **FR-002**: A login with a target page MUST keep that target, with the checks Odoo makes today.
- **FR-003**: After such a login, a portal user who is linked to an employee without portal access MUST land on `/my` with the existing "no
  access" message.
- **FR-004**: Login of internal users and of portal users who are not employees MUST NOT change.
- **FR-005**: The decision MUST use the same employee check as `/my/ess`; nothing from the request may choose the employee.

**Header and account menu**

- **FR-006**: The header of every portal page of every logged-in user MUST show the company logo and the company name. (Changed 2026-12-26; before:
  of an employee.)
- **FR-007**: For a company without its own logo the header MUST show the initials and the name of the company, not Odoo's placeholder.
- **FR-008**: The user menu of an employee with portal access MUST offer My Profile, Password and Log out.
- **FR-009**: Changing the password MUST stay possible for every portal user, from the menu under the name; the page of the password keeps Odoo's own
  checks. (Changed 2026-12-26.)
- **FR-010**: `/my` MUST NOT show the cards "Addresses" and "Connection & Security" to a portal user. Customers and employees without access MUST
  find both pages in the menu under the name, with My Account and Logout. (Changed 2026-12-26; before: only employees with access lost the cards.)
- **FR-011**: The protection of the contact data from spec 003 (`/my/account`, `/my/address/submit`) MUST stay as it is: hiding a card is not
  a protection.

**Data in Arabic**

- **FR-012**: HR MUST be able to type an Arabic name for an employee and for a work location. Employees cannot change either.
- **FR-013**: On a page in Arabic the portal MUST show these Arabic names, and the normal name when the Arabic one is empty.
- **FR-014**: The portal MUST show the job title in the language of the page, unless HR wrote a custom title for the employee.
- **FR-015**: Department and job MUST use Odoo's own translation; no second field is added for them.
- **FR-016**: The names MUST be shown the same way in the welcome line, profile, contract, department, attendance page, card and messages.
- **FR-017**: The demo data MUST hold the Arabic text of every persona, job, department and work location of the project.
- **FR-018**: `docs/translation-glossary.md` MUST say which data is translated and by whom; its rule "names are not translated" is replaced.

**Findings and documents**

- **FR-019**: The link rule of cards and tiles MUST also refuse a backslash, `%2e` in any case and a final `/..`.
- **FR-020**: A hook result that is not a list MUST be treated as a failed hook; a database error MUST still reach Odoo.
- **FR-021**: The attendance card MUST NOT invite to check in when the employee has no allowed work location.
- **FR-022**: The quickstarts of specs 004 and 006 MUST name the menu Employees > Employee Portal.
- **FR-023**: The three catalogs MUST stay complete, and the changes MUST be listed under `[1.0.0]` in `CHANGELOG.md`: the version is not
  tagged yet.

**Second round (2026-12-26)**

- **FR-024**: Entries that other addons add to Odoo's own account menu MUST stay for customers and employees without access.
- **FR-025**: The name in the header MUST follow FR-013 for every employee, with or without access. A person without an employee record keeps the
  name of the login.
- **FR-026**: The dashboard MUST show the company in a line of its own, apart from job and department. (Replaced by spec 019, decisions 12 and 13: the job only.)
- **FR-027**: The rows of the working schedule MUST begin with the first day of the week of the language (`res.lang.week_start`).
- **FR-028**: Durations and balances of time off MUST be built from the numbers when the page is shown, in the language of the page, with the
  correct Arabic form for half a unit, 1, 2, 3 to 10 and 11 or more.
- **FR-029**: A request refused because of another request MUST name that request: an authorization with date and hours, time off with type and
  dates, and whether it is approved or pending. Only a request of the same employee that Odoo's own check counts may be named.
- **FR-030**: The demo MUST offer only annual, casual, sick, unpaid, maternity, Hajj and bereavement leave and the authorization on the portal, with
  Arabic names. No native type is deleted or archived. Each demo employee with access MUST have a balance for annual and casual leave.
- **FR-031**: Both demo companies MUST have the logo of the mockup, drawn by a script.
- **FR-032**: The demo MUST have the work location "Minya" with the largest allowed radius and accuracy, as extra location of Mostafa.
- **FR-033**: My Contract MUST be one sheet: company, date of issue, title, five numbered parts (parties, job, contract period, working hours as a
  table in the order of FR-027 with the second hours after "or", wage) and the note. The wage part MUST be absent, heading included, when
  `hpe_show_wage` is off or no wage is recorded. It MUST fit a screen of 360 px.
- **FR-034**: "Download PDF" MUST give the same values in the language of the page. The page and the PDF MUST use one method and one template of the sheet.
- **FR-035**: The PDF address MUST take no id and nothing from the request: the employee of the session, with the access check of the page. The model
  MUST check the owner again. Odoo's `/report/...` addresses MUST NOT give a contract to anybody through this feature. The answer MUST NOT be stored by a
  cache, and the file name MUST hold no personal data.
- **FR-036**: When the PDF cannot be made, the employee MUST come back to the page with a fixed message, and the log MUST hold no value of the contract.

**Fourth round (2026-12-26, attendance rules C-24 to C-28)**

- **FR-037**: The portal MUST accept one check-in per working day of the employee. The working day is the day, in the employee's timezone, on which the
  shift starts; without a shift it is the date of the check-in. A second one MUST be refused on the server. A record of HR that lies completely outside the
  hours of a shift does not use up that shift (decision of 2026-12-27).
- **FR-038**: The company setting "Several check-ins a day" (off by default) MUST lift FR-037 and the question of FR-040, and nothing else.
- **FR-039**: Check-in MUST be possible only from the minutes of the company setting "Check-in before work" (default 60, 0 to 720) before the start of
  work until the end of work, both ends included. The second schedule of the day (spec 003) counts in the same way.
- **FR-040**: Before a check-out the page MUST ask "Check out now? You cannot check in again today." The question MUST work with the keyboard, in Arabic and
  at 360 px. No location is read before the answer.
- **FR-041**: On a day off, on a public holiday and on a day that is completely covered by approved time off, check-in MUST be refused with a message of its own.
- **FR-042**: Approved time off for a part of the day and an authorization MUST count as follows: work starts with the first and ends with the last hour that
  is left. An absence inside the day changes nothing, and nobody has to check out for it. A pending request changes nothing.
- **FR-043**: An employee with a flexible schedule or without a schedule has no time limit and no day off. FR-037, public holidays and time off for the whole
  day still count.
- **FR-044**: A shift over midnight MUST be one shift and one working day. Daylight saving MUST NOT move a limit.
- **FR-045**: Check-out MUST be possible until the shift of the check-in has ended, however long it is. After that it MUST stay possible until the next check-in
  opens, and at most 16 hours after the check-in or 4 hours after the end of the shift, whichever is later. On the working day itself only both together end it.
  With a flexible schedule, without one, or with days that have no end between them, only the working day and the 16 hours count.
- **FR-046**: After that the attendance counts as left open. The portal MUST say so with its date, MUST refuse a check-out, and MUST accept the check-in of the
  new day. Only that accepted check-in may end the old attendance: with no worked hours, a mark and a note for HR. Odoo's rule of one open attendance stays.
- **FR-047**: HR MUST find these attendances with one filter in Odoo. When HR types the check-out, mark and message MUST disappear.
- **FR-048**: The history MUST show the weeks of the current month that have started, cut at the ends of the month, and the total of the month. `month=previous` is
  the only value of the request that is read. Replaced by decision 23 of spec 019: one week at a time.
- **FR-049**: The page, the card of the dashboard and the server MUST take the state and the reason from one method, so that they never disagree. Without a
  possible check-in there is no button, only the reason.
- **FR-050**: The settings MUST be those of the company of the employee, never those of the session or of the request.

**Fifth round (2026-12-26, C-29 to C-33)**

- **FR-051**: Portal users MUST NOT see "Edit information" on `/my`; internal users keep it. The name in that block MUST be the one of the header. The guard of the
  contact data and the address pages do not change.
- **FR-052**: The messages of an authorization MUST say "authorization", not "time off", after sending, withdrawing, cancelling and a refused creation.
- **FR-053**: The demo MUST give every employee with access 8 paid hours a month by an accrual plan of Odoo, apart from annual leave, without carrying unused hours over. The portal
  MUST hold no number of its own; HR changes them in Odoo.
- **FR-054**: An authorization longer than what is left in its month MUST be refused with the amount that is left. Every pending or approved request of that month counts, also a later one.
- **FR-055**: What is left MUST be shown on the form, after sending and on the page of the request, calculated when the page is drawn and never taken from the request. Another month MUST be
  named; a past month and a type without an allocation MUST show nothing.

### Key Entities

- **Employee**: gets an optional Arabic name, typed by HR.
- **Work location**: gets an optional Arabic name, typed by HR.
- **Department, job**: no change; Odoo already translates their names.

## Success Criteria *(mandatory)*

- **SC-001**: An employee reaches the dashboard with one step, the login, instead of two.
- **SC-002**: "Your logo" appears on no portal page of a logged-in user.
- **SC-003**: With the demo data in Arabic, the five pages of an employee show no English word except brand names, codes and e-mail
  addresses.
- **SC-004**: The dashboard stays within its limit of 80 queries, and the number does not grow with the number of colleagues or records.
- **SC-005**: No person sees data that they could not see before; every security test of release 1.0 stays green.
- **SC-006**: Coverage of each addon stays at 90 % or more.
- **SC-007**: No sequence of requests gives an employee two open attendances, two check-ins on one working day, or worked hours that nobody recorded.

## Decisions

Confirmed by the maintainer on 2026-12-25.

| # | Question | Decision | Not chosen |
|---|---|---|---|
| 1 | Who sees the "no access" message after login? | Only employees without access (Omar). Sara keeps the normal `/my`, where a customer finds invoices and quotations | Everyone without access, Sara too |
| 2 | How do names become Arabic? | HR types an Arabic name; empty shows the normal name | Names stay as they are, or an automatic spelling, which makes mistakes in names |
| 3 | Dark mode | Its own spec after this one: Odoo Community has no dark mode for portal pages, so it touches every page | Part of this spec |
| 4 | Which company does a customer see? (2026-12-26) | The company of the session: Odoo takes it from the companies that the login may use, and its own header shows the logo of the same company. Nothing from the request or from a document chooses it | The company of the last invoice, or of the customer's contact: both could name a company that the login has no right to |
| 5 | Annual and casual leave in the demo | Two balances, 14 and 7 days: together the 21 days of the law, because casual leave counts as part of the annual leave (research D16) | 21 and 7, more than the law gives |
| 6 | Shape of the contract page (2026-12-26, approved by the maintainer after a preview) | One sheet with five numbered parts and a PDF (C-16) | Three cards, no PDF |
| 7 | How the PDF is made | Without a report record in Odoo (research D18) | A record `ir.actions.report` with the check in `_get_report_values` |
| 8 | What is stored for a forgotten check-out (2026-12-26) | A check-out one second after the check-in, Odoo's own mode "Technical", a note: 0 hours until HR types the time (research D24) | Odoo's automatic check-out, which adds hours; a refused check-in; two open attendances; a second table |
| 9 | Partial time off | The working time that is left decides (research D23) | Time off changes nothing |

## Assumptions

- Specs 001 to 006 are merged. Release 1.0 is not tagged, so the manifest version stays `19.0.1.0.0` and no migration script is needed.
- The name of the company in the header stays as it is written in Odoo, in both languages.
- Odoo facts read on 2026-12-25: the login sends portal users to `/my` (`portal/controllers/web.py:18-21`); `hr.department.name` and
  `hr.job.name` are translatable (`hr/models/hr_department.py:19`, `hr_job.py:15`); `hr.employee.name`, `hr.work.location.name` and
  `hr.version.job_title` are not (`hr_employee.py:84`, `hr_work_location.py:13`, `hr_version.py:131`); a custom job title is marked by
  `is_custom_job_title` (`hr_version.py:133`); `res.company.uses_default_logo` exists (`base/models/res_company.py:66`).
- The change of the login and of the controller is `[STRONG]`, and `docs/implementation-guide.md` §7 asks for a final independent review.

## Out of Scope

- Dark mode (C-02).
- A contract to sign, a letter for a bank, and a button for HR that prints the contract of an employee: C-16 is for the employee's own information.
- Overtime requests and correction requests: spec 016. Recorded time is never approved overtime.
- Limits for the kiosk, the systray and HR in the backend: Odoo's own ways stay as they are.
- Real time off types and numbers of days: HR decides them. The demo holds examples only.
- Arabic names of companies, contract types and time off types beyond Odoo's own translations.
- New content on the dashboard, and any page of release 1.1.
- The pictures, the checks by hand and the tag of release 1.0: tasks T019, T031 and T034 to T037 of spec 006, after this spec.

## Related gaps

G-L1-023 (contact data is managed by HR), G-L1-085 (Arabic read by a native speaker), G-L1-128 (link rule), G-L1-129 (hook without a list),
G-L1-130 (card without a work location). See `docs/gaps/`.
