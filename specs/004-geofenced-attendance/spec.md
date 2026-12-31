# Feature Specification: Work locations and geofenced attendance

**Feature Branch**: `004-geofenced-attendance`

**Created**: 2026-12-09

**Status**: Built

**Input**: User description: "Release 1.0, spec 004 of the HR Self-Service Portal (brief §8): HR
configures a geofence (centre, radius, maximum accuracy) on the existing work locations; a linked
employee checks in and out from the portal page `/my/ess/attendance`; the browser reads the
position only when the button is pressed; the server validates the position, its accuracy and its
age, measures the distance to the employee's allowed locations and creates or closes a native
attendance only when the employee is inside a geofence. The page shows the current status, today,
this week and the last four calendar weeks with worked hours."

Addon: `hr_portal_eg_attendance` (depends on `hr_portal_eg`, `hr_attendance`).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Check in and out inside the geofence (Priority: P1)

Mona, a portal employee of Nile Heights Developments whose work location is Cairo HQ, opens "Attendance" from the
Employee Self-Service dashboard on her phone. She presses "Check in". The browser asks once for
location permission, reads her position, and sends it to the server. She is 40 m from the Cairo HQ
centre with 15 m accuracy, so the server records a native attendance and the page now shows
"Checked in since 08:57 at Cairo HQ". At the end of the day she presses "Check out" at the same
place and the attendance is closed with the worked hours.

**Why this priority**: It is the reason the addon exists: attendance from the employee's own phone,
only at an allowed place. Without it there is nothing to show or to configure.

**Independent Test**: With one geofenced work location configured by a test HR user and one test
portal employee, post a check-in and a check-out with coordinates inside the radius and verify that
exactly one native attendance exists with check-in, check-out, coordinates, the portal mode, the
matched work location and the distance.

**Acceptance Scenarios**:

1. **Given** Mona is checked out and her work location Cairo HQ has its geofence enabled with
   radius 150 m and maximum accuracy 50 m, **When** she presses "Check in" at 40 m from the centre
   with accuracy 15 m and a position taken 3 seconds ago, **Then** one attendance is created for
   Mona with the check-in time of the server, her latitude and longitude, her IP address and
   browser, the mode "Employee Portal", the work location Cairo HQ, the distance 40 m and the
   accuracy 15 m, and she sees "You are checked in at Cairo HQ."
2. **Given** Mona is checked in, **When** she presses "Check out" inside the geofence, **Then** the
   open attendance is closed with the same kind of data in its check-out fields and she sees
   "You are checked out."
3. **Given** Youssef works at Alexandria Branch and HR added Cairo HQ as an extra allowed location
   for him, **When** he checks in at Cairo HQ, **Then** the attendance is accepted and records
   Cairo HQ as the matched location.
4. **Given** Mona's allowed locations include a location whose geofence is disabled (for example
   "Home" with location type Home), **When** she checks in from anywhere with a valid position,
   **Then** the attendance is accepted, records that location and no distance.
5. **Given** a position exactly on the radius (distance equal to the radius, rounded to the metre),
   **When** Mona checks in, **Then** the attendance is accepted.

---

### User Story 2 - Clear refusal when the check is not allowed (Priority: P1)

When the server refuses a check-in or check-out, Mona sees one clear, fixed reason and what to do,
and nothing is recorded.

**Why this priority**: A refusal without a reason creates calls to HR and makes people distrust the
system; a wrong acceptance breaks the whole purpose. Both directions are part of the MVP.

**Independent Test**: Post check-ins with positions outside the radius, with poor accuracy, with an
old or future timestamp, with invalid numbers, and for an employee without a configured location;
verify the reason code and message of each answer and that no attendance was created.

**Acceptance Scenarios**:

1. **Given** Mona is 900 m from Cairo HQ (radius 150 m), **When** she presses "Check in",
   **Then** she sees "You are 900 m away from Cairo HQ. The allowed distance is 150 m." and no
   attendance is created.
2. **Given** the reported accuracy is 120 m and the location maximum is 50 m, **When** she checks
   in, **Then** she sees the low accuracy message with both values and no attendance is created.
3. **Given** the position was taken more than 120 seconds before the server receives it, **When**
   she checks in, **Then** she sees "Your device sent an old reading of your location, so nothing was recorded. Please try again."
