# Research: Level 1 changes after the first use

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

- OAuth and passkeys were read, not tried.
- With `website` installed, the login, the menu and the names were tried; the colours and the width of the header were not looked at.
- The look in a browser at 360 px, in English and Arabic: T030 (MANUAL).
