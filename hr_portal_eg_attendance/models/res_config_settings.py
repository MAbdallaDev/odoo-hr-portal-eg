from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    hpe_location_retention_days = fields.Integer(
        related="company_id.hpe_location_retention_days",
        readonly=False,
    )
