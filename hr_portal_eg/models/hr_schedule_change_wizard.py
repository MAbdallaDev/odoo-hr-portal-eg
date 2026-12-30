# Beside the other wizard of this addon.
# pylint: disable=no-wizard-in-models
from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


class HrScheduleChangeWizard(models.TransientModel):
    """Give many employees another working schedule for some days.

    Odoo keeps the schedule on the employee's version, one for each start date. HR would
    have to add them by hand for every employee, for example twice for Ramadan.
    """

    _name = "hr.schedule.change.wizard"
    _description = "Change Working Hours"

    company_id = fields.Many2one(
        "res.company",
        required=True,
        readonly=True,
        default=lambda self: self.env.company,
        ondelete="cascade",
    )
    calendar_id = fields.Many2one(
        "resource.calendar", string="New Schedule", ondelete="cascade"
    )
    date_from = fields.Date(string="First Day")
    date_to = fields.Date(
        string="Last Day",
        help="From the next day on, the employees have their old schedule again. "
        "Empty: the new schedule stays.",
    )
    apply_to = fields.Selection(
        [
            ("company", "All employees"),
            ("department", "Departments"),
            ("employee", "Chosen employees"),
        ],
        required=True,
        default="company",
    )
    department_ids = fields.Many2many("hr.department", string="Departments")
    employee_ids = fields.Many2many("hr.employee", string="Employees")
    employee_count = fields.Integer(
        string="Number of Employees", compute="_compute_employee_count"
    )
    result = fields.Text(readonly=True)

    @api.depends("company_id", "apply_to", "department_ids", "employee_ids")
    def _compute_employee_count(self):
        for wizard in self:
            wizard.employee_count = len(wizard._hpe_employees())

    def _hpe_employees(self):
        self.ensure_one()
        domain = [("company_id", "=", self.company_id.id)]
        if self.apply_to == "department":
            domain.append(("department_id", "child_of", self.department_ids.ids))
        elif self.apply_to == "employee":
            domain.append(("id", "in", self.employee_ids.ids))
        return self.env["hr.employee"].search(domain)

    def _hpe_check(self):
        if not self.env.user.has_group("hr.group_hr_manager"):
            raise AccessError(
                self.env._("Only HR managers can change the working hours.")
            )
        if self.company_id not in self.env.companies:
            raise AccessError(self.env._("Please choose this company first."))
        if not self.calendar_id or not self.date_from:
            raise UserError(
                self.env._("Please choose the new schedule and the first day.")
            )
        if self.calendar_id.company_id - self.company_id:
            raise ValidationError(
                self.env._("The schedule must be shared or belong to this company.")
            )
        if self.date_to and self.date_to < self.date_from:
            raise ValidationError(
                self.env._("The last day must be on or after the first day.")
            )

    def action_apply(self):
        """Change every employee by itself: one that fails does not stop the others."""
        self.ensure_one()
        self._hpe_check()
        employees = self._hpe_employees()
        if not employees:
            raise UserError(self.env._("There are no employees to change."))
        changed, failed = 0, []
        # sudo: moving time off to the new hours needs rights that an HR manager may
        # not have; the group, the company and the employees are checked above
        for employee in employees.sudo():
            try:
                with self.env.cr.savepoint():
                    changed += self._hpe_change(employee)
            except UserError as error:
                failed.append(f"{employee.name}: {error}")
        lines = [
            self.env._("Changed employees: %(count)s", count=changed),
            self.env._(
                "Already had these hours or have no contract on these days: %(count)s",
                count=len(employees) - changed - len(failed),
            ),
        ]
        if failed:
            lines.append(
                self.env._("Not changed, please check: %(count)s", count=len(failed))
            )
        self.result = "\n".join(lines + failed)
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Change Working Hours"),
            "res_model": self._name,
            "res_id": self.id,
            "view_mode": "form",
            "target": "new",
        }

    def _hpe_change(self, employee):
        """Give one employee the schedule from the first to the last day.

        Return whether something changed. The caller passes a sudo record.
        """

        def version_on(day):
            versions = employee.version_ids.filtered(
                lambda version: version.date_version <= day
                and (not version.contract_date_end or version.contract_date_end >= day)
            )
            return versions.sorted("date_version")[-1:]

        def in_the_days():
            return employee.version_ids.filtered(
                lambda version: version.date_version >= self.date_from
                and (not self.date_to or version.date_version <= self.date_to)
            )

        first = version_on(self.date_from)
        if not self.date_to:
            # Later versions that somebody planned keep their own schedule
            touched = first
        else:
            touched = first | in_the_days()
        if not touched or touched.resource_calendar_id == self.calendar_id:
            return False
        if self.date_to:
            # Before the change: this version keeps the old schedule
            after = self.date_to + timedelta(days=1)
            if version_on(after):
                employee.create_version({"date_version": after})
        if first:
            first = employee.create_version({"date_version": self.date_from})
        versions = in_the_days() if self.date_to else first
        # One by one: each change looks at the time off of its own days
        for version in versions.sorted("date_version"):
            version.resource_calendar_id = self.calendar_id
        return True
