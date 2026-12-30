# Architecture

How the nine addons of levels 1-3 fit together: what each owns, the shared extension points of
brief §12 with code skeletons, the main request flows, the dashboard layout, and the rules for
multi-company, timezones and Arabic.

> The code in this document is an **illustration** of the contracts. The exact tasks, file
> paths, names and messages are in each spec (`specs/NNN-name/`); where a spec and this document
> differ on a detail, the spec wins and this document is corrected. Names fixed by brief §12 are
> never changed.

Native facts used here are verified in [odoo19-reference.md](odoo19-reference.md). Security rules
are detailed in [security-model.md](security-model.md).

## 1. Addons and dependency graph

```mermaid
flowchart BT
    subgraph native["Odoo 19 Community"]
        hr[hr]
        portal[portal]
        mail[mail]
        hr_attendance[hr_attendance]
        hr_holidays[hr_holidays]
        hr_expense[hr_expense]
        hr_maintenance[hr_maintenance]
    end
    subgraph L1["Level 1 - release 1.0"]
        core[hr_portal_eg]
        att[hr_portal_eg_attendance]
        leave[hr_portal_eg_leave]
        suite["hr_portal_eg_suite (the app, no code)"]
    end
    subgraph L2["Level 2 - release 1.1"]
        exp[hr_portal_eg_expense]
        equ[hr_portal_eg_equipment]
    end
    subgraph L3["Level 3 - release 1.2"]
        req[hr_portal_eg_request]
        reqatt["hr_portal_eg_request_attendance (auto_install)"]
        reqequ["hr_portal_eg_request_equipment (auto_install)"]
    end
    suite --> core
    suite --> att
    suite --> leave
    core --> hr
    core --> portal
    core --> mail
    att --> core
    att --> hr_attendance
    leave --> core
    leave --> hr_holidays
    exp --> core
    exp --> hr_expense
    equ --> core
    equ --> hr_maintenance
    req --> core
    reqatt --> req
    reqatt --> att
    reqequ --> req
    reqequ --> equ
```

Rules (brief §4, constitution I):

- Arrows point to dependencies. `hr_portal_eg_suite` depends on every free addon, those of level 2 from release 1.1; no other addon depends on an addon of a higher level, and no addon of
  levels 1-3 depends on an Enterprise module.
- Source addons never test whether another addon is installed. They contribute through the
  `super()` hooks of §4 below; a missing addon simply contributes nothing.
- The two bridge addons of level 3 are `auto_install: True`: they install themselves when both of
  their dependencies are present.

## 2. What each addon owns

| Addon | Owns | Native models touched | Spec(s) |
|---|---|---|---|
| `hr_portal_eg` (core) | Groups `group_hpe_employee`, `group_hpe_officer`, `group_hpe_manager`; `hr.employee.hpe_portal_enabled`; grant/revoke portal access; `hr.employee._hpe_get_portal_employee()`; controller base `HrPortal`; the `/my/ess` shell, navigation and dashboard framework (tiles and cards hooks); profile, department and contract pages; the My Requests framework (`_hpe_collect_requests()`, `/my/ess/requests`); the chatter mixin `hr.portal.chatter.mixin` and `/my/ess/messages/...` routes; `odoo.addons.hr_portal_eg.tools.validation`; the "Employee Portal" settings block; demo personas and companies | `hr.employee`, `hr.version` (read), `hr.department` (read), `res.company`, `res.config.settings`, `res.users` | 001, 002, 003, 006, 007, 008 |
| `hr_portal_eg_attendance` | Geofence fields on `hr.work.location`; `hr.employee.hpe_extra_work_location_ids`; extra `hpe_*` fields on `hr.attendance`; server-side geofence validation (Haversine); `/my/ess/attendance` page and check-in/out route; the Interaction that reads the browser position on button press; attendance status card and tile; location retention setting | `hr.work.location`, `hr.attendance`, `hr.employee` | 004 |
| `hr_portal_eg_leave` | `/my/ess/time-off` list, request form, detail, withdraw/cancel; leave balance card; time off rows in My Requests; chatter on `hr.leave` | `hr.leave`, `hr.leave.type`, `hr.leave.allocation` | 005, 007, 008 |
| `hr_portal_eg_expense` | `/my/ess/expenses` list, new expense with receipt upload, submit; rows in My Requests; chatter on `hr.expense` | `hr.expense`, `product.product` (read) | 009 |
| `hr_portal_eg_equipment` | `/my/ess/equipment` (assets in custody, acknowledgement), `/my/ess/maintenance` (maintenance requests for own equipment); rows in My Requests; chatter on `maintenance.request` | `maintenance.equipment`, `maintenance.request` | 010 |
| `hr_portal_eg_request` | Request catalog: `hr.portal.request.type` (fixed field set, eligibility, approval step lines, fulfilment team), `hr.portal.request`, `hr.portal.request.approval`; `/my/ess/catalog`; submission; approval engine; fulfilment; rows in My Requests; chatter | `mail.activity`, `mail.message` | 012-015 |
| `hr_portal_eg_request_attendance` | Request types with effects on attendance: attendance correction (applies approved times to `hr.attendance`, keeps the original values) and overtime; the "Overtime" tile | `hr.attendance` | 016 |
| `hr_portal_eg_request_equipment` | Borrow item request type linked to `maintenance.equipment` | `maintenance.equipment` | 017 |

### File layout of an addon

Every addon follows the same layout (details in [conventions.md](conventions.md)):

