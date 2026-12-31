# Feature Specification: Dark mode of the employee portal

**Feature Branch**: `019-dark-mode`

**Created**: 2026-12-26

**Status**: Built, waiting for the manual check

**Input**: C-02 of the maintainer's list of notes (`C-nn` is the number of a note). It changes D-13 of spec 006 and `docs/design/design-guide.md` §7 ("not in 1.0"). Built on
top of `018-level-1-changes`, which changed the header, the dashboard, the contract page and most styles.

The number 019 only means "the next free number": 007 to 017 belong to releases 1.1 and 1.2.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - My pages follow my phone (Priority: P1)

Mona uses her phone in dark mode. Her portal is dark too, without any setting.

**Acceptance Scenarios**:

1. **Given** the device is in dark mode, **When** Mona opens the dashboard, **Then** page, header, menu, cards, tiles and footer are dark.
2. **Given** the same, **When** she opens My Profile, My Contract, My Department, Attendance, Time Off, a request form, a request, `/my` or
   the page of her password, **Then** each is dark and readable, forms, tables, badges, messages and dialogs included.
3. **Given** JavaScript is off, **Then** the pages still follow the device.
4. **Given** the device is in light mode and she never pressed the button, **Then** the pages look as before.

### User Story 2 - I choose myself (Priority: P1)

In the menu of my account I choose Light, Dark or Auto. Auto follows the device and is the default.

**Acceptance Scenarios**:

1. **Given** a light page, **When** Mona chooses Dark, **Then** the page is dark at once, and stays dark on the next pages and after she
   closes the browser.
2. **Given** she chose light on a dark phone, **When** a page loads, **Then** it is never dark for a moment first.
3. **Given** she chooses Auto again, **Then** the page follows the device.
4. **Given** a screen reader, **Then** each choice has a name and says whether it is chosen.
5. **Given** a keyboard only, **Then** the menu opens and each choice is reached, shows where the focus is and is chosen.
6. **Given** the browser blocks its storage, **Then** a choice still changes the page that is open.

### User Story 4 - A calm header and footer (Priority: P1)

The maintainer tried dark mode and chose design A on 2026-12-27. The header holds the company on one side and one round button on the
other; everything about the account is in the menu under it.

**Acceptance Scenarios**:

1. **Given** Mona, **When** a page loads, **Then** the header shows the company and one round button with her photo or an icon: no name,
   no caret, no button of its own for dark mode.
2. **Given** she opens the menu, **Then** it holds, in order: her name with the job title in small text (not a link); My Profile; Password;
   a line; Language; Appearance; a line; Log out. My Profile, Password and Log out are plain rows: icon and text, no border and no box, a
   soft background on hover and a ring on focus. Only Language and Appearance are segmented controls; the chosen part has a check mark and
   bold text, not only another colour.
3. **Given** Omar (employee without access) or Sara (customer), **Then** the same button, and Odoo's menu with Addresses and Connection &
   Security as before, plus Language. No name line and no Appearance.
4. **Given** a logged-in portal user, **Then** the footer is one centred line, "© company · Powered by Odoo", with no language there.
5. **Given** a visitor (login, reset password), **Then** the footer keeps the language, because there is no menu.
6. **Given** a phone at 360 px, **Then** the menu fits without sideways scrolling, left to right and right to left.

### User Story 3 - Nobody else is affected (Priority: P1)

**Acceptance Scenarios**:

1. **Given** Sara (customer), Omar (employee without access), Karim (internal user) or a visitor who is not logged in, **Then** no page is
   dark and no menu holds Appearance.
2. **Given** Mona downloads her contract as PDF, or prints a page, **Then** it is light.

## Scope: where dark mode applies

| Page | Dark |
|---|---|
| `/my/ess` and every page below it that our templates draw | yes |
| `/my`, `/my/home`, `/my/security` (opened from the menu under the name) | yes |
| Login, sign up, reset password, two factor | no: the person is not known yet |
| Other pages of Odoo (`/my/account`, `/my/addresses`, documents of other apps), error pages | no |
| Backend (`/odoo`), emails, the contract PDF, printing | no |
| Any page that the `website` app draws | no: the theme of the website owns its colours |

"Yes" holds only for a portal user who is an employee with access, the same persons who get our menu. Dark is never half applied: a page
either has Appearance in its menu and both modes, or it stays light.

