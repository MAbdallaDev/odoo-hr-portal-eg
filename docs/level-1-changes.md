# Level 1: change list after the first use

What the maintainer wants to change after using level 1 by hand. It is a list, not a spec. [Spec 018](../specs/018-level-1-changes/spec.md) built
all of it on its own branch, except dark mode (C-02), which [spec 019](../specs/019-dark-mode/spec.md) built. The column "Today" is the state before spec 018. New notes get the next number.

Status: **open** (not in a spec yet), **in 018** (being built), **later**, **done**.

## Design and navigation (notes of 2026-12-25)

| # | Wanted | Today | Notes | Status |
|---|---|---|---|---|
| C-01 | The header of the agreed mockup: company logo **and** company name | Only the logo. A company without a logo shows Odoo's placeholder "Your logo" | `docs/design/portal-level-1.html` shows both. Without a logo: the initials and the name of the company. The other portal pages (`/my`, account) need the same header; our style covers only pages with `o_hpe_page` | done |
| C-02 | Dark mode | Only a preview in the mockup; `design-guide.md` §7 and D-13 of spec 006 say "not in 1.0" | Changes that decision. Built in spec 019. Odoo Community has no dark mode for portal pages, so every colour of our pages, and Odoo's header, forms and messages on them, need a dark value. Largest item of this list | done (spec 019) |
| C-03 | "Addresses" and "Connection & Security" are not on the first page; they are reached from the account menu | Both cards are on `/my` | Menu under the user name: My profile, Password, Log out. Employees need no "Addresses": HR manages their contact data (G-L1-023). Keep `/my/security` reachable, because it is the only place to change the password | done |
| C-04 | An employee with portal access lands on `/my/ess` right after the login | Lands on `/my` and has to press "Employee Self-Service" | Odoo sends portal users to `/my` in `_login_redirect` (`portal/controllers/web.py:18-21`). Keep an explicit `redirect=`. Touches the login: `[STRONG]` | done |
| C-05 | A person without access sees a clear message after the login | The message appears only when they open `/my/ess` | Two cases: an employee without the flag (Omar), and a customer (Sara), who may use `/my` for quotations and invoices | done |

## Translation of data

`docs/translation-glossary.md` covers the texts of the screens. Its section "Translated data", written for C-06 to C-09, says which names have an
Arabic text and who writes it. Names of companies stay as they are.

| # | Wanted in Arabic | Today | Notes | Status |
|---|---|---|---|---|
| C-06 | Department ("Sales") | English | Odoo can translate `hr.department.name` (`hr/models/hr_department.py:19`): only the Arabic value is missing in the demo data | done |
| C-07 | Job ("Sales Representative") | English | `hr.job.name` can be translated (`hr/models/hr_job.py:15`), but our pages show `job_title`, a plain text (`hr/models/hr_version.py:131`). Show the name of the job unless HR wrote a custom title | done |
| C-08 | Work location ("Cairo HQ": المقر الرئيسي بالقاهرة) | English | `hr.work.location.name` cannot be translated (`hr/models/hr_work_location.py:13`): needs a field for the Arabic name or a translatable field | done |
| C-09 | Name of the person | English | `hr.employee.name` cannot be translated (`hr/models/hr_employee.py:84`), and a machine must not guess the spelling: needs a field "Arabic name" that HR fills in; empty shows the normal name | done |

## Left over from the review of spec 006

| # | Change | Where | Status |
|---|---|---|---|
| C-10 | (G-L1-128) The link filter of cards and tiles also refuses a backslash, `%2e` and a final `/..` | `_hpe_is_own_url` in `hr_portal_eg/controllers/portal.py` | done |
| C-11 | (G-L1-129) A hook that does not return a list is treated as a failed hook, not as HTTP 500 | `_hpe_clean_cards`, `_hpe_clean_tiles` in the same file | done |
| C-12 | (G-L1-130) "Tap to check in" is not shown to an employee without an allowed work location | `_hpe_attendance_status_card` in `hr_portal_eg_attendance/models/hr_employee.py` | done |
| C-13 | The quickstarts of specs 004 and 006 name the menu in full: Employees > Employee Portal | `specs/004-geofenced-attendance/quickstart.md`, `specs/006-dashboard-release-1-0/quickstart.md` | done |

