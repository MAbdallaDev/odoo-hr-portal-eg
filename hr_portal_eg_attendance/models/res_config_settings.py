from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    hpe_location_retention_days = fields.Integer(
        related="company_id.hpe_location_retention_days",
        readonly=False,
    )
    hpe_check_in_early_minutes = fields.Integer(
        related="company_id.hpe_check_in_early_minutes",
        readonly=False,
    )
    hpe_several_check_ins = fields.Boolean(
        related="company_id.hpe_several_check_ins",
        readonly=False,
    )
