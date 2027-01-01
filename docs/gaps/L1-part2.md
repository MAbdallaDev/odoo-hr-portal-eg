# Gaps: release 1.0, part 2 (specs 005 and 006)

Continuation of `L1.md` (ids `G-L1-001` to `G-L1-099` belong to that file). These gaps were found while completing the
documents of specs 005 (time off) and 006 (dashboard and release 1.0). Format and rules: [README.md](README.md). Ids start
at `G-L1-101` so they never collide with `L1.md`.

## G-L1-101: Which spec owns the dashboard card code of the leave addon
- Spec: 005, 006
- Context: `docs/architecture.md` §4.4 shows the `leave_balance` card inside `hr_portal_eg_leave/models/hr_employee.py`
  (spec 005 territory). Spec 005's first draft also listed both leave cards in its methods contract, and spec 006 plans the
  same cards in `models/hr_employee_dashboard.py`. Two owners would produce two `_hpe_dashboard_cards` overrides and
  duplicate cards.
- Options: A. 005 writes the data methods only, 006 writes all card dicts. B. 005 writes the cards, 006 only tests them.
- Default chosen in the docs: A. 005 provides `_hpe_annual_leave_balance()`, `_hpe_annual_leave_remaining_days()` and
  `_hpe_pending_leave_count()`; 006 writes `_hpe_dashboard_cards`, `_hpe_leave_balance_card`,
  `_hpe_pending_requests_card` in `models/hr_employee_dashboard.py`. Architecture §4.4 stays as an illustration.
- Blocking: no
- Status: resolved (2026-12-25, spec 006 T005). Decision: A. The cards are in `hr_portal_eg_leave/models/hr_employee_dashboard.py`.

## G-L1-102: HR officers cannot edit "Available on Employee Portal"
- Spec: 005
- Context: the new checkbox lives on the native time off type form. Native access to `hr.leave.type` lets only the Time Off
  "Administrator" group write it and open "Time Off Types" (`hr_holidays/security/ir.model.access.csv:8-10`,
  `hr_holidays/views/hr_holidays_views.xml:99-105`). Hala (HR officer, Time Off officer) can read but not change it. The
  security model (`docs/security-model.md`) gives her no Time Off administrator role.
- Options: A. keep native access (administrator only). B. give `group_hpe_manager` the Time Off administrator role
  (a change of spec 002). C. add an ACL row for `group_hpe_officer` on `hr.leave.type` (opens a native model, against brief §6).
- Default chosen in the docs: A. User story 4 and the quickstart use the administrator.
- Blocking: no
- Resolve when: HR confirms who maintains time off types at a company.

## G-L1-103: Types that allow requests on top of existing time off
- Spec: 005
- Context: a type with `allow_request_on_top` skips the native overlap constraint
  (`hr_holidays/models/hr_leave_type.py:118`). The portal pre-check follows the same flag, so an employee may submit overlapping
  requests of such a type.
- Options: A. follow the native flag. B. always refuse overlaps from the portal.
- Default chosen in the docs: A (`contracts/methods.md` 1.10 step 7).
- Blocking: no
- Resolve when: HR uses such a type and wants a stricter portal.

## G-L1-104: Types that need no validation are approved at submission
- Spec: 005, 006
- Context: for `leave_validation_type == 'no_validation'` the native `create()` approves the request at once
  (`hr_holidays/models/hr_leave.py:925-967`). The portal then shows "Approved" immediately, the pending card does not count it,
  and the employee may cancel it (state `validate`).
- Options: A. accept the native behaviour. B. hide such types from the portal.
- Default chosen in the docs: A; the success notice stays "Your time off request was submitted."
- Blocking: no
- Resolve when: the company defines its time off types.

## G-L1-105: Company context inside the sudo methods
- Spec: 005
- Context: native helpers such as `_get_mandatory_days` filter by `self.env.companies`
  (`hr_holidays/models/hr_employee.py:380-392`). In a portal request `env.companies` is the user's current company. An employee
  with employees in several companies (G-GEN-005) is served in the current company only, which is consistent with brief §6.4, but
  a mandatory day of another company is ignored.
- Options: A. current company only. B. pass `allowed_company_ids` explicitly from the employee's company in every sudo method.
- Default chosen in the docs: A, with the explicit company domain of `_hpe_offered_leave_types`.
- Blocking: no
- Resolve when: G-GEN-005 (company selector) is decided.

## G-L1-106: The duration preview is a POST route with CSRF, not a JSON-RPC route
- Spec: 005
- Context: the preview could be `type='jsonrpc'` (Odoo 19) or `type='http'` returning JSON. The project rule is POST plus CSRF
  for everything that is not a plain page (brief §6.6), and spec 004 uses the same style for its check-in route.
- Options: A. `type='http'`, `methods=['POST']`, CSRF on, JSON body. B. `type='jsonrpc'`.
- Default chosen in the docs: A (`contracts/routes.md` 2.4).
- Blocking: no
- Resolve when: spec 002 fixes a project-wide pattern for JSON routes; then align 004 and 005.

