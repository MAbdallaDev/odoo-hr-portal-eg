=======================
ESS HR Portal: Time Off
=======================

Employees see their balances and request time off from the employee portal.
Managers and HR approve in Odoo's Time Off app, as before.

Install
=======

Normally install ``hr_portal_eg_suite``, which brings all parts. To install
only this part, remove the filter "Apps" in the Apps menu and install
``hr_portal_eg_leave``. It needs ``hr_portal_eg`` and ``hr_holidays``.

Groups
======

It adds no group. It uses the groups of ``hr_portal_eg``.

Settings
========

- Settings > Employee Portal > "Annual Leave Type": the type whose balance is
  meant for the portal dashboard.
- Settings > Employee Portal > "Authorization": a type counted in hours for a
  short absence, with its shortest and longest length (1 and 3 hours by
  default) and how long before its start it must be asked for (1 hour by
  default, 0 to 24). It is for today and the next working day; the setting takes 0
  (today only) to 20 working days. Without this type, employees do not see "Request
  authorization".
  See "Monthly authorization balance" below.
- Settings > Employee Portal > "Time Off for Today": time off can start today
  while at least this many hours of work are left (3 by default, 0 to 24).
- On a time off type, untick "Available on Employee Portal" to hide it from
  the request form.

Which types to offer
====================

HR decides the types and the days. Odoo brings about 75 types of many countries.
Employees are offered those without a country and those of the country of their
company, until you untick "Available on Employee Portal".
Select them in Time Off > Configuration > Time Off Types, and keep the few that
your company uses.

The demo data shows such a list for Egypt: annual, casual, sick, unpaid,
maternity, Hajj and bereavement leave, and the authorization with 8 hours a
month, also an example: read your own rules. Maternity and Hajj leave need an
allocation, so only the employees to whom HR gives one see them.

The 14 days of annual and 7 days of casual leave in the demo are examples, not
advice. According to WageIndicator (not the official text; link below), Egyptian
Labour Law 14 of 2025 counts casual leave (at most 7 days a year, 2 at a time) as part of the annual leave
(15 days in the first year, 21 from the second, 30 after ten years or above the
age of 50). Odoo has no shared balance for two types, so the demo splits 21
days into 14 and 7. The limit of 2 days at a time is not checked. Read the law,
or ask a lawyer, before you set your own numbers. Source read on 2026-12-26:
https://wageindicator.org/ar-eg/work-in-egypt/labour-law/annual-leave-and-holidays

Monthly authorization balance
=============================

For example 8 paid hours in each month, apart from annual leave and lost when
they are not used. Odoo counts them, the portal has no number of its own:

1. On the authorization type (Time Off > Configuration > Time Off Types), tick
   "Requires allocation".
2. In Time Off > Configuration > Accrual Plans, create a plan and keep "At the
   end of the accrual period". Create one milestone: 8 Hours, Monthly, on day 1
   of the month (Odoo proposes 1 Days, Daily). Tick "Define a balance cap?" and
   enter 8.
3. In Time Off > Management > Allocations, create an "Accrual Allocation" for the
   employee with this type and this plan, and approve it. The start date is the
   first day of the month before the first month with a quota: for January,
   1 December. The hours arrive when a month ends, so with 1 January the
   employee has nothing until February.
4. For many employees, use "New Group Allocation" in the same list, with the same
   type, plan and start date, and leave "Allocation" on 0.
5. For a new employee, repeat step 3. For other numbers, change the hours of the
   milestone and its cap; hours that were already given stay until the next month.

Each month then begins with 8 hours, never more. Do not choose "At the start of the
accrual period": Odoo then carries unused hours over (11 hours, then 19, in a test
with 5 hours taken). Use only a monthly plan: the portal calls the number "this
month".

The hours of a month stay the same when the working hours per day change, for
example in Ramadan or with a longer shift.

Answer the requests before the month ends. Odoo gives back only time that was
approved: a request that is still pending on the first day of a month also takes
its hours from the new month.

The employee sees what is left in the month of the request on the form, after
sending and on the page of the request. Pending requests count as used. A longer
request is refused with the number of hours that are left.

New working hours from a date
=============================

For example the hours of Ramadan. Do not type new hours into the schedule in use: it
has no start date, so past days would show the new hours too, and requests that are
already there would not move. "Employees > Employee Portal > Change Working Hours"
gives the new hours to all employees at once: see "Change the working hours of many
employees" in the README of ``hr_portal_eg``.

