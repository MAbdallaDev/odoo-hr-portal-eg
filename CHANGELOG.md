# Changelog

All notable changes to the addons of this repository are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow Odoo's module
numbering: `19.0.x.y.z` in the manifest, tagged `vx.y.z` in git.

## [Unreleased]

## [1.0.2] - 2027-01-02

The store pages and the icon of the app only; the code is the same. The four addons have the manifest version `19.0.1.0.2`.

### Changed

- `hr_portal_eg_suite`: a new icon, the card of an employee. The old one, a phone with a map pin, spoke only of attendance.

### Fixed

- The links under "Support and author" on the store pages: the store turns a link to another site into plain text, so "LinkedIn" and
  "portfolio" led nowhere. The pages now show the addresses themselves, and the README has the same links.

## [1.0.1] - 2027-01-01

New names and pages on the Odoo Apps Store, and one correction in the code: the monthly balance of authorizations. The four addons have
the manifest version `19.0.1.0.1`.

### Changed

- The app is now named "Employee Self-Service (ESS) HR Portal", and the others "ESS HR Portal: Core", "Attendance" and "Time Off":
  "Egypt" left the names, because the app is for companies in any country. The technical names stay the same.

### Fixed

- `hr_portal_eg_leave`: the monthly balance of authorizations stays the same when the working hours per day change. Odoo worked out the cap
  and the used hours with the schedule of the new month, so 8 hours a month became 10:40 in Ramadan (6 hours a day), 5:20 with a shift of 12
  hours and 2:40 with a schedule of 24 hours, and the portal accepted or refused requests by that number. The screens of Odoo have the same
  right number. Only balances in hours with an accrual plan change (G-L1-152).
- A balance that was wrong before this update is right from the first day of the next month. One case takes longer: the balance was too small,
  and the employee had already used more hours since the start of the allocation than its total. Then HR opens the allocation and sets its
  hours to the used hours plus the hours of one month.
- The title of the store pages was invisible and their pictures had different sizes: the store removes `background` and `flex` from a
  page. The pages now use dark text and columns of Bootstrap, and a test refuses CSS that the store removes.
- Pictures of the store pages: a login that is an email address, the address of the demo company, a whole column title "Off-site
  check-out", and a request that does not cover a public holiday.

### Added

- The store page of `hr_portal_eg_suite`: the app is for any company, with full Arabic; how it was tested, Odoo.sh included; answers to
  six questions; and pictures of My Department and of an authorization.
- The store pages of the four addons: links for support and to the author.
- `hr_portal_eg_suite`: a cover that moves, with an employee and real pages of the demo data, and an icon of its own.

## [1.0.0] - 2027-01-01

The first release: the addons `hr_portal_eg`, `hr_portal_eg_attendance`, `hr_portal_eg_leave` and `hr_portal_eg_suite`
(manifest version `19.0.1.0.0`).

### Added

- Project tooling: Makefile, linters, Odoo log checker, Docker and GitHub CI, release script.
- `hr_portal_eg_suite`: one app that installs the three addons. The core addon is now named "ESS HR Portal – Egypt: Core".
- `hr_portal_eg`: the groups Portal Employee, Portal Officer and Portal Manager, and the flag
  "Employee Portal Access" on the employee.
- `hr_portal_eg`: HR officers grant and revoke portal access from the employee form (grant dialog, invitation
  email, archive revokes access); portal users cannot change their own HR details through `res.users`
  (35 protected fields); settings app "Employee Portal" (wage switch, upload limit); backend menu
  "Employee Portal".
- `hr_portal_eg`: the page `/my/ess` for employees with portal access; everyone else is sent to `/my`
  with a notice.
- `hr_portal_eg`: after the login, from the login form, `/` or `/odoo`, a portal employee opens `/my/ess`; an employee without access
  opens `/my` with the notice. An explicit target of the login link is kept; customers and internal users see no change.
- `hr_portal_eg`: every portal page of a logged-in user shows the logo and the name of the company (without a logo: its initials). Portal
  users without access find "Addresses" and "Connection &
  Security" in Odoo's own menu; the two cards are on no `/my` of a portal user. The block with the name on `/my` shows the
  Arabic name on an Arabic page and has no link "Edit information" for portal users.
- `hr_portal_eg`: the header of a portal user holds the company and one round button, "My account". Its menu shows, for an employee
  with access, the name and job, My Profile, Password, Language, Appearance and Log out. The footer is one line with the company and
  "Powered by Odoo". Internal users and pages drawn by the Website app keep Odoo's header and footer.
- `hr_portal_eg`: dark mode on the pages of an employee with access, `/my` and the password page included. It follows the device; in
  Appearance the employee chooses Light, Dark or Auto, remembered in that browser. PDF and print stay light. Customers, employees
  without access, internal users and the login page stay light.
- `hr_portal_eg`: Arabic pages have the font Cairo (SIL Open Font License), which is part of the addon.
- `hr_portal_eg`: the working week on the contract page begins with the first day of the week of the language.
- `hr_portal_eg`: the optional field "Arabic Name" on the employee (HR only) and on the work location, shown on Arabic pages in all three
  addons; an empty one shows the normal name. The job and the department use the translation of Odoo; a custom job title is shown as typed.
