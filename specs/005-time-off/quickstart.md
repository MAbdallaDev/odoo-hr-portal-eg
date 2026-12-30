# Quickstart: Time off (manual test)

Prerequisite: specs 001-004 done. Persona data: brief §13. Passwords of the personas are `demo` in the demo database only.
The balances, requests and approvers below come from the demo file of this spec (task T028). Demo dates are relative to the
day `make demo` ran (gap G-L1-108): start from a fresh `make demo` every time you repeat this script.

## 0. Commands

```bash
make test ADDON=hr_portal_eg_leave                       # all automated tests of this spec
make test ADDON=hr_portal_eg_leave TEST_TAGS=hpe_security
make coverage ADDON=hr_portal_eg_leave                   # target: at least 90 %
make demo                                                # fresh hrp_demo, demo data, Arabic loaded
make run DB=hrp_demo                                     # http://localhost:8020
```

From Windows: `wsl -d Ubuntu-24.04 --cd ~/odoo_projects/odoo-hr-portal-eg -- make demo`.

Use two browser profiles (or one normal and one private window) so two personas can be logged in at the same time. The backend
is at `http://localhost:8020/odoo`, the portal at `http://localhost:8020/my/ess`.

## 1. Configure (administrator)

1. Log in at `/web/login` as the Odoo administrator of the demo database (`admin` / `admin`,
   gap G-L1-109). Open Time Off > Configuration > Time Off Types (this menu needs the Time Off "Administrator" role).
2. Open "Annual leave". The form has a group "Employee Portal" with the checkbox "Available on Employee Portal", ticked.
3. Create a type "Compensatory Days" (Requires allocation off), untick "Available on Employee Portal", save. It stays hidden on
   the portal in step 3.2.
4. Open Settings > Employee Portal: the block "Time Off" shows "Annual Leave Type" = "Annual leave" and
   "Authorization Type" = "Authorization", from 1 to 3 hours.
5. Try to choose a type that belongs to Nile Heights KSA in the settings of Nile Heights Developments: Odoo refuses with "The annual leave type must
   be shared or belong to this company." (create such a type first, with company "Nile Heights KSA", if none exists).
6. Log in as `hala` / `demo`: she can open Time Off > Management but cannot open Configuration > Time Off Types (gap G-L1-102).

## 2. See balances and requests (Mona)

1. In the second browser log in as `mona` / `demo`; open `/my/ess` and tap the tile "Time Off" (calendar icon). The page
   `/my/ess/time-off` opens.