The round button, its menu and the one-line footer are for every logged-in **portal** user, on every page Odoo draws for them, dark or not.
Internal users, visitors and pages drawn by `website` keep the header and footer they had.

## Requirements *(mandatory)*

- **FR-001**: Dark mode MUST apply to the pages marked "yes" above, for a portal employee with access, and to them only.
- **FR-002**: Every other page and person MUST stay light, with no Appearance choice and no script of ours.
- **FR-003**: Without a stored choice a page MUST follow `prefers-color-scheme`, with and without JavaScript.
- **FR-004**: On the pages of dark mode the menu of the account MUST hold Appearance: Light, Dark, Auto, each with a name for screen
  readers in English and Arabic and its state (`aria-checked`), usable by keyboard, at least 44 px high. Without JavaScript it is not shown.
- **FR-005**: Light and Dark MUST be remembered in the browser (`localStorage`, key `hpe_theme`, values `light` or `dark`). Auto removes
  the value; a missing or any other value means Auto. Nothing is sent to the server or stored in the database.
- **FR-006**: A stored choice MUST be applied before the content of the page is drawn.
- **FR-007**: Colours MUST come from one set of variables with a light and a dark value. No style or template of the three addons holds a
  colour of its own outside the theme file.
- **FR-008**: In both modes text MUST reach a contrast of 4.5:1, status badges included, and the edges of form fields and every focus ring
  3:1 against what is around them (WCAG 2.1 AA).
- **FR-009**: No information MUST be given by colour alone. Logical properties and classes only, as before.
- **FR-010**: The contract PDF and printed pages MUST stay light.
- **FR-011**: The pages of attendance, with the check-out dialog of spec 018, MUST be readable in dark mode (checked after 018 is merged).

- **FR-012**: For a portal user the header MUST hold one round button of at least 44 px for the menu, with the photo (our pages) or an
  icon, named "My account" / "حسابي", with `aria-expanded`; no name, no caret, no other button.
- **FR-013**: The menu MUST be as User Story 4 says. The job title shown is the own one, read for the logged-in employee only.
- **FR-014**: Language MUST use Odoo's own list of languages and its own links (the same page after the switch), with no list of ours; it
  is hidden with one language. Two or three languages are a segmented control, more are a list.
- **FR-015**: The footer of a logged-in portal user MUST be one centred line with the company and Odoo's own "Powered by Odoo", with no
  language. The footer of visitors, internal users and pages of `website` MUST be as before.
- **FR-016**: The menu MUST fit at 360 px in both directions.

## Success Criteria *(mandatory)*

- **SC-001**: Every colour pair of the contrast table in `research.md` reaches its ratio in light and in dark, calculated by a test.
- **SC-002**: No page outside the scope table turns dark: no marker, no Appearance, no script of dark mode.
- **SC-003**: Pictures of the pages in light and dark, English and Arabic, on a desktop and at 360 px show no unreadable part.
- **SC-004**: Dark mode adds no database query; the job title of the menu adds one.

## Edge cases

- A logo of a company is made for white paper: in dark it sits on a light backing, so a dark logo stays visible.
- The user chose dark, then access is revoked: the next page is light and has no Appearance; the stored choice stays in the browser.
- Two tabs: the other tab takes the choice at its next page.
- A browser without `:has()` (older than 2023): pages stay light.

## Decisions