4. **Given** the position timestamp is more than 60 seconds in the future of the server clock,
   **When** she checks in, **Then** she sees the invalid time message asking her to check the date
   and time of her device.
5. **Given** latitude, longitude or accuracy are missing, not numbers, `NaN`, `Infinity` or out of
   range, **When** the request reaches the server, **Then** it is refused with the invalid position
   or invalid accuracy message.
6. **Given** Mona has no work location and no extra location, **When** she checks in, **Then** she
   sees "No work location is set for you. Please contact HR."
7. **Given** all her allowed locations have the geofence enabled but no coordinates, **When** she
   checks in, **Then** she sees "Your work location is not set up for check-in yet. Please contact
   HR."
8. **Given** Mona is already checked in (for example after a double tap or a second browser tab),
   **When** a second "Check in" arrives, **Then** no second attendance is created and she sees
   "You are already checked in."; a "Check out" while checked out answers "You are not checked in."
9. **Given** the browser refuses location permission, has no location service or times out,
   **When** Mona presses the button, **Then** nothing is sent to the server and she sees a message
   that names the cause (permission blocked, location unavailable, took too long).

---

### User Story 3 - HR configures geofences (Priority: P1)

Hala (HR officer) opens a work location in the backend, enters its latitude and longitude, radius
and maximum accuracy, opens the map link to check the point, and adds extra allowed locations to an
employee.

**Why this priority**: Check-in cannot be accepted until at least one location is configured; this
is needed for the MVP and for the demo.

**Independent Test**: As a test HR officer, write geofence values on a work location and extra
locations on an employee; verify range constraints, the default values, that a Home location has
the geofence disabled by default and that the map link points to the coordinates.

**Acceptance Scenarios**:

1. **Given** a new office work location, **When** Hala creates it, **Then** the geofence is enabled
   by default with radius 150 m and maximum accuracy 50 m and empty (zero) coordinates.
2. **Given** a new location with type Home, **When** it is created, **Then** its geofence is
   disabled by default; Hala may still enable it.
3. **Given** Hala enters latitude 95 or longitude 200 or radius 5 m or 6000 m or maximum accuracy
   2 m or 800 m, **When** she saves, **Then** the record is refused with a message naming the
   allowed range.
4. **Given** coordinates are set, **When** Hala clicks "Open in map", **Then** a map opens at those
   coordinates in a new tab.
5. **Given** an employee of Nile Heights Developments, **When** Hala adds extra allowed work locations, **Then**
   only locations of the employee's company can be selected.
6. **Given** a backend attendance created from the portal, **When** Hala opens it, **Then** she
   sees the mode "Employee Portal", the matched location, distance and accuracy for check-in and
   check-out.

---

### User Story 4 - Attendance history and worked hours (Priority: P2)

Mona sees on the attendance page her current status, her attendances of today, the total worked
hours of today and of the month, and her attendances of the weeks of the current month that have
started, one tab per week with its dates and total, this week first; a button shows the month before
(since spec 018, C-26; before: the last four calendar weeks).

**Why this priority**: Gives the employee confidence that the punch was recorded and reduces
questions to HR, but the check-in itself works without it.

**Independent Test**: Create attendances for a test employee on several days (including one just
after midnight in Cairo time that is still "yesterday" in UTC) and verify the page groups them by
the employee's local date and sums the worked hours.

**Acceptance Scenarios**:

1. **Given** Mona has two closed attendances today, **When** she opens the page, **Then** both are
   listed under "Today" with check-in and check-out times in her timezone and the total of today.
2. **Given** an attendance started at 00:30 Cairo time (22:30 UTC the day before), **When** she
   opens the page, **Then** it is counted under today, not yesterday.
3. **Given** Mona has attendances of earlier months, **When** she opens the page, **Then** they are not
   listed; "Previous month" shows the month before and nothing older; a week without attendance keeps
   its tab with the total "0:00".
4. **Given** Mona has no attendance yet, **When** she opens the page, **Then** she sees an empty
   state explaining how to check in.
5. **Given** Youssef has attendances, **When** Mona opens her page, **Then** none of Youssef's
   attendances appear.

---

### User Story 5 - Location retention (Priority: P3)

An HR manager sets, per company, after how many days the stored coordinates and IP address of
attendances are cleared. The default keeps them (0 days).

**Why this priority**: Privacy requirement of the constitution (VII); not needed for the first
demo.

