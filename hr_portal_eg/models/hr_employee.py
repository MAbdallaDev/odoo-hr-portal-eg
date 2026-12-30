from odoo import api, fields, models

from ..tools.profile import company_initials, job_title_text, local_name


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    hpe_portal_enabled = fields.Boolean(
        string="Employee Portal Access",
        default=False,
        copy=False,
        readonly=True,
        groups="hr.group_hr_user",
        tracking=False,
    )
    hpe_name_ar = fields.Char(
        string="Arabic Name",
        copy=False,
        groups="hr.group_hr_user",
        tracking=True,
        help="Shown on Arabic portal pages. Empty: the normal name is shown.",
    )

    @api.model
    def _hpe_get_portal_employee(self):
        """Return the employee of the logged-in portal user, or an empty recordset.

        It takes no argument on purpose: the employee always comes from the session.
        The result is in the caller's environment, never in superuser mode.
        """
        user = self.env.user
        if user._is_public() or not user.has_group("hr_portal_eg.group_hpe_employee"):
            return self.browse()
        employees = (
            # sudo: portal users have no read access on hr.employee
            self.sudo()
            .with_context(active_test=True)
            .search(
                [
                    ("user_id", "=", user.id),
                    ("company_id", "=", self.env.company.id),
                    ("hpe_portal_enabled", "=", True),
                ],
                limit=2,
            )
        )
        if len(employees) != 1:
            return self.browse()
        return employees.with_env(self.env)

    @api.model
    def _hpe_user_is_employee(self):
        """Tell whether an active employee of any company is linked to the user.

        A bool only, for the user of the session: it gives no access to anything.
        """
        user = self.env.user
        if user._is_public():
            return False
        # sudo: portal users have no read access on hr.employee; a bool only
        employees = self.sudo().with_context(active_test=True)
        return bool(employees.search_count([("user_id", "=", user.id)], limit=1))

    def _hpe_today(self):
        """Return today's date in the employee's timezone."""
        self.ensure_one()
        # sudo: portal users cannot read the working calendar; only its timezone is used
        tz = self.sudo()._get_tz()
        return fields.Date.context_today(self.with_context(tz=tz))

    def _hpe_local_name(self):
        """Return the name in the language of the page; an empty record gives ""."""
        if not self:
            return ""
        self.ensure_one()
        return local_name(self.env.lang, self.name, self.hpe_name_ar)

    def _hpe_job_title_text(self):
        """Return the job title of the current version; an empty record gives ""."""
        if not self:
            return ""
        self.ensure_one()
        version = self.current_version_id
        return job_title_text(
            version.job_id.name, version.job_title, version.is_custom_job_title
        )

    def _hpe_portal_header_values(self):
        """Return the plain strings shown in the portal page header."""
        self.ensure_one()
        # sudo: portal users have no read access on hr.employee; four values only
        employee = self.sudo()
        return {
            "name": employee._hpe_local_name(),
            "job_title": employee._hpe_job_title_text(),
            "department": employee.department_id.name or "",
            "company": employee.company_id.name or "",
        }

    @api.model
    def _hpe_account_header_values(self):
        """Return the plain values of the header, for every page of the portal.

        It takes no argument on purpose: a page cannot ask for another person.
        """
        values = {
            "has_brand": False,
            "has_menu": False,
            "name": "",
            "initials": "",
            "job_title": "",
        }
        user = self.env.user
        if user._is_public():
            return values
        # The company of the session: always one that the login may use.
        company = self.env.company
        values["has_brand"] = True
        values["initials"] = company_initials(company.name)
        # sudo: portal users have no read access on hr.employee; own name only
        employee = self._hpe_get_portal_employee().sudo()
        # Internal users keep the menu of Odoo: it holds the way to the backend.
        values["has_menu"] = bool(employee) and not user._is_internal()
        if not employee:
            employee = employee.with_context(active_test=True).search(
                [("user_id", "=", user.id), ("company_id", "=", company.id)], limit=1
            )
        values["name"] = employee._hpe_local_name()
        if values["has_menu"]:
            values["job_title"] = employee._hpe_job_title_text()
        return values

    @api.model
    def _hpe_service_tiles(self):
        """Hook: later addons add service tiles with super()."""
        return []

    def _hpe_has_authorizations(self):
        """Hook: the time off addon says whether this employee can request them."""
        return False

    @api.model
    def _hpe_dashboard_cards(self):
        """Hook: later addons add dashboard cards with super()."""
        return []