| # | Decision | Chosen | Not chosen |
|---|---|---|---|
| 1 | Pages outside our scope | stay light (safest) | dark everywhere in the portal |
| 2 | `website` installed | no dark mode on the pages it draws | dark on top of the theme of the website |
| 3 | The choice | Light, Dark, Auto in the menu (design A, the maintainer, 2026-12-27) | the button of the header with two states (built first, replaced) |
| 4 | Where the choice is kept | the browser | a field of the user (a write route and a database change) |
| 5 | Field edges in light mode | darker than Odoo's, on our pages only, to reach 3:1 | Odoo's light grey edge (1.3:1) |
| 6 | Other changes of light mode, on the same pages | a 2 px focus outline on buttons and fields; the language button of the footer takes the text colour, not Odoo's light orange (2.2:1) | leaving them below AA |
| 7 | Photo on the round button | on our pages; an icon on other pages, as spec 018 did (the photo costs 5 queries) | the photo everywhere |
| 8 | Internal users on portal pages | keep Odoo's header, menu and footer of before | the new menu for them too |
| 9 | Appearance on a page that stays light (`/my/account`, 404) | not shown: the choice would change nothing there | shown everywhere |
| 10 | Names of the languages | Odoo's own ("English (US)") | short names of ours |
| 11 | A choice in the menu | the menu stays open | it closes after each press |
| 12 | The welcome line of the dashboard | the job only (the maintainer, 2026-12-27); the department has a page of its own | job and department, as in FR-026 of spec 018 |
| 13 | The company in the welcome box | not shown (the maintainer, 2026-12-27): the header names it. Replaces FR-026 of spec 018 | a line of its own |
| 14 | When a balance goes down | when the request is approved (the maintainer, 2026-12-27); the pending amount stands below it, and the form shows what can still be requested. Replaces a part of FR-002 and FR-018 of spec 005 | when it is sent |
| 15 | Time off on a day with attendance | it cannot cover time already worked (the maintainer, 2026-12-27): a full day is refused after a check-in, half a day only when at least 15 minutes were worked in that half. The second half can be asked for before it begins. HR sees a warning and decides; nothing is changed by itself | accepting it and correcting later; closing the attendance by itself |
| 16 | When an authorization can start | at least one hour after the request (the maintainer, 2026-12-27), a company setting from 0 to 24 hours; never in the past | today's rule: any time, also last week |
| 17 | Half days in the demo | casual and sick leave too, because an emergency or an illness can begin during the day; annual leave stays in full days | full days only |
| 18 | Days on which time off can start | not a day that has passed, and today only while at least 3 hours of the working day are left (the maintainer, 2026-12-27), a company setting from 0 to 24 hours; half days too. These days are closed in the calendar; no text on the form explains it. Replaces the answer A of G-L1-064 | a message after sending only; a line on the form (built, then removed by the maintainer) |
| 19 | Sick leave of past days | allowed up to 7 days ago in the demo (the maintainer, 2026-12-27), because who is ill often cannot ask on the same day, and a document is required. A number on each time off type, 0 by default, set by HR | only through HR; one number for all types |
| 20 | The attached document on the page of a request | its name opens the file in a new tab (the maintainer, 2026-12-27), by a route that checks the owner and the file. Replaces the answer A of G-L1-066 for time off | the name only |
| 21 | A request for days that had passed when it was made | HR sees a yellow label "Past days" in the list and on the cards, where a request is approved without opening it, and the dates in a warning on the form (the maintainer, 2026-12-27); for every type and also for requests made in Odoo | sick leave only; the dates only |
| 22 | How many apps people see | one (the maintainer, 2026-12-30): the addon `hr_portal_eg_suite` has no code and installs the others; release 1.1 adds its addons to it | three apps; one addon with all the code |
| 23 | The history on the attendance page | one whole week at a time, by two buttons or a swipe (the maintainer, 2026-12-30), back to the week with the first day of last month; a week over two months is named after its middle day. Every day up to today has a line: attendance, approved time off or a public holiday by name, or no attendance; a day off of the schedule only when the employee worked. The days are shown before the first check-in too (the maintainer, 2026-12-30). A request that waits is not shown. Replaces FR-048 and D27 of spec 018 | tabs for the weeks of one month, a button for the other month, only days with attendance |
| 24 | The way back from a form | a round arrow beside the title, with the name "Back" for screen readers (the maintainer, 2026-12-30) | a link beside "Send request" |
| 25 | The font of right-to-left pages | Cairo, weight 500, titles 700 (the maintainer, 2026-12-30), from the addon and not from Google; SIL Open Font License. The Arabic contract PDF has it too. English pages stay | the font of the device; Tajawal; IBM Plex Sans Arabic |
| 26 | Work locations in several companies | HR sees and changes the locations of the own companies only (the maintainer, 2026-12-30): a rule for the portal officers. An HR manager without the portal group keeps Odoo's own rights | all locations, as Odoo |
| 27 | Who reads latitude and longitude | HR officers (`hr.group_hr_user`) only (the maintainer, 2026-12-30); names stay readable for every internal user, as in Odoo | every internal user |
| 28 | Withdrawing a request for past days | possible for a type with past days (sick leave) until somebody approves it (the maintainer, 2026-12-30). Odoo lets only HR delete such a request, so the portal does it after its own checks | only through HR |
| 29 | An authorization that nobody approved | closed at the end of its day by a job that runs every hour (the maintainer, 2026-12-30): state cancelled, "Closed without an answer" for the employee, the reason in the messages; its hours come back | one hour after its start (built first: a manager who answers late could not approve it any more); pending for ever |
| 30 | The days of an authorization | today and the next working day, in the form and on the server (the maintainer, 2026-12-30): a company setting from 0 (today only) to 20 working days; days off and public holidays are not counted. Time off can still be asked for months ahead | up to a year ahead; the current month |
| 31 | An authorization outside the hours of a new schedule | refused, also when it was approved, with the reason for the employee and HR (the maintainer, 2026-12-30). It counts as outside when it has less working time than before. The same for time off on a day that has no work any more | stays approved in time without work |
| 32 | Half a day when a new schedule starts | Odoo moves it to the new hours; the employee and HR see the hours before and after (the maintainer, 2026-12-30). A full day moves without a message | moved without a word |
| 33 | New hours typed into the schedule in use | nothing happens to requests, and old days show the new hours, as in Odoo; the guide for HR says to make a new schedule with a start date (C-55) | watching every change of a schedule |
| 34 | Cancelling an approved request | until it starts, by the hour | until the end of its first day: hours came back after they were used |
| 35 | Authorizations in one day | one (the maintainer, 2026-12-30) | several, each up to the longest one: three made a day off |
| 36 | A request for days off that nobody answered | closed at the end of its last day, as an authorization (the maintainer, 2026-12-30); with several days the approver has time until the last one. Not when it has a first approval, not for a type with past days (sick and casual leave), not when it was made after its days, and not when it ended more than 7 days ago. The employee can withdraw a request without an approval at any time | waits for ever and keeps its days out of the balance |
| 37 | Past days of the demo | casual leave 2, sick leave 7; HR records earlier ones (the maintainer, 2026-12-30) | casual leave 0; sick leave 14 |
| 38 | Maternity and Hajj leave of the demo | need an allocation, so only entitled employees see them | offered to everybody |
| 39 | How long positions are kept | 180 days by default, a company setting (the maintainer, 2026-12-30) | for ever |
| 40 | The message about a forgotten check-out | until the end of the next month | for ever, also when HR leaves the day without hours |
| 41 | Check-out away from the work location | accepted and marked "Off-site check-out" for the employee and HR (first "External work", which looked like a name for the location of the check-in), with the distance to the nearest location (the maintainer, 2026-12-30). A weak position near the location is still refused, and so is a check-in from outside | refused: a day that ended at a customer had 0 hours until HR corrected it |
| 42 | New hours for many employees | one window: schedule, first day, last day, and all employees, departments or chosen ones (the maintainer, 2026-12-30: release 1.0 should not go out without it). Each employee is changed by itself, so one that fails is named and does not stop the others | by hand on each employee, twice for Ramadan; release 1.1 |
| 43 | Time off over the first day of new hours | one request for each schedule, with the same status and documents; the old one is refused and says why | as Odoo: with two schedules in one contract it stops with an error, so this employee could not get the new hours |
| 44 | Totals on the attendance page | only the total of each week, below its days (the maintainer, 2026-12-31): the hours of today are in the table of today, and an employee with a fixed salary needs the days, not a sum of the month. HR has all hours in Odoo | two cards, "Today" and the month, with hours that did not say what they are |
| 45 | A weak position far from every location | the message says the distance when the employee is outside even with the error of the reading (the maintainer, 2026-12-31); near the location it says that the reading is weak | always the weak reading first: "move to an open area" does not help 21 km away |
| 46 | A withdrawn request | stays in the lists as "Withdrawn", in Odoo as cancelled with this label and a note (the maintainer, 2026-12-31); it takes nothing from the balance, and the same days can be asked for again. Its files are deleted. A second click gets the same answer | deleted, as Odoo does |
| 47 | The days of an authorization in words | "today or tomorrow" when both are possible, else the next working day by name; the date only when a company allows more days (the maintainer, 2026-12-31) | always "until" and a date |
| 48 | The place of work in My Profile | the main work location, as in My Contract (the maintainer, 2026-12-31); the other allowed locations are on the attendance page | not shown |

## Out of scope

The backend of Odoo, emails, the PDF, pages of other apps, a setting for the company.