2. Expected: a card "Annual leave" showing "12 days" (14 allocated, minus 2 approved days) and "2 days pending approval" (they are
   taken off with the approval; Odoo's own Time Off dashboard takes them off at once, compare with step 4.6), a card "Casual leave" with "7 days" and a card "Authorization" with "8 hours".
   "Compensatory Days" is not shown.
3. Expected: two requests, newest start date first: one "Pending", one "Approved". On a 360 px wide window the table becomes cards.
4. Open the approved request: type, dates, duration, "Approved", native state label "Approved", no buttons (it started in the
   past). Open the pending one: "Pending", native label "To Approve", a "Withdraw" button and no "Cancel request" button.

## 3. Request time off (Mona)

1. Press "Request time off". The type list contains exactly the seven demo types of `specs/018-level-1-changes/data-model.md` §5 ("Annual leave"
   first), and no "Compensatory Days" or "Authorization". Choose
   "Annual leave": "Available to request" shows "10 days" and there is no full or half day choice. Choose "Unpaid leave": the balance
   shows "Not needed" and the choice appears, as for "Casual leave" and "Sick leave"; "Half day" asks for one date and shows Morning 08:00 - 12:00 and Afternoon
   12:00 - 16:00; the duration is half a day.
2. Choose "Annual leave", start next Monday, end next Tuesday. Without pressing anything else the area under the dates shows
   "2 days" within a second (server-side preview). Change the end date to the Monday after: the preview shows the number of
   working days of Mona's calendar (read it on her employee form, Work Information), not 8.
3. Choose start and end on the days of a weekend of Mona's calendar only: the preview shows "The selected dates contain no
   working time."
4. Set the end before the start and press "Send request": the form stays, shows "The end date must be on or after the start
   date." and keeps your inputs.
5. Request 30 days of "Annual leave" (more than the balance): "You do not have enough balance for this time off type."
6. Request the same two days as an existing pending request: the message names it: "You already have time off
   from (date) to (date): Annual leave (Pending)."
7. Now request next Monday to next Tuesday, description "Family visit", press "Send request". Expected: you land on the detail
   page with "Your time off request was submitted." and status "Pending".
8. Double tap test: on the form press "Send request" twice quickly for a new range (the following week). Expected: one request
   only; the second tap shows the overlap message or nothing (the first redirect wins).
9. The document field is always there and optional. Ask an administrator to tick "Support document" on "Annual leave" later if you
   want to test a required one: submit without a file
   ("Please attach a supporting document for this time off type."), with a `.txt` file ("This file type is not allowed. Allowed
   types: PDF, JPEG, PNG, WEBP."), then with a small PDF (accepted; the detail page lists the file name). Untick it afterwards.

## 3b. Request an authorization (Mona)

1. On the Time Off page press "Request authorization". Choose a free working day, start 08:00: the end list offers 09:00 to
   11:00. Choose 10:00 and send. Expected: the detail page shows the date, "08:00 to 10:00" and "Pending".
2. Choose a Friday, or 08:00 to 10:00 on the same day again: the form stays and shows a fixed message.
3. On a Sunday (second allowed time 10:00 - 18:00) the latest end is still 16:00, and the form says to contact HR for another time.
4. Today, for a time that begins in less than one hour: refused, with the first time that is possible. For yesterday: "An authorization cannot
   start in the past. For an earlier time, please contact HR." A day after the next working day cannot be chosen (spec 019, decision 30).
5. Monthly balance: the demo gives 8 hours a month, and the form shows what is left (spec 018, quickstart §8, also the setup for HR).

## 3c. Time off on a day with attendance (Mona)

1. Check in, then request "Annual leave" for today: "You have attendance on (date). You cannot request a full day of time off when you have already checked in."
2. In the morning, request half a day of "Casual leave" for this afternoon: accepted, and the check-out stays possible.
3. Send a request for today first, then check in: Karim and Hala see a yellow warning on the request in Odoo and decide.

## 3d. Closed days (Mona)

1. In both forms the days before today cannot be chosen in the calendar.
2. On a working day, when less than 3 hours are left of the later schedule (08:00 - 16:00: after 13:00; on a Sunday Mona may work until 18:00: after
   15:00), today is closed too.
3. Choose "Sick leave": the calendar opens the last 7 days. A day with attendance is still refused.

## 4. Approve in the backend (Karim, then Hala)

1. In the first browser log in as `karim` / `demo`, open `/odoo`, Time Off > Management > Time Off. Mona's new request is in
   "To Approve". Karim got an approval activity on it (clock icon in the record's chatter).
2. Open it and press "Approve". The state becomes "Second Approval" ("Annual leave" needs the employee's approver and then a Time
   Off officer).
3. Log out, log in as `hala` / `demo`, open the same request and press "Validate" (state "Approved").
4. In Mona's browser reload `/my/ess/time-off`: the request shows "Pending" while it is "Second Approval" and "Approved" after
   Hala's step. The card "Annual leave" is reduced by the requested days (pending requests count against the balance too).
5. Hala presses "Refuse" on another pending request (create one first if needed): Mona sees "Refused" and no button.
6. Compare the balance: Time Off > Overview (backend, as Karim or Hala, filter on Mona) shows the same number as the card.

## 5. Withdraw and cancel (Mona)

1. Create a request for two weeks ahead and leave it pending. Open it, press "Withdraw", confirm with "Yes, withdraw". Expected:
   back on the list with "Your time off request was withdrawn."; the request is gone.
2. Open the request that Hala approved (starts in the future). It shows "Cancel request" and no "Withdraw". Type the reason
   "Trip moved" and press "Cancel request". Expected: "Your time off request was cancelled.", the request stays in the list as
   "Cancelled".
3. As Hala open that request in the backend: the chatter has an internal note "The time off request has been cancelled for the
   following reason: Trip moved". The note is not visible to Mona anywhere on the portal.
4. Open the demo request that started in the past: no buttons. Forged requests are covered in §7.

## 6. Concurrency (two tabs)

1. As Mona open `/my/ess/time-off/new` in two tabs and fill both with the same type and dates (a free week).
2. Press "Send request" in tab 1 and, within a second, in tab 2.
3. Expected: exactly one new request in the list. Tab 2 names the request of tab 1 as in step 3.6 (or lands on
   the same detail page if it ran after the first commit). A second pending request for the same days never appears.

## 7. Negative security checks

1. Youssef's request id: log in as `youssef` / `demo` in a private window, request one day, note the id in the URL
   (`/my/ess/time-off/<id>`). As `mona` open `/my/ess/time-off/<that id>`. Expected: the standard "page not found" (404), the same
   page as for `/my/ess/time-off/999999999`.
2. As Mona, from the developer console, send a forged withdraw for that id:
   `fetch('/my/ess/time-off/<id>/withdraw', {method: 'POST', body: new URLSearchParams({csrf_token: odoo.csrf_token})})`.
   Expected: HTTP 404; as Youssef the request is still there. Repeat with `/cancel`: 404.
3. Forged state: as Mona withdraw/cancel her own **approved** request with the console call of step 2. Expected: a redirect to the
   request page with "This request can no longer be changed from the portal. Please contact HR."; nothing changed.
4. Forged form fields: as Mona submit the form with the console and extra fields
   `employee_id=<Youssef's employee id>&state=validate&company_id=1`. Expected: the request belongs to Mona and is "Pending".
5. Forged authorization: post `request_hour_from=8&request_hour_to=15` with a valid token to `/my/ess/time-off/authorization`.
   Expected: "An authorization must be from 1 to 3 hours.", nothing created. No CSRF token: `fetch('/my/ess/time-off/new', {method: 'POST', body: new URLSearchParams({holiday_status_id: 1})})`.
   Expected: HTTP 400, nothing created.
6. JSON-RPC: as Mona run in the console
   `fetch('/web/dataset/call_kw/hr.leave/search_read', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({jsonrpc: '2.0', method: 'call', params: {model: 'hr.leave', method: 'search_read', args: [[]], kwargs: {}}})}).then(r => r.json()).then(console.log)`.
   Expected: an access error, no records. Repeat with model `hr.leave.type` and `hr.leave.allocation`.
7. Another company: log in as `ahmed` / `demo`. `/my/ess/time-off` shows only his own balance and no request of Mona; opening
   Mona's request id gives 404; the type list has no type of Nile Heights Developments.
8. Not an employee: log in as `sara.customer` / `demo`. `/my` has no Employee Self-Service entry; `/my/ess/time-off` redirects to
   `/my`; the preview call `POST /my/ess/time-off/preview` from the console answers 403.
9. Anonymous: in a window without login open `/my/ess/time-off`: redirect to `/web/login`.
10. Revoked access: as Hala revoke Mona's portal access (Employee form, the revoke button of spec 002); Mona's next click on any
    time off page redirects to `/my` with the "no access" notice. Grant it again afterwards.
11. Attachment: as Mona with a request that has a document, open `/web/content/<attachment id>` (id from the backend): not
    downloadable (no 200 with content).

## 8. Arabic and phone width

1. Switch Mona's language to Arabic (portal "My account" > language, or the user preference). Open the time off pages:
   texts of this addon appear in Arabic after spec 006 delivered the catalog; the layout flows right to left. Before that, the
   English text is shown (no error).
2. In the browser developer tools choose a 360 px wide device: no horizontal scroll on list, form and detail.

## 9. Automated proof

`make test ADDON=hr_portal_eg_leave` and `make test ADDON=hr_portal_eg_leave TEST_TAGS=hpe_security` are green with a clean log,
`make coverage ADDON=hr_portal_eg_leave` reports at least 90 %.
