=================================
ESS HR Portal – Egypt: Attendance
=================================

Geofenced check-in and check-out from the employee portal.

Install
=======

Normally install ``hr_portal_eg_suite``, which brings all parts. To install
only this part, remove the filter "Apps" in the Apps menu and install
``hr_portal_eg_attendance``. It needs ``hr_portal_eg`` and ``hr_attendance``.

Groups
======

It adds no group. It uses the groups of ``hr_portal_eg``.

Geofenced attendance
====================

Employees check in and check out on the portal page ``/my/ess/attendance``.
HR gives each work location a centre, a radius and a maximum accuracy
(Employees > Employee Portal > Work Locations). The server accepts a check-in only
when the position is inside the radius of an allowed work location, accurate enough
and fresh (at most 120 seconds old). A check-out from another place is accepted and
marked "Off-site check-out", because a day can end at a customer: Attendances > filter
"Off-site check-out" finds these days, with the distance to the nearest location.

.. image:: static/description/screenshot_geofence_form.png
   :width: 700
   :alt: A work location with its geofence

.. list-table::

   * - .. image:: static/description/checkin.gif
            :width: 230
            :alt: A check-in on the phone, from the dashboard and back
     - .. image:: static/description/screenshot_checkin_rejected.png
            :width: 230
            :alt: A refused check-in with its reason
     - .. image:: static/description/screenshot_checkin_ar.png
            :width: 230
            :alt: The attendance page in Arabic after a check-in

The attendance in Odoo, with the location and the distance of the check-in and the check-out:

.. image:: static/description/screenshot_attendance_hr.png
   :width: 700
   :alt: An attendance with the location, the distance and the accuracy

When a check-in is possible:

- One check-in and one check-out a day, in the timezone of the employee. The
  page asks before the check-out, because there is no second check-in on that
  day. Settings > Employee Portal > Attendance > "Several check-ins a day"
  allows more.
- From 60 minutes before work until the end of work, on a working day. The 60
  minutes are the setting "Check-in before work" (0 to 720, per company). When
  the working schedule names a second schedule, both count. An employee who is
  late can still check in until the end of work.
- Not on a day off, a public holiday or approved time off; the page says why.
  Approved time off for a part of the day moves the start or the end. HR records
  work on such a day in the Attendances app.
- With a flexible schedule or without one there is no fixed time; a public
  holiday and a full day of approved time off still count.
- The timezone of the employee and of the working schedule must be the same.
  Otherwise a day off does not cover the day, and check-in stays open.
- For a night shift enter time off for both dates: Odoo takes away only the hours
  of the date.
- Check-out has no limit at the end of the day, because of overtime: it is possible
  until the shift has ended, and then until the next check-in opens (at most 16
  hours after the check-in or 4 hours after a long shift). Recorded time is not
  approved overtime: when Odoo counts extra hours, set "Extra Hours Validation" to
  "Approved by Manager".

Forgotten check-out:

- The employee sees "You did not check out on (date). Please contact HR." and
  can check in on the next working day.
- With that check-in the old attendance ends without hours and with a note.
  Attendances > filter "Missing check-out" finds these days. Type the real
  check-out time, and the hours count again and the message is gone.
- The message ends after the next month, also when HR leaves the day without hours.
- Odoo's own "Automatic Check-Out" (Settings > Attendances) also works. It comes
  first when it is on, and then nothing is marked.

The page shows today, and one week at a time with its total, back to last month. Every day has a line: the hours, the name of the approved time
off or public holiday, or no attendance. Days off are left out.

Browser rules:

- Check-in needs HTTPS or localhost; browsers refuse location on plain HTTP.
  The page then asks the employee to open the HTTPS address.
- The location is read only when the employee presses the button. It is never
  read in the background.
- The employee must allow the location permission once in the browser.

Limits:

- Browser location can be faked (developer tools, fake GPS apps): the geofence
  is a deterrent with an audit trail, not proof of presence.
- A work location without a position, such as "Home", accepts a check-in from any
  place, on every day. Give it only to employees who may work anywhere.
- The kiosk of Odoo's Attendances app does not check the location, and anyone
  who has its address can use it. Where a kiosk is used, turn on its employee
  PIN in the Attendances settings, and create a new address if the old one
  was shared.

Retention:

- Settings > Employee Portal > Attendance > "Location retention" (days, per
  company, 0 to 3650). The default is 180. With 0 the stored positions are
  kept as long as the attendance. With a number of days, a daily scheduled action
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