## G-L1-107: Demo approvers change a native demo record
- Spec: 005, 006
- Context: "Paid Time Off" (`hr_holidays.leave_type_paid_time_off`) needs a first approver (the employee's approver, Karim) and a
  second approver (`responsible_ids`, natively only the admin user, `hr_holidays/data/hr_leave_type_data.xml:4-18`). The demo file
  adds Hala to `responsible_ids` of that native record and gives her `hr_holidays.group_hr_holidays_user`, so the quickstart can
  show the two-step flow with the personas.
- Options: A. add Hala from the demo file of 005. B. create a project-owned demo type and leave the native one alone.
- Default chosen in the docs: A; the record is the annual leave type of both demo companies.
- Blocking: no
- Status: resolved (2026-12-24, spec 005 T028). Decision: A, the demo file does it.
- Update (2026-12-26, spec 018 T041): the demo uses its own type "Annual leave" with the same two steps (Karim, then Hala).

## G-L1-108: Demo dates age
- Spec: 005, 006
- Context: demo requests and attendances use dates relative to the day the demo database was created. After some days the "future"
  request becomes past, so withdraw and cancel buttons disappear and screenshots show old dates. The quickstarts therefore require a
  fresh `make demo` for every run.
- Options: A. document it (done). B. add a `make demo-refresh` target that re-dates the records.
- Default chosen in the docs: A.
- Blocking: no
- Reviewed 2026-12-25 (spec 006 T033): the quickstarts say to start from a fresh `make demo`; still open.
- Resolve when: the demo is used for a presentation longer than a few days.

## G-L1-109: Password of the administrator in the demo database
- Spec: 006
- Context: brief §13 fixes the persona passwords (`demo`) but not the administrator login used for settings and for the Time Off
  Types menu. The quickstarts of 005 and 006 need that account.
- Options: A. `admin` / `admin` set by `make demo`. B. a random password printed at the end of `make demo`.
- Default chosen in the docs: the quickstarts say "login `admin`, password as set by `make demo`"; spec 001 decides.
- Blocking: no
- Status: resolved (2026-12-25, spec 006 T033). Decision: A. Odoo itself creates `admin` / `admin`
  (`odoo/odoo/addons/base/data/res_users_data.xml:14-16`) and `make demo` does not change it. Only for a local demo database.

## G-L1-110: Arabic plural forms of "days" and "hours" on cards and balances
- Spec: 005, 006
- Context: card and balance texts are built as "%(amount)s days" / "%(amount)s hours". Arabic uses different noun forms for
  1, 2, 3-10 and 11+ ("يوم", "يومان", "أيام", "يوماً"), but a Python `_()` string has one translation. A single form is grammatically
  wrong for some numbers.
- Options: A. one neutral form, for example "الأيام: 19" / "%(amount)s يوم". B. separate strings for singular, dual and plural chosen in
  code. C. write the unit as a separate label next to the number.
- Default chosen in the docs: A. The glossary (`docs/translation-glossary.md`) fixes the word; the native Arabic reviewer decides (G-L1-085).
- Blocking: no
- State (2026-12-25, spec 006 T015): A, "%(amount)s يوم" and "%(amount)s ساعة". The duration of a request comes from Odoo and
  has the right plural ("2 أيام"), so a balance and a duration can show two forms on one page.
- Reviewed 2026-12-25 (spec 006 T033): no change; still open.
- Resolve when: the Arabic review of release 1.0 (spec 006 T035, MANUAL).
- Resolved (2026-12-26, spec 018 T037): B, decided by the maintainer. `amount_form` chooses one of six texts, for cards, balances, the
  list, the detail page and the preview. A native speaker still reads the words in T030.

## G-L1-111: `_hpe_today` as written in the contract fails for portal users
- Spec: 001
- Context: `contracts/methods.md` gave `context_today(self.with_context(tz=self._get_tz()))`. `_get_tz()`
  (`hr_employee.py:1580-1585`) reads `resource_calendar_id.tz`, and a portal user has no read access on
  `resource.calendar` or `hr.employee.public`, so the call raised `AccessError`. A test hides this unless it
  clears the cache first, because values cached by the test setup are read without an access check.
- Options: A) read the timezone only under `sudo()`; B) every caller passes a sudo recordset.
- Default chosen in the docs: A, one `sudo()` in `_hpe_today` that returns only the timezone name.
- Blocking: no.
- Status: resolved (2026-12-16).
- Decision: option A. `plan.md`, `contracts/methods.md` and `research.md` D7 updated; `TestPortalEmployee`
  covers an employee with and without a working calendar.

## G-L1-112: Validation helper signatures in the 001 contract differ from the brief
- Spec: 001
- Context: brief §12 and specs 005 and 013 use `parse_float(value, minimum, maximum)` and
  `validate_upload(file_storage, max_bytes, allowed_mimetypes) -> (filename, mimetype, raw_bytes)`.
  `specs/001-project-foundation/contracts/methods.md` had `min_value`/`max_value`, no `allowed_mimetypes` and
  the order `(filename, content, mimetype)`. It also asked for `message % params` on a lazy string, which
  `LazyGettext` does not support (`odoo/tools/translate.py:589-660`), and gave no message for a single bound.
- Options: A) follow the brief; B) change the brief and specs 005 and 013.
- Default chosen in the docs: A (the brief is binding). One bound only: "Please enter a valid number.".
  With a narrowed `allowed_mimetypes` the wrong-type message still lists all four types.
- Blocking: no.
- Status: resolved (2026-12-16).
- Decision: option A; the 001 contract is updated.
- Resolve when: spec 013 narrows the types; decide then whether its message needs the narrowed list.