```text
addons/hr_portal_eg_attendance/
├── __init__.py
├── __manifest__.py
├── controllers/
│   ├── __init__.py
│   └── portal.py            # class HrPortalAttendance(HrPortal)
├── data/                    # records loaded on install (noupdate where HR edits them)
├── demo/                    # demo records (only with demo data)
├── i18n/                    # hr_portal_eg_attendance.pot, ar.po
├── models/                  # one model per file
├── security/
│   ├── ir.model.access.csv
│   └── ir_rules.xml
├── static/
│   ├── description/         # icon.png, index.html (Apps Store page)
│   └── src/
│       ├── interactions/    # Interaction classes (JS)
│       └── scss/
├── tests/
│   ├── __init__.py
│   ├── common.py
│   └── test_*.py
├── tools/                   # pure helpers (no ORM state), e.g. geo.py
└── views/                   # backend views, portal templates (portal_templates.xml)
```

## 3. The portal shell

- `/my` (native `portal.portal_my_home`) gets one entry card "Employee Self-Service" pointing to
  `/my/ess`, shown only when `hr.employee._hpe_get_portal_employee()` returns an employee.
- After the login a portal employee opens `/my/ess`, and an employee without access opens `/my` with the "no access" notice. `HpeHome`
  (`controllers/web.py`) decides this in `_login_redirect`, `/` and `/odoo`, because the login form often holds `redirect=/odoo?`. A
  target chosen by the person is kept, `/my` never redirects, and Odoo decides for customers and internal users (spec 018).
- The header of every portal page comes from `portal.frontend_layout` and reads `hr.employee._hpe_account_header_values()` once: the logo
  (or the initials) and the name of the company for every logged-in user; one menu (My Profile, Password, Log out) for a portal employee
  with access. Every other portal user finds "Addresses" and "Connection & Security" in Odoo's own account menu; no portal user has these two
  cards on `/my`. Internal users keep the cards and Odoo's menu (G-L1-136).
- `/my/ess` is the dashboard: header, welcome line, summary cards, grid of service tiles
  (section 7).
- Every ESS page is rendered by `HrPortal._hpe_render()`, which calls a page template that
  calls `portal.portal_layout`; breadcrumbs are `Home > Employee Self-Service > <page>`.
- Page routes are `type='http'`, `auth='user'`, `website=True` (so `http_routing` handles the
  language prefix such as `/ar/my/ess` and the `frontend_lang` cookie, and a `website` addon, if
  installed, applies its layout). State changes are `POST` with `csrf_token`.

## 4. Shared extension points (brief §12)

Signatures in this section are fixed. A spec may add optional keyword arguments or extra dict
keys, never change or remove them.

### 4.1 Employee resolution (spec 002)

`hr.employee._hpe_get_portal_employee()` is the only way to get the acting employee.

```python
# addons/hr_portal_eg/models/hr_employee.py
from odoo import api, fields, models


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    hpe_portal_enabled = fields.Boolean(
        string="Employee Portal Access",
        copy=False,
        tracking=True,
        groups="hr.group_hr_user",
    )

    @api.model
    def _hpe_get_portal_employee(self):
        """Return the employee of env.user in env.company with portal access, or an empty
        recordset. Never raises. The record is returned WITHOUT sudo: a portal user cannot
        read it directly, so any forgotten sudo fails closed (AccessError), never leaks."""
        user = self.env.user
        if user._is_public() or not user.has_group("hr_portal_eg.group_hpe_employee"):
            return self.browse()
        # sudo: portal users have no ACL on hr.employee; the domain is bound to the session
        # user and the current company, so only the caller's own employee can match.
        employees = self.sudo().search(
            [
                ("user_id", "=", user.id),
                ("company_id", "=", self.env.company.id),
                ("hpe_portal_enabled", "=", True),
            ],
            limit=2,
        )
        if len(employees) != 1:
            return self.browse()
        return employees.sudo(False)
```

Notes:

- `active_test` is on by default, so archived employees never match. `hr.employee` allows one
  employee per user per company (`_user_uniq`), so `limit=2` is a safety net.
- `env.company` in a portal page is the user's main company (`res.users.company_id`); there is no
  company switcher on the portal (gap G-GEN-005).
- Model methods called on the returned employee (all named `_hpe_*`) take `self.sudo()`
  internally with a one-line comment, and return plain values.

### 4.2 Portal controller base (spec 002)

```python
# addons/hr_portal_eg/controllers/portal.py
from odoo import models
from odoo.http import request, route

from odoo.addons.portal.controllers.portal import CustomerPortal


class HrPortal(CustomerPortal):
    def _hpe_employee_or_redirect(self):
        """Return the portal employee, or a redirect to /my with a fixed notice code."""
        employee = request.env["hr.employee"]._hpe_get_portal_employee()
        if not employee:
            return request.redirect("/my?hpe_notice=no_access")
        return employee

    def _hpe_render(self, template, values, page_key):
        """Render an ESS page with the shared layout values."""
        employee = values.pop("employee")
        layout = self._prepare_portal_layout_values()
        layout.update(
            {
                "page_name": "hpe_" + page_key,
                "hpe_page_key": page_key,
                "hpe_employee": employee._hpe_portal_header_values(),
                "hpe_nav_items": employee._hpe_service_tiles(),
                "hpe_breadcrumbs": self._hpe_breadcrumbs(page_key),
            }
        )
        layout.update(values)
        return request.render(template, layout)

    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        if "hpe_count" in counters:
            employee = request.env["hr.employee"]._hpe_get_portal_employee()
            values["hpe_count"] = 1 if employee else 0
        return values

    @route("/my/ess", type="http", auth="user", website=True)
    def hpe_dashboard(self, **kwargs):
        employee = self._hpe_employee_or_redirect()
        if not isinstance(employee, models.BaseModel):
            return employee  # the redirect response
        # Never call the two hooks directly: this helper isolates a failing hook, cleans
        # and sorts (spec 006, contracts/methods.md §6)
        cards, tiles = self._hpe_dashboard_items(employee)
        values = {"employee": employee, "hpe_cards": cards, "hpe_tiles": tiles}
        return self._hpe_render("hr_portal_eg.portal_hpe_dashboard", values, "dashboard")
```

