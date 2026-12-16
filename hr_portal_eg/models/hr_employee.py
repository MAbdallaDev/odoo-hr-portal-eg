from odoo import fields, models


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
