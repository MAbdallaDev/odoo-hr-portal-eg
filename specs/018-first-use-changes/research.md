# Research: Changes after the first use

**Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

Paths without a prefix are relative to `odoo-src/odoo/addons/`; `odoo/...` means `odoo-src/odoo/odoo/...`. "Tried" means that a prototype
outside the repository was run on 2026-12-25 on a throw-away database with the demo data. The prototype is not in the repository: the tasks
build the code again, test first.

## 1. Decisions

### D1: The landing page is decided at three places, not only in `_login_redirect`

- **Decision**: a new controller class `HpeHome` extends `_login_redirect`, `index` (`/`) and `web_client` (`/odoo`, `/web`). All three ask one
  method, `_hpe_landing(uid)`.
- **Rationale**: Odoo sends a portal user to `/my` in `_login_redirect` only when there is no target (`portal/controllers/web.py:18-21`). But
  the login form often has a target that the person never chose: who types the address of the site, or logs out, gets a form with
  `redirect=/odoo?`. After the login the browser opens `/odoo`, and there `web_client` sends portal users to `/my`
  (`portal/controllers/web.py:24`; the same for `index`, `:13`). Tried: with `_login_redirect` alone, Mona still landed on `/my` in the most
  common case.
- **Consequence**: a portal employee who opens `/` or `/odoo` while logged in also goes to `/my/ess`, not to `/my`. `/my` itself never
  redirects.
- **Alternatives**: a redirect inside `/my` (then `/my` is closed to an employee who has invoices, against the edge case of the spec); a value
  in `res.users.action_id` (works for the backend only).

### D2: `HpeHome` extends the `Home` of `web`, not the one of `portal`

- **Decision**: `from odoo.addons.web.controllers.home import Home`.
- **Rationale**: Odoo builds one class from all leaf classes, in reversed order of their creation (`odoo/http.py:861-905`). `portal` is a
  dependency, so its class is created first and ours always runs before it. The class of the `website` addon is a child of the `portal` class
  (`website/controllers/main.py:86`) and sets `/my` itself (`:191-200`). As a direct child of the `web` class, ours stands before both,
  whatever the order of the addons is.
- **Tried**: Mona, Omar, Sara and Karim with and without `website` installed: the same first page in both cases.

### D3: The second factor, the invitation and other ways to log in

| Way | What happens | Source | Result |
|---|---|---|---|
| Password | `web_login` calls `_login_redirect` | `web/controllers/home.py:100-134` | covered |
| Second factor (code) | step 1 builds the URL of step 2 with the target of `_login_redirect`; step 2 opens that target | `auth_totp/models/res_users.py:54`, `auth_totp/controllers/home.py:23-59` | tried: `/web/login/totp?redirect=%2Fmy%2Fess`, then `/my/ess` |
| Invitation (`/web/signup?token=`) | `web_auth_signup` calls `web_login` | `auth_signup/controllers/main.py:67` | tried: `/my/ess` |
| Password reset | no login (`do_login=False`); the person logs in afterwards | `auth_signup/controllers/main.py:99` | normal login |
| Passkey | goes through `web_login` | `auth_passkey` | covered by reading, not tried |
| OAuth | mostly opens `/web` | `auth_oauth/controllers/main.py:129` | covered by `web_client`, by reading, not tried |

In step 1 of the second factor the request has no user yet (`odoo/http.py:1227-1264`): the decision must use `request.env(user=uid)`, not
`request.env`. With `website`, the context then holds the website's company, and `env.company` raises when the user has no right to it (403 on
`/web/login/totp` without a target, found by the final review T031): `_hpe_landing` then takes the user's own company, as `website` does.
The address of step 2 shows only a path, never a name or an id. `/my/ess` checks the access again when it opens, so a wrong target gives no access.

### D4: Which people get the message

- **Decision**: `_hpe_landing` returns `/my/ess` when `_hpe_get_portal_employee()` finds an employee; `/my?hpe_notice=no_access` when the user
  is linked to an **active** employee; `None` (Odoo decides) for everyone else. Internal users always get `None`.
- **Rationale**: FR-005 asks for the same check as `/my/ess`. The second question ("is this user an employee at all?") exists already in
  `controllers/account_guard.py` as `_hpe_user_has_employee`; it moves to the model, and the guard calls it. There is one check and one
  `sudo()` fewer in a controller.
- **An archived employee** is not active, so that login gets the normal `/my` without a message: gap G-L1-135.

### D5: The header is changed by three small template changes

- **Decision**: extend `portal.frontend_layout` (logo and name), `portal.user_dropdown` (menu) and `portal.portal_my_home` (cards). The values
  come from one method, `hr.employee._hpe_account_header_values()`, read once per page.
- **Rationale**: the header is on every portal page, also on pages of other addons and on the "not found" page, so no controller of ours can
  prepare it. `res_company` and `user_id` are always there for templates (`odoo/addons/base/models/ir_qweb.py:1309-1310`).
