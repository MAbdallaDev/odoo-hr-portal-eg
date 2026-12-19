from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    hpe_show_wage = fields.Boolean(
        related="company_id.hpe_show_wage",
        readonly=False,
    )
    hpe_max_upload_mb = fields.Integer(
        related="company_id.hpe_max_upload_mb",
        readonly=False,
    )
