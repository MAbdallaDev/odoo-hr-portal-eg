=============================================
Employee Self-Service (ESS) HR Portal – Egypt
=============================================

The whole employee portal as one app: the dashboard, profile and contract
pages, geofenced attendance, and time off, in English and Arabic.

This addon has no code of its own. It installs the addons that do the work:

- ``hr_portal_eg``: access, dashboard, profile, contract and department.
- ``hr_portal_eg_attendance``: check-in and check-out near a work location.
- ``hr_portal_eg_leave``: balances, time off and short authorizations.

Screenshots
===========

.. list-table::

   * - .. image:: static/description/checkin.gif
            :width: 230
            :alt: A check-in on the phone, from the dashboard and back
     - .. image:: static/description/screenshot_checkin_rejected.png
            :width: 230
            :alt: A refused check-in with its reason
     - .. image:: static/description/screenshot_time_off.png
            :width: 230
            :alt: Balances and requests

.. list-table::

   * - .. image:: static/description/screenshot_dashboard.png
            :width: 230
            :alt: The dashboard with cards and tiles
     - .. image:: static/description/screenshot_dashboard_ar.png
            :width: 230
            :alt: The dashboard in Arabic
     - .. image:: static/description/screenshot_dashboard_dark.png
            :width: 230
            :alt: The dashboard in dark mode

The same portal on a computer:

.. image:: static/description/screenshot_dashboard_desktop.png
   :width: 700
   :alt: The dashboard on a computer

HR works in the apps of Odoo. Grant the portal access on the employee form:

.. image:: static/description/screenshot_grant_access.png
   :width: 700
   :alt: The window Grant Portal Access on the employee form

Give each work location a place, a radius and a maximum accuracy:

.. image:: static/description/screenshot_geofence_form.png
   :width: 700
   :alt: A work location with its geofence

See every check-in in Attendances, with a mark on a check-out from another place:

.. image:: static/description/screenshot_attendances.png
   :width: 700
   :alt: The list of attendances with the column Off-site check-out

Approve or refuse the requests in Time Off:

.. image:: static/description/screenshot_approval.png
   :width: 700
   :alt: A time off request with the buttons Approve and Refuse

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