A source addon subclasses `HrPortal` for its own routes. Odoo merges controller subclasses, so
every addon extends the same controller class chain:

```python
# addons/hr_portal_eg_leave/controllers/portal.py
from odoo import models
from odoo.http import request, route

from odoo.addons.hr_portal_eg.controllers.portal import HrPortal


class HrPortalLeave(HrPortal):
    @route("/my/ess/time-off", type="http", auth="user", website=True)
    def hpe_time_off(self, page=1, **kwargs):
        employee = self._hpe_employee_or_redirect()
        if not isinstance(employee, models.BaseModel):
            return employee
        values = {"employee": employee, **employee._hpe_time_off_page_values(page=page)}
        return self._hpe_render("hr_portal_eg_leave.portal_hpe_time_off", values, "time_off")

    @route("/my/ess/time-off/<int:leave_id>", type="http", auth="user", website=True)
    def hpe_time_off_detail(self, leave_id, **kwargs):
        employee = self._hpe_employee_or_redirect()
        if not isinstance(employee, models.BaseModel):
            return employee
        values = employee._hpe_leave_detail_values(leave_id)  # None when not found or not owned
        if values is None:
            raise request.not_found()
        values["employee"] = employee
        return self._hpe_render("hr_portal_eg_leave.portal_hpe_time_off_detail", values, "time_off")
```

The owner check lives in the model method, inside the same search as the id:

```python
# addons/hr_portal_eg_leave/models/hr_employee.py (illustration)
def _hpe_leave_detail_values(self, leave_id):
    self.ensure_one()
    # sudo: the employee has no ACL on hr.leave; the domain pins the record to this employee
    leave = self.env["hr.leave"].sudo().search(
        [("id", "=", leave_id), ("employee_id", "=", self.id)], limit=1
    )
    if not leave:
        return None
    return leave._hpe_portal_values()  # a plain dict, never the sudo record
```

The `/my` entry card is a template inheriting `portal.portal_my_home`:

```xml
<!-- addons/hr_portal_eg/views/portal_templates.xml -->
<template id="portal_hpe_my_home_entry" inherit_id="portal.portal_my_home" name="Employee Self-Service entry">
    <xpath expr="//div[@id='portal_common_category']" position="before">
        <div class="o_portal_category row g-2 mt-3" id="portal_hpe_category">
            <t t-call="portal.portal_docs_entry">
                <t t-set="title">Employee Self-Service</t>
                <t t-set="text">Attendance, time off, requests and your HR information</t>
                <t t-set="url" t-value="'/my/ess'"/>
                <t t-set="placeholder_count" t-value="'hpe_count'"/>
            </t>
        </div>
    </xpath>
</template>
```

`portal.portal_docs_entry` hides a card whose counter is 0; the native `/my/counters` call
(Interaction `portal.portal_home_counters`) fills `hpe_count`, so non-employees never see it.

### 4.3 Navigation and service tiles (spec 002 / 006)

```python
# hr_portal_eg (base) and each source addon
def _hpe_service_tiles(self):
    """Return [{key, sequence, title, url, icon, badge}] sorted by sequence.
    icon is a Font Awesome 4 class shipped with Odoo (fa-...). badge is an int or False."""
    self.ensure_one()
    return []

# addons/hr_portal_eg_attendance/models/hr_employee.py
def _hpe_service_tiles(self):
    tiles = super()._hpe_service_tiles()
    tiles.append({
        "key": "attendance",
        "sequence": 40,
        "title": self.env._("Attendance"),
        "url": "/my/ess/attendance",
        "icon": "fa-clock-o",
        "badge": False,
    })
    return tiles
```

The core sorts the merged list by `(sequence, key)`; the dashboard renders it as the tile grid
and the ESS pages render it as the navigation list.

### 4.4 Dashboard cards (spec 006)

```python
def _hpe_dashboard_cards(self):
    """Return [{key, sequence, title, value, subtitle, url, tone}].
    tone in ('neutral', 'success', 'warning', 'danger'). Never wage or other confidential
    values. value is a short display string, already formatted in the user's language."""
    self.ensure_one()
    return []

# addons/hr_portal_eg_attendance/models/hr_employee.py
def _hpe_dashboard_cards(self):
    cards = super()._hpe_dashboard_cards()
    try:
        cards.append(self._hpe_attendance_status_card())  # returns one card dict
    except psycopg2.Error:
        # The transaction is aborted: Odoo has to retry or fail the request.
        raise
    except Exception:
        # deliberate: a card must never break the portal
        _logger.exception("Attendance card failed for employee %s", self.id)
    return cards
```

Every addon protects its own cards like this. The controller protects only the whole chain: without the
`try`, one failing card removes the cards of all addons. An addon with several cards gives each its own `try`
(`hr_portal_eg_leave/models/hr_employee_dashboard.py`). Both hooks return a `list`: anything else, a generator
too, is logged and counts as empty. A link that leaves `/my/ess` as a browser reads it is dropped (spec 018). Contract: spec 006 `contracts/methods.md` §1 and §3.

### 4.5 My Requests rows (spec 007)