**Independent Test**: Set retention to 30 days on the test company, create one attendance of 40
days ago and one of 10 days ago with coordinates, run the cleanup, and verify only the old one lost
its coordinates, location text, IP address and accuracy while times, matched location and distance
remain.

**Acceptance Scenarios**:

1. **Given** retention is 0, **When** the daily cleanup runs, **Then** nothing changes.
2. **Given** retention is 30 days in Nile Heights Developments and 0 in Nile Heights KSA, **When** the cleanup runs,
   **Then** only Nile Heights Developments attendances older than 30 days are cleared.
3. **Given** a negative or too large value (above 3650), **When** the HR manager saves the
   settings, **Then** the value is refused.

### Edge Cases

- Double tap or two tabs sending "Check in" at the same moment: the employee row is locked before
  the open attendance is read; only one attendance is created; the other answer is "already checked
  in".
- The position is accurate but the phone clock is wrong by minutes: refused as stale or invalid
  time; the message tells the employee to check the device time (gap G-L1-042).
- Several allowed locations: the nearest configured one decides (distance and its own radius and
  maximum accuracy).
- A location of another company in the extra locations (data error or company change): ignored.
- An archived work location: ignored.
- The employee is archived or loses portal access between page load and button press: the request
  answers "no access" and nothing is recorded.
- A native attendance was closed by HR or by the native automatic check-out between page load and
  button press: the explicit action is compared with the current state, so the employee gets
  "You are not checked in." instead of a new check-in.
- Browser without geolocation or page not served over HTTPS (except `localhost`): no request is
  sent; the page explains that the browser cannot share the location (gap G-L1-045).
- Coordinates `0, 0` on a geofence-enabled location mean "not configured" (the point is in the
  Atlantic Ocean, never a real office).
- Internal users who also have the native Attendances systray or a kiosk can still record
  attendance without the geofence (gap G-L1-040). The native systray routes refuse portal users.
- Anyone who has the address of the company's native kiosk page can record any employee without the
  geofence, also without a login. Portal users cannot read that address in Odoo, but they can copy
  it from the kiosk device (gap G-L1-040).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `hr.work.location` MUST have the fields geofence enabled, latitude, longitude, radius
  in metres (default 150) and maximum accuracy in metres (default 50). Geofence enabled MUST
  default to false for location type Home and true otherwise, and stay editable.
- **FR-002**: The database MUST refuse latitude outside −90..90, longitude outside −180..180, radius
  outside 10..5000 and maximum accuracy outside 5..500.
- **FR-003**: The work location form MUST show the geofence fields and a link that opens a map at
  the coordinates; only HR officers of this project and HR managers may edit work locations.
- **FR-004**: `hr.employee` MUST have extra allowed work locations, restricted to the employee's
  company and visible to HR users only.
- **FR-005**: The allowed locations of an employee MUST be the current work location plus the extra
  locations, keeping only active locations of the employee's company.
- **FR-006**: The portal page `/my/ess/attendance` MUST show the current status (checked in since
  a local time at a location, or checked out), one button for the next action, today's
  attendances with their hours, and one week at a time with its dates and total, back to last month,
  all in the employee's timezone (spec 019, decisions 23 and 44).
- **FR-007**: The browser MUST read the position only after the employee presses the button, with
  high accuracy, a 15 second timeout and no cached position, and MUST send latitude, longitude,
  accuracy, the position timestamp and the requested action with the CSRF token.
- **FR-008**: The server MUST validate in this order and stop at the first failure: action is
  `check_in` or `check_out`; latitude, longitude and accuracy are finite numbers in range; the
  position is not older than 120 s and not more than 60 s in the future; the employee's current
  state matches the action; a check-in is possible now (one a day, working time, no day off: spec 018,
  FR-037 to FR-046); at least one allowed location exists; at least one allowed location
  is usable; accuracy is within the maximum of the nearest location; distance is within its radius.
  With a weak accuracy the answer is the distance when the position is outside also with that error (spec 019, decision 45).
  A location with the geofence disabled accepts any valid position.
- **FR-009**: The server MUST lock the employee before reading the current attendance state so
  that concurrent requests cannot create two open attendances.
- **FR-010**: An accepted request MUST create or close the native attendance through the native
  check-in/check-out method and store latitude, longitude, IP address, browser, mode "Employee
  Portal" and location name in the native fields, plus the matched work location, the distance
  and the accuracy in the new fields.
