=============================================
Employee Self-Service (ESS) HR Portal – Egypt
=============================================

Core addon: security groups, portal pages and the shared helpers that
the other addons of the portal extend. On its own it gives a portal user
the page ``/my/ess`` and nothing else; features come from the other addons.

Install
=======

Odoo 19 Community. Install ``hr_portal_eg`` from the Apps menu (it needs
``hr`` and ``portal``). Install ``hr_portal_eg_attendance`` and
``hr_portal_eg_leave`` the same way when you need them.

Groups
======

* **Portal Employee**: for portal users who are employees. It implies no
  other group and no access rights; the portal reads data only through
  checked controller code.
* **Portal Officer**: HR officer (implies Internal User and HR Officer).
* **Portal Manager**: HR manager (implies Portal Officer and HR Manager).

A portal user sees ``/my/ess`` only when they are in *Portal Employee* and
the flag *Employee Portal Access* is on for their employee.