```python
def _hpe_collect_requests(self):
    """Return [{source_key, source_label, res_model, res_id, name, date, portal_status,
    state_label, url}] for this employee. portal_status in ('draft', 'pending', 'returned',
    'approved', 'refused', 'done', 'cancelled'); date is a naive UTC datetime."""
    self.ensure_one()
    return []

# addons/hr_portal_eg_leave/models/hr_employee.py
LEAVE_PORTAL_STATUS = {
    "confirm": "pending",
    "validate1": "pending",
    "validate": "approved",
    "refuse": "refused",
    "cancel": "cancelled",
}

def _hpe_collect_requests(self):
    rows = super()._hpe_collect_requests()
    # sudo: the employee has no ACL on hr.leave; the domain is pinned to this employee
    leaves = self.env["hr.leave"].sudo().search([("employee_id", "=", self.id)])
    state_labels = dict(leaves._fields["state"]._description_selection(self.env))
    for leave in leaves:
        rows.append({
            "source_key": "time_off",
            "source_label": self.env._("Time Off"),
            "res_model": "hr.leave",
            "res_id": leave.id,
            "name": leave.holiday_status_id.name,
            "date": leave.create_date,
            "portal_status": LEAVE_PORTAL_STATUS[leave.state],
            "state_label": state_labels[leave.state],
            "url": f"/my/ess/time-off/{leave.id}",
        })
    return rows
```

The core page `/my/ess/requests` merges, filters by `portal_status` and `source_key`, sorts by
`date` descending and paginates with `portal.controllers.portal.pager`. Spec 007 decides
whether sources receive date/limit hints (optional keyword arguments) for large histories.

### 4.6 Employee-visible chatter (spec 008)

```python
# addons/hr_portal_eg/models/hr_portal_chatter_mixin.py
from odoo import models
from odoo.tools.mail import plaintext2html


class HrPortalChatterMixin(models.AbstractModel):
    _name = "hr.portal.chatter.mixin"
    _description = "Employee Portal Chatter"

    def _hpe_portal_messages(self):
        """Safe dicts {id, author_name, date, body_html, attachments: [{id, name, mimetype,
        url}]}: only comments with subtype mail.mt_comment that are not internal."""
        self.ensure_one()
        comment = self.env.ref("mail.mt_comment")
        # sudo: the employee cannot read mail.message of this record; the domain keeps only
        # public comments of this single, already owner-checked record
        messages = self.env["mail.message"].sudo().search(
            [
                ("model", "=", self._name),
                ("res_id", "=", self.id),
                ("message_type", "=", "comment"),
                ("subtype_id", "=", comment.id),
                ("is_internal", "=", False),
            ],
            order="date asc, id asc",
        )
        return [self._hpe_message_values(message) for message in messages]

    def _hpe_portal_post(self, body, uploaded_files):
        """Post `body` (plain text) and validated uploads as the employee's partner."""
        self.ensure_one()
        partner = self.env.user.partner_id
        # sudo: the employee has no write access on the record; author is the session user's
        # partner, type and subtype are fixed to a public comment
        return self.sudo().message_post(
            body=plaintext2html(body),
            message_type="comment",
            subtype_xmlid="mail.mt_comment",
            author_id=partner.id,
            attachments=[(name, raw) for name, _mimetype, raw in uploaded_files],
        )
```

Source addons add the mixin to their native model and register the source key:

```python
# addons/hr_portal_eg_leave/models/hr_leave.py
class HrLeave(models.Model):
    _name = "hr.leave"
    _inherit = ["hr.leave", "hr.portal.chatter.mixin"]

# addons/hr_portal_eg_leave/models/hr_employee.py
def _hpe_chatter_sources(self):
    sources = super()._hpe_chatter_sources()
    sources["time_off"] = "hr.leave"
    return sources
```

Routes (core): `GET /my/ess/messages/<string:source_key>/<int:res_id>` returns the message list
fragment, `POST` the same path posts a message. The controller rejects any `source_key` not in
`employee._hpe_chatter_sources()` with 404, then finds the record with the owner condition (each
source model declares how its owner is matched; spec 008 fixes that helper), then calls the
mixin. Attachment downloads go through an ESS route that checks the attachment belongs to a
visible message of an owned record; the generic `/web/content` route stays closed to the
employee because there is no ACL on the record (see security-model §5).

### 4.7 Validation helpers (spec 002)

```python
# addons/hr_portal_eg/tools/validation.py
import math

from odoo.exceptions import UserError
from odoo.tools import mimetypes
from odoo.tools.translate import _lt

DEFAULT_MAX_BYTES = 10 * 1024 * 1024
DEFAULT_MIMETYPES = ("application/pdf", "image/jpeg", "image/png", "image/webp")


class HpeUserError(UserError):
    """Our own fixed text, safe to show to an employee."""


def parse_float(value, minimum, maximum):
    """Return a finite float in [minimum, maximum] or raise HpeUserError (fixed message)."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise HpeUserError(_lt("Please enter a valid number.")) from None
    if not math.isfinite(number) or not minimum <= number <= maximum:
        raise HpeUserError(_lt("Please enter a number between %(min)s and %(max)s.", min=minimum, max=maximum))
    return number


def parse_int(value, minimum, maximum): ...
def parse_date(value): ...                       # ISO 'YYYY-MM-DD' -> date
def parse_datetime_local(value, tz_name): ...    # 'YYYY-MM-DDTHH:MM' in tz_name -> naive UTC


def validate_upload(file_storage, max_bytes=DEFAULT_MAX_BYTES, allowed_mimetypes=DEFAULT_MIMETYPES):
    """Return (filename, mimetype, raw_bytes); mimetype is sniffed from the content with
    odoo.tools.mimetypes.guess_mimetype, never trusted from the browser."""
```

`_lt` (lazy translation, `odoo/odoo/tools/translate.py:685`) is used because the module has no
`env`; models use `self.env._()` (`odoo/odoo/orm/environments.py:315`). Spec 002 fixes the exact
messages. The helpers raise `HpeUserError`, our subclass of `UserError` in the same module. Callers show
the text of `HpeUserError` only; any other exception, a native `UserError` included, is logged and
replaced by a generic fixed message (constitution S-12).

### 4.8 Company settings (each spec)