What happens to the time off of these days:

- Half a day and a full day move to the new hours.
- An authorization that is not completely inside the new hours is refused, and so is
  time off on a day without work.
- Time off that begins before the first day and ends after it is replaced by one
  request for each schedule, with the same status. The old request shows as refused
  and says why. (Odoo alone stops with an error here.)

The employee needs a contract start date: without one, Odoo does not move half days.

Whoever changes the hours also needs the right "Officer" of the Time Off app when
employees have an approved allocation in hours, for example the monthly balance of
authorizations. Without it Odoo refuses these employees, as soon as Time Off and
Attendances are both installed. The window then names them, and they keep their old
schedule.

On the portal
=============

.. list-table::

   * - .. image:: static/description/screenshot_time_off.png
            :width: 230
            :alt: Balances and requests
     - .. image:: static/description/screenshot_time_off_form.png
            :width: 230
            :alt: The request form with the number of days
     - .. image:: static/description/screenshot_authorization.png
            :width: 230
            :alt: The form of an authorization with the hours left this month

The request of the employee, as the manager or HR sees it in Time Off:

.. image:: static/description/screenshot_approval.png
   :width: 700
   :alt: A time off request with the buttons Approve and Refuse

- The dashboard shows two cards: the balance of the annual leave type (no card
  when no type is chosen) and the number of requests that wait for approval.

- ``/my/ess/time-off`` lists the balances and the employee's own requests.
- A request is one or more full days, or one half day. An absence in hours is
  an authorization: one date, in half-hour steps, inside the working hours.
  It is for today or the next working day. A later day is a request for time off.
  Only one a day is possible.
- A request that nobody approves is closed at the end of its last day by a scheduled
  job, and its time comes back. Types with past days, such as sick leave, and
  requests with a first approval still wait for their answer.
- When a new working schedule starts, an authorization outside the new working
  hours is refused, and so is time off on a day without work. Half a day moves to
  the new hours. The employee gets a message, and the request has the label
  "Working hours changed" on the portal and in Odoo. A full day only moves.
- Time off starts today or later. Past days are closed in the calendar, and
  today is closed too when few hours of work are left. "Past Days on Employee
  Portal" on a time off type opens that many past days, for example 7 for sick
  leave and 2 for casual leave; HR records earlier ones in Odoo.
- A request for days that had passed when it was made has the label "Past days"
  in the list, on the cards and on the form in Odoo.
- With Odoo's Attendances app, time off cannot cover time already worked: a full
  day is refused after a check-in, half a day after work in that half. When the
  attendance comes after the request, HR sees a warning on the request in Odoo
  and decides. For an earlier time, the employee contacts HR.
- The employee can withdraw a request that nobody approved yet, also after its
  days. It stays in the lists as "Withdrawn", and its files are deleted. The
  employee can cancel an approved one until it starts. Later changes go through
  HR. Odoo tells the approvers about a cancellation, not about a withdrawal.
- A type that needs an allocation is offered when the employee has one that is
  valid today or later. A request over the change of year uses both years.
- A type counted in hours is offered only as the authorization type. Set
  another one to "Day" or "Half Day" when employees should use it.

Limits
======

- One request covers at most 1096 days and starts at most 366 days
  from today. HR can create any other one in the Time Off app.
- Odoo does not accept an employee with portal access only as the manager of
  another employee once Time Off is installed. A team leader needs an internal
  user, or no user.
- Odoo gives a new time off type the country of the company in which it is
  created, also when the type is shared. Employees of a company in another
  country are then not offered it, and nothing tells HR. Use one type per
  country, or a shared type without a country.
- Files that HR adds to a request are not shown on the portal. Employees can
  open the files they sent, and cannot change them.
- Documents are added when the request is sent, not later.
- Employees cannot ask for an allocation on the portal; HR allocates in Odoo.
- The notification emails of Odoo link to the backend, which a portal user cannot
  open. The employee finds the request on ``/my/ess/time-off``.

Credits
=======

* Author: Mostafa Abdallah
* Source, documentation and issues:
  https://github.com/MAbdallaDev/odoo-hr-portal-eg

License
=======

LGPL-3. See https://www.gnu.org/licenses/lgpl-3.0.html.
