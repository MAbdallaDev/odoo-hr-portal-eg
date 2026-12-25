from odoo import fields, models


class HrWorkLocation(models.Model):
    _inherit = "hr.work.location"

    hpe_name_ar = fields.Char(
        string="Arabic Name",
        help="Shown on Arabic portal pages. Empty: the normal name is shown.",
    )