- **Logo**: `res.company.uses_default_logo` (`odoo/addons/base/models/res_company.py:66,175-178`) is true for an empty logo and for Odoo's
  placeholder. The picture comes from `/logo.png?company=<id>` (`web/controllers/binary.py:263`).
- **Priority 5 for the brand template**: with a normal priority the installation of `website` stops with "Element
  `//a[hasclass('navbar-brand')]/img` cannot be located", because `website` replaces the brand link. Tried: priority 40 fails, priority 5
  installs. With `website`, its own logo replaces ours: gap G-L1-131.
- **The native menu is hidden as a whole** and ours stands beside it. Changing its items one by one would depend on the items of other addons
  (`portal/views/portal_templates.xml:99-120`), and the order of FR-008 could not be promised.
- **The cards** are found by the address they open (`/my/addresses`, `/my/security`), not by their position.
- **Alternatives**: a second header for `/my/ess` only (rejected: FR-006 says every page); JavaScript (rejected: the old header would flash).

### D6: Who gets which part of the header

| Person | Logo and name of the company | Menu with three items | Cards of `/my` hidden |
|---|---|---|---|
| Portal user, employee with access (Mona) | yes | yes | yes |
| Portal user, employee without access (Omar) | yes | no: native menu | no (FR-010) |
| Internal user who is an employee (Karim), with or without the flag | yes | no: native menu, it holds the way to the backend | no |
| Customer (Sara), visitor without login | no: Odoo's header | no | no |

FR-006 and SC-002 say "an employee", so the brand is for every linked active employee. The menu and the cards go together: whoever loses the
card "Connection & Security" has "Password" in the menu. The row of the internal user is a choice of this plan: gap G-L1-136.

### D7: Arabic names are a second field, chosen when the page is drawn

- **Decision**: `hpe_name_ar` on `hr.employee` (`groups="hr.group_hr_user"`) and on `hr.work.location`, both in the core addon. One pure
  function, `local_name(lang, name, name_ar)`, decides; one thin method per model calls it.
- **Rationale**: the contract page of the core addon shows the work location, so the field cannot live in the attendance addon.
- **Rejected: make `name` translatable**. `hr.employee.name` is a stored related field of `resource.name` (`hr/models/hr_employee.py:84`), it is
  copied into the database view of `hr.employee.public` (`hr/models/hr_employee_public.py:185`), and Odoo sorts and searches by it. A
  translatable field has another column type (jsonb), so native code would break.
- **Who reads it**: with the group, a normal internal user gets an access error, and the field is not on `hr.employee.public` or `res.users`.
  Tried: yes. Portal users have no read access to `hr.employee` at all.
- **Stored texts stay normal**: the attendance stores the name of the location (`hr_portal_eg_attendance/models/hr_employee.py:282`). That text
  is read by HR in the backend, so it keeps the normal name; only what the page shows is chosen by language.

### D8: Job title: the job, unless HR wrote a custom title

- **Decision**: show `job_id.name` when there is a job and the title is not custom (`is_custom_job_title` false) or empty; otherwise
  `job_title`.
- **Rationale**: `job_title` is one plain text (`hr/models/hr_version.py:130-133`), filled from the job and marked as custom when HR types
  something else (`:214-228`). `hr.job.name` is translatable (`hr/models/hr_job.py:15`).
- **Trap (tried)**: HR who works in Arabic and types the English title makes it "custom", because Odoo compares it with the Arabic name of the
  job. It then stays English on both pages: gap G-L1-132.

### D9: Demo data in Arabic

- **Decision**: `<field name="name@ar">…</field>` beside `name` in the demo files for departments and jobs, and `hpe_name_ar` for persons and
  work locations.
- **Rationale**: Odoo reads `name@ar` when a language is loaded (`odoo/tools/translate.py:791-819`, `:1851`), the import of the record skips it
  (`odoo/tools/convert.py:398`) and the export of catalogs leaves it out (`odoo/tools/translate.py:1400-1415`), so the three `ar.po` files stay
  free of demo names. Tried: yes.
- **`make demo` must load Arabic in another way.** Today it uses `--load-language=ar_001`. That runs before the addons are in the registry
  (`odoo/modules/loading.py:416-423`), and Odoo then skips translations of models it does not know (`odoo/tools/translate.py:1595`). The labels
  become Arabic, the data does not: the contract type stays "Permanent". `odoo-bin i18n loadlang -c odoo.conf -d <db> -l ar`, as `make i18n`
  does it, loads both. Tried: "دائم", "المبيعات" and "مندوب مبيعات" appear.
- **Alternative**: an `i18n_extra/ar.po` works too, but it separates the Arabic from the record.

### D10: The three findings

- **Links** (G-L1-128, option B): `_hpe_is_own_url` also uses the existing `_LOCAL_PATH_RE`, which refuses a backslash and control characters
  (browsers remove tabs and line breaks from a link), refuses `%2e` in any case, and refuses any part `..` in the path before `?` and `#`. That
  covers a final `/..`, `/..?x` and `/..#x`. T028 added: no space at an end, because browsers remove it and `/my/ess/.. ` then ends with `..`.
