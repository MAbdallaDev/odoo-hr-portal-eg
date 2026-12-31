from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    # Every portal user may read the own company (base/security/ir.model.access.csv)
    hpe_location_retention_days = fields.Integer(
        string="Location retention (days)",
        default=180,
        help="0 keeps the stored positions as long as the attendance.",
        groups="base.group_user",
    )
    hpe_check_in_early_minutes = fields.Integer(
        string="Check-in before work (minutes)",
        default=60,
        help="Employees can check in from this number of minutes before their work "
        "starts until it ends.",
        groups="base.group_user",
    )
    hpe_several_check_ins = fields.Boolean(
        string="Several check-ins a day",
        help="Employees can check in again after a check-out on the same day.",
        groups="base.group_user",
    )

    _hpe_location_retention_range = models.Constraint(
        "CHECK(hpe_location_retention_days BETWEEN 0 AND 3650)",
        "The location retention must be between 0 and 3650 days.",
    )
    _hpe_check_in_early_range = models.Constraint(
        "CHECK(hpe_check_in_early_minutes BETWEEN 0 AND 720)",
        "The minutes before work must be between 0 and 720.",
    )