- `hr_portal_eg`: the read-only pages `/my/ess/profile` (with the work location), `/my/ess/contract` and `/my/ess/department`,
  with their three dashboard tiles; the second schedule `resource.calendar.hpe_second_calendar_id`
  shown on the contract page; demo contract types, Youssef's fixed-term dates, Mona's older version
  and Karim as Sales department manager in `data/hpe_demo_contracts.xml`.
- `hr_portal_eg`: My Contract is one sheet: company, date of issue, parties, job, contract period, the working week as a table and, only when
  the company shows it, the wage. "Download PDF" gives the same sheet as a file in the language of the page (`/my/ess/contract/pdf`).
- `hr_portal_eg`: the dashboard shows the cards and tiles of the installed addons, in a fixed order. A card or tile
  list that fails, or that is not a list, is logged and left out, and the rest of the page still opens; a database error still reaches
  Odoo. Cards and tiles whose link leaves `/my/ess`, also with a backslash, `%2e` or a final `..`, are dropped, and an unknown tone
  becomes neutral.
- `hr_portal_eg`: shared base for the next addons: employee resolution, portal controller, page
  layout, checks of form values and uploads, and test classes.
- `hr_portal_eg`: demo data with two companies and eight people, with Arabic names of the employees, departments, jobs and work locations, and a
  logo for both companies.
