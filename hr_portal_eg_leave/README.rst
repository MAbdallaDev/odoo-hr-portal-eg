===============================
ESS HR Portal – Egypt: Time Off
===============================

Employees see their balances and request time off from the employee portal
(spec 005). Managers and HR approve in Odoo's Time Off app, as before.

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
  For a monthly balance, use an allocation with an accrual plan in Time Off.
- On a time off type, untick "Available on Employee Portal" to hide it from
  the request form.

On the portal
=============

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
- The portal texts are in English; Arabic comes with spec 006.
