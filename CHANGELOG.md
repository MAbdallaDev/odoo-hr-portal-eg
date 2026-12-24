# Changelog

All notable changes to the addons of this repository are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow Odoo's module
numbering: `19.0.x.y.z` in the manifest, tagged `vx.y.z` in git.

## [Unreleased]

### Added

- Project tooling: Makefile, linters, Odoo log checker, Docker and GitHub CI, release script.
- `hr_portal_eg`: the groups Portal Employee, Portal Officer and Portal Manager, and the flag
  "Employee Portal Access" on the employee.
- `hr_portal_eg`: HR officers grant and revoke portal access from the employee form (grant dialog, invitation
  email, archive revokes access); portal users cannot change their own HR details through `res.users`
  (35 protected fields); settings app "Employee Portal" (wage switch, upload limit); backend menu
  "Employee Portal".
- `hr_portal_eg`: the page `/my/ess` for employees with portal access; everyone else is sent to `/my`
  with a notice.
- `hr_portal_eg`: the read-only pages `/my/ess/profile`, `/my/ess/contract` and `/my/ess/department`,
  with their three dashboard tiles; the second schedule `resource.calendar.hpe_second_calendar_id`
  shown on the contract page; demo contract types, Youssef's fixed-term dates, Mona's older version
  and Karim as Sales department manager in `data/hpe_demo_contracts.xml`.
- `hr_portal_eg`: shared base for the next addons: employee resolution, portal controller, page
  layout, checks of form values and uploads, and test classes.
- `hr_portal_eg`: demo data with two companies and eight people.
- `hr_portal_eg_attendance`: geofence on the native work locations (centre, radius, maximum accuracy, "Open in
  map"; backend menu "Work Locations" for portal officers) and extra allowed locations on the employee.
- `hr_portal_eg_attendance`: the page `/my/ess/attendance` with one Check in / Check out button; the browser reads
  the position only on the button press and the server decides (allowed location, radius, accuracy, a position at
  most 120 s old, the employee row locked), then stores the matched location, distance and accuracy on the native
  attendance (mode "Employee Portal"); today, this week and the last four weeks; the dashboard tile "Attendance"
  and card "attendance_status".
- `hr_portal_eg_attendance`: company setting "Location retention" (0-3650 days, default 0 keeps) and a daily
  scheduled action that clears the coordinates, location text, IP address and accuracy of older attendances
  (times, browser, matched location and distance stay; G-L1-120).
- `hr_portal_eg_attendance`: demo geofences of Cairo HQ, Alexandria Branch and Riyadh Office, the attendance
  officer group for Hala, and closed portal attendances of Mona and Youssef on the three previous working days.
- `hr_portal_eg_leave`: the pages `/my/ess/time-off`: balances, own requests (20 per page) and their details; request
  full days or one half day with an optional or required document; a duration preview calculated by the server; withdraw a
  pending request; cancel an approved one up to its first day. Approval stays in Odoo's Time Off app.
- `hr_portal_eg_leave`: "Request authorization", a short absence in hours, when the company has set an authorization type.
- `hr_portal_eg_leave`: company settings for the annual leave type, the authorization type and its shortest and longest
  length (default 1 to 3 hours); the field "Available on Employee Portal" on the time off type.
- `hr_portal_eg_leave`: the dashboard tile "Time Off", and the annual balance and pending count for the cards of spec 006.
- `hr_portal_eg_leave`: demo allocations for Mona, Youssef and Ahmed, one approved and one pending request of Mona,
  the type "Authorization", and Hala as second approver of "Paid Time Off".
- `hr_portal_eg_leave`: known limits: one request covers at most 1096 days and starts at most 366 days from today
  (G-L1-124); a portal employee cannot be the manager of another employee (G-L1-125); a shared type with the country
  of another company is not offered (G-L1-126).
- `make coverage ADDON=<addon>` reports and checks only that addon.

### Security

- `hr_portal_eg`: portal users can no longer read fields limited to a group on their own `res.users`
  record through RPC (`_self_accessible_fields` override, G-L1-036, FR-053); the write protection of
  spec 002 is unchanged.
- `hr_portal_eg`: the native employee contact paths `/my/account`, `/my/address/submit` and
  `/my/deactivate_account` are guarded for employees (G-L1-023), also against a new Tax ID sent with an
  address (G-L1-118); customers keep the native behaviour.
- `hr_portal_eg`: the wage is shown only on the contract page and only when the company setting
  `hpe_show_wage` is on; when off the field is not read and the key is absent.
- `hr_portal_eg_attendance`: no access rights for portal or Portal Employee users on attendances or work
  locations; every portal read and write goes through five documented `sudo()` methods after the employee is
  resolved from the session (checked by `TestSudoInventory`); the native systray routes of `hr_attendance` refuse
  portal users, who could use them to check in without a position; the check route is POST with CSRF; the `hpe_*`
  attendance fields are visible to attendance officers only.
- `hr_portal_eg_leave`: no access rights for portal or Portal Employee users on time off, types or allocations; every
  portal read and write goes through documented `sudo()` methods bound to the employee of the session (checked by
  `TestSudoInventory`); a missing and a foreign request both answer 404; state changes are POST with CSRF; native error
  texts, which may name employees, are logged and never shown.
- `hr_portal_eg`: an uploaded file is stored under a name that ends with the extension of its content and has no hidden or
  direction characters, so a PDF sent as `run.exe` reaches HR as `run.exe.pdf`.
- `hr_portal_eg_leave`: two requests sent at the same moment cannot both pass the overlap check; one request is limited to
  1096 days and to a first day at most 366 days from today, because a wrong year kept a server process busy (G-L1-124).
- `hr_portal_eg_leave`: portal users, customers included, can no longer read public holidays and mandatory days through
  native methods of `hr_holidays`, nor the return date and "on leave" status of a colleague under the same parent contact.
