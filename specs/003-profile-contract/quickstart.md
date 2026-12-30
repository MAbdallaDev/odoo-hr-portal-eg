# Quickstart: Employee profile, job and contract summary

Goal: see spec 003 working on the demo database and run its tests. Commands are from the repository root (see
`docs/dev-environment.md`). Demo users have password `demo` (demo data only, never use on a real database). Prerequisite:
specs 001 and 002 are done.

## 1. Prepare

```bash
make demo              # creates and installs hrp_demo with the personas of spec 001 and the contract data of spec 003
make run DB=hrp_demo   # http://localhost:8020
```

Use two browser profiles (or a normal and a private window) so two personas can be logged in at once. Personas (brief
section 13): Mona and Youssef (portal employees of Nile Heights Developments), Karim (their manager, internal), Hala (HR officer), Omar (user
and group, portal flag off), Ahmed (portal employee of Nile Heights KSA), Sara (portal customer, not an employee).

## 2. Mona reads her contract (User Story 1)

1. Log in at `/web/login` as `mona` / `demo`, open `/my/ess`. The first three tiles are **My Contract**, **My Department**,
   **My Profile**.
2. Open **My Contract** (`/my/ess/contract`). Expected (one sheet since spec 018): Job part (job title Sales Representative, department Sales, manager Karim
   Fathy, work location Cairo HQ), Working hours part ("40 hours per week", a table with one row per working day; Sunday and Thursday show "08:00 - 16:00 or
   10:00 - 18:00"; no schedule name), Contract period part (type
   "Permanent", status "Active", start date, end "Open-ended").
3. Check that nothing of her older version appears: the text "Junior Sales Representative" is **not** on the page (it is her
   2020 version, `hpe_version_mona_old`). There is no wage part.
4. Try other ids: open `/my/ess/contract?employee_id=1`, `/my/ess/contract?version_id=1` (same page, her own data) and
   `/my/ess/contract/1` (404 page).

## 3. The wage (User Story 3)

0. Once, on a fresh database: `admin` belongs only to "YourCompany". As `admin` open Settings > Users & Companies > Users, open
   your own user, add "Nile Heights Developments" and "Nile Heights KSA" to **Allowed Companies**, save and reload. Then pick
   "Nile Heights Developments" in the company menu at the top.
1. As the Odoo administrator (a second window, `/web`, login `admin`, password as set by `make demo`): Settings > Employee Portal:
   switch **Show Wage** on for "Nile Heights Developments" and save (an administrator must save, gap G-L1-021).
2. Reload Mona's contract page: a part **5. Wage** with **Monthly gross wage** appears with the amount of her current
   version (her 2020 value 7,311.00 is never shown). Open `/my/ess`, `/my/ess/profile`, `/my/ess/department`, `/my`: no amount anywhere.
3. Log in as `ahmed` (Nile Heights KSA): his contract page has no wage part (the setting is per company).
4. Switch the setting off again and reload Mona's page without logging in again: the row is gone.

## 4. Profile (User Story 2)

As Mona open **My Profile**: photo or initials, name, job title, company, department, work email, work phone, work mobile and the
sentence "These details are managed by HR. To change them, please contact HR." There is no field, button or form.

## 5. Department (User Story 5)

As Mona open **My Department**: "Sales", the manager Karim Fathy and the list of colleagues of Sales (Mona marked "You", Youssef, ...)
with their job titles and nothing else. Youssef's email and phone are not shown. Karim is listed too: his version has the
Sales department.

## 6. The native "My account" page (User Story 6, gap G-L1-023)

1. As Mona open `/my/account`: you land on My Profile with "Your contact details are managed by HR. Please contact HR to change them."
2. Browser console on any `/my` page, as Mona (replace the numbers with her partner id shown in Settings > Users as admin):

   ```javascript
   const f = new FormData();
   f.append("csrf_token", odoo.csrf_token);
   f.append("partner_id", "<Mona's partner id>");
   f.append("name", "Hacked"); f.append("email", "x@example.test"); f.append("phone", "123");
   f.append("address_type", "billing"); f.append("country_id", "1");
   fetch("/my/address/submit", {method: "POST", body: f}).then(r => r.text()).then(console.log);
   ```

   Expected: `{"invalid_fields": [], "messages": ["Your contact details are managed by HR. Please contact HR to change them."]}`;
   Mona's name, email and phone are unchanged (check as Hala in the employee form).
3. As Mona open `/my/security`: changing the password still works (use a throw-away database only).
4. As Sara (`sara.customer` / `demo`) open `/my/account`: the standard Odoo page opens and her address can be saved.

## 7. Negative security checks

- Sara, Omar and an anonymous visitor open `/my/ess/profile`, `/my/ess/contract`, `/my/ess/department`: Sara and Omar are sent to
  `/my` with "Your account does not have access to Employee Self-Service. Please contact HR."; the visitor to the login page.
- Revoke while logged in: keep Mona on `/my/ess/contract`; as Hala press **Revoke Portal Access** on Mona's employee form; reload
  Mona's page: you are sent to `/my` with the notice. Grant again as Hala; reload: the page works again.
- RPC as Mona (console on `/my`):

  ```javascript
  const call = (model, method, args) => fetch(`/web/dataset/call_kw/${model}/${method}`, {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({jsonrpc: "2.0", method: "call", params: {model, method, args, kwargs: {}}}),
  }).then(r => r.json()).then(j => j.error ? j.error.data.name : j.result);
  await call("hr.version", "search_read", [[], ["wage"]]);        // expected: odoo.exceptions.AccessError
  await call("hr.employee", "search_read", [[], ["job_title"]]);   // expected: odoo.exceptions.AccessError
  await call("hr.employee", "_hpe_contract_values", [[1]]);        // expected: error, private method
  ```

- Deactivation: as Mona (or in a throw-away database) POST `/my/deactivate_account` from `/my/security`: you are sent to `/my` with
  "Your account is linked to your employee record, so it cannot be deleted here. Please contact HR."; the user stays active.

## 8. Run the tests

```bash
make test ADDON=hr_portal_eg                                                   # everything
make test ADDON=hr_portal_eg TEST_TAGS=hpe_security                            # security tests only
make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestContractValues        # contract values
make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestWageRule              # wage rule
make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestNeverExposed          # sentinel markers
make test ADDON=hr_portal_eg TEST_TAGS=/hr_portal_eg:TestAccountGuard          # G-L1-023
make demo-ci                                                                   # demo data checks
make lint
```

Expected: all green and a clean log. `TestRpcSelfRead` proves FR-053 (G-L1-036 resolved): group-limited own-user fields are refused and no marker is returned.

## 9. Record the result

This quickstart is a MANUAL step (`tasks.md` T035): only the maintainer runs it and ticks it. Write the result in the Evidence line of T035 ("Quickstart run on <date>: all steps passed", or the
failing step). Then check the pages at 360 px and at 992 px or wider, in English and Arabic, with the "Design rules checklist" of `tasks.md` (T036). A script may prepare the demo database; only the person
who looked at the pages reports these steps as done.
