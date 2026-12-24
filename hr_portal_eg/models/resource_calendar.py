from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ResourceCalendar(models.Model):
    _inherit = "resource.calendar"

    hpe_second_calendar_id = fields.Many2one(
        "resource.calendar",
        string="Second Schedule",
        ondelete="set null",
        copy=False,
        help="Optional schedule that holds only the days with a second allowed time. "
        "Shown on the Employee Portal; attendance and time off keep using the main "
        "schedule.",
    )

    @api.constrains("hpe_second_calendar_id", "company_id")
    def _check_hpe_second_calendar(self):
        for calendar in self:
            second = calendar.hpe_second_calendar_id
            if not second:
                continue
            if second == calendar:
                raise ValidationError(
                    self.env._("A schedule cannot be its own second schedule.")
                )
            if second.company_id and second.company_id != calendar.company_id:
                raise ValidationError(
                    self.env._(
                        "The second schedule must be shared or belong to the same "
                        "company."
                    )
                )
