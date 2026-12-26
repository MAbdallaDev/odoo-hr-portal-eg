# Level 1: change list after the first use

What the maintainer wants to change after using level 1 by hand. It is a list, not a spec. [Spec 018](../specs/018-level-1-changes/spec.md) built
all of it on its own branch, except dark mode (C-02). The column "Today" is the state before spec 018. New notes get the next number.

Status: **open** (not in a spec yet), **in 018** (being built), **later**, **done**.

## Design and navigation (notes of 2026-12-25)

| # | Wanted | Today | Notes | Status |
|---|---|---|---|---|
| C-01 | The header of the agreed mockup: company logo **and** company name | Only the logo. A company without a logo shows Odoo's placeholder "Your logo" | `docs/design/portal-level-1.html` shows both. Without a logo: the initials and the name of the company. The other portal pages (`/my`, account) need the same header; our style covers only pages with `o_hpe_page` | done |
| C-02 | Dark mode | Only a preview in the mockup; `design-guide.md` §7 and D-13 of spec 006 say "not in 1.0" | Changes that decision. Odoo Community has no dark mode for portal pages, so every colour of our pages, and Odoo's header, forms and messages on them, need a dark value. Largest item of this list | later: own spec after 018 |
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

## Order

1. Spec 006 is merged without the pictures (2026-12-25); T019, T037, T031, T034 and T035 stay open.
2. Spec 018 is written and its three decisions are confirmed (2026-12-25). Its plan and tasks are
   written (2026-12-25): 31 tasks in `specs/018-level-1-changes/tasks.md`.
3. They are built (2026-12-26). Next: the check by hand and the independent review (T030, T031 of spec 018), then make the pictures (T019, T037), the checks by hand (T034, T035), the last gate (T031) and the tag `v1.0.0` (T036): almost
   every page changes, so doing these before would mean doing them twice.