- **Hooks** (G-L1-129, option B): `_hpe_safe_hook` accepts only a `list`. Anything else is one `ERROR` line with the name of the hook, the type
  and the id of the employee, and gives `[]`. A generator is refused before it runs. `psycopg2.Error` is still raised.
- **Card** (G-L1-130, option B): not checked in and no allowed work location gives an empty second line.

### D11: Queries

Measured with the prototype, first call of each method (cold):

| Part | Queries |
|---|---|
| Header values: Mona / Omar / Sara | 2 / 2 / 1 |
| Attendance card before / with the allowed locations | 3 / 7 |

Whole pages were between 31 and 61 queries in the log of a running server; the limit is 80 (SC-004). The dashboard reads no colleague. The
department page reads all colleagues in one search, and Odoo reads `name`, `hpe_name_ar` and the version of all of them together. T016 and
T026 prove it with 1 and 25 colleagues or records.

### D12: The header of every portal user (C-14, C-22)

- **Decision**: `_hpe_account_header_values` gives the brand to everyone who is logged in. The key `is_employee` becomes `has_brand`. The name comes
  from the employee record of the session's company, with or without access; without a record it is `""` and the template shows Odoo's user name.
- **Company**: `self.env.company`, the same company whose logo Odoo's own header shows (`portal/views/portal_templates.xml`, `/logo.png?company=`).
  Odoo takes it from the companies of the login (`odoo/orm/environments.py`, `company`) and raises for any other, so a customer learns nothing new.
- **Menu**: customers and employees without access keep Odoo's own menu, because other addons extend it (`inherit_id="portal.user_dropdown"`). Two
  entries are added before `o_logout_divider`, for users who are not internal (`groups="!base.group_user"`, as Odoo writes it in the same file).
  My Account (`/my/home`, the same page as `/my`) and Logout are Odoo's.
- **Cards**: gone for every portal user, by `groups="base.group_user"` on both cards. The value `hpe_own_menu` of the controller is no longer needed.
  Internal users keep both cards and Odoo's menu (G-L1-136), and now see the brand on portal pages too.
- **What Omar reaches** (read and tested): "Edit information" and the edit link of his own address open `/my/account`, which sends him to `/my` with
  "Your contact details are managed by HR"; a direct post for his own contact is refused. "Addresses" opens, and he may add an invoice or
  delivery address of his own, as before: it does not change his contact (`TestAccountGuard.test_new_address_unaffected`).

### D13: First day of the week (C-17)

`res.lang.week_start` is "1" (Monday) to "7" (Sunday) (`odoo/addons/base/models/res_lang.py:91`); `dayofweek` is "0" (Monday) to "6". `en_US` has 7, `ar_001`
has 6 (`odoo/addons/base/data/res.lang.csv`). `get_lang(env)` (`odoo/tools/misc.py:1313`) gives the language of the page, or a safe one when there is none.

### D14: Durations (C-19)

- **Finding**: `hr.leave.duration_display` is stored and computed with the language of that moment (`hr_holidays/models/hr_leave.py:717`).
- **Decision**: `_hpe_amount_text` builds every amount from the number: durations, balances, the card. A pure function gives the form (half, one,
  two, few, many, other), and each form is a text of its own in the catalog, because `_()` knows no plural. English shows the same words for few
  and many. Hours that are not whole are written as 1:30.
- **Arabic**: 0.5 نصف يوم, 1 يوم واحد, 2 يومان, 3 to 10 (and 103 to 110) أيام, 11 to 99 يومًا, everything else (0, 100, 1.5, negative) يوم. This
  closes option B of G-L1-110.

### D15: The request that is in the way (C-20)

- **Finding**: Odoo's check (`hr_leave.py:298-352`, raised in `_check_date`) counts leaves of the employee that touch the same time, are not refused or
  cancelled, and whose type has no `allow_request_on_top`. Its text may name an employee and is never shown.
- **Decision**: Odoo's warning stays the only question "is something in the way?". Only then the same search, pinned to the employee, finds what to
  name. If it finds nothing (another addon changed the check), the old general text stays.

### D16: Time off types of the demo (C-18)

- **Finding**: `hr_holidays` brings 73 types in its data and 2 in its demo; the portal switch is on for all of them.
- **Decision**: eight types of our own without company and country, so that both demo companies are offered them; every other type gets
  `hpe_portal_available` off. Own types, not renamed native ones: a translation of a native record would depend on the order in which catalogs load.
