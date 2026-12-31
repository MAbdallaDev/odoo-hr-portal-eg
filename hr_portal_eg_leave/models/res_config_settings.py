from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    hpe_annual_leave_type_id = fields.Many2one(
        related="company_id.hpe_annual_leave_type_id", readonly=False
    )
    hpe_authorization_type_id = fields.Many2one(
        related="company_id.hpe_authorization_type_id", readonly=False
    )
    hpe_authorization_min_hours = fields.Float(
        related="company_id.hpe_authorization_min_hours", readonly=False
    )
    hpe_authorization_max_hours = fields.Float(
        related="company_id.hpe_authorization_max_hours", readonly=False
    )
    hpe_authorization_notice_hours = fields.Float(
        related="company_id.hpe_authorization_notice_hours", readonly=False
    )
    hpe_authorization_days_ahead = fields.Integer(
        related="company_id.hpe_authorization_days_ahead", readonly=False
    )
    hpe_time_off_today_hours = fields.Float(
        related="company_id.hpe_time_off_today_hours", readonly=False
    )