```python
# addons/hr_portal_eg/models/res_company.py
class ResCompany(models.Model):
    _inherit = "res.company"

    hpe_show_wage = fields.Boolean(string="Show wage on the portal contract page", default=False)

# addons/hr_portal_eg/models/res_config_settings.py
class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    hpe_show_wage = fields.Boolean(related="company_id.hpe_show_wage", readonly=False)
```

One settings `<app>` "Employee Portal" (`name="hr_portal_eg"`) is owned by the core; other
addons add `<setting>` elements to its `<block>`s by `xpath`.

### 4.9 Frontend skeletons

A page template:

```xml
<!-- addons/hr_portal_eg_attendance/views/portal_templates.xml -->
<template id="portal_hpe_attendance" name="ESS: Attendance">
    <t t-call="portal.portal_layout">
        <t t-set="breadcrumbs_searchbar" t-value="True"/>
        <t t-call="hr_portal_eg.portal_hpe_breadcrumbs"/>
        <section class="o_hpe_attendance" t-att-data-hpe-state="hpe_state">
            <h2 class="h4 mb-3">Attendance</h2>
            <p class="text-muted" t-if="hpe_state == 'checked_in'">
                Checked in since <span t-out="hpe_since"/>
            </p>
            <div class="alert d-none o_hpe_result" role="status"/>
            <button type="button" class="btn btn-primary btn-lg w-100 o_hpe_punch"
                    t-att-data-action="'check_out' if hpe_state == 'checked_in' else 'check_in'">
                <i class="fa fa-map-marker me-2"/>
                <t t-if="hpe_state == 'checked_in'">Check out</t>
                <t t-else="">Check in</t>
            </button>
            <p class="small text-muted mt-2 mb-0">
                Your location is read only when you press the button.
            </p>
        </section>
    </t>
</template>
```

The Interaction that reads the position only on click (`hpe_since`, the messages and the exact
POST parameters are fixed in spec 004):

```javascript
// addons/hr_portal_eg_attendance/static/src/interactions/attendance_punch.js
import { Interaction } from "@web/public/interaction";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";

export class HpeAttendancePunch extends Interaction {
    static selector = ".o_hpe_attendance";
    dynamicContent = {
        ".o_hpe_punch": { "t-on-click": this.locked(this.onPunch, true) },
    };

    async onPunch(ev) {
        const action = ev.currentTarget.dataset.action;
        const position = await this.waitFor(this.readPosition());
        if (!position) {
            return this.showResult(_t("Location permission is needed to check in."), "danger");
        }
        const body = new FormData();
        body.append("csrf_token", odoo.csrf_token);
        body.append("action", action);
        body.append("latitude", position.coords.latitude);
        body.append("longitude", position.coords.longitude);
        body.append("accuracy", position.coords.accuracy);
        body.append("position_ts", Math.round(position.timestamp));
        const response = await this.waitFor(
            fetch("/my/ess/attendance/check", { method: "POST", body, credentials: "same-origin" })
        );
        const result = await this.waitFor(response.json());
        this.showResult(result.message, result.ok ? "success" : "danger");
        if (result.ok) {
            window.location.reload();
        }
    }

    readPosition() {
        return new Promise((resolve) => {
            if (!navigator.geolocation) {
                return resolve(null);
            }
            navigator.geolocation.getCurrentPosition(resolve, () => resolve(null), {
                enableHighAccuracy: true,
                timeout: 15000,
                maximumAge: 0,
            });
        });
    }

    showResult(message, tone) {
        const el = this.el.querySelector(".o_hpe_result");
        el.textContent = message;
        el.className = `alert alert-${tone} o_hpe_result`;
    }
}

registry.category("public.interactions").add("hr_portal_eg_attendance.punch", HpeAttendancePunch);
```

The manifest adds `hr_portal_eg_attendance/static/src/interactions/**/*` to
`web.assets_frontend`. No other JS library is used.

## 5. Request flows

### 5.1 Grant portal access (spec 002)

```mermaid
sequenceDiagram
    actor Hala as HR officer (Hala, group_hpe_officer)
    participant Form as hr.employee form (backend)
    participant Emp as hr.employee
    participant Users as res.users
    participant Mail as auth_signup mail
    Hala->>Form: click "Grant portal access" on Mona
    Form->>Emp: action_hpe_grant_portal_access()
    Emp->>Emp: check caller in group_hpe_officer, employee active, work_email set
    alt employee has no user
        Emp->>Users: _create_user_from_template(login=work_email, partner=work_contact_id, company)
        Users-->>Emp: new portal user (base.group_portal)
        Emp->>Emp: write user_id
    else employee already has a user (portal or internal)
        Emp->>Users: keep the user, check it is active
    end
    Emp->>Users: add group_hpe_employee (group_ids: (4, id))
    Emp->>Emp: hpe_portal_enabled = True, message_post (internal note)
    Emp->>Mail: invitation (auth_signup.portal_set_password_email) for a new user
    Mail-->>Hala: notification "Portal access granted"
    Note over Emp,Users: Revoke: hpe_portal_enabled = False, remove group_hpe_employee,<br/>archive the user only if it is a portal user created for this purpose
```

The grant method names (`action_hpe_grant_portal_access`, `action_hpe_revoke_portal_access`)
are defaults; spec 002 is authoritative. The native `portal.wizard` is not used, because it works
on partners and does not set `group_hpe_employee` or `hpe_portal_enabled`.

### 5.2 Geofenced check-in (spec 004)

