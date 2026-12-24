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
  approved one up to its first day. Later changes go through HR.

Limits
======

- One request covers at most 1096 days. HR can create a longer one in the Time
  Off app.
- Odoo does not accept an employee with portal access only as the manager of
  another employee once Time Off is installed. A team leader needs an internal
  user, or no user.
- Odoo gives a new time off type the country of the company in which it is
  created, also when the type is shared. Employees of a company in another
  country are then not offered it, and nothing tells HR. Use one type per
  country, or a shared type without a country.
- Files that HR adds to a request are not shown on the portal, and employees
  see only the names of the files they sent.
