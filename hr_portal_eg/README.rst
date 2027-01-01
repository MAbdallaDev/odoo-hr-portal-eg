===================
ESS HR Portal: Core
===================

Employees with a portal user (no internal user needed) open ``/my/ess`` and
see their own HR data, on a phone or a computer, in English or Arabic.

This is the core addon. It brings the security groups, the access of the
employees and these pages:

* the dashboard ``/my/ess``: cards with today's values and one tile per service;
* the profile, read-only: changes go through HR;
* the contract as one sheet, also as a PDF, without the wage unless HR turns it on;
* the department: its manager and the colleagues.

``hr_portal_eg_attendance`` adds check-in and check-out with a geofence, and
``hr_portal_eg_leave`` adds time off. The dashboard shows only the cards and
tiles of the installed addons.

.. list-table::

   * - .. image:: static/description/screenshot_dashboard.png
            :width: 230
            :alt: The dashboard with cards and tiles
     - .. image:: static/description/screenshot_contract.png
            :width: 230
            :alt: The contract page with the button Download PDF
     - .. image:: static/description/screenshot_dashboard_ar.png
            :width: 230
            :alt: The dashboard in Arabic

Install
=======

Odoo 19 Community. Normally install ``hr_portal_eg_suite``, which brings all parts. To install
only this part, remove the filter "Apps" in the Apps menu and install
``hr_portal_eg``. It needs ``hr`` and ``portal``.

The contract PDF needs ``wkhtmltopdf`` on the server, as every PDF of Odoo does.
Without it the page works, and the button shows a message.

Groups
======

* **Portal Employee**: for portal users who are employees. It implies no
  other group and no access rights; the portal reads data only through
  checked controller code.
* **Portal Officer**: HR officer (implies Internal User and HR Officer).
* **Portal Manager**: HR manager (implies Portal Officer and HR Manager).

A portal user sees ``/my/ess`` only when they are in *Portal Employee* and
the flag *Employee Portal Access* is on for their employee.

Configuration
=============

Settings > Employee Portal, per company. A *Portal Manager* sees the page, but
Odoo saves settings only for its own administrator (*Role / Administrator*):

* **Show Wage**: shows the wage on the contract page and in its PDF. Off by
  default. The wage is never shown on the dashboard.
* **Maximum Upload Size**: the largest file an employee may send, 1 to 25 MB
  (10 by default).

Access: press *Grant Portal Access* on the employee form, and *Revoke Portal
Access* to end it. A revoked employee loses the pages at the next click.
Employees > Employee Portal > Portal Access lists who has access and who needs attention.

.. image:: static/description/screenshot_grant_access.png
   :width: 700
   :alt: The window Grant Portal Access on the employee form

Arabic: add it to the database first, in Settings > Languages > Add Languages. The
portal offers the choice of language only when two languages are active.
Then fill in *Arabic Name* on the employee and on the work location. Arabic
pages show it; when it is empty, they show the normal name. Departments and jobs
use the translation button of Odoo.

A working schedule can name a second schedule: the portal shows both times of a
day, and check-in on the portal is possible in both. Odoo counts time off and
overtime from the main schedule only.
With the overtime rule "Outside of a specific schedule", hours that belong only
to the second schedule would count as overtime.

Change the working hours of many employees
==========================================

For example for Ramadan. It needs the right "Administrator" of the Employees app, and
*Portal Officer* to see the menu. With balances in hours also "Officer" of the Time Off
app: see the README of ``hr_portal_eg_leave``.

1. In Employees > Configuration > Working Schedules, open the schedule in use and
   choose "Duplicate" in the actions menu. Give the copy a name and change its hours.
   If it names a second schedule, change or empty that field too.
2. In Employees > Employee Portal > Change Working Hours, choose the new schedule, the
   first and the last day, and all employees, some departments or some employees.
3. Press "Change the Hours". The window says how many employees were changed, and
   names those that could not be changed with the reason.

After the last day the employees have their old schedule again. Without a last day
the new one stays. Past days keep their hours. Odoo shows the dates at the top of the
employee form; the plus sign there does the same for one employee. Never type new
hours into the schedule in use: it has no start date, so past days would change too.

Employees on different schedules, such as shifts: do it once for each group.

Usage
=====

The employee signs in and lands on ``/my/ess``. The round button of the header
opens the menu of the account: the profile, the password, the language (with two
active languages or more), the appearance and the log out. Arabic pages run from
right to left.

The pages turn dark when the device asks for it. In *Appearance* the employee
chooses *Light*, *Dark* or *Auto* (the default); the browser remembers the choice.
PDF and print stay light. Without JavaScript the device decides. Visitors and the
login page stay light.

Known limits
============

* The demo data of Odoo's own Employees app gives HR manager rights to every
  internal demo user. Do not judge access rights with internal demo users.
* An employee who works for two companies sees the employee record of the main
  company of the user. The portal has no company switch.

Credits
=======

* Author: Mostafa Abdallah
* Source, documentation and issues:
  https://github.com/MAbdallaDev/odoo-hr-portal-eg

License
=======

LGPL-3. See https://www.gnu.org/licenses/lgpl-3.0.html.
The font Cairo in ``static/fonts/cairo`` has the SIL Open Font License (``OFL.txt``).