## G-L1-113: Hour types that are not authorizations are not offered
- Spec: 005
- Context: the time off form no longer asks for hours, and the authorization form uses one type per company. Odoo's
  own "Unpaid" and "Extra Hours" types are counted in hours (`hr_holidays/data/hr_leave_type_data.xml:55,83`), so
  employees do not see them on the portal.
- Options: A) HR sets the type to "Day" or "Half-Day"; B) offer such types in the authorization form too; C) keep
  hours in the time off form.
- Default chosen in the docs: A. The demo data sets "Unpaid" to half days; the README tells HR (spec 006).
- Blocking: no.
- Status: resolved (2026-12-17).
- Decision: option A, by the maintainer. On the portal, leave is taken in days or half days only; any absence in
  hours is an authorization, with its own type, and never reduces the balance of a leave type.
- Update (2026-12-26, spec 018 T041): the demo has its own type "Unpaid leave" in half days; Odoo's "Unpaid" is unchanged and off the portal.

## G-L1-114: The second allowed time counts for check-in only
- Spec: 003, 005, 018
- Context: some days allow 08:00 - 16:00 or 10:00 - 18:00. Odoo counts attendance, time off and overtime from one
  schedule per employee, so on a 10:00 - 18:00 day an authorization from 16:00 to 18:00 counts 0 hours.
- Options: A) show the second time, count everything from the main schedule, contact HR for a later time; B) the
  employee chooses the time in advance and the native hour computation is changed.
- Default chosen in the docs: A (decided by the maintainer on 2026-12-17). Changed on 2026-12-26 (spec 018, C-25): check-in is possible in
  both times. Time off, authorizations and overtime still use the main schedule, so the example above is unchanged.
- Blocking: no.
- Note: the overtime rule "Outside of a specific schedule" would count 16:00 - 18:00 as overtime on such a day;
  the README warns HR (spec 006).
- Resolve when: spec 016 (overtime) starts, or users ask to choose the time.

## G-L1-115: Native error text could pass through `_hpe_error_message`
- Spec: 001 (finding); 002 to 005 and later specs use it
- Context: the 001 contract returned the text of every `UserError` and `ValidationError`. Odoo raises the same classes
  with its own text, which may name employees (`addons/hr_attendance/models/hr_attendance.py:224,236,248`), and brief
  §6.12 allows fixed messages only. Found in the review of 2026-12-17; nothing called the method yet.
- Options: A) a subclass `HpeUserError` for our own messages, every other error gives the generic text; B) always the
  generic text, and each controller maps its own messages.
- Default chosen in the docs: A, in `tools/validation.py`; the 001 contract and architecture §4.7 and §11 are updated.
- Blocking: no for 001.
- Note: the contracts of later specs still write `raise UserError(...)` for messages shown on the portal. With a plain
  `UserError` the employee sees only the generic text, so those must become `HpeUserError`. Messages shown only in the
  backend may stay `UserError`.
- Resolve when: each later spec is aligned before its first task.

## G-L1-116: The PIN marker `MARK-PIN-29` is refused by Odoo's PIN constraint
- Spec: 003
- Context: `hr.employee` has `@api.constrains("pin") _verify_pin` (`addons/hr/models/hr_employee.py:1323-1327`) that
  requires a PIN to be a sequence of digits. The never-exposed fixture of T002 cannot store the marker `MARK-PIN-29`.
- Options: A) store a digits-only marker (`290029`); B) keep the PIN unset.
- Default chosen in the docs: A; the marker is `290029` in `data-model.md` 6.3, `HPE_MARKERS` and T023.
- Blocking: no.
- Resolve when: the marker list of spec 003 is reviewed.

## G-L1-117: `BaseModel.__getitem__` does not see dot-access field reads
- Spec: 003
- Context: The wage-not-read spy of T011 patches `odoo.models.BaseModel.__getitem__` (`odoo/orm/models.py:6693`),
  but `hr.version.wage` goes through the field descriptor's `__get__` (`odoo/orm/fields.py:1643`) and never calls
  `__getitem__`. The spy therefore sees `"wage"` only when the field is read with bracket access.
- Options: A) read the wage with `version["wage"]` so the spy sees it; B) patch the field descriptor in the test.
- Status: resolved (2026-12-22)
- Decision: B. The spy of `TestWageRule` patches `fields.Monetary.__get__`, which sees both forms, so a read outside the
  switch fails the test. `_hpe_contract_values` still reads `version["wage"]` only inside the switch.
- Blocking: no.
- Resolve when: resolved.

## G-L1-118: A new address could fill an empty Tax ID on the work contact
- Spec: 003
- Status: resolved (2026-12-22)
- Context: `POST /my/address/submit` without `partner_id` creates a child of the user's main contact. When a `vat` is sent
  and the main contact has none, Odoo copies it up (`odoo/addons/base/models/res_partner.py:814-824`). An employee could
  so write one field of a contact that HR manages. Found in the final review of spec 003 (F-05).
- Options: A) refuse a different Tax ID for linked employees; B) accept the native behaviour.
- Decision (2026-12-22, maintainer): A, in `HrPortalAccountGuard._hpe_changes_contact_vat` (FR-061). The unchanged value,
  which the native form always sends, is accepted. Customers keep the native behaviour. Tests in `TestAccountGuard`.
- Update (2026-12-22, independent review): a `vat` sent as a file part without a file name passed the first version of the
  guard, and Odoo wrote its text form to the contact. The guard now compares `str(value)`, as Odoo stores it. Checked and
  safe: `company_name` (Odoo clears it on a child, `res_partner.py:954-955`) and the address of the contact (only children
  of type `contact` write upwards, and the portal creates `invoice`, `delivery` or `other`).
