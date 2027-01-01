# Employee Self-Service (ESS) HR Portal, for Odoo 19

An employee portal for Odoo 19 Community. Employees sign in with a **portal user**, which needs no
internal Odoo user, and find their HR services on one page, `/my/ess`: on a phone or a computer, in
English or Arabic, in light or dark mode. Managers and HR keep working in the normal Odoo apps.

> **Status:** version 1.0 is released, and free on the [Odoo Apps Store](https://apps.odoo.com/apps/modules/19.0/hr_portal_eg_suite).

## What it does today (version 1.0)

- **Dashboard**: cards with today's values and one tile for each service.
- **Attendance**: one button to check in and check out. The server accepts a check-in only near an
  allowed work location, in working hours, and with a fresh and accurate position. One week at a
  time shows the hours of every day.
- **Time off**: balances, requests for full or half days with a document, and their state. The
  length is calculated before sending. A request can be withdrawn or cancelled.
- **Authorizations**: a short absence in hours, with a monthly quota that HR sets.
- **My Contract**: one sheet, also as a PDF. The wage is hidden unless HR turns it on.
- **My Profile** and **My Department**, read-only.
- **For HR**: grant and revoke the portal access, set the place and radius of the work locations, and change the
  working hours of many employees at once, for example for Ramadan.

### On the phone

<p align="center">
  <img src="hr_portal_eg_suite/static/description/checkin.gif" width="155" alt="A check-in on the phone">
  <img src="hr_portal_eg_suite/static/description/screenshot_checkin_rejected.png" width="155" alt="A refused check-in with its reason">
  <img src="hr_portal_eg_suite/static/description/screenshot_time_off.png" width="155" alt="Balances and requests">
  <img src="hr_portal_eg_suite/static/description/screenshot_dashboard_ar.png" width="155" alt="The dashboard in Arabic">
  <img src="hr_portal_eg_suite/static/description/screenshot_dashboard_dark.png" width="155" alt="The dashboard in dark mode">
</p>

### On a computer

<p align="center">
  <img src="hr_portal_eg_suite/static/description/screenshot_dashboard_desktop.png" width="720" alt="The dashboard on a computer">
</p>

### For HR, in the Odoo apps

<table>
  <tr>
    <td width="50%" valign="top"><b>Employees</b>: grant the portal access on the employee form.<br><img src="hr_portal_eg_suite/static/description/screenshot_grant_access.png" alt="The window Grant Portal Access on the employee form"></td>
    <td width="50%" valign="top"><b>Work Locations</b>: the place, the radius and the accuracy.<br><img src="hr_portal_eg_suite/static/description/screenshot_geofence_form.png" alt="A work location with its geofence"></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><b>Attendances</b>: every check-in; a check-out from another place is marked.<br><img src="hr_portal_eg_suite/static/description/screenshot_attendances.png" alt="The list of attendances with the column Off-site check-out"></td>
    <td width="50%" valign="top"><b>Time Off</b>: approve or refuse the request of an employee.<br><img src="hr_portal_eg_suite/static/description/screenshot_approval.png" alt="A time off request with the buttons Approve and Refuse"></td>
  </tr>
</table>

### The addons

| Addon | What it does |
|---|---|
| [`hr_portal_eg_suite`](hr_portal_eg_suite/README.rst) | **The app.** Install this one: it brings the three addons below. |
| [`hr_portal_eg`](hr_portal_eg/README.rst) | Portal access and groups, the dashboard, profile, contract and department pages. |
| [`hr_portal_eg_attendance`](hr_portal_eg_attendance/README.rst) | Check in and check out with a geofence, on Odoo's own attendances. |
| [`hr_portal_eg_leave`](hr_portal_eg_leave/README.rst) | Balances, time off requests and authorizations, on Odoo's own time off. |

Every record is a normal Odoo record (`hr.attendance`, `hr.leave`), so reports and approvals work as before.

## Install

You need Odoo **19.0** Community with Python 3.12 and PostgreSQL 16.

1. Get the addons:

   ```bash
   git clone https://github.com/MAbdallaDev/odoo-hr-portal-eg.git
   ```

2. Add the folder to `addons_path` in `odoo.conf` and restart Odoo.
3. Activate the developer mode, open **Apps**, press **Update Apps List**, and install
   **Employee Self-Service (ESS) HR Portal** (`hr_portal_eg_suite`). Odoo installs
   Employees, Attendances and Time Off with it.
4. Open an employee and press **Grant Portal Access**. The employee gets an invitation by email.
5. Give the work locations a place and a radius: **Employees > Employee Portal > Work Locations**.
6. Choose the settings: **Settings > Employee Portal**.

Good to know:

- Browsers give the position only over **HTTPS** (or on `localhost`).
- A position can be faked on a phone. The geofence leaves a trail for HR; it is not a proof.
- PDF files need `wkhtmltopdf`, and Arabic pages need `rtlcss`, as everywhere in Odoo.

To try it with sample employees, in English and Arabic:

```bash
make setup    # Odoo 19, a virtual environment and the tools
make demo     # the database hrp_demo with sample data
make run DB=hrp_demo    # http://localhost:8020
```

The setup of a development computer is in [docs/dev-environment.md](docs/dev-environment.md).

## Planned

| Release | What it adds | State |
|---|---|---|
| 2.0 | My Requests (one list of everything), a conversation with HR on each request, expenses, equipment in custody and maintenance | partly specified |
| 3.0 | A catalog of request types that HR configures, with approval in several steps; attendance correction, overtime, borrowing equipment | partly specified |

More in [docs/roadmap.md](docs/roadmap.md).

## For developers

| Start here | What it holds |
|---|---|
| [docs/architecture.md](docs/architecture.md) | The addons, the extension points and the request flows |
| [docs/security-model.md](docs/security-model.md) | Groups, access, the `sudo()` policy, threats and the tests that prove each one |
| [docs/README.md](docs/README.md) | The index of all documents and specifications |
| [specs/](specs/) | One folder per feature: what, why, plan, tasks and the evidence of the tests |
| [CHANGELOG.md](CHANGELOG.md) | What each version contains |

The main rules: a portal user has no access rights on any HR model; the employee always comes from
the session; every record in a link is checked against its owner, and a foreign one gives the same
404 as a missing one.

```bash
make test          # all tests on a fresh database; a warning in the log is a failure
make lint          # ruff, pylint-odoo, prettier and the OCA checks
make help          # every other command
```

The project was written with [Spec Kit](https://github.com/github/spec-kit): first the
specification, then small tasks, each with its test. Rules for AI coding agents are in
[AGENTS.md](AGENTS.md).

## Support and author

Questions and problems: [GitHub Issues](https://github.com/MAbdallaDev/odoo-hr-portal-eg/issues).

Made by **Mostafa Abdallah**, Odoo developer: [LinkedIn](https://www.linkedin.com/in/mostafa-abdallah0) ·
[portfolio](https://mostafa-abdallah.vercel.app/) · [GitHub](https://github.com/MAbdallaDev).

## License

[LGPL-3](LICENSE). Author: Mostafa Abdallah.

## ملخص بالعربي

بوابة خدمة ذاتية للموظفين على أودو 19 كوميونيتي. الموظف بيدخل بحساب بوابة عادي (portal) مربوط بسجل
الموظف بتاعه، ومن صفحة واحدة `/my/ess` بيلاقي خدماته، بالعربي أو الإنجليزي، من الموبايل أو الكمبيوتر.
المديرين والـ HR بيشتغلوا من شاشات أودو العادية.

- **الموجود دلوقتي (إصدار 1.0):** الصفحة الرئيسية، والحضور والانصراف بالموقع، وطلب الإجازات والأذونات
  بالأرصدة، والعقد وملف PDF، والملف الشخصي والقسم، ووضع داكن.
- **المخطط:** إصدار 2.0 فيه كل الطلبات في مكان واحد والمحادثة مع الـ HR والمصروفات والعُهد والصيانة،
  وإصدار 3.0 فيه كتالوج طلبات بموافقات على أكتر من مرحلة، وتصحيح الحضور، والأوفر تايم.
- **التثبيت:** نزّل المستودع، وضيفه في `addons_path`، وثبّت `hr_portal_eg_suite`، وبعدها افتح الموظف
  ودوس **Grant Portal Access**.
- **الأمان:** حساب البوابة مالوش أي صلاحية على جداول الـ HR، والموظف بيشوف بياناته هو بس.