C-10 and C-11 change a controller: `docs/implementation-guide.md` §7 then asks for a final independent review.

## Notes of 2026-12-26, after the build of spec 018

Same branch, `018-level-1-changes`. "Today" is what the code and the demo database show.

| # | Wanted | Today | Notes | Status |
|---|---|---|---|---|
| C-14 | Every portal user sees the header with the company. Nobody sees the cards Addresses and Connection & Security on `/my`: Omar and Sara reach them from the menu under the name, as employees with access do | Only employees get the header; Sara, a customer, sees "Your logo" and Odoo's own header. Omar and Sara see both cards | Changes FR-006, FR-009 and SC-002 of spec 018. Decided 2026-12-26: the "no access" message stays for employees like Omar only; a customer keeps her addresses, because invoices use them | done |
| C-15 | The line under the name on the dashboard is in the right order in Arabic | Job, department and company stand in one line; an English company name between Arabic words looks reversed | `portal_hpe_dashboard`, `o_hpe_welcome_job`: for example the company on a line of its own | done |
| C-16 | My Contract is one page in the shape of a contract, with a button that downloads it as PDF | Three cards in two columns, no PDF | Approved 2026-12-26 after a preview: one sheet with five numbered parts, the wage only under `hpe_show_wage`, a note that it does not replace the signed contract. The PDF has no report record in Odoo, so the generic `/report/...` routes cannot print it; the model checks the owner (rule 10). `[STRONG]` | done |
| C-17 | The working week begins on Sunday | Monday first: `_hpe_schedule_rows` sorts by Odoo's number of the day, and 0 is Monday | Take the first day of the week from the language: Saturday in Arabic, Sunday in English. With Friday and Saturday off, Sunday is the first row in both | done |
| C-18 | A short list of time off types: annual (سنوية), casual (عارضة), sick (مرضية), unpaid (بدون أجر), maternity (وضع), Hajj (حج), bereavement (وفاة), and the authorization (إذن) | `hr_holidays` demo data brings about 75 types of many countries, all marked for the portal; there is no casual leave, and Mostafa has no annual balance | Demo data and documentation; HR decides the real types and days. Decided 2026-12-26: this list; annual and casual have separate balances, because Odoo has no shared one | done |
| C-19 | The type "Authorization" and the durations are Arabic on Arabic pages | "Authorization" has no Arabic name in the demo data. "0.5 days" and "1:30 hours" come from `hr.leave.duration_display`, a stored text in the language of the moment it was computed | Build the duration text from the numbers when the page is shown. Also check "0.5 أيام" in the form | done |
| C-20 | A refused overlap says what is in the way: an authorization or a time off, its date and, for an authorization, its hours | "You already have time off on some of these days", also for one morning blocked by an authorization | `_hpe_leave_check_overlap` uses only the truth of Odoo's warning. The new text names only requests of the employee | done |
| C-21 | The demo company has the wave logo of the mockup | "NH": no logo is set, so the header shows the initials | Demo data only (`docs/design/portal-level-1.html`). A company without a logo keeps its initials | done |
| C-22 | The name in the header is Arabic for an employee without access too | "Omar Nabil" on an Arabic page, although his employee record has عمر نبيل: `portal_hpe_user_menu` uses the Arabic name only for employees with access | A customer has no employee record, so her name stays as typed | done |
| C-23 | A demo work location in Minya, so that check-in can be tried from there | Cairo HQ, Alexandria Branch and Riyadh Office only | "Minya Branch" (فرع المنيا), a public point in the city centre, radius 5000 m and accuracy 500 m, the largest allowed values: a laptop has no GPS. Allowed for Mostafa next to Cairo HQ | done |

## Attendance rules, decided on 2026-12-26 after the first check-in

The maintainer tried the check-in and agreed to these rules. Built as the fourth round of spec 018 (US9 to US11, T050 to T060, 2026-12-27).

