from datetime import timedelta

from odoo import api, fields, models
from odoo.fields import Domain
from odoo.tools.misc import format_date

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
# Work inside a half day that is shorter than this does not count as work in it
HPE_WORKED_TOLERANCE = timedelta(minutes=15)
# An older open attendance is a forgotten check-out: only its check-in is known
HPE_WORKED_OPEN = timedelta(hours=16)


class HrLeave(models.Model):
    _inherit = "hr.leave"

    hpe_attendance_warning = fields.Char(
        string="Attendance Warning", compute="_compute_hpe_attendance_warning"
    )

    @api.depends(
        "state",
        "employee_id",
        "holiday_status_id",
        "date_from",
        "date_to",
        "request_date_from_period",
        "request_date_to_period",
    )
    def _compute_hpe_attendance_warning(self):
        for leave in self:
            days = leave._hpe_worked_days() if leave.state != "validate" else []
            if leave.state not in ("confirm", "validate1") or not days:
                leave.hpe_attendance_warning = False
                continue
            leave.hpe_attendance_warning = self.env._(
                "The employee has attendance on %(dates)s. If you approve this "
                "request, the same time counts as work and as time off.",
                dates=", ".join(format_date(self.env, day) for day in days),
            )

    def _hpe_worked_days(self):
        """Return the days on which the employee worked in the time of this request.

        A full day counts as soon as it has an attendance, half a day only with work in
        that half. Nobody checks out for an authorization, so it is not compared.
        """
        self.ensure_one()
        first, last = self.request_date_from, self.request_date_to
        unit = self.holiday_status_id.request_unit
        # The portal does not need Odoo's attendance app
        if "hr.attendance" not in self.env or unit == "hour" or not (first and last):
            return []
        # sudo: who approves time off may not read attendances; only dates are used
        attendances = (
            self.env["hr.attendance"]
            .sudo()
            .search(
                Domain("employee_id", "=", self.employee_id._origin.id)
                & Domain("date", ">=", first)
                & Domain("date", "<=", last)
                # Odoo's own records of an absence
                & Domain("in_mode", "!=", "technical")
            )
        )
        half_days = set()
        if unit == "half_day":
            if self.request_date_from_period == "pm":
                half_days.add(first)
            if self.request_date_to_period == "am":
                half_days.add(last)
        now = fields.Datetime.now()
        days = set()
        for attendance in attendances:
            start, stop = attendance.check_in, attendance.check_out
            if not stop:
                stop = now if now - start <= HPE_WORKED_OPEN else start
            worked = min(stop, self.date_to) - max(start, self.date_from)
            if attendance.date not in half_days or worked >= HPE_WORKED_TOLERANCE:
                days.add(attendance.date)
        return sorted(days)

    @api.model
    def _hpe_time_off_state_labels(self):
        """Return {state: native label} in the user's language."""
        return dict(self._fields["state"]._description_selection(self.env))

    def _hpe_portal_status(self):
        """Return the portal status of this leave."""
        self.ensure_one()
        return HPE_LEAVE_STATUS_MAP[self.state]
