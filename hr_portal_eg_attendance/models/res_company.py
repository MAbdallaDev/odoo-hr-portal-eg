from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    hpe_location_retention_days = fields.Integer(
        string="Location retention (days)",
        default=0,
        help="0 keeps the stored positions as long as the attendance.",
    )

    _hpe_location_retention_range = models.Constraint(
        "CHECK(hpe_location_retention_days BETWEEN 0 AND 3650)",
        "The location retention must be between 0 and 3650 days.",
    )
