from odoo import api, models

# Native state -> the status every portal page shows
HPE_LEAVE_STATUS_MAP = {
    "confirm": "pending",
    "validate1": "pending",
    "validate": "approved",
    "refuse": "refused",
    "cancel": "cancelled",
}
HPE_LEAVE_PAGE_SIZE = 20
# Longest request in days, first and last included (three years, G-L1-124)
HPE_LEAVE_MAX_DAYS = 1096
# A request starts at most this many days from today, before or after: Odoo works out an
# accrual plan day by day up to the start, again on every page (G-L1-124)
HPE_LEAVE_MAX_DISTANCE = 366
HPE_LEAVE_DESCRIPTION_MAX = 1000
HPE_LEAVE_REASON_MAX = 500
# 0.0, 0.5 ... 23.5
HPE_LEAVE_HOUR_STEPS = [step / 2 for step in range(48)]
# States that block another request on the same days
HPE_LEAVE_ACTIVE_STATES = ("confirm", "validate1", "validate")


class HrLeave(models.Model):
    _inherit = "hr.leave"

    @api.model
    def _hpe_time_off_state_labels(self):
        """Return {state: native label} in the user's language."""
        return dict(self._fields["state"]._description_selection(self.env))

    def _hpe_portal_status(self):
        """Return the portal status of this leave."""
        self.ensure_one()
        return HPE_LEAVE_STATUS_MAP[self.state]
