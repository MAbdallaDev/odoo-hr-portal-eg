# Quickstart: Dashboard, translations, demo data and release 1.0 (manual test)

Prerequisite: specs 001-005 done and their tests green. Persona data: brief §13; passwords of the personas are `demo` in the
demo database only. The numbers below come from the demo files of specs 004 and 005; demo dates are relative to the day
`make demo` ran (gap G-L1-108), so start every run from a fresh demo database. Browser location works on
`http://localhost:8020` and on HTTPS only; a GPS position can be faked, so check-in reduces mistakes but does not prove
presence.

## 0. Commands

```bash
make lint                                                # pre-commit hooks, must be clean
make test                                                # all three release 1.0 addons, all tags, clean log
make test TEST_TAGS=hpe_security                         # security tests of every spec
make test TEST_TAGS=hpe_release CHECK_ARGS=hr_portal_eg_attendance   # all release 1.0 addons together (T006, T007)
make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestDashboardCards
make demo                                                # fresh hrp_demo, demo data, Arabic loaded
make demo-test                                           # demo tests on a fresh test database (T017)
make run DB=hrp_demo                                     # http://localhost:8020
make i18n ADDON=hr_portal_eg                             # rewrite .pot and ar.po (also _attendance, _leave)
make reinstall-check                                     # install, uninstall, install again; prints check_reinstall: OK
make coverage ADDON=hr_portal_eg                         # repeat for hr_portal_eg_attendance and hr_portal_eg_leave
make test-ci                                             # the same inside the CI image
DRY_RUN=1 make release-apps                              # prints the Apps Store tree, pushes nothing
```

## 1. Prepare

1. `make demo` and wait for the clean-log message, then `make demo-test` (expected: green, every persona exists).
2. `make run DB=hrp_demo`. Use two browser profiles (or a normal and a private window) so two personas can be logged in at
   the same time. Portal: `http://localhost:8020/my/ess`; backend: `http://localhost:8020/odoo`.
3. For the check-in steps open Chrome DevTools > More tools > Sensors and set a custom location (see §2.1 and §2.4).

## 2. One persona at a time

### 2.1 Mona Adel (portal employee, Cairo HQ)

1. Log in at `/web/login` as `mona` / `demo`, open `/my/ess` (the "Employee Self-Service" card on `/my`).
2. Expected cards, in this order (two per row on a phone width, the last one on the full row): "Annual leave balance" = "12 days" with
   subtitle "2 days pending approval" (neutral tone), "Pending requests" = "1" with subtitle "Waiting for approval" (warning tone), "Attendance" =
   "Not checked in" with subtitle "Tap to check in" (neutral tone). 12 = 14 allocated, 2 approved (spec 005 demo).
3. Expected tiles, three per row, in this order: My Contract, My Department, My Profile, Attendance, Time Off.
4. Tap every card and every tile: each opens its page with no error (contract, department, profile, attendance, time off).
5. Check in: in DevTools Sensors set latitude `30.0712`, longitude `31.0175`, accuracy `10` (Cairo HQ). On `/my/ess/attendance`
   press "Check in". Go back to `/my/ess`: the attendance card says "Checked in since HH:MM" (your local time) in the success tone
   with subtitle "Cairo HQ". Check out again: the card says "Checked out at HH:MM" in
   the neutral tone (spec 018).
6. Nothing on the dashboard shows money: no wage, no salary, no amount, even after §2.6.

### 2.2 Youssef Hassan (portal employee, Alexandria branch)

1. In a private window log in as `youssef` / `demo`, open `/my/ess`. The cards show his own values: balance "14 days" (no request
   in the demo), "Not checked in", "Pending requests" = "0" in the neutral tone. None of Mona's numbers appears.
2. Set the sensor to `31.2001`, `29.9187`, accuracy `10` and check in: the card shows "Checked in since ..." with subtitle
   "Alexandria Branch".

### 2.3 Karim Fathy (internal, direct manager)

1. Log in at `/web/login` as `karim` / `demo`, open `/odoo`, Time Off > Management > Time Off. Mona's pending request is listed
   (spec 005 quickstart §4 approves it). Karim approves only the requests of his team.
2. After the approval step, reload Mona's dashboard: "Pending requests" still counts the request while it is "Second Approval",
   and the balance is unchanged until it is refused or cancelled.

### 2.4 Hala Samir (internal, HR officer)

1. Log in as `hala` / `demo`, open `/odoo`. Open Employees > Employee Portal > Work Locations, then "Cairo HQ": geofence enabled,
   `30.0712`, `31.0175`, radius 150.
2. Open the employee form of Mona: the grant/revoke portal access buttons exist (spec 002). Revoke access, reload Mona's
   dashboard in her window: it redirects to `/my` with the "no access" notice; grant access again and the dashboard returns.
3. Validate Mona's request as the second approver (spec 005 quickstart §4). Mona's dashboard then still shows the balance
   reduced by the request and "Pending requests" = "0".

### 2.5 Ahmed Saleh (portal employee, second company)

1. Log in as `ahmed` / `demo`, open `/my/ess`. Cards: balance "14 days", "Not checked in", "Pending requests" = "0".
2. Open `/my/ess/attendance`: the allowed location is Riyadh Office only (`24.7136`, `46.6753`). With the sensor still on Cairo
   HQ the check-in is refused with the "outside" message; with Riyadh coordinates it is accepted.

### 2.6 Hide the balance card and check the wage rule (administrator)

1. Log in as the Odoo administrator (`admin` / `admin`, gap G-L1-109). Once: Settings > Users > Administrator, add Nile Heights Developments to the
   allowed companies, save, and choose that company at the top right. Settings > Employee Portal >
   Time Off: clear "Annual Leave Type" for Nile Heights Developments, save. Reload Mona's dashboard: the "Annual leave balance" card is gone, the
   other two cards are unchanged. Set the type back to "Annual leave".
