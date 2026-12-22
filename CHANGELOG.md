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
- `hr_portal_eg_attendance` and `hr_portal_eg_leave`: empty addons that install; their features come
  later.

### Security

- `hr_portal_eg`: portal users can no longer read fields limited to a group on their own `res.users`
  record through RPC (`_self_accessible_fields` override, G-L1-036, FR-053); the write protection of
  spec 002 is unchanged.
- `hr_portal_eg`: the native employee contact paths `/my/account`, `/my/address/submit` and
  `/my/deactivate_account` are guarded for employees (G-L1-023), also against a new Tax ID sent with an
  address (G-L1-118); customers keep the native behaviour.
- `hr_portal_eg`: the wage is shown only on the contract page and only when the company setting
  `hpe_show_wage` is on; when off the field is not read and the key is absent.
