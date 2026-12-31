# Quickstart: Portal access, security model and portal shell

Goal: see spec 002 working on the demo database and run its tests. Commands are from the repository root, in
Ubuntu (see `docs/dev-environment.md`). Demo users have password `demo` (demo data only, never use on a real database).

## 1. Prepare

```bash
make demo              # creates and installs hrp_demo with the demo personas of spec 001
make run DB=hrp_demo   # http://localhost:8020
```

Personas: Hala (HR officer), Mona and Youssef (employees, company A), Ahmed (company B), Omar (user and
group, access flag off), Sara (portal customer, not an employee).

## 2. Grant access to a new employee (User Story 1)

1. Log in at `/web` as Hala. Open Employees, then create an employee "Test Person" with work email
   `test.person@example.com` and save.
2. Press **Grant Portal Access**. The dialog shows the login `test.person@example.com` and "Send Invitation
   Email" ticked. Confirm.
3. Expected: a notification, the badge "Portal Access: Active", a note in the chatter, and a new portal user
   (Settings, Users) in company A only. In a development setup without a mail server the notification says the
   invitation could not be sent; as an administrator open the user and set a password (G-L1-026).
   To see the new portal user in Settings, Users, the administrator must have the employee's company in
   "Allowed Companies" and select it in the company switcher (Odoo hides portal users of other companies).
   If the grant says "A user with this email already exists", an earlier test left a user with that email:
   link it on the employee's Settings tab (Related User) or archive it, then grant again.
4. Press the button again: nothing changes (it is hidden once the status is Active).

## 3. Grant access to an existing user (Omar)

Open Omar's employee form: status "Not Granted". Press **Grant Portal Access**: the dialog shows his existing
login read-only. Confirm: his user keeps its portal type and groups (in the demo data he already has
"Portal Employee") and the access status becomes Active.

## 4. Use the portal (User Story 2)

Private window, log in as Mona at `/web/login`, open `/my`: the card "Employee Self-Service" is shown. Open it:
`/my/ess` shows "Welcome, Mona ...", with job title, department and company. Without other specs installed you see
the empty state "Nothing to show yet". Log in as Ahmed: his own values only.

## 5. Revoke while logged in (User Story 3 and 5)

1. Keep Mona's window open on `/my/ess`.
2. As Hala press **Revoke Portal Access** on Mona's form and confirm (note logged, flag off, user still active).
3. In Mona's window reload `/my/ess`: you are sent to `/my` with "Your account does not have access to Employee
   Self-Service. Please contact HR." The card is gone. She is still logged in (G-L1-022).
4. Grant again as Hala; reload: `/my/ess` works without logging in again.
5. Archive an employee with access: access is revoked; un-archive does not restore it (G-L1-027).

## 6. Negative checks

- Sara opens `/my/ess`: sent to `/my` with the same notice, no card.
- Anonymous visitor opens `/my/ess`: sent to the login page.
- RPC check as Mona (browser console on `/my`, or `curl` with her session): a `call_kw` of `res.users.write`
  with `{"work_location_id": 1}` on her own user answers an `odoo.exceptions.AccessError`; a `search_read` on
  `hr.employee` is refused; `res.users` returns only her own record.
- As a plain internal user, Employees, Employee Portal menu is not shown.

## 7. Settings (User Story 6)

As the Odoo administrator open Settings, "Employee Portal": switch "Show Wage" and set the maximum upload size
(1 to 25). Values are per company (switch company to verify). A manager who is not an Odoo administrator
sees the app but cannot save (G-L1-021).

## 8. Run the tests

```bash
make test ADDON=hr_portal_eg                         # everything
make test ADDON=hr_portal_eg TEST_TAGS=hpe_security  # security tests only
make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestResUsersProtection   # G-L1-008
make lint
```

Expected: all green; tests that need mail mock `_action_reset_password` (no mail is sent while testing).

## 9. Look and feel (manual, only the maintainer ticks it)

Repeat in English, then in Arabic (right to left), as Mona (Persona with access) and as Sara (no access):

1. Phone width 360 px (browser dev tools): the dashboard, the navigation and the breadcrumbs fit without sideways
   scrolling; breadcrumb links, navigation links and tiles are easy to tap (at least 44 px high).
2. Header (FR-027): white with a bottom border, as wide as the page, company logo (without one: its initials)
   and the user's photo 32 px high, since spec 018 the company name beside the logo; the user's name is hidden on phones. On `/my` as Sara the header shows the same company, with Odoo's own menu (spec 018).
3. Cards and tiles: two cards per row, three tiles per row, long names do not overflow; the empty state shows when
   there are no tiles.
4. Arabic: text, breadcrumbs and navigation mirror correctly; the employee's name stays readable inside the
   welcome line.
