===============================
ESS HR Portal – Egypt: Time Off
===============================

Employees see their balances and request time off from the employee portal.
Managers and HR approve in Odoo's Time Off app, as before.

Install
=======

Install ``hr_portal_eg_leave`` from the Apps menu. It needs
``hr_portal_eg`` and ``hr_holidays``.

Groups
======

It adds no group. It uses the groups of ``hr_portal_eg``.

Settings
========

- Settings > Employee Portal > "Annual Leave Type": the type whose balance is
  meant for the portal dashboard.
- Settings > Employee Portal > "Authorization": a type counted in hours for a
  short absence, with its shortest and longest length (1 and 3 hours by
  default). Without this type, employees do not see "Request authorization".
  See "Monthly authorization balance" below.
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
maternity, Hajj and bereavement leave, and the authorization. Its 14 days of
annual and 7 days of casual leave are examples, not advice. Egyptian Labour Law
14 of 2025 counts casual leave (at most 7 days a year, 2 at a time) as part of the
annual leave (15 days in the first year, 21 from the second, 30 after ten years or
above the age of 50). Odoo has no shared balance for two types, so the demo splits
21 days into 14 and 7. The limit of 2 days at a time is not checked. Read the law,
or ask a lawyer, before you set your own numbers. Source read on 2026-12-26:
https://wageindicator.org/ar-eg/work-in-egypt/labour-law/annual-leave-and-holidays

Monthly authorization balance
=============================

For example 4 hours each month, lost when they are not used:

1. On the authorization type (Time Off > Configuration > Time Off Types), tick
   "Requires allocation".
2. In Time Off > Configuration > Accrual Plans, create a plan and keep "At the
   end of the accrual period". Create one milestone: 4 Hours, Monthly, on day 1
   of the month (Odoo proposes 1 Days, Daily). Tick "Define a balance cap?" and
   enter 4.
3. In Time Off > Management > Allocations, create an "Accrual Allocation" for the
   employee with this type and this plan, and approve it. Use the first day of a
   month as start date: Odoo gives only a part of the hours for a part of a month.

The first 4 hours arrive on the first day of the next month. After that the
balance goes back to 4 hours each month and never above it. Do not choose "At the
start of the accrual period": Odoo then goes above the cap (6 hours, then 10, in a
test with 2 hours taken).

On the portal
=============

- The dashboard shows two cards: the balance of the annual leave type (no card
  when no type is chosen) and the number of requests that wait for approval.

- ``/my/ess/time-off`` lists the balances and the employee's own requests.
- A request is one or more full days, or one half day. An absence in hours is
  an authorization: one date, in half-hour steps, inside the working hours.
- The employee can withdraw a request that nobody approved yet, and cancel an
  approved one up to its first day. Later changes go through HR. Odoo tells the
  approvers about a cancellation.
- A type that needs an allocation is offered when the employee has one that is
  valid today or later. A request over the change of year uses both years.
- A type counted in hours is offered only as the authorization type. Set
  another one to "Day" or "Half Day" when employees should use it.

Limits
======

- One request covers at most 1096 days and starts at most 366 days before or
  after today. HR can create any other one in the Time Off app.
- Odoo does not accept an employee with portal access only as the manager of
  another employee once Time Off is installed. A team leader needs an internal
  user, or no user.
- Odoo gives a new time off type the country of the company in which it is
  created, also when the type is shared. Employees of a company in another
  country are then not offered it, and nothing tells HR. Use one type per
  country, or a shared type without a country.
- Files that HR adds to a request are not shown on the portal. Employees see
  only the names of the files they sent, and cannot change or download them.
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