- Blocking: no.
- Resolve when: resolved.

## G-L1-119: Spec 004 `tasks.md` is not in the format of implementation-guide §2.1
- Spec: 004
- Context: `specs/004-geofenced-attendance/tasks.md` was written before the rules of §2.1.
- Blocking: no.
- Status: resolved (2026-12-24)
- Decision: evidence lines, the requirement coverage table, the design rules checklist, the numbers register and the
  measured numbers were added. The task texts keep their old form; the coverage table gives the tasks of each requirement.

## G-L1-120: Security model disagrees with spec 004 on stored accuracy and on clearing the browser
- Spec: 004
- Context: `docs/security-model.md` (personal data table) says the accuracy is "Request only, not stored", and its
  retention rule says the cron clears "the coordinates, IP and browser". Spec 004 stores the accuracy
  (`hpe_in_accuracy_m`, `hpe_out_accuracy_m`, data-model §3, FR-010) and its cron clears the accuracy but keeps the
  browser (`contracts/methods.md` §4, research D9).
- Options: A) follow spec 004 and correct `docs/security-model.md`; B) change spec 004 to match the security model.
- Default chosen in the docs: A for the code (the spec is the more detailed source); `docs/security-model.md` is corrected.
- Blocking: no (it decides T029 only).
- Applied (T029, 2026-12-22): default A. The cron stores and clears the accuracy and keeps the browser, as spec 004
  says; `docs/security-model.md` §6 (personal data table and retention rule) now says the same.

## G-L1-121: `format_duration` writes "08:06", spec 004 writes "8:06" and "0:00"
- Spec: 004
- Context: `contracts/methods.md` §3.3 and research D17 say the attendance hours and totals are formatted with
  `format_duration`, and the same contract, spec US4 and the design mockup show "8:06", "40:22" and
  "0:00". Odoo's `format_duration` (`odoo/tools/misc.py:1659-1670`) pads the hours to two digits: "08:06", "00:00".
  The `since` example "09 Dec 08:57" also differs from `format_datetime(..., dt_format="short")`, which uses the date
  format of the language (en_US: "12/09/2026 08:57").
- Options: A) keep `format_duration` for the rounding and drop the leading zero of the hours (`_hpe_hours_text`);
  B) show "08:06" and correct the documents; C) a custom date pattern for `since`.
- Default chosen in the docs: A for hours; `since` uses `format_datetime` short as the contract names it, so the date
  follows the language. The contract comments now say so.
- Blocking: no.
- Resolve when: users ask for another display.

## G-L1-122: `make coverage ADDON=<addon>` fails on the total of all three addons
- Spec: 004 (also any later spec of a non-core addon)
- Context: tasks.md T033 and the Definition of done ask for `make coverage ADDON=hr_portal_eg_attendance` at least
  90 %. `ADDON` narrows the tests that run, but `.coveragerc` (`source` lists all three addons, `fail_under = 90`)
  reports and checks the total of all three. With only the attendance tests, `hr_portal_eg` (tested by its own tests)
  is mostly unexecuted, so the run of 2026-12-22 printed TOTAL 66 % and exited 2, while every file of
  `hr_portal_eg_attendance` was at 100 % (291 statements, 0 missed). Spec 003 did not meet this: its `ADDON` was the
  core addon itself. Found in T033.
