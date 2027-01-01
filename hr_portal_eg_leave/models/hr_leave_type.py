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
    hpe_past_days = fields.Integer(
        string="Past Days on Employee Portal",
        help="How many days ago time off of this type can start on the Employee "
        "Portal, for example 7 for sick leave. 0: today or later.",
    )

    _hpe_past_days_check = models.Constraint(
        "CHECK(hpe_past_days >= 0 AND hpe_past_days <= 366)",
        "The past days on the Employee Portal must be from 0 to 366.",
    )