- **Days** (read on 2026-12-26; articles 124 to 129 of Egyptian Labour Law 14 of 2025; secondary sources, the official text was not read):
  annual leave is 15 days in the first year, 21 from the second, 30 after ten years or above the age of 50; casual leave is at most 7 days a year and
  2 days at a time, **counted as part of the annual leave**
  ([WageIndicator](https://wageindicator.org/ar-eg/work-in-egypt/labour-law/annual-leave-and-holidays),
  [Clyde & Co](https://www.clydeco.com/en/insights/2025/05/egypt-new-labour-law)). Odoo has no shared balance, so the demo gives 14 and 7.
- For maternity (120 days, Clyde & Co) and Hajj (one month, once, after five years, WageIndicator) the demo sets no number, and for bereavement no
  source was found: these types need no allocation, and HR checks the days when it approves.

### D17: Demo logo and the location in Minya (C-21, C-23)

- The logo is drawn by `scripts/make_addon_images.py` from the numbers of the mockup and stored as `hr_portal_eg/static/img/hpe_demo_logo.png`.
- Minya: latitude 28.1099, longitude 30.7503, the point of the city in the GeoNames list, not an address. Radius 5000 m and accuracy 500 m are the upper
  limits of `hr_portal_eg_attendance/models/hr_work_location.py:33,37`.

### D18: The PDF has no report record (C-16)

- **Finding 1**: `/report/<converter>/<reportname>/<docids>` is open to every login (`web/controllers/report.py:23-27`) and finds a report only through
  `ir.actions.report` (`base/models/ir_actions_report.py:660-686`): a name without such a record is an error.
- **Finding 2**: the same route copies `context` and every other value of the address into the rendering (`report.py:32-36`). So a mark such as
  `context["from_portal"]`, by which `_get_report_values` could know our own route, can be forged with `?context={...}`.
- **Finding 3**: `web.minimal_layout` makes wkhtmltopdf load the CSS of the backend over HTTP from `web.base.url`; a wrong address there gives a PDF
  without style.
- **Decision**: no `ir.actions.report` and no `report.*` model. `hr.employee._hpe_contract_document()` draws a complete HTML page with its own CSS and the logo
  inside, and `_hpe_contract_pdf()` gives it to Odoo's `_run_wkhtmltopdf`. There is nothing that a generic route could print. Rule 10 of the project
  brief ("in the model or report code itself") is met in the model: `_hpe_contract_document` refuses every record but the employee of the session.
- **Not chosen**: a report record whose `_get_report_values` ignores the ids and takes the session employee. It would be safe for other people's
  contracts, but `/report/pdf/...` would then give the own one, without `no-store` and without our message for an error.

### D19: What the old engine of wkhtmltopdf does not know (C-16)

- wkhtmltopdf 0.12.6.1 has no `var()`, no grid, no logical properties, and it does not isolate `<bdi>`: hours and amounts turn around in Arabic. So the
  PDF has its own small CSS inside `report_hpe_contract`: `bdi` is `inline-block` with an explicit direction, `text-align: start`, equal
  spaces on both sides, and fixed colours. That is the one place with hex colours; design rule D-01 is about the portal pages.
- The sheet itself is one template, `portal_hpe_contract_sheet`, for the page and the PDF.
- The logo goes into the HTML as data (PNG, JPEG or GIF). Another format, for example WebP, is not drawn by this engine: the PDF shows the initials then.
- The Arabic letters need a font on the server (`fonts-noto-core`, in the CI image; `docs/architecture.md` §9).

### D20: Name and headers of the file (C-16)

`contract-details-<date of issue>.pdf`: the date is not personal, and there is no name, number or company in it, because file names end up in download
lists and mails. `Cache-Control: no-store` as on every page of the portal, `Content-Disposition: attachment`, `X-Content-Type-Options: nosniff`.

### D21: One place decides, in UTC (C-24, C-25)

- **Decision**: `_hpe_attendance_status()` answers the state, the open attendance, the reason why a check-in is not possible, and the forgotten days. The check, the
  page and the card call it (FR-049). Shifts are calculated in `tools/shifts.py`, pure functions on naive UTC times; the timezone is used only to find the days and
  to show a time.
- **Timezone**: `employee._get_tz()` (the schedule first, then the employee), because `hr.attendance.date` uses the same (`hr_attendance.py:89-95`), and so does
  `_hpe_today`.
- **Schedule**: `resource_calendar_id` of `employee._get_version(today)` (`hr/models/hr_employee.py:566`), read with
  `calendar._work_intervals_batch(start, stop, tz=tz, compute_leaves=False)[False]` without a resource: two-week schedules, breaks and daylight saving
  (`tz.localize`) are Odoo's work. `_get_expected_attendances` was not taken: it uses `employee.tz`, which may differ from the schedule, and it knows no second
  schedule. The second schedule counts under the conditions of `_hpe_schedule_rows` (active, fixed, not two weeks), moved to one method of the calendar, and only
  on a day that the main schedule has.
- **Limits**: each schedule of a day gives one window, from the start of the first hour minus the minutes to the end of the last hour. A break or a gap inside
  one schedule does not close it. Two windows that do not touch stay two; between them "Check-in opens at" names the second.
- **Setting 0 to 720 minutes**: more than 12 hours would reach into the day before.

### D22: The working day and shifts over midnight (C-24, C-28)

- **Fact**: a line of a schedule cannot pass midnight (`resource_calendar_attendance.py:52-59`), so a night shift is 22:00-24:00 and 00:00-06:00 of the next day. 24:00 is
  read as 23:59:59.999999: a gap of up to one minute counts as touching.
- **Decision**: a piece that touches the last piece of the day before belongs to the shift of that day, when together they are shorter than 24 hours. The day
  of a shift is the day on which it starts. An attendance belongs to the first shift whose window holds its check-in and that has no attendance yet, else
  to the first one that holds it (a second record of HR in the same shift, FR-037), else to its `date`. It uses up the shift of that day only when it begins or goes
  on inside one of its windows: a training at noon leaves the night shift free (decision of 2026-12-27, F-03 of the review). Read from two days before to two days after, and one more day on
  both sides for the grouping, so that no shift is cut.
- **"Together shorter than 24 hours"** means the two pieces that touch, not the whole day: a night shift every day of the week stays one shift a day.
- **Duration-based schedules** (`duration_based`): Odoo stores their hours around 12:00; the portal shows those hours on the contract page and uses the same here.
- **Why**: a person who comes late to the night shift of Sunday checks in on Monday at 00:30. By the date alone Monday evening would then be refused.
- A shift that starts at 00:00 opens at 23:00 of the day before; it still counts as its own day.
- **Order of the reasons**: already today; then the window: too early, too late; then no shift: public holiday, time off, day off.

### D23: Time off, holidays, flexible schedules (C-28)

- **Source**: `resource.calendar.leaves` of `resource`, which `hr_holidays` fills when a request is approved (`hr_leave.py:1056-1076`) and empties when it is cancelled.
  So the attendance addon needs no dependency on time off. Only `time_type = 'leave'` counts; "other" (training) is work. Pending requests have no line.
- **Which lines**: those of the employee's resource; and those without a resource of the same company or none, with the main schedule or none.
- **Rule**: the lines are taken away from the hours of the shift; what is left gives start and end. Leftovers under one minute do not count (a holiday often ends at
  23:59:59). Nothing left: public holiday when a line without a resource took any of it, else time off.
- **Second schedule**: a request stores the hours of the main schedule. Taken away literally, a full day (08:00-16:00) would leave 16:00-18:00 of the second one. So
  a line that covers the start (the end) of the main hours is extended to the start (the end) of the second ones. Nothing left of the main schedule: the day is off.
- **Authorization**: 11:00-13:00 leaves start and end alone, so nobody checks out for it. 08:00-10:00: check-in opens at 09:00; the two hours before are already
  covered by the authorization. The hours of an authorization inside the day are part of Odoo's worked hours; that was so before this round.
- **Flexible or none**: Odoo knows no hours, so the window is the whole day and no minutes are added. The day is off when the lines cover at least the hours per day of the
  schedule (without one: of the company's schedule, else 8). `_leave_intervals_batch` was not taken here: for flexible employees it makes a whole day of an authorization
  of two hours (`resource_calendar.py:488-493`).
- **Tried (T052)**: a full day of a flexible employee is written as 08:00 to 16:00 (hours per day 8), of an employee without a schedule as 08:00 to 17:00, half a day and an
  authorization as their own hours; pending, refused and cancelled requests leave no line. So the length is the right measure.
- **Holiday and night shift**: a holiday of one date takes away only the hours of that date; the part of the shift after midnight stays a (shorter) working day.
  A day off of one person does the same: off on Sunday leaves the end of the Sunday night shift open, and off on Monday ends that shift at midnight, so whoever comes
  at 00:30 is refused. HR enters time off for both dates (G-L1-148).
- **Two timezones**: Odoo stores time off in the timezone of the employee, the window has the one of the schedule. They must be the same (G-L1-147).
- **Full minutes**: what is left after an absence until 23:59:59 begins at 00:00, so the page says 11:00 PM and not 10:59 PM.
- **Company of a holiday**: Odoo sets it from the schedule, else from the company of the session (`resource_calendar_leaves.py`, `_compute_company_id`).
- **Alternative**: time off never moves the window. Simpler, but a person with a free afternoon could check in at 15:00.
- **Overtime**: if the company lets Odoo count extra hours, "Extra Hours Validation" must be "Approved by Manager" (`res_company.py:36-39`; Odoo's default approves by
  itself). This is a setting of HR; the quickstart names it, the portal does not change it (G-L1-144).

### D24: A forgotten check-out (C-27)

Option F: confirmed by the maintainer, 2026-12-26. A forgotten check-out counts 0 hours until HR enters the real time.

Odoo allows one open attendance per employee (`_check_validity`, `hr_attendance.py:209-250`). So a new check-in needs an answer for the old one:

| Option | What happens | Verdict |
|---|---|---|
| A. Odoo's automatic check-out: `auto_check_out`, `_cron_auto_check_out` (`hr_attendance.py:614-689`) | every 4 hours it closes attendances that are longer than expected hours plus tolerance (2), at exactly that many hours; off by default; skips flexible schedules | No: it invents a full day of work plus 2 hours, and it may come after the next check-in |
| B. Refuse the check-in until HR has corrected | nothing is stored | No: against C-27; the new day would be lost |
| C. Two open attendances, by going around the constraint | | No: forbidden, and kiosk, overtime and reports rely on it |
| D. Keep the new check-in in a table of our own | | No: a second attendance engine (constitution III) |
| E. Store the new day closed and leave the old one open | Odoo would call a person at work "checked out" | No: the wrong day looks wrong |
| F. End the old one with no hours and mark it, only when a new check-in is accepted | see below | **Chosen** |

- **F in detail**: `check_out` = `check_in` + 1 second, then `out_mode` = `technical`, then a note in the chatter. This is how Odoo itself marks a day without hours
  (`_cron_absence_detection`, `:731-748`). No new field and no override:
  - Odoo shows such a record in red in the list and the planning (`_compute_color`, `:102-108`);
  - when anybody types a check-out, Odoo sets the mode back to `manual` (`write`, `:393-394`), so mark, filter and message disappear by themselves. For the same reason
    the portal must write the mode **after** the check-out, in a second `write`;
  - "forgotten" is `out_mode = technical` with another `in_mode`; Odoo's absence records have `technical` in both.
- **What it means for pay**: the day counts 0 hours until HR corrects it. That is visible and too little, never invented and too much. With Odoo's "Absence Management"
  on, the day may show negative extra hours until then; the correction calculates them again (G-L1-145).
- **"Not closed by the portal"**: until the next accepted check-in the record is not touched, not even by opening the page. A refused check-in changes nothing: both writes
  and the new record are in one savepoint.
- **The old one is found by** `check_out = False`, not by `last_attendance_id`: HR may have added a later record.
- **When is it "from an earlier day"?** Check-out has no limit because of overtime, so midnight alone cannot be the border. Changed on 2026-12-27 (F-01 and F-02 of the review):
  1. Until the shift of the check-in has ended it is current, also a shift of 16 hours or more. Shifts that touch are followed to their last end (24 hours: 08:00-24:00 and
     00:00-08:00).
  2. After that end it is current until the next check-in opens, and at most 16 hours after the check-in or 4 hours after the end, whichever is later. 16 hours is where Odoo
     itself suspects an error (`:105`, filter "Errors"); the 4 hours are ours, else a shift of 16 hours would be "forgotten" in the minute in which it ends.
  3. On the working day itself only both together end it. So a shift that starts at 00:00 is ended by the next opening at 23:00, and overtime is not ended by an early opening.
  4. A next check-in that opens before the end of the shift (a break shorter than the minutes before work) says nothing about the first one; then only the 4 hours count.
- **Flexible schedule, none, or around the clock** (an end more than a day away): no hour says when the work is over; only the working day and the 16 hours count. Without
  this, somebody who works from 20:00 to 01:00 could not check out.
- **What this cannot tell apart** is in G-L1-150.
- **Tried (T054)**: Odoo accepts the second of check-out, sets the mode to `manual` when a check-out is typed (also when the mode is in the same `write`), and shows the record in
  red. It also logs the change of the check-out in the chatter, beside our note.
- **Odoo's absence records** (`technical` in both modes) are no check-in: they do not use up the working day.
- **If HR switches on Odoo's automatic check-out**: it closes first, with its own mode and note; then there is nothing for the portal to do.

### D25: Two requests at the same moment (C-28)

- The row lock of spec 004 (D7) stays, and both rules are checked after it. Whoever waits gets a serialization failure, because the first request changed the row of the
  employee (`last_attendance_id`, `last_check_out`); Odoo repeats the request and it then sees the new state. An automated test runs in one transaction, so T059 also sends two
  real requests at once to a server of its own (G-L1-046).

### D26: The question before the check-out (C-24)

- **Decision**: the `<dialog>` element with `showModal()`: focus stays inside, Escape closes, screen readers announce it, no library. The texts are in the template, so they are
  translated; `window.confirm` would show its buttons in the language of the browser. The focus starts on "Cancel", so two quick Enter presses do not check out.
- The server does not ask for the answer: the question protects against a mistake, not against an attack, and a check-out is the employee's right.

### D27: The month (C-26)

- **Decision**: `month=previous` or nothing. No date is parsed, so there is nothing to guess. Weeks follow the first day of the week of the language and are cut at the month, so that
  the weeks add up to the month. Labels: "This week" and "Week 1" to "Week 6"; the newest first.
- The second number box shows the month instead of the week: a week cut at the first of the month would be read as the whole week.

### D28: The quota of authorizations (C-32)

- **Decision**: type "Authorization" with `requires_allocation`; one accrual plan with one level: 8 hours, monthly on the 1st, `cap_accrued_time` with `maximum_leave` 8,
  `accrued_gain_time = "end"`, and an allocation per employee that **starts on the first day of the month before** the first month with a quota.
- **Why the cap**: Odoo's carry-over happens once a year (`carryover_date`), so "lost" does not work by month. The cap fills up to 8 on the 1st instead.
- **Why not "at the start"** (`accrued_gain_time = "start"`), which looks natural: there Odoo's cap compares hours with days (the last block of `_process_accrual_plans`,
  `hr_leave_allocation.py`, does not divide `leaves_taken` by the hours per day). Tried with 5 hours used in January: 11 hours in February, 19 in March. With "end": 8 and 8.
- **Programmed allocations** need `lastcall = date_from`; without it `_add_lastcalls` takes today and the first month gives 0. The form and Odoo's wizard for many employees set it.
  Then `_process_accrual_plans` (or the daily cron `_update_accrual`) gives the hours.
- **Tried on 2026-12-27** (frozen clock, Odoo's own `get_allocation_data`), January then February then March:

  | Case | January left | February | March |
  |---|---|---|---|
  | nothing used | 8 | 8 | 8 |
  | 5 hours used and approved in January | 3 | 8 | 8 |
  | 3 hours on 10 February, approved in January | 8 | 5 | 8 |
  | 5 hours of January still pending on 1 February | 3 | 3 | 3 |
  | 3 hours on 1 February, approved in January | 8 | 8 (3 too many) | 8 |

- **A change of the hours per day** (Ramadan, a longer shift) made the quota wrong in Odoo; since 1.0.1 every step of the accrual uses the first day of the allocation (G-L1-152).
- **Two limits of Odoo**, recorded as G-L1-146: only approved time is refilled, so HR answers requests before the month ends; and a leave on the 1st, approved before, is refilled at once.

### D29: What is left in a month (C-33)

- **Decision**: Odoo's `virtual_remaining_leaves` on the **last day of the month** of the request, from `_get_consumed_leaves(type, last day)`, summed over the allocations that are valid on the
  day of the request. With today as the target Odoo leaves out every later request on an accrual plan, so a pending request of the 25th would not count on the 10th.
- **The same number refuses** (FR-054). `_hpe_leave_has_balance` alone looks at the day of the request and leaves later ones out: with 8 hours booked for the 20th to the 22nd, 3 more on the 5th
  would pass. The new check stands before it and only for accrual allocations; the old one stays. This is Odoo's number, not a limit engine.
- **Texts**: this month "Left this month: %(amount)s." (المتبقي لك هذا الشهر: %(amount)s.), a later one "Left in %(month)s: %(amount)s." (المتبقي لك في %(month)s: %(amount)s.), an
  allocation without a plan "Left: %(amount)s." (المتبقي لك: %(amount)s.), because it does not come back every month. A past month: nothing, Odoo has only the number of today.
- **A later month** is the number that the check enforces on that month, with its name. It can rise when HR approves requests of this month (D28, row 4); it never promises too much.
- The balance on the time off page uses the same number for this type, so that two pages never disagree.

### D30: The account block and the messages (C-29, C-30)

- `portal.side_content` is one template for the side column and the phone menu. The link gets `groups="base.group_user"`; the name is `hpe_header['name']` when there is one. As in
  "Read before the code", 7, the content is drawn before the layout: `hpe_header` must be set by `HrPortal.home`, not expected.
- New notice codes `authorization_submitted`, `authorization_withdrawn`, `authorization_cancelled`. The controller adds the text of D29 when it draws the page of the request; on any other page the code gives
  the sentence without a number.

## 2. Existing tests that change on purpose

Every other test must stay green without a change (SC-005). A red test that is not in this table is a defect of the new code.

| Test | Why it changes | Task |
|---|---|---|
| `hr_portal_eg` `TestSudoInventory` (`SOURCE_FILES`, `EXPECTED`) | the `sudo()` of `_hpe_user_has_employee` moves to the model; `controllers/web.py`, `controllers/portal.py` and `models/hr_work_location.py` are scanned too | T001, T005, T028 |
| `TestDashboardItems.test_external_url_dropped`, `TestDashboardCards.test_card_with_bad_url_dropped` | more links that must be dropped; the old ones stay | T021 |
| `TestLogicalProperties` (`BIDI_VALUES`) | the name of the company and of the employee in the header | T006, T007 |
| `TestDemoData` and the file `test_attendance_demo.py` | new checks of the Arabic demo; the old ones stay | T017, T019 |
| `TestStatusCardAndTile` | a new test without a location; `test_card_not_checked_in` stays (its employee has a location) | T023 |
| `TestIsolation.test_employee_cannot_use_other_employee_ids` | `HpeHome.web_client` registers Odoo's own `/odoo/<path:subpath>` and `/scoped_app/<path:subpath>` again, so they count as routes of the addon; the test allows exactly these two rules on that endpoint, whose code never reads the path. Every other rule still may not take a parameter | T002 |
| `TestProfileTiles.test_dashboard_shows_tiles_in_order` | it took the first place of each title in the whole page, and the new menu holds "My Profile" in the header; the same three titles, in the same order, are now looked for among the tiles only | T007 |
| `TestReleaseDashboardQueries` | a new test with 1 and 25 colleagues, for which `setUpClass` gets a department, a job and the Arabic names; the old test stays | T026 |
| `TestHeaderValues.*`, `TestHeaderBrand.test_customer_header_native`, `test_photo_or_icon_on_every_page` | second round: the key `has_brand`, the brand for everyone, the name without access (D12) | T032 |
| `TestHeaderMenu.test_native_menu_*`, `TestMyHomeEntry.test_account_cards_*` | second round: two more entries in Odoo's menu; no cards for portal users | T033 |
| `TestContractValues.test_schedule_rows` and page tests with rows in Monday order | second round: first day of the week (D13) | T036 |
| tests of the leave addon with "0.5 days", "10.50 days", "3:00 hours" or `duration_display` | second round: texts from the numbers (D14) | T037 |
| tests of the leave addon with "You already have time off on some of these days." | second round: the request is named (D15) | T038 |
| `TestTimeOffDemo`, `TestAttendanceDemo.test_allowed_locations`, `TestDemoData.test_every_person_and_location_has_an_arabic_name`, `TestPersonaDashboards` | second round: new demo data | T039 to T041 |
| `TestContractPage.test_shows_schedule_name_without_rows`, `TestProfileDesign.test_week_boxes_markup`, `test_blocks_are_cards`, `test_no_links_in_page_sections`, `test_scss_rules` | third round: a sheet with a table instead of three cards; one link, "Download PDF"; no `display: contents` for the wage, which is a part of its own | T045 |
| `TestSudoInventory` (core), `TestProfileAccess.test_private_methods_not_callable` | third round: three more methods, two with `sudo()` | T045, T046 |
| the fixture `_hpe_attendance_setup` of the attendance addon | fourth round: the employees get a flexible schedule, so that old tests with the real clock also pass at night and on Fridays | T053 |
| `TestCheckState.test_check_in_after_check_out_creates_second_attendance` and other tests with two check-ins a day | fourth round: they switch on several a day; the default has tests of its own | T053 |
| `TestPageValues.test_four_weeks_shape`, `test_week_boundary`, `test_first_week_total_equals_week_total`, `test_week_total_uses_language_week_start`, `test_open_attendance_of_yesterday_has_date`, `test_query_count_independent_of_rows` (one older row), and the page tests with the four labels | fourth round: weeks of the month (D27), the forgotten check-out (D24) | T054 to T056 |
| `TestStatusCardAndTile` (a flexible schedule; `test_card_after_check_out_is_not_checked_in` became `test_card_after_check_out`), `TestPersonaDashboards`, `TestPunchScript.test_server_accepts_what_the_script_sends` | fourth round: a frozen working hour, the texts of the states, the question | T055, T057, T060 |
| `TestHeader*.test_edit_information_without_access` | fifth round: the link on `/my` is gone, `/my/account` itself stays guarded | T064 |
| `TestAuthorization.test_monthly_accrual_plan`, `test_accrual_of_a_later_month`, `test_accrual_leaves_later_requests_out`, tests that expect `time_off_submitted` after an authorization, the table of notice codes in `TestTimeOffPages.test_notice_code_rendered` | fifth round: the month decides (D29), messages of their own (D30) | T065, T066 |
| `TestAuthorization.test_form_values`, `TestDetailValues.test_shape`, `TestAuthorizationRoutes.test_form_shows_the_balance_of_an_allocation` | fifth round: new keys `has_quota` and `left_text`; the form shows the sentence of D29 | T066 |
| `TestTimeOffDemo.test_types_of_the_demo` | fifth round: the authorization type needs an allocation | T067 |
| `Makefile` `DEMO_TEST` | the two new classes of demo tests | T018, T019 |

Tests that look as if they must change, but must **not**: `TestPortalNav.test_header_photo_on_our_pages`, `test_header_unchanged_elsewhere` (a
customer), `TestMyHomeEntry.*`, `TestPortalEmployee.test_header_values_plain`, `TestProfileValues.test_job_title_falls_back_to_job_position`,
`TestAccountGuard.*`.

## 3. Facts used

| # | Fact | Source |
|---|---|---|
| F1 | `hr.department.name` and `hr.job.name` are translatable; `hr.contract.type.name` too | `hr/models/hr_department.py:19`, `hr_job.py:15`, `hr_contract_type.py:12` |
| F2 | `hr.work.location.name` and `resource.calendar.name` are not | `hr/models/hr_work_location.py:13`, `resource/models/resource_calendar.py:62` |
| F3 | In the core addon alone only `hr.group_hr_manager` may change a work location | `hr/security/ir.model.access.csv:16-17` |
| F4 | A portal user may read the own company | `odoo/addons/base/security/ir.model.access.csv:44` |
| F5 | The code of Arabic in Odoo is `ar_001`; `i18n loadlang` and `name@ar` use `ar` | tried |
| F6 | A `POST` to `/web/login/totp` with `remember` needs the user agent of a browser | `auth_totp/controllers/home.py:59-62` |
| F7 | The class of the menu is `t-attf-class`, so `hasclass()` does not find it | `portal/views/portal_templates.xml:99-120` |
| F8 | `web/session/logout?redirect=/` is the native address of "Log out" | same place |

## 4. Not verified

- Fourth round: everything in D21 to D27 was read in Odoo's source on 2026-12-26, T051 to T054 then tried it: the
  facts are right; what was made more exact stands in D22, D23 and D24.
- OAuth and passkeys were read, not tried.
- With `website` installed, the login, the menu and the names were tried; the colours and the width of the header were not looked at.
- The look in a browser at 360 px, in English and Arabic: T030 (MANUAL).
