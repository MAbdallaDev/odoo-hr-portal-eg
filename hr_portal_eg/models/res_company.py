from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ResCompany(models.Model):
    _inherit = "res.company"

    hpe_show_wage = fields.Boolean(
        string="Show Wage on the Portal",
        default=False,
    )
    hpe_max_upload_mb = fields.Integer(
        string="Maximum Upload Size (MB)",
        default=10,
        required=True,
    )

    _hpe_max_upload_mb_range = models.Constraint(
        "CHECK (hpe_max_upload_mb BETWEEN 1 AND 25)",
        "The maximum upload size must be between 1 and 25 MB.",
    )

    @api.constrains("hpe_max_upload_mb")
    def _check_hpe_max_upload_mb(self):
        for company in self:
            if (
                not company.hpe_max_upload_mb
                or not 1 <= company.hpe_max_upload_mb <= 25
            ):
                raise ValidationError(
                    self.env._("The maximum upload size must be between 1 and 25 MB.")
                )
