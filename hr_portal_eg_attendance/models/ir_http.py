from odoo import api, models


class IrHttp(models.AbstractModel):
    _inherit = "ir.http"

    @api.model
    def lazy_session_info(self):
        """No native attendance data for portal users, also not through RPC."""
        info = super().lazy_session_info()
        if not self.env.user._is_internal():
            info.pop("attendance_user_data", None)
        return info