- **FR-011**: Every answer MUST carry a fixed reason code and a fixed, translated message;
  refusals MUST NOT create or change any record and MUST NOT be stored.
- **FR-012**: The distance MUST be computed on the server with the Haversine formula; no distance
  or location decision from the browser is accepted.
- **FR-013**: The attendance tile (sequence 40) MUST appear on the dashboard and in the navigation
  of employees with portal access.
- **FR-014**: Employees MUST have no access rights on attendances or work locations; all reading
  and writing for the portal happens in narrow server methods after the employee is resolved from
  the session. The native systray routes MUST refuse portal users; the native
  kiosk stays as it is (gap G-L1-040).
- **FR-015**: Each company MUST have a location retention setting in days (default 180, 0 = keep, maximum
  3650); a daily job MUST clear coordinates, location text, IP address and accuracy of that
  company's attendances older than the setting.
- **FR-016**: The page MUST state that the location is read only when the button is pressed and
  MUST NOT claim that the location cannot be faked.
- **FR-017**: All texts (page, messages, JavaScript messages, backend labels) MUST be translatable
  and the page MUST work at 360 px width and in right-to-left Arabic.

### Key Entities

- **Work location** (native `hr.work.location`, extended): a named place of a company with type
  (office, home, other) and now a geofence (centre, radius, maximum accuracy, enabled flag).
- **Employee** (native `hr.employee`, extended): has a current work location (native, from the
  current contract version) and now extra allowed locations.
- **Attendance** (native `hr.attendance`, extended): check-in/check-out with native position, IP,
  browser and mode fields; now also the matched location, distance and accuracy for in and out.
- **Company** (native `res.company`, extended): location retention days.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An employee standing inside a configured geofence completes a check-in in under
  10 seconds from pressing the button on a current phone with location enabled.
- **SC-002**: 100% of automated test cases with positions outside the radius, with accuracy above
  the maximum, older than 120 s or more than 60 s in the future, or with invalid numbers are
  refused and create no attendance.
- **SC-003**: Ten consecutive "Check in" submissions for the same employee result in exactly one
  open attendance.
- **SC-004**: No test user without portal access (customer portal user, anonymous visitor, other
  employee) can read or change any attendance or work location through the portal or JSON-RPC.
- **SC-005**: Every refusal shown to the employee names the cause and the next step; no technical
  error text is ever shown.
- **SC-006**: The attendance page is usable at 360 px width in English and Arabic without
  horizontal scrolling.
- **SC-007**: Coverage of `hr_portal_eg_attendance` is at least 90%.

## Assumptions

- Browser geolocation requires HTTPS or `localhost`; production runs behind HTTPS (gap G-L1-045).
- The position timestamp is in milliseconds since the Unix epoch (W3C Geolocation API); phones keep
  their clock within one minute of the server (gap G-L1-042).
- The nearest configured location decides the result; overlapping geofences of different sizes
  are rare (gap G-L1-047).
- Refused attempts are not stored (privacy, constitution VII); HR sees only accepted attendances
  (gap G-L1-043).
- The check-out was subject to the same geofence as the check-in (gap G-L1-044). Since decision 41 of spec 019 a check-out from another place is
  accepted and marked "Off-site check-out".
- "This week" starts on the first day of the week of the employee's language settings
  (`res.lang.week_start`) in the employee's timezone.
- `hr_homeworking`, if installed, is not consulted; only work locations decide (G-GEN-013).
- The native automatic check-out stays as configured by HR (G-GEN-016).
- GPS positions can be faked by a determined user; the feature reduces casual abuse, it does not
  prove presence (gap G-L1-041).

## Out of Scope

- Kiosk mode, badge or PIN check-in (native `hr_attendance`).
- Attendance correction and overtime requests (spec 016, release 3.0).
- Automatic check-in, background location, forgotten check-out reminders (later).
- Storing refused attempts or an audit trail of locations (gap G-L1-043).
- Map display inside the portal page; backend uses a plain map link.
- The attendance status card on the dashboard (spec 006).

## Related gaps

G-L1-040, G-L1-041, G-L1-042, G-L1-043, G-L1-044, G-L1-045, G-L1-046, G-L1-047, G-L1-048,
G-L1-049; project-wide G-GEN-005, G-GEN-013, G-GEN-016 (see `docs/gaps/L1.md`).