```mermaid
sequenceDiagram
    actor Mona as Mona (portal employee)
    participant JS as Interaction (browser)
    participant Ctl as HrPortalAttendance
    participant Emp as hr.employee
    participant Loc as hr.work.location
    participant Att as hr.attendance
    Mona->>JS: press "Check in"
    JS->>JS: navigator.geolocation.getCurrentPosition (only now)
    JS->>Ctl: POST /my/ess/attendance/check (csrf_token, action, latitude, longitude, accuracy, position_ts)
    Ctl->>Emp: _hpe_get_portal_employee()
    Ctl->>Ctl: parse_float ranges, action in (check_in, check_out)
    Ctl->>Emp: _hpe_attendance_check(action, position, ip, user agent)
    Emp->>Emp: lock the employee row (FOR UPDATE)
    Emp->>Emp: current state vs requested action (repeat tap = no change)
    Emp->>Emp: position age <= 120 s
    Emp->>Loc: allowed locations (work_location_id + hpe_extra_work_location_ids)
    Loc-->>Emp: Haversine distance to each, nearest first
    alt geofence disabled on the location (e.g. Home)
        Emp->>Att: create (accepted, distance recorded)
    else accuracy <= hpe_max_accuracy_m and distance <= hpe_radius_m
        Emp->>Att: create check_in, in_latitude, in_longitude, in_ip_address, in_browser,<br/>in_mode, hpe_in_work_location_id, hpe_in_distance_m
    else rejected
        Emp-->>Ctl: {ok: false, reason: outside | low_accuracy | stale | no_location}
    end
    Emp-->>Ctl: {ok, state, message, location_name, distance_m}
    Ctl-->>JS: JSON (request.make_json_response)
    JS-->>Mona: result message, page reload on success
```

Design points:

- The server decides everything; the browser only reports raw values. The distance is never
  taken from the client.
- `in_mode` must be one of the native values `kiosk`, `systray`, `manual`, `technical`
  (`hr_attendance/models/hr_attendance.py:65-71`); spec 004 chooses which one and records it.
- Concurrency: the employee row is locked before reading the open attendance. Because
  `lock_for_update()` uses `SKIP LOCKED` and raises `LockError` instead of waiting, spec 004
  either catches `LockError` (fixed message "Your previous check-in is still being processed")
  or takes a waiting `SELECT ... FOR UPDATE`. The explicit `action` makes a repeated tap
  harmless either way.
- Rejections are not stored in levels 1-3 (privacy, constitution VII); spec 004 records the
  decision.

### 5.3 Time off request (spec 005)

```mermaid
sequenceDiagram
    actor Mona as Mona (portal employee)
    participant Ctl as HrPortalLeave
    participant Emp as hr.employee
    participant Leave as hr.leave
    actor Karim as Karim (manager, backend)
    Mona->>Ctl: GET /my/ess/time-off/new
    Ctl->>Emp: _hpe_leave_form_values() (types for the employee's company, balances)
    Ctl-->>Mona: form (type, balance, dates or half day, reason, attachment)
    Mona->>Ctl: POST /my/ess/time-off/new (csrf_token + allow-listed fields)
    Ctl->>Ctl: parse_date / parse_int, validate_upload
    Ctl->>Emp: _hpe_leave_create(values)
    Emp->>Emp: type allowed for this employee and company, dates in order
    Emp->>Leave: sudo create (employee_id = self, holiday_status_id, request_date_from, request_date_to, ...)
    Leave->>Leave: native _compute_date_from_to, _compute_duration, _check_validity
    Leave-->>Emp: state confirm (behaviour for no_validation types verified in spec 005)
    Leave->>Karim: native activity and notification per leave_validation_type
    Emp-->>Ctl: leave id, or a fixed error message
    Ctl-->>Mona: redirect /my/ess/time-off/<id> with a success notice
    Karim->>Leave: approve in Time Off app (native)
    Mona->>Ctl: GET /my/ess/time-off/<id> shows Approved
```

Withdraw and cancel: a `confirm` request is withdrawn by deletion (native rule allows the owner to
delete `confirm`/`validate1` leaves that are not in the past); a `validate1`, `validate` or
`refuse` leave is cancelled with `_action_user_cancel(reason)`. Because
`_check_approval_update()` returns `True` under `sudo()`, the portal method checks ownership,
state and date itself first (security-model §4).

### 5.4 Catalog request with two approval steps and fulfilment (specs 012-015)

```mermaid
sequenceDiagram
    actor Mona as Mona (portal employee)
    participant Ctl as HrPortalRequest
    participant Req as hr.portal.request
    participant Apr as hr.portal.request.approval
    actor Karim as Karim (step 1: direct manager)
    actor Hala as Hala (step 2: HR officers group)
    actor Omar as Omar (fulfilment: IT team)
    Mona->>Ctl: GET /my/ess/catalog (types eligible for Mona)
    Mona->>Ctl: POST /my/ess/catalog/<type_id>/new (fields per the type's field set)
    Ctl->>Req: _hpe_portal_create(employee, values) then action_submit()
    Req->>Req: draft -> submitted -> in_approval
    Req->>Apr: one approval line per step (step 1: Karim, step 2: HR officers)
    Req->>Karim: mail.activity (to-do) + chatter note
    Karim->>Apr: approve (backend)
    Apr->>Req: step 1 done, activate step 2
    Req->>Hala: mail.activity for the HR officers
    Hala->>Apr: approve (backend)
    Req->>Req: in_approval -> approved -> in_fulfilment
    Req->>Omar: mail.activity for the fulfilment team
    Omar->>Req: action_done (backend)
    Req->>Req: in_fulfilment -> done, activities closed, chatter log
    Req-->>Mona: status visible on /my/ess/requests and the request page
    Note over Karim,Req: Refuse -> refused (end). Return -> returned: Mona edits and resubmits,<br/>approvals restart from step 1. Mona may cancel while draft, submitted or returned.
```

