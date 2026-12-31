=============================================
Employee Self-Service (ESS) HR Portal – Egypt
=============================================

The whole employee portal as one app: the dashboard, profile and contract
pages, geofenced attendance, and time off, in English and Arabic.

This addon has no code of its own. It installs the addons that do the work:

- ``hr_portal_eg``: access, dashboard, profile, contract and department.
- ``hr_portal_eg_attendance``: check-in and check-out near a work location.
- ``hr_portal_eg_leave``: balances, time off and short authorizations.

Install
=======

Install ``hr_portal_eg_suite`` from the Apps menu. Odoo installs the three
addons with it, and the apps Employees, Attendances and Time Off if they are
missing. Their settings are described in the README of each addon.

For Arabic pages, add the language in Settings > Languages > Add Languages. Without
a second language the portal shows no choice of language.

To use only a part, install that addon instead, for example
``hr_portal_eg_leave`` in a company that has its own time clock.

Uninstall
=========

Uninstalling this addon alone removes nothing else: the three addons stay.
Uninstall ``hr_portal_eg`` to remove all of them.

Credits
=======

* Author: Mostafa Abdallah
* Source, documentation and issues:
  https://github.com/MAbdallaDev/odoo-hr-portal-eg

License
=======

LGPL-3. See https://www.gnu.org/licenses/lgpl-3.0.html.
