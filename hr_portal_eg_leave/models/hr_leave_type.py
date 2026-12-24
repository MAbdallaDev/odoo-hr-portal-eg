from odoo import fields, models


class HrLeaveType(models.Model):
    _inherit = "hr.leave.type"

    hpe_portal_available = fields.Boolean(
        string="Available on Employee Portal",
        default=True,
        copy=True,
        help="Untick to hide this time off type from the Employee Portal request form. "
        "HR can still use it in the Time Off app.",
    )
