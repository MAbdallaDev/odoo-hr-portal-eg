# Quickstart: Work locations and geofenced attendance (manual test)

Prerequisite: specs 001-003 done. Persona data: brief §13. Browser geolocation works on `http://localhost:8020` and on
HTTPS only. A GPS position can be faked (DevTools, fake-GPS apps): this feature reduces mistakes, it does not prove
presence.

## 0. Commands

```bash
make test ADDON=hr_portal_eg_attendance          # all automated tests of this spec
make test ADDON=hr_portal_eg_attendance TEST_TAGS=hpe_security
make demo                                        # fresh hrp_demo, demo data, Arabic loaded
make run DB=hrp_demo                             # http://localhost:8020
```

From Windows: `wsl -d Ubuntu-24.04 --cd ~/odoo_projects/odoo-hr-portal-eg -- make demo`.

Demo note: the native hr demo data gives new internal demo users HR manager rights in the demo database only.

Since spec 018 an employee can check in once a day, from 60 minutes before work until its end, on a working day. To do the steps below at
any time and more than once: as administrator give Mona the working hours "Demo: every day, any time" and switch on Settings > Employee
Portal > "Several check-ins a day" (then there is no question before the check-out). The rules themselves: quickstart of spec 018, part 7.

## 1. HR configures (Hala)

1. Log in at `/web/login` as `hala` / `demo`. Open Employees > Employee Portal > Work Locations.
2. Open "Cairo HQ": the Geofence group shows enabled, latitude 30.0712, longitude 31.0175, radius 150, maximum accuracy 50.
   Click "Open in map": a new tab opens at that point.
3. Open "Home": geofence is disabled and the coordinate fields are hidden.
4. Try latitude 95, radius 5, radius 6000, accuracy 2, accuracy 800: each save is refused with the range message.
5. Open an employee form (Settings of Mona): the field "Extra allowed work locations" lists only Nile Heights Developments locations.
6. Settings > Employee Portal: block "Attendance" shows "Location retention" 0, "Check-in before work" 60 and "Several check-ins a day" off (log in as an HR administrator if Hala has no
   settings access).

## 2. Check in and out (Mona, Chrome DevTools)

1. In a private window log in as `mona` / `demo`; open `/my/ess/attendance` (or the tile "Attendance" on `/my/ess`).
   Page shows "Not checked in", one "Check in" button, the line "Your location is read only when you press the button."
2. F12 > three dots > More tools > Sensors > Location > Other: latitude `30.0712`, longitude `31.0175`. Accuracy: if the
   Sensors panel allows, set it to 15 m; otherwise raise the demo location's maximum accuracy to 200 for this test only.
3. Press "Check in", allow the permission once: message "You are checked in at Cairo HQ.", the page reloads and shows
   "Checked in since HH:MM" and the location.
4. As `hala` open Attendances: the new record shows mode "Employee Portal", location Cairo HQ, distance, accuracy.
5. Back as Mona set the location to `30.0739`, `31.0175` (about 300 m north), press "Check out": refused with
   "You are ... m away from Cairo HQ. The allowed distance is 150 m." and no change in the backend.
6. Set the location back to `30.0712, 31.0175` and press "Check out": "You are checked out."; today's list shows the row and total.
7. Press "Check in" twice quickly in two tabs: only one open attendance exists afterwards; the second tab answers
   "You are already checked in." (this is the real concurrency check, gap G-L1-046).

## 3. Refusal cases (Mona)

| Step | Expected |
|---|---|
| Set Cairo HQ latitude and longitude to 0 as Hala (not configured), then Mona presses Check in | "Your work location is not set up for check-in yet. Please contact HR."; restore the coordinates |
| Clear Mona's work location and extras as Hala | "No work location is set for you. Please contact HR." |
| Block the permission in the site settings | "Location permission is blocked ..." and nothing sent (Network tab shows no POST) |
| Alexandria coordinates `31.2001, 29.9187` for Mona | refused (outside Cairo HQ) |
| Sensors: choose a location with high accuracy error (set accuracy > 50) | "Your location is not accurate enough ..." |
| Set the device clock 5 minutes ahead (or wait > 120 s between reading and sending using DevTools throttling) | stale or invalid time message |

Youssef: log in as `youssef`; Alexandria coordinates are accepted; Cairo HQ is refused unless Hala adds Cairo HQ to his extra
locations (then accepted). Ahmed (`ahmed`): only Riyadh Office `24.7136, 46.6753` is accepted.
Mostafa (`mostafa`): Cairo HQ and Minya Branch `28.1099, 30.7503` are accepted; Minya up to 5000 m away and with an accuracy up to 500 m.

## 4. History

As Mona: the page shows Today, the total of the month and one tab for each week of the month that has started (this week first) with dates and
totals; "Previous month" shows the month before; demo attendances of earlier days are listed; nothing of Youssef is visible.

## 5. Negative security checks

1. Log in as `sara.customer` / `demo`: `/my` has no Employee Self-Service entry; `/my/ess/attendance` redirects to `/my`
   with the "no access" notice.
2. Log out, open `/my/ess/attendance`: redirected to `/web/login`.
3. As Mona, in DevTools console run
   `fetch('/web/dataset/call_kw', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({jsonrpc:'2.0', method:'call', params:{model:'hr.attendance', method:'search_read', args:[[]], kwargs:{fields:['check_in']}}})}).then(r => r.json()).then(console.log)`:
   the answer is an access error. Repeat with model `hr.work.location` and `hr.employee`.
4. POST without CSRF: `fetch('/my/ess/attendance/check', {method:'POST', body:new FormData()})` returns HTTP 400.
5. As Ahmed, the page lists no Cairo location name and no attendance of Mona.

## 6. Arabic and mobile

Switch the language to Arabic (`/ar/my/ess/attendance` or the language selector): all page texts, the browser messages
(try the denied permission case) and the server messages are Arabic; the layout is right to left. Repeat steps 2-3 at
360 px width with the device toolbar (Ctrl+Shift+M): no horizontal scroll.

## 7. Retention

As an HR administrator set Location retention to 1 day, run the cron "Attendance: clear old locations" manually
(Settings > Technical > Scheduled Actions) after backdating a test attendance's check-in with a shell; coordinates and IP
of old records are empty, times and location remain. Set 0 again.

## Result record

Write in the pull request: "Quickstart 004 run on <date>: all steps passed" or the failing step.