| # | Wanted | Status |
|---|---|---|
| C-24 | One check-in and one check-out per day, the employee's day in their timezone. Before the check-out the page asks: "Check out now? You cannot check in again today." A second check-in on the same day is refused with a clear message. A company setting allows several a day, off by default. HR corrects mistakes in Odoo; the correction request is spec 016 | done |
| C-25 | Check-in only from 60 minutes before the start of work until the end of work, on a working day. The 60 minutes are a company setting. When the day has two allowed schedules, both count. A late employee can still check in. On days off, public holidays included, it is refused with a clear message, and HR records such work in Odoo. Check-out has no limit at the end of the day, because of overtime; recorded time is not approved overtime | done |
| C-26 | The history shows the weeks of the current month that have started, not the last 4 weeks, with a total for the month, and a button for the previous month | done |
| C-27 | An attendance left open from an earlier day is not closed by the portal. The employee sees "You did not check out on (date). Please contact HR" and can still check in for the new day; HR completes the old one. Open technical question: Odoo allows one open attendance per employee, so the plan must find a safe way (Odoo's own automatic check-out is one candidate) and say what is stored for the old day. Answer: research D24 of spec 018, option F: when the next check-in is accepted, the old day ends with 0 hours and a mark until HR enters the real time (confirmed by the maintainer, 2026-12-26) | done |
| C-28 | Cases that the plan of these rules must settle and write down: an approved authorization during the day (no check-out needed), approved time off for a full or half day, flexible schedules and employees without a schedule, shifts over midnight, and what the dashboard card says in each state | done |

After the independent review (2026-12-27): a check-out is always possible until the own shift has ended, also for shifts of 16 hours or more and around the clock; and a record that HR
enters outside the hours of a shift does not use up that shift.

## Notes of 2026-12-26, after trying the demo

Built as the fifth round of spec 018 (US12, T063 to T068, 2026-12-27). C-31 needed no code.

| # | Wanted | Today | Decision | Status |
|---|---|---|---|---|
| C-29 | On `/my` portal users see no "Edit information" link; the name in that block is Arabic on Arabic pages | Omar and Sara see the link to `/my/account`; the block shows "Omar Nabil" | They reach the same data by "Addresses" in the menu under the name, which keeps working for Sara. The guard of the contact data stays | done |
| C-30 | After sending an authorization: "Your authorization request was submitted." / "تم إرسال طلب الإذن." | The text for time off (`time_off_submitted`) | Withdraw, cancel, errors and titles of the same flow are checked too. The Arabic word stays "إذن" | done |
| C-31 | "Refuse" on an approved request in the backend | Odoo shows it to HR | Nothing to build: it is Odoo's own way for HR to undo an approval | decided |
| C-32 | Authorizations have a paid quota of their own: 8 hours a month, unused hours not carried over, at most 3 hours each. Not taken from annual leave. Used up: the portal refuses, says how much is left, and the employee can ask for normal leave | The demo type needs no allocation, so there is no limit | Odoo's allocation with an accrual plan; HR can change the numbers; no limit engine of our own (FR-024 of spec 005). Reason: Law 14/2025 as published on Arabic Wikisource has no rule on short permissions, so companies set it in their own rules; 8 hours a month are 12 days a year and would leave 2 of the 14 annual days of the demo | done |
| C-33 | The employee sees what is left this month: on the form, in the message after sending ("تم إرسال طلب الإذن. المتبقي لك هذا الشهر: 5 ساعات.") and on the page of the request | Only a balance on the form | Pending requests count as used. A later month is named, never called "this month". Without an allocation nothing is shown | done |

## Notes of 2026-12-27, after trying dark mode

Built in [spec 019](../specs/019-dark-mode/spec.md) (decisions 7 to 12, tasks T011 to T016).

| # | Wanted | Today | Decision | Status |
|---|---|---|---|---|
| C-34 | The header menu in one design (design A) | A button for dark mode in the header, the name with a caret, the language in the footer | One round button "My account"; its menu has the name and job, My Profile, Password, Language, Appearance (Light, Dark, Auto) and Log out. Omar and Sara have the same button with Odoo's menu and Language | done |
| C-35 | A footer of one line | Two blocks, with the language | "© company · Powered by Odoo" for a portal user; visitors keep the language in the footer | done |
| C-36 | The welcome line without the department | Job, department and company | The job only, and the company in its own line | done |
| C-37 | The demo location is called "Minya" (المنيا) | "Minya Branch" (فرع المنيا), from C-23 | Only the name; radius and accuracy stay | done |
| C-38 | The welcome box without the company | The company under the job, and in the header above it | The header names it on every page | done |
| C-39 | A balance is reduced when a request is approved, not when it is sent | Pending requests were taken off at once: 14 days became 9 | The cards show 14 days and "5 days pending approval"; the form shows what can still be requested (9), because Odoo refuses the same days twice. "Left this month" of an authorization still counts pending requests (C-33) | done |
| C-40 | Clear rules for time off on a day with attendance | A full day was accepted after hours of work; after the approval the same hours counted as work and as time off | Time off cannot cover time already worked. The second half can be asked for before it begins. HR sees a warning on a waiting request and decides | done |
| C-41 | An authorization starts at least one hour after the request | Accepted for hours that were over, also of last week | One hour, a company setting; never in the past | done |
| C-42 | Casual and sick leave as half a day | Full days only in the demo | An emergency or an illness can begin during the day. Annual leave stays in full days | done |
| C-43 | Closed days in the calendar | Past days could be requested, and today at any hour | Past days are closed; today closes when less than 3 hours of work are left (a company setting), half days too | done |
| C-44 | Sick leave for past days | Closed by C-43 | A number of past days on each time off type: 7 for sick leave in the demo, 0 for the others. The line on the form about today is removed | done |
| C-45 | The document attached to a request can be opened on the portal | Only its name was shown | The name opens the file in a new tab; only own files of own requests | done |
| C-46 | Who approves sees that a request is for past days | Only the dates | A label "Past days" in the list and on the cards, and a warning with the dates on the form | done |
| C-47 | The project is one app, not three | Three addons, none marked as an app | `hr_portal_eg_suite` installs all of them and is the only app; level 2 becomes an update of it | done |
| C-48 | A plain message when time off is refused because of attendance | "Time off cannot cover time that you worked. Please choose another time or contact HR." | "You have attendance on (date). You cannot request a full day of time off when you have already checked in." Half a day has its own sentence; the rule of C-40 stays | done |
| C-49 | The history of attendance is easier to read | Tabs for the weeks of a month; days without attendance were missing | One week at a time, with a button on both sides and a swipe: "This week", "Last week", "Third week of December". Every day has a line: the hours, the name of the approved time off or holiday, or "No attendance". Days off, such as Friday and Saturday, are left out, except when the employee worked | done |
| C-50 | The way back is above the form | "Back" beside "Send request" | A round arrow beside the title, like the one of the weeks, on the two forms and on the page of one request | done |
| C-51 | Another Arabic font, a little bolder | The font of the device: Segoe UI on Windows, another one on each phone | Three were compared on the contract and attendance pages: Tajawal, Cairo, IBM Plex Sans Arabic. Cairo was chosen; the files are in the addon, normal text has the weight 500, titles 700 | done |
| C-52 | The PDF of the contract in Cairo too | Noto Sans | The font is inside the document, in Arabic only, because the PDF engine loads nothing | done |
| C-53 | After the check-out the page does not say "Not checked in" | "Not checked in" above "You already checked in and out today" | The heading says the same as the card of the dashboard: "Checked out at 16:03", "Day off", "Public holiday", "Time off" | done |
| C-54 | Findings of the two testers of 2026-12-30 (employee and HR), the small ones | See the next column | The second page of the requests opens; a form is sent once on a double click; no script error on the attendance page; the balance card stays when every day is pending; "Has attendance" in the list and on the cards of HR; half a day of time off says which half; the list of requests shows the half or the hours; every page has a title and a language; distances in km; one date in the warning for one past day; small texts | done |
| C-55 | Findings of the same day that change a rule | New hours typed into a schedule in use change past days in the list (F-9). A new schedule from a date does not (tested) | Left as in Odoo; the README tells HR to make a new schedule with a start date (decision 33) | done |
| C-56 | The maintainer's answers of 2026-12-30 to the other findings | HR changes work locations of every company; internal users read coordinates; a pending sick request for past days stays; "Not needed" as a balance; last month's total under every week | Own companies only; HR only; it can be withdrawn; no balance field for a type without a balance; the line is gone | done |
| C-57 | Authorizations are for the next days, and one without an answer is closed (F-6) | Up to a year ahead; pending for ever, and its hours are missing in later months | Today and the next working day, a company setting; closed at the end of its day, and the hours come back | done |
| C-58 | A new working schedule, such as the hours of Ramadan | An approved authorization stayed outside the working hours; half a day moved without a word | The authorization is refused with the reason; half a day says its hours before and after; the README has the steps for HR | done |
| C-59 | Review of the business rules | An authorization could be cancelled after it was used and split to fill a day; a request without an answer waited for ever; casual leave not for yesterday; a day that ended at a customer had no hours; positions kept for ever | Decisions 34 to 41 of spec 019 | done |
| C-60 | The hours of Ramadan for the whole company | One employee at a time | "Change Working Hours" in the menu of the portal: one window for all employees, with the last day | done |
| C-61 | The days are on the attendance page before the first check-in | "No attendance yet" until the first check-in, then all the days at once | The days are always there. "No attendance yet" only for somebody whose first day is a day off | done |
| C-62 | The question before a check-out says when an authorization needs none | "For an authorization you do not need to check out": wrong for one at the end of the day, after which nobody comes back | "If you are out on an authorization and will come back today, do not check out." | done |
| C-63 | A location older than two minutes is refused with words that say what happened | "Your location is too old. Please try again." reads as if the place itself were wrong | "Your device sent an old reading of your location, so nothing was recorded. Please try again." The limit of two minutes stays | done |
| C-64 | No cards with hours on the attendance page | "Today 0:25" and "December 2026 0:25": not clear, and the first is in the table below | Both removed; each week keeps its total | done |
| C-65 | A check-out away from the work location says that it is the check-out | "External work" beside the location of the check-in: reads as one thing | "Off-site check-out" (انصراف من خارج الموقع) for the employee and HR | done |
| C-66 | A weak location reading: clear words, and only for somebody who can be at the location | "Not accurate enough (150 m, maximum 50 m)" also 21 km away; the bigger number looks like the better one | "The reading of your location is weak and may be wrong by about 150 m. At most 50 m is allowed." Surely outside, also with the error of the reading: the distance | done |
| C-67 | A withdrawn request stays in the lists | It was deleted, as in Odoo: nobody could see that there had been a request | "Withdrawn" (مسحوب) for the employee and in Odoo, with a note. Its files are deleted: they can be medical, and nobody needs them | done |
| C-68 | The words of the authorization form | "Until 31/12/2026", "From 1 to 3 hours" | "For today or tomorrow only", or the next working day by name; "From 1 hour to 3 hours" (أقل مدة: ساعة واحدة، وأقصى مدة: 3 ساعات) | done |
| C-69 | The work location in My Profile | Only in My Contract | A line under the department: the main work location | done |
| C-70 | The demo shows maternity and Hajj leave | Nobody had an allocation, so nobody could see these types | An allocation of maternity leave for Mona and of Hajj leave for Mostafa | done |
| C-71 | The Arabic of the result of "Change Working Hours" | Two lines that did not say whom they count | Each line begins with the employees it counts | done |

## Order

1. Spec 006 is merged without the pictures (2026-12-25); T019, T037, T031, T034 and T035 stay open.
2. Spec 018 is written and its three decisions are confirmed (2026-12-25). Its plan and tasks are
   written (2026-12-25): 31 tasks in `specs/018-level-1-changes/tasks.md`.
3. They are built (2026-12-26), and so is the second round, C-14, C-15 and C-17 to C-23 (T032 to T043). Next: the independent review of the
   second round and the check by hand (T044, T030 of spec 018), then make the pictures (T019, T037), the checks by hand (T034, T035), the last
   gate (T031) and the tag `v1.0.0` (T036): almost every page changes, so doing these before would mean doing them twice.
4. C-16, the contract page and its PDF, was the third round (T045 to T049), built on 2026-12-26. The review and the pictures come after it.
5. The attendance rules C-24 to C-28 were the fourth round and the notes C-29 to C-33 the fifth (T050 to T068), built on 2026-12-27; T061 and T062
   closed both. Next: the independent review of rounds two to five (T044) in a fresh session, the merge into the branch of dark mode (C-02), and the
   check by hand of the maintainer (T030).
6. Dark mode (C-02) and the notes C-34 to C-36 are spec 019; spec 018 was merged into its branch on 2026-12-27. Left: the fixes of the review,
   the final gate (T010 of spec 019) and the check by hand (T006).