- `hr_portal_eg_attendance`: geofence on the native work locations (centre, radius, maximum accuracy, "Open in
  map"; backend menu "Work Locations" for portal officers) and extra allowed locations on the employee.
- `hr_portal_eg_attendance`: the page `/my/ess/attendance` with one Check in / Check out button; the browser reads
  the position only on the button press and the server decides (allowed location, radius, accuracy, a position at
  most 120 s old, the employee row locked), then stores the matched location, distance and accuracy on the native
  attendance (mode "Employee Portal"); today, and one week at a time with its total (buttons or a swipe)
  with a line for every day: hours, time off or holiday by name, no attendance; the dashboard tile "Attendance" and a card that names every state of the working day: checked in since when, not
  checked in ("Tap to check in", only when a check-in is possible now), too early, closed for today, checked out, day off, public holiday
  or time off.
- `hr_portal_eg_attendance`: one check-in and one check-out a day, in the timezone of the employee; the page asks before the check-out.
  Check-in is possible from 60 minutes before work until its end, on a working day, in the main and in the second schedule. Days off,
  public holidays and approved time off are refused with the reason. A check-out away from the work location is accepted and marked "Off-site check-out". Check-out has no limit at the end of the day. Two company settings:
  "Check-in before work (minutes)" (0 to 720) and "Several check-ins a day" (off).
- `hr_portal_eg_attendance`: a forgotten check-out does not block the new day. The employee sees which day it is; with the next accepted
  check-in the old attendance ends without hours and with a note, until HR types the real time. HR finds these days with the filter
  "Missing check-out" and a warning on the form.
- `hr_portal_eg_attendance`: company setting "Location retention" (0-3650 days, default 180, 0 keeps) and a daily
  scheduled action that clears the coordinates, location text, IP address and accuracy of older attendances
  (times, browser, matched location and distance stay).
- `hr_portal_eg_attendance`: demo geofences of Cairo HQ, Alexandria Branch, Riyadh Office and Minya (an extra
  location of Mostafa), the attendance officer group for Hala, closed portal attendances of Mona and Youssef on the three previous working
  days, and the schedule "Demo: every day, any time", given to nobody, to try the page on a day off or at night.
- Demo data: an older demo database is not completed by an update. Make a new one with `make demo`; real data is not affected.
- `hr_portal_eg_leave`: the pages `/my/ess/time-off`: balances, own requests (20 per page) and their details; request
  full days or one half day with an optional or required document; a duration preview calculated by the server; withdraw a
  pending request, which stays in the list as "Withdrawn"; cancel an approved one up to its first day. Approval stays in Odoo's Time Off app.
- `hr_portal_eg_leave`: "Request authorization", a short absence in hours, when the company has set an authorization type.
- `hr_portal_eg_leave`: an authorization has its own messages after sending, withdrawing and cancelling. When its type needs an allocation, the
  form, the message and the page of the request say what is left in that month, pending requests included; a longer request is refused with
  the amount that is left. The quota is an accrual plan of Odoo that HR sets up (README of the addon).
- `hr_portal_eg_leave`: company settings for the annual leave type, the authorization type and its shortest and longest
  length (default 1 to 3 hours); the field "Available on Employee Portal" on the time off type.
- `hr_portal_eg_leave`: the dashboard tile "Time Off" and two cards: the balance of the annual leave type (no card
  without one) and the number of requests that wait for approval.
- `hr_portal_eg_leave`: a balance goes down when a request is approved. Until then the card names the pending amount ("5 days pending approval"), and
  the form shows what can still be requested.
- `hr_portal_eg_leave`: time off cannot cover time that the employee has already worked, and HR sees a warning on a waiting request whose days
  have attendance. An authorization must be asked for one hour ahead, a company setting from 0 to 24 hours. It is for today or the next working day (a company setting), and only one a day is possible. A request that nobody approves is closed at the end of its last day.
- `hr_portal_eg`: "Change Working Hours" gives all employees, some departments or some employees another working schedule for some days, for
  example for Ramadan.
- `hr_portal_eg_leave`: when a new working schedule starts, an authorization outside the new hours is refused and half a day moves to the new
  hours; the employee gets a message, and the request has the label "Working hours changed".
- `hr_portal_eg_leave`: days that have passed are closed in the calendar of the request forms, and so is today when less than 3 hours of work
  are left (a company setting). A time off type can allow a number of past days, as sick leave of the demo data does (7 days).
- `hr_portal_eg_leave`: the employee can open the document attached to an own request. Who approves sees the label "Past days" in the list, on
  the cards and on the form of a request for days that had passed when it was made.
- `hr_portal_eg_leave`: durations and balances are written as people say them, with the right Arabic form: "Half a day", "2 days", "1:30
  hours" (يومان, 3 أيام, 11 يومًا).
- `hr_portal_eg_leave`: a request on time that is taken is refused with the name of the own request in the way: its type or
  "authorization", its dates or hours, and whether it is approved.
- `hr_portal_eg_leave`: demo data with a short list of time off types, in English and Arabic: annual, casual, sick, unpaid, maternity, Hajj
  and bereavement leave, and the authorization with 8 paid hours a month. Every other type is switched off on the demo portal and unchanged in Odoo. Annual (14 days)
  and casual leave (7 days) for the four employees with access, maternity leave for Mona and Hajj leave for Mostafa, one approved and one pending request of Mona, and Hala as second approver.
  The days are examples.
- `hr_portal_eg_leave`: known limits: one request covers at most 1096 days and starts at most 366 days from today
 ; a portal employee cannot be the manager of another employee; a shared type with the country
  of another company is not offered.
- Arabic translation of the three addons, the browser messages included; pages run from right to left in Arabic.
- Release files of each addon: `README.rst`, store page, icon, cover and pictures of the demo data; a moving picture of a check-in.
- `make demo` loads Arabic after the installation, so that the translated names of departments, jobs and contract types are loaded too.
- `make coverage ADDON=<addon>` reports and checks only that addon; `make demo-test` tests the demo data, `make i18n`
  exports the translation catalogs, `make reinstall-check` installs, uninstalls and installs the addons again.

### Security

- `hr_portal_eg`: portal users can no longer read fields limited to a group on their own `res.users`
  record through RPC (`_self_accessible_fields` override).
- `hr_portal_eg`: the first page after the login and the header read only the user of the session: no value of the request chooses the
  employee, and `/my/ess` checks the access again. Only HR reads the Arabic name of an employee outside the portal pages.
- `hr_portal_eg`: the native employee contact paths `/my/account`, `/my/address/submit` and
  `/my/deactivate_account` are guarded for employees, also against a new Tax ID sent with an
  address; customers keep the native behaviour.
- `hr_portal_eg`: the wage is shown only on the contract page and only when the company setting
  `hpe_show_wage` is on; when off the field is not read and the key is absent.
- `hr_portal_eg_attendance`: no access rights for portal or Portal Employee users on attendances or work
  locations; every portal read and write goes through six documented `sudo()` methods after the employee is
  resolved from the session (checked by `TestSudoInventory`); the native systray routes of `hr_attendance` refuse
  portal users, who could use them to check in without a position; the check route is POST with CSRF; the `hpe_*`
  attendance fields are visible to attendance officers only.
- `hr_portal_eg_attendance`: the check-in rules read only the schedule, the time off, the attendances and the company of the employee of the
  session; no value of the request changes them. Portal users cannot read the two settings by RPC.
- `hr_portal_eg_leave`: no access rights for portal or Portal Employee users on time off, types or allocations; every
  portal read and write goes through documented `sudo()` methods bound to the employee of the session (checked by
  `TestSudoInventory`); a missing and a foreign request both answer 404; state changes are POST with CSRF; native error
  texts, which may name employees, are logged and never shown.
- `hr_portal_eg`: the contract PDF takes no id: it is always the contract of the logged-in employee, and the model checks the owner again.
  Odoo's own `/report/...` routes cannot print it. It is sent with `Cache-Control: no-store`, and its name holds only the date.
- `hr_portal_eg`: an uploaded file is stored under a name that ends with the extension of its content and has no hidden or
  direction characters, so a PDF sent as `run.exe` reaches HR as `run.exe.pdf`.
- `hr_portal_eg_leave`: two requests sent at the same moment cannot both pass the overlap check; one request is limited to
  1096 days and to a first day at most 366 days from today, because a wrong year kept a server process busy.
- `hr_portal_eg_leave`: portal users, customers included, can no longer read public holidays and mandatory days through
  native methods of `hr_holidays`, nor the return date and "on leave" status of a colleague under the same parent contact.