Approver kinds (brief §9): direct manager (`employee.parent_id.user_id`), department manager
(`employee.department_id.manager_id.user_id`), HR officers group
(`hr_portal_eg.group_hpe_officer`), a specific user, a specific group; optional "skip if the
approver is the requester". The model of the type's step lines, method names and transition
guards are fixed in specs 012 and 014.

### 5.5 Employee posts a message (spec 008)

```mermaid
sequenceDiagram
    actor Mona as Mona (portal employee)
    participant Ctl as HrPortal (messages route)
    participant Emp as hr.employee
    participant Rec as hr.leave (with hr.portal.chatter.mixin)
    participant Msg as mail.message
    actor Hala as Hala (HR officer, follower)
    Mona->>Ctl: POST /my/ess/messages/time_off/<res_id> (csrf_token, body, files)
    Ctl->>Emp: _hpe_get_portal_employee()
    Ctl->>Emp: _hpe_chatter_sources() contains "time_off"? else 404
    Ctl->>Rec: find res_id with owner condition (employee_id = Mona) else 404
    Ctl->>Ctl: body length and content, validate_upload for each file
    Ctl->>Rec: _hpe_portal_post(body, uploaded_files)
    Rec->>Msg: message_post(message_type=comment, subtype=mail.mt_comment, author=Mona's partner)
    Msg->>Hala: native follower notification
    Ctl-->>Mona: redirect back to the page (or the refreshed message fragment)
    Hala->>Rec: reply with "Send message" (visible) or "Log note" (never visible to Mona)
    Mona->>Ctl: GET /my/ess/messages/time_off/<res_id>
    Ctl->>Rec: _hpe_portal_messages() (comments, mt_comment, not internal)
```

## 6. Status mapping to the employee

Each source maps its native state to one `portal_status` (§4.5) so My Requests can filter
across sources. Default mapping (each spec confirms its own):

| Source | Native state | `portal_status` |
|---|---|---|
| `hr.leave` | `confirm`, `validate1` | `pending` |
| | `validate` | `approved` |
| | `refuse` | `refused` |
| | `cancel` | `cancelled` |
| `hr.expense` | `draft` | `draft` |
| | `submitted` | `pending` |
| | `approved` | `approved` |
| | `posted`, `in_payment`, `paid` | `done` |
| | `refused` | `refused` |
| `maintenance.request` | stage not `done`, not archived | `pending` |
| | stage `done` | `done` |
| | `archive = True` and not done | `cancelled` |
| `hr.portal.request` | `draft` | `draft` |
| | `submitted`, `in_approval`, `in_fulfilment` | `pending` |
| | `returned` | `returned` |
| | `approved` | `approved` |
| | `done` | `done` |
| | `refused` | `refused` |
| | `cancelled` | `cancelled` |

## 7. Dashboard layout

Mobile-first, one column on phones, centred and wider on desktop:

```text
┌──────────────────────────────────────────┐
│ Employee Self-Service                    │  header (h1), page title
│ Welcome, Mona Adel                       │  welcome line: name, job title, department
├────────────────────┬─────────────────────┤
│ Annual leave       │ Pending requests    │  summary cards, two per row
│ 12.5 days          │ 2                   │  (_hpe_dashboard_cards)
├────────────────────┴─────────────────────┤
│ Attendance                               │  a last odd card takes the full row
│ Checked in since 08:57                   │  (no card for assets in level 2: a
├────────────┬─────────────┬───────────────┤   number on the tile, G-GEN-018)
│ My Contract│ My Department│ My Profile    │  3-column grid of service tiles
├────────────┼─────────────┼───────────────┤  (_hpe_service_tiles): icon + label
│ Attendance │ Time Off    │ My Assets     │
├────────────┼─────────────┼───────────────┤
│ Expenses   │ Maintenance │ My Requests   │
├────────────┼─────────────┼───────────────┤
│ HR Requests│ Overtime    │               │
└────────────┴─────────────┴───────────────┘
   (bottom navigation bar: level 5, not built in levels 1-3)
```

- The look (colours, sizes, card tones) is in `docs/design/design-guide.md`.
- Cards: `row g-2` with `col-6` per card; tiles: `row g-2` with `col-4` per tile (three columns
  also on phones, icon above label; from level 2 two columns below 768 px, label beside the icon).
  Logical spacing classes only.
- The mockup's "documents" counter needs the Enterprise Documents app (level 4); levels 1-3 show
  three cards (gap G-GEN-014), and from level 2 the "My Assets" tile has the number of assets as
  its badge (G-GEN-018). Level 3 adds "Requests to correct" on the days it is needed (spec 015).

| Tile | `key` | URL | Addon | Spec | Level | Icon (default) | Sequence |
|---|---|---|---|---|---|---|---|
| My Contract | `contract` | `/my/ess/contract` | `hr_portal_eg` | 003 | 1 | `fa-file-text-o` | 10 |
| My Department | `department` | `/my/ess/department` | `hr_portal_eg` | 003 | 1 | `fa-sitemap` | 20 |
| My Profile | `profile` | `/my/ess/profile` | `hr_portal_eg` | 003 | 1 | `fa-user` | 30 |
| Attendance | `attendance` | `/my/ess/attendance` | `hr_portal_eg_attendance` | 004 | 1 | `fa-clock-o` | 40 |
| Time Off | `time_off` | `/my/ess/time-off` | `hr_portal_eg_leave` | 005 | 1 | `fa-calendar` | 50 |
| My Assets | `equipment` | `/my/ess/equipment` | `hr_portal_eg_equipment` | 010 | 2 | `fa-laptop` | 60 |
| Expenses | `expenses` | `/my/ess/expenses` | `hr_portal_eg_expense` | 009 | 2 | `fa-money` | 70 |
| Maintenance | `maintenance` | `/my/ess/maintenance` | `hr_portal_eg_equipment` | 010 | 2 | `fa-wrench` | 80 |
| My Requests | `requests` | `/my/ess/requests` | `hr_portal_eg` | 007 | 2 | `fa-list-alt` | 90 |
| HR Requests | `catalog` | `/my/ess/catalog` | `hr_portal_eg_request` | 013 | 3 | `fa-th-large` | 100 |
| Overtime | `overtime` | overtime request type page under `/my/ess/catalog` | `hr_portal_eg_request_attendance` | 016 | 3 | `fa-hourglass-half` | 110 |

