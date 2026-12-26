=================================
ESS HR Portal – Egypt: Attendance
=================================

Geofenced check-in and check-out from the employee portal.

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
(Employees > Employee Portal > Work Locations). The server accepts a check-in or
check-out only when the position is inside the radius of an allowed work
location, accurate enough and fresh (at most 120 seconds old).

Browser rules:

- Check-in needs HTTPS or localhost; browsers refuse location on plain HTTP.
  The page then asks the employee to open the HTTPS address.
- The location is read only when the employee presses the button. It is never
  read in the background.
- The employee must allow the location permission once in the browser.

Limits:

- Browser location can be faked (developer tools, fake GPS apps): the geofence
  is a deterrent with an audit trail, not proof of presence.
- An employee who forgets to check out stays checked in. Odoo can close such an
  attendance: Settings > Attendances > "Automatic Check-Out". This addon adds
  nothing to it.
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

Credits
=======

* Author: Mostafa Abdallah
* Source, documentation and issues:
  https://github.com/MAbdallaDev/odoo-hr-portal-eg

License
=======

LGPL-3. See https://www.gnu.org/licenses/lgpl-3.0.html.
