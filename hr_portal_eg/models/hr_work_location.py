from odoo import fields, models

from ..tools.profile import local_name


class HrWorkLocation(models.Model):
    _inherit = "hr.work.location"

    hpe_name_ar = fields.Char(
        string="Arabic Name",
        help="Shown on Arabic portal pages. Empty: the normal name is shown.",
    )

    def _hpe_local_name(self):
        """Return the name in the language of the page; an empty record gives ""."""
        if not self:
            return ""
        self.ensure_one()
        return local_name(self.env.lang, self.name, self.hpe_name_ar)