- Options: A) read the addon's own total from the same data (`venv/bin/coverage report --include='<addon>/*'`) and
  check the 90 % on all addons with plain `make coverage`; B) change the `Makefile` so that `ADDON` also limits the
  report (`--include=$(ADDON)/*`); C) run the dependency's tests too.
- Default chosen in the docs: A for spec 004; the evidence gives both numbers.
- Blocking: no.
- Resolved 2026-12-24 with B: `coverage report --include` now lists the selected addons, so `ADDON` also limits the 90 %
  check. `make coverage ADDON=hr_portal_eg_attendance` -> 211 tests, 316 statements, 100 %, exit 0; plain
  `make coverage` -> 597 tests, all three addons, 931 statements, 99 %, exit 0; the report of an addon at 51 % still
  exits 2. Plain `make coverage` checks the total of all addons, not each addon alone.

## G-L1-123: Which files of a request the employee sees on the detail page
- Spec: 005
- Context: The contract lists the names of `attachment_ids`, which are all files of the record. Rule S-09 says that files of internal notes and other files of the record must never be shown. A file that HR adds to the request, or to an internal note on it, is also in `attachment_ids`.
- Options: A) show only the files the employee added; B) show also the files HR added for the employee, once a file can be marked for that.
- Default chosen in the docs: A (more restrictive).
- Blocking: no.
- Resolve when: spec 008 shows the conversation and its files.

## G-L1-124: Longest period of one time off request
- Spec: 005
- Context: Odoo works out the duration day by day. Measured on 2026-12-24: a 10-year request takes 0.4 s, a 99-year one 3.6 s, and one that ends in the year 9999 blocks a worker for minutes. An employee could do that by typing a wrong year, also in the preview. The spec sets no limit.
- Context (review of 2026-12-24): the first day matters too. For a type with an accrual plan Odoo works the plan out up to the first day of the request, and again on every page for a stored one. With a monthly plan a day in 2126 took 28.5 s, and a stored request in 2066 made the list take 4.6 s each time. One year ahead takes 0.07 s with a monthly plan and 1.7 s with a daily one.
- Options: A) at most three years (1096 days), and a first day at most 366 days before or after today, both answered with "Please enter a valid date."; B) a limit per type; C) no limit.
- Default chosen in the docs: A.
- Blocking: no.
- Resolve when: a company needs a longer single request, or one further away (HR can always create it in the Time Off app; one far away on an accrual plan slows the pages of that employee).

## G-L1-125: A portal employee cannot be the manager of another employee
- Spec: 005
- Context: `hr_holidays` makes the manager (`parent_id`) of an employee the time off approver and adds that user to the group "Time Off Responsible", which implies an internal user. For a portal user Odoo refuses to save the employee: "cannot be at the same time in exclusive groups" (seen on 2026-12-24; `hr_holidays/models/hr_employee.py:194-226`). A team leader who only has portal access can therefore not be set as manager once `hr_holidays` is installed.
- Options: A) native behaviour: a manager has an internal user, or no user; B) skip the approver for a manager with a portal user, so that HR approves.
- Default chosen in the docs: A (no portal user can become an approver).
- Blocking: no.
- Resolve when: a company has team leaders without an internal user, or release 3.0 defines approvals in the portal.

## G-L1-126: The country of a shared time off type can hide it without a message
- Spec: 005
- Context: Odoo gives a new time off type the country of the company in which it is created, also when the type has no company (`hr_holidays/models/hr_leave_type.py:75-79`). The portal offers a shared type only to companies of that country, or of every country when it is empty (native company rule). The company settings accept an annual leave or authorization type of another country: its balance or the "Request authorization" button is then missing, and nothing tells HR why. Found on 2026-12-24 in the demo data, where the type now has no country.
- Options: A) keep it and name it in the README: use one type per country, or one created without a country; B) refuse such a type in the company settings.
- Default chosen in the docs: A (nothing is shown that Odoo's own rule hides).
- Blocking: no.
- Resolve when: a group with companies in two countries reports a missing type.

## G-L1-127: The release script pushes for every value of `DRY_RUN` except `1`
- Spec: 006 (script of spec 001)
- Context: `scripts/release_apps.sh` compares `DRY_RUN` with `1` only. `DRY_RUN=true make release-apps` therefore takes the real path: it
  fetches, builds from `origin/main` and pushes `19.0`. Seen on 2026-12-25 on a copy in a clone without a remote.
- Options: A) keep the script and write only `DRY_RUN=1` in the documents; B) accept an empty value, `0` and `1`, and stop with an
  error for anything else, before the first `git` command.
- Default chosen in the docs: A until the maintainer decided.
- Blocking: no.
- Status: resolved (2026-12-25). Decision of the maintainer: B. Another value ends with exit code 2 before the first `git` command
  (`scripts/tests/test_release_apps.sh`, also run by CI).

## G-L1-128: The link rule of cards and tiles accepts encoded and final `..`
- Spec: 006 (rule of spec 002)
- Context: `_hpe_is_own_url` (`hr_portal_eg/controllers/portal.py`) refuses `/../` only. It accepts `/my/ess/..`,
  `/my/ess/%2e%2e/...` and forms with a backslash, which a browser may open outside `/my/ess`. The link stays on the same site, and
  only the code of an addon sets it, never a user. Found on 2026-12-25 in the review of spec 006 (F4).
- Options: A) keep the rule; B) refuse a backslash, `%2e` and a final `/..` too, with these links in `test_card_with_bad_url_dropped`
  and `test_external_url_dropped`.
- Default chosen in the docs: A for 1.0; B is recommended.
- Blocking: no.
- Resolve when: the next change of `controllers/portal.py` (spec 007), at the latest before a link holds a value that a user typed.
- Decided 2026-12-25: B.
- Resolved (2026-12-26, spec 018 T021): B. `_hpe_is_own_url` refuses a backslash, control characters, a space at an end, `%2e` in any case and a part `..` in the path.

## G-L1-129: A dashboard hook that does not return a list breaks the page
- Spec: 006
- Context: `_hpe_safe_hook` protects the call of the hook, but the cleaning runs after it. A hook that returns a number, or a generator
  that fails later, still gives HTTP 500. No addon of release 1.0 does this. Found on 2026-12-25 by reading (review of spec 006, F5).
- Options: A) keep it; B) treat a result that is not a list as a failed hook: log it and return `[]`, with a test.
- Default chosen in the docs: A for 1.0; B is recommended.
- Blocking: no.
- Resolve when: the next change of `controllers/portal.py` (spec 007), before the addons of release 2.0 add their cards.
- Decided 2026-12-25: B.
- Resolved (2026-12-26, spec 018 T022): B. A result that is not a `list` gives one `ERROR` line (hook, type, employee id) and an empty list.

## G-L1-130: The attendance card says "Tap to check in" without a work location
- Spec: 006 (card of spec 004)
- Context: an employee without an allowed work location sees "Tap to check in" on the dashboard. The attendance page then shows "No work
  location is set for you. Please contact HR." and no button. Found on 2026-12-25 by reading (review of spec 006, F6).
- Options: A) keep the text of the approved mockup (G-L1-083); B) an empty subtitle in that case; C) the subtitle "No work location".
- Default chosen in the docs: A for 1.0; B is recommended. B and C read the allowed locations on the dashboard: measure the queries again.
- Blocking: no.
- Resolve when: the maintainer chooses.
- Decided 2026-12-25: B.
- Resolved (2026-12-26, spec 018 T023): B. The second line is empty; the dashboard needs 31 or 32 queries of the allowed 80 (T026).

## G-L1-131: With the `website` addon the header shows the logo of the website
- Spec: 018
- Context: `website` replaces the brand link of the portal header, so an employee sees the logo of the website, not ours. The login, the account
  menu and the names still work. `website` is not a dependency of the addons. Tried on 2026-12-25 on a throw-away database.
- Options: A) leave it: a site with `website` manages its own header; B) a small extra addon for `website`.
- Default chosen in the docs: A. Our template has priority 5, so that `website` can be installed.
- Blocking: no.
- Resolve when: a user of `website` asks for it.

## G-L1-132: A job title typed in an Arabic session becomes a custom title
- Spec: 018
- Context: Odoo compares the typed title with the name of the job in the language of the session (`hr/models/hr_version.py:214-228`). HR who works
  in Arabic and types the English title of the same job makes it a custom title, and it is then shown as typed in both languages.
- Options: A) follow Odoo's mark; B) compare with the name of the job in every language.
- Default chosen in the docs: A, because B would guess what HR meant. To go back: empty the title, or choose the job again.
- Blocking: no.
- Resolve when: HR reports it.

## G-L1-133: Some data stays as typed on Arabic pages
- Spec: 018
- Context: the name of a working schedule (`resource.calendar.name`) and of a company cannot be translated in Odoo. The name of the schedule is shown
  only when the schedule has no rows. The language list in the menu shows each language in its own name ("English (US)").
- Options: A) leave them; B) an Arabic name for schedules too.
- Default chosen in the docs: A. The test of SC-003 leaves out the company name and the language list.
- Blocking: no.
- Resolve when: an employee sees an English schedule name in real use.

## G-L1-134: Without the attendance addon only HR managers edit work locations
- Spec: 018
- Context: the Arabic name of a work location is in `hr_portal_eg`. Odoo lets only `hr.group_hr_manager` change a work location
  (`hr/security/ir.model.access.csv:16-17`); the attendance addon gives this right to Portal Officers. With the core addon alone, an officer cannot
  type the Arabic name of a location.
- Options: A) keep Odoo's rights; B) give the right in the core addon.
- Default chosen in the docs: A: spec 018 adds no access row.
- Blocking: no.
- Resolve when: the core addon is used alone by an officer without the HR manager right.

## G-L1-135: An archived employee whose login is still active gets no message
- Spec: 018
- Context: after the login only a user linked to an **active** employee sees the "no access" message. A person whose employee record is archived is
  treated as a customer: Odoo's normal `/my`, Odoo's header, no message. Archiving already revokes the portal access (spec 002).
- Options: A) like a customer; B) the message for them too.
- Default chosen in the docs: A: a person who left is not an employee, and may still be a customer.
- Blocking: no.
- Resolve when: the maintainer wants the message.

## G-L1-136: Internal users keep Odoo's account menu on portal pages
- Spec: 018
- Context: an internal user who is an employee sees the logo and the name of the company, but Odoo's own menu and the two cards of `/my`, also with
  the flag "Employee Portal Access". The native menu holds the way back to the backend.
- Options: A) as described; B) our menu with a fourth item for the backend.
- Default chosen in the docs: A: the spec speaks of portal employees, and nothing is taken away from internal users.
- Blocking: no.
- Resolve when: internal users use the portal pages every day.
- Update (2026-12-26, spec 018 T032 and T033): the logo and the company name are for every logged-in user now; internal users keep Odoo's menu and
  the two cards of `/my`.

## G-L1-137: The photo of the user is only on the pages of the portal suite
- Spec: 018
- Context: phones hide the user name, so something else has to open the account menu. On the pages below `/my/ess` it is the photo, as before. Odoo
  reads the photo with 5 queries, and T010 allows the header at most 3 queries more than Odoo's own (measured: 2 without the photo, 7 with it).
- Options: A) an icon on the other pages of an employee (`/my`, `/my/security`, "not found"); B) the photo everywhere and a higher bound; C) the photo as
  a picture with its own address, which costs one more request per page.
- Default chosen in the docs: A.
- Blocking: no.
- Resolve when: the maintainer looks at the header by hand (T030).
- Update (2026-12-26, spec 018 T032): the icon is for customers and employees without access too, because they see the same header.

## G-L1-138: With the `website` addon a logged-in employee cannot open the home page at `/`
- Spec: 018
- Context: `HpeHome.index` sends a portal employee from `/` to `/my/ess` (contracts/routes.md §1). With `website` installed, `/` is the public home
  page: customers and internal users see it, a logged-in portal employee does not. The login page and `/odoo` are right with `website` too (tried
  2026-12-25). `TestLoginLanding` expects a login form at `/`, so its tests for `/` fail when `website` is installed.
- Options: A) keep it; B) leave `/` to `website` when that addon is installed.
- Default chosen in the docs: A: release 1.0 does not depend on `website`, and the other pages of the site stay open.
- Blocking: no.
- Resolve when: a company uses the portal and `website` in one database.

## G-L1-139: The core addon does not extend `hr.version`
- Spec: 018
- Context: Odoo exports the name of every model that an addon extends. `hr.version` is called "Version" (`hr/models/hr_version.py:36`), but "Employee
  Contract" when Time Off is installed (`hr_holidays/models/hr_version.py:20`). With a method of ours on that model, the catalog of the core addon
  is wrong in one of the two setups and `TestTranslations.test_template_is_current` fails there (seen 2026-12-26).
- Options: A) `_hpe_job_title_text` on `hr.employee`, which reads `current_version_id`; B) extend `hr.version` and make the test weaker.
- Default chosen in the docs: A: every caller shows the current version of an employee, and no test changes.
- Blocking: no.
- Resolve when: a later spec needs its own field or method on `hr.version`.

## G-L1-140: Annual and casual leave have no shared balance
- Spec: 018
- Context: Egyptian Labour Law 14 of 2025 counts casual leave (at most 7 days a year, 2 at a time) as part of the annual leave. This was read in
  secondary sources, not in the official text. In Odoo every type has its own balance, and nothing limits one request to 2 days. The portal does not
  know the law either: an employee may ask for 7 casual days at once.
- Options: A) two balances that add up to the days of the law (demo: 14 and 7), and the manager refuses a casual request that is too long; B) a
  link between two types and a longest length per type in our addon.
- Default chosen in the docs: A, decided by the maintainer on 2026-12-26. The README of the leave addon tells HR.
- Blocking: no.
- Resolve when: a company with real data asks for it; a lawyer or HR checks the days first.

## G-L1-141: Time off types that appear later are on the portal at once
- Spec: 018 (switch of spec 005)
- Context: the demo data switches off every type that exists at its installation. `hpe_portal_available` is on by default, so a type that HR creates
  or that another addon brings later is offered to employees. A company without demo data starts with all types of Odoo that have no country, and those
  of its own country.
- Options: A) keep the default and tell HR in the README; B) off by default: then a new installation offers nothing until HR ticks a type.
- Default chosen in the docs: A, the default of spec 005.
- Blocking: no.
- Resolve when: the maintainer looks at the list of a database without demo data.

## G-L1-142: Nothing limits how often an employee asks for the contract PDF
- Spec: 018
- Context: each download starts wkhtmltopdf and keeps one server process busy for about 1.2 s (measured 2026-12-26). An employee with access who
  asks again and again can slow a small server down. The PDFs of Odoo itself have the same property.
- Options: A) no limit in the addon, the web server limits requests; B) keep the PDF for some minutes; C) count the downloads per employee.
- Default chosen in the docs: A: the route needs a login with portal access, and a stored copy would be one more place with personal data.
- Blocking: no.
- Resolve when: the server is set up for real use, or the log shows many downloads.

## G-L1-143: An SVG or WebP logo is not in the contract PDF
- Spec: 018
- Context: wkhtmltopdf cannot draw WebP, and an SVG may load other files while it is drawn. The page shows such a logo, the PDF shows the
  initials of the company instead.
- Options: A) initials in the PDF; B) convert the logo to PNG on the server.
- Default chosen in the docs: A: PNG and JPEG are the usual formats, and nothing is converted.
- Blocking: no.
- Resolve when: a company has only such a logo.

## G-L1-144: Odoo may approve extra hours by itself
- Spec: 018
- Context: check-out has no limit because of overtime. When a company lets Odoo count extra hours, the default of `attendance_overtime_validation` is "Automatically Approved".
- Options: A) name the setting in the quickstart; B) change the setting when the addon is installed.
- Default chosen in the docs: A: it is a setting of Odoo that HR owns. The portal never calls recorded time approved.
- Blocking: no.
- Resolve when: spec 016 (overtime requests) is planned.

## G-L1-145: A forgotten check-out counts no hours until HR corrects it
- Spec: 018
- Context: Odoo allows one open attendance, so the next check-in ends the old one with 0 hours and a mark (research D24). With "Absence Management" on, that day may show
  negative extra hours until HR types the real time.
- Options: A) 0 hours and a mark; B) Odoo's automatic check-out, which adds the expected hours plus a tolerance.
- Default chosen in the docs: A: too little and visible is safer than hours that nobody worked.
- Blocking: no.
- Resolve when: the maintainer has tried it, or spec 016 brings the correction request.

## G-L1-146: The monthly quota of authorizations refills only approved time
- Spec: 018 (005)
- Context: An accrual plan of Odoo fills the quota up to its cap on the 1st, and counts only approved requests as used. A request that is still pending then reduces the new month too, and a request for
  the 1st itself, approved before, is refilled at once (measured, research D28 of spec 018). When HR refuses an approved request of a past month, its hours come back on
  top of the full quota of the new month, above the cap (11 instead of 8 hours, measured). Only a monthly plan is supported: every accrual plan is called "this month".
- Options: A) keep Odoo's plan and tell HR to answer requests before the month ends; B) one allocation per month and employee; C) a limit engine of our own (against FR-024 of spec 005).
- Default chosen in the docs: A.
- Blocking: no.
- Resolve when: HR reports a wrong balance, or Odoo changes the accrual of hours.

## G-L1-147: The employee and the schedule must have the same timezone
- Spec: 018
- Context: Odoo stores time off in the timezone of the employee, the hours of work are in the one of the schedule. When they differ, a full day off does not cover the day, and the
  portal offers a check-in (F-04 of the review). Odoo fills the timezone of a new employee from the user who creates it.
- Options: A) one line in the README for HR; B) a warning on the form of the employee; C) convert the time off again on the portal.
- Default chosen in the docs: A. C would disagree with Odoo's own calendar.
- Blocking: no.
- Resolve when: a company works in more than one timezone, or HR reports a wrong day.

## G-L1-148: A day off of one date cuts a shift over midnight
- Spec: 018
- Context: Odoo takes away the hours of the date. Off on Sunday: the part of the Sunday night shift after midnight stays open. Off on Monday: that shift ends at midnight, and whoever
  comes at 00:30 is refused (F-05 of the review; research D23).
- Options: A) HR enters time off for both dates; B) a day off takes the whole shift that starts on it.
- Default chosen in the docs: A: the portal does not count time off in another way than Odoo.
- Blocking: no.
- Resolve when: a company with night shifts uses the portal.

## G-L1-149: A later record of HR blocks the check-out of the same day
- Spec: 018
- Context: HR adds a record that starts after an open check-in, for example 09:00 to 10:00 while the employee is at work since 08:00. Odoo allows no attendances that overlap, so no check-out
  after it can be stored, neither by its own method nor directly. The portal answers "Something went wrong" and changes nothing (F-08 of the review).
- Options: A) leave it to HR, who has to correct the wrong record; B) a message of its own.
- Default chosen in the docs: A.
- Blocking: no.
- Resolve when: it happens in real use, or spec 016 brings the correction request.

## G-L1-150: When hours cannot show that a check-out was forgotten
- Spec: 018
- Context: Without an end between two days (a flexible schedule, none, or around the clock) nobody can tell a forgotten check-out from work on the same working day, so the hours until a late
  check-out count. The same is true for up to 4 hours after a shift when the next one begins less than an hour after its end (research D24).
- Options: A) keep it: a person at work is never told that they forgot; B) a limit of hours per attendance, as a setting.
- Default chosen in the docs: A. HR sees such days in Odoo's filter "Errors" (more than 16 hours).
- Blocking: no.
- Resolve when: a company with such schedules uses the portal.

## G-L1-151: Where HR sees that a request covers worked time
- Spec: 019 (005)
- Context: The warning stands on the form of the request in Odoo. Who approves from the list, the kanban cards or an activity without opening the request does not see it, and an approval is never
  blocked. After such an approval the same hours count as work and, by Odoo, as extra hours.
- Options: A) keep it: HR decides, and Odoo's setting "Extra Hours Validation: Approved by Manager" keeps extra hours waiting; B) ask for a confirmation at the approval; C) refuse the approval.
- Default chosen in the docs: A.
- Blocking: no.
- Resolve when: HR reports approvals that nobody wanted.

## G-L1-152: The monthly quota was wrong after a change of the hours per day
- Spec: 018 (005)
- Context: Odoo stores a balance in hours as days. In `hr.leave.allocation._process_accrual_plans` it adds hours, and shows them, with the hours per day of the first day of the
  allocation, but divides the cap and the used hours by those of the day of the accrual. With another schedule on that day the quota of 8 hours was wrong (measured with our window
  "Change Working Hours" on 2027-01-01; the same code in the Odoo builds of 2026-11-12, 2026-12-02 and 2027-01-01):

  | Hours per day | Left in the next months before | Now |
  |---|---|---|
  | always 8 | 8 | 8 |
  | 8, then 24 (the demo schedule "every day, any time") | 2.67 | 8 |
  | 8, then 6 in Ramadan, then 8 | 10.67 in the month that begins in Ramadan, then 8 | 8 |
  | 6 on the first day of the allocation, then 8 | 6 | 8 |
  | 8, then 12 | 5.33 | 8 |
  | 24 hours used in four months, then 24 / then 6 in Ramadan | 0 / 16 | 8 / 8 |

- Options: A) every step of the accrual uses the hours per day of the first day, for balances in hours with an accrual plan only; B) tell HR to start a new allocation at each change of the
  schedule; C) a limit engine of our own (against FR-024 of spec 005).
- Default chosen in the docs: A.
- Blocking: no.
- Status: resolved (2027-01-01)
- Decision: A, in `hr_portal_eg_leave/models/hr_leave_allocation.py`, without a new `sudo()`. Before each accrual the hours that are stored also win over the days, because the lines of a
  schedule can be edited. Tests: `TestAuthorizationSchedule`. Balances in days and allocations without a plan stay as in Odoo.
- Limits: a balance that was wrong before is right on the next 1st, except when more hours were used than its wrong total: HR then sets the hours of the allocation to the used hours plus one
  month (`test_wrong_balance_after_many_used_hours`). An allocation that starts inside a month gets only a part of the hours for that month, as in Odoo.
- Limit of the window "Change Working Hours", also in 1.0.0: with another schedule on a version Odoo writes the days of every approved allocation in hours again (`hr_holidays/models/hr_version.py:127-134`),
  and `hr_holidays_attendance`, which Odoo installs by itself beside Time Off and Attendances, refuses this write for a user who is no Officer of Time Off, also under `sudo()`
  (`hr_holidays_attendance/models/hr_leave_allocation.py:47-51`). So an HR manager without that right cannot give such an employee the hours of Ramadan: the window names the employee and changes
  nothing for them. Measured on 2027-01-01: refused with a last day in the Odoo builds of 2026-11-12 and 2026-12-02, and without a last day too in the newest one; with the right everybody is
  changed. Default: both README files ask for the right. Resolve when: HR managers without it have to use the window; that needs a decision, because the change then goes past Odoo's check.
