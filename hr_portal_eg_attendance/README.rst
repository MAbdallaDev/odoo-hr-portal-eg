=================================
ESS HR Portal – Egypt: Attendance
=================================

Geofenced check-in and check-out from the employee portal (spec 004).

Install
=======

Install ``hr_portal_eg_attendance`` from the Apps menu. It needs
``hr_portal_eg`` and ``hr_attendance``.

Groups
======

It adds no group. It uses the groups of ``hr_portal_eg``.

Geofenced attendance
====================

Employees check in and check out on the portal page ``/my/ess/attendance``.
HR gives each work location a centre, a radius and a maximum accuracy
(Employee Portal > Work Locations). The server accepts a check-in or
check-out only when the position is inside the radius of an allowed work
location, accurate enough and fresh (at most 120 seconds old).

Browser rules:

- The browser gives a position only on HTTPS or on ``localhost``. On plain
  HTTP the page asks the employee to open the HTTPS address.
- The location is read only when the employee presses "Check in" or
  "Check out". It is never read in the background.
- The employee must allow the location permission once in the browser.

Limits:

- A GPS position can be faked (browser developer tools, fake-GPS apps). The
  check reduces mistakes; it is not proof that the employee was present.
- The kiosk of Odoo's Attendances app does not check the location, and anyone
  who has its address can use it. Where a kiosk is used, turn on its employee
  PIN in the Attendances settings, and create a new address if the old one
  was shared.

Retention:

- Settings > Employee Portal > Attendance > "Location retention" (days, per
  company, 0 to 3650). With 0 (the default) the stored positions are kept as
  long as the attendance. With a number of days, a daily scheduled action
  clears the coordinates, location text, IP address and accuracy of older
  attendances. The times, the browser, the matched work location and the
  distance are kept.
