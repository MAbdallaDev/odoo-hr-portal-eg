from odoo import api, fields, models
from odoo.exceptions import ValidationError


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    hpe_extra_work_location_ids = fields.Many2many(
        "hr.work.location",
        relation="hr_employee_hpe_extra_work_location_rel",
        column1="employee_id",
        column2="work_location_id",
        string="Extra allowed work locations",
        domain="[('company_id', '=', company_id)]",
        check_company=True,
        copy=False,
        groups="hr.group_hr_user",
    )

    @api.constrains("hpe_extra_work_location_ids", "company_id")
    def _check_hpe_extra_work_location_company(self):
        # hr.employee has no _check_company_auto, so check_company alone checks nothing.
        for employee in self:
            companies = employee.hpe_extra_work_location_ids.company_id
            if companies - employee.company_id:
                raise ValidationError(
                    self.env._(
                        "The extra work locations must belong to the "
                        "employee's company."
                    )
                )

    def _hpe_allowed_work_locations(self):
        """Active work locations of the employee's company where they may punch."""
        self.ensure_one()
        # sudo: no ACL on hr.employee/hr.work.location for portal employees; self only.
        employee = self.sudo()
        locations = employee.work_location_id | employee.hpe_extra_work_location_ids
        return locations.filtered(
            lambda location: location.active
            and location.company_id == employee.company_id
        ).sorted("id")