2. Settings > Employee Portal: switch on the wage setting (`hpe_show_wage`, label "Show wage" or as named by spec 002) for Nile Heights Developments and save. Open Mona's `/my/ess/contract` (the wage appears
   there) and then `/my/ess`: no wage and no amount on the dashboard. Switch "Show wage" off again.

### 2.7 Sara Customer (portal customer, not an employee)

1. Log in as `sara.customer` / `demo`. `/my` has no Employee Self-Service entry. Open `/my/ess` directly: you are redirected to
   `/my` with the "no access" notice. Open `/my/ess/time-off` and `/my/ess/attendance`: same redirect.

### 2.8 Omar Nabil (portal user without portal access, release 3.0 persona)

1. The demo gives Omar the group but not the flag "Employee Portal Access" (G-L1-020). Log in as `omar` / `demo`: `/my/ess`
   redirects to `/my` with the "no access" notice. Nothing else is tested for this persona in release 1.0.

## 3. Negative security checks

Employee ids: open the backend Employees list as Hala, open Youssef and read the number in the URL (`.../hr.employee/<id>`).

1. No data of another employee: in Mona's window open `/my/ess?employee_id=<Youssef's id>`. The dashboard still shows Mona's
   own values (the parameter is ignored).
2. Hooks are not callable through JSON-RPC: as Mona run in the console
   `fetch('/web/dataset/call_kw/hr.employee/_hpe_dashboard_cards', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({jsonrpc: '2.0', method: 'call', params: {model: 'hr.employee', method: '_hpe_dashboard_cards', args: [[<Youssef's id>]], kwargs: {}}})}).then(r => r.json()).then(console.log)`.
   Expected: an error object (private method / access error), no card list. Repeat with `_hpe_service_tiles` and in Sara's
   window.
3. Direct model reads: as Mona run the same call with `hr.leave`, `hr.attendance` and `hr.employee` and method `search_read`:
   expected access errors, no records.
4. Anonymous: in a window without login open `/my/ess`: redirect to `/web/login?redirect=/my/ess`.
5. Sara and Ahmed: Sara is redirected (§2.7); Ahmed's dashboard (§2.5) never lists Mona's or Youssef's values.
6. State change by GET: open `/my/ess` ten times: no attendance, request or message appears in the backend (the dashboard only reads).
7. Wage: with "Show wage" on (§2.6) search the dashboard HTML (View Source, find the wage digits): not found.

## 4. Arabic and phone width

1. Load check: `make demo` loads Arabic. Choose Arabic in the language list at the bottom of Mona's page (`/my/account`
   is closed for employees, spec 003; or set the language on the user in the backend) and open `/my/ess`: titles, card text, tile names and notices are Arabic; the page flows right to left and icons and
   spacing are mirrored.
2. In DevTools choose a 360 px wide device. Expected: two cards per row, three tiles per row, no horizontal scroll, no overlapping
   text, in English and in Arabic. Check every release 1.0 page: dashboard, profile, contract, department, attendance, time off
   (list, form, detail).
3. Block location for the site in Chrome (lock icon > Site settings > Location: Block) and press "Check in": the message is the
   Arabic text, not English. This proves that the browser messages are translated (research D6).
4. Run `make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestTranslations` (and the same for the other two addons): green.
   The right-to-left look is checked by eye. It needs `rtlcss` (`make rtlcss`; installed, G-GEN-012).
5. Switch the language back to English; the same pages show English text without error. A string that is missing from `ar.po` shows
   in English.

## 5. Release checklist (evidence for the pull request)

Tick each item and paste the command output or file name.

- [ ] `make lint` clean.
- [ ] `make test` green, log clean (no WARNING, ERROR, CRITICAL, traceback).
- [ ] `make test TEST_TAGS=hpe_security` green.
- [ ] `make test TEST_TAGS=hpe_release CHECK_ARGS=hr_portal_eg_attendance` green and not skipped (the test count is not zero).
- [ ] `make coverage ADDON=hr_portal_eg`, `... hr_portal_eg_attendance`, `... hr_portal_eg_leave`: each at least 90 %.
- [ ] `make demo` clean; `make demo-test` green; this quickstart §2-§4 done on a fresh demo database.
- [ ] `make reinstall-check` prints `check_reinstall: OK` (install, uninstall and install again, three clean logs).
- [ ] `make test-ci` green.
- [ ] Each of the four addons has `README.rst`, `static/description/index.html`, `icon.png` (128 x 128), `cover.png` and at least two
      screenshots; the attendance addon and the app also have `checkin.gif`; the README and page of attendance say that location can be faked and that check-in
      needs HTTPS or localhost.
- [ ] `ar.po` and the `.pot` exist for each addon and contain no empty translation; the glossary check test is green.
- [ ] Manifests are `19.0.1.0.0`, license `LGPL-3`, author "Mostafa Abdallah", no Enterprise dependency.
- [ ] `CHANGELOG.md` contains the heading `## [1.0.0]` with the day of the merge and an empty `## [Unreleased]` above it.
- [ ] After the merge and on the author's request (T036): `git tag -l v1.0.0` lists the local tag; it has not been pushed.
- [ ] `DRY_RUN=1 make release-apps` lists exactly the four addon folders plus `LICENSE` and `README.md`.
- [ ] The author approved publishing on the Odoo Apps Store in writing; without that approval `make release-apps` (without
      `DRY_RUN=1`) and `git push` of the tag are NOT run (FR-023).
- [ ] The gaps G-L1-080 to G-L1-089 and G-L1-101 to G-L1-110 were reviewed and are still accurate.