| Card | `key` | Addon | Spec | Level | Value |
|---|---|---|---|---|---|
| Annual leave balance | `leave_balance` | `hr_portal_eg_leave` | 005/006 | 1 | Remaining days of the company's annual leave type |
| Pending requests | `pending_requests` | `hr_portal_eg_leave` (L1), then `hr_portal_eg` from 007 | 006/007 | 1 | Count of `pending` + `returned` rows |
| Attendance status | `attendance_status` | `hr_portal_eg_attendance` | 004/006 | 1 | One text for every state of the working day (spec 018, contracts/methods.md §12.5): "Checked in since HH:MM" (tone `success`), "Not checked in" with "Tap to check in" only when a check-in is possible now, "Checked out at HH:MM", "Day off" (`neutral`); a forgotten check-out is `warning` |

The My Department page shows only the department name, its manager's name and the colleagues'
names and job titles (no contact data beyond work email/phone if spec 003 allows it; gap
G-GEN-015).

## 8. Multi-company behaviour

- `hr.employee` allows one employee per user per company (`_user_uniq`). The acting employee is
  the one in `env.company`; in portal pages this is the user's main company
  (`res.users.company_id`), because portal requests carry no `allowed_company_ids` context.
- A user with employees in two companies (for example an internal user who also uses the portal)
  sees only the employee of their main company in levels 1-3. A company selector is gap
  G-GEN-005.
- Every new model has `company_id` (required, default `env.company`) and a global multi-company
  record rule `[('company_id', 'in', company_ids)]`; native models keep their native
  multi-company rules.
- Lookups always include the employee condition, which pins the company implicitly (the employee
  belongs to one company). Configuration lists (leave types, request types, expense categories,
  work locations) are filtered on the employee's company (`company_id in (employee company,
  False)` where the native model allows shared records).
- Demo: Ahmed (Nile Heights KSA) must never see Nile Heights Developments (Cairo) work locations, request types or
  colleagues; every spec's security tests include one cross-company case.

## 9. Timezone handling

- The database stores datetimes in UTC (naive). Display and input use the **employee's
  timezone**: `employee._get_tz()` (resource calendar tz, then employee tz, then company
  calendar tz, then `UTC`), not the browser's.
- Form inputs of type `date` are parsed with `parse_date()`; `datetime-local` inputs with
  `parse_datetime_local(value, employee._get_tz())`, which converts to naive UTC.
- Output uses `odoo.tools.misc.format_datetime(env, value, tz=employee_tz)` and `format_date`,
  so numbers, months and AM/PM follow the user's language (Arabic or English).
- "Today" for a business rule (for example "not in the past") is the date in the employee's
  timezone, not the server's.
- Geofence freshness compares the browser position timestamp (milliseconds since epoch, UTC) with
  the server time; clocks of phones can drift, so the 120-second window is checked in both
  directions with a small tolerance fixed in spec 004.
- `hr.leave` dates are entered as dates (`request_date_from`, `request_date_to`) and periods; the
  native computes `date_from`/`date_to` from the employee's calendar.

## 10. Internationalisation and right-to-left

- Every user-facing string is translatable: QWeb text nodes, `_()`/`self.env._()` in Python with
  named placeholders, `_t()` from `@web/core/l10n/translation` in JS, `_lt()` for module-level
  constants. Each addon ships `i18n/<addon>.pot` and `i18n/ar.po`.
- Arabic terms follow [translation-glossary.md](translation-glossary.md) (Modern Standard Arabic on
  screens).
- The portal language comes from the user's `lang`, the URL prefix (`/ar/...`) or the
  `frontend_lang` cookie (`http_routing`); `website=True` routes get this handling.
- Direction comes from `res.lang.direction` (`rtl` for Arabic); Odoo flips the CSS bundle with
  `rtlcss`, which must be installed on the server (`make rtlcss`, dev-environment.md).
- Templates and SCSS use logical properties only: `ms-*`/`me-*`, `ps-*`/`pe-*`, `text-start`,
  `text-end`, `float-start`, `float-end`, `border-start`; icons that imply direction (arrows) use
  a pair of classes chosen by the language direction.
- Names in Arabic: `_hpe_local_name()` of `hr.employee` and `hr.work.location` gives `hpe_name_ar` on an Arabic page, or the normal name
  when it is empty; departments and jobs use Odoo's own translation. Texts that Odoo stores keep the normal name (spec 018).
- Numbers and dates are formatted by Odoo helpers, never concatenated by hand in a sentence.
- Arabic PDFs (if a spec adds one) need `fonts-noto-core` (Noto Naskh Arabic) on the server.

## 11. Errors and messages

- Controllers catch `HpeUserError` (`tools/validation.py`) raised by the narrow model methods and show
  its fixed, translated message. Every other exception, native `UserError` and `ValidationError`
  included, is logged with `_logger.exception` and replaced by "Something went wrong. Please try again or contact HR." (exact text per spec).
- Not found and not owned are the same `request.not_found()` (HTTP 404).
- Redirect notices use fixed codes in the URL (`?hpe_notice=<code>`), mapped to translated text in
  the template; free text never travels in a URL. `_hpe_notice_tones()` gives the alert tone of a
  code (`warning` by default, `success` for a finished action).
