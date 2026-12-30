from datetime import timedelta

import pytz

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
# An authorization that nobody approved is closed this long after its start
HPE_AUTHORIZATION_ANSWER = timedelta(hours=1)


class HrLeave(models.Model):
    _inherit = "hr.leave"

    hpe_closed_unanswered = fields.Boolean(
        string="Closed Without an Answer", readonly=True, copy=False
    )

    hpe_attendance_warning = fields.Char(
        string="Attendance Warning", compute="_compute_hpe_attendance_warning"
    )
    hpe_attendance_label = fields.Char(
        string="Attendance on These Days", compute="_compute_hpe_attendance_warning"
    )

    hpe_past_label = fields.Char(
        string="Past Days", compute="_compute_hpe_past_label", compute_sudo=True
    )
    hpe_past_warning = fields.Char(
        string="Past Days Warning", compute="_compute_hpe_past_label", compute_sudo=True
    )

    @api.depends("request_date_from", "request_date_to", "create_date", "tz")
    @api.depends_context("lang")
    def _compute_hpe_past_label(self):
        """Mark a request for days that had passed when it was made."""
        for leave in self:
            leave.hpe_past_label = leave.hpe_past_warning = False
            requested = leave.create_date or fields.Datetime.now()
            tz = pytz.timezone(leave.tz or "UTC")
            requested = pytz.utc.localize(requested).astimezone(tz).date()
            start, end = leave.request_date_from, leave.request_date_to
            if not start or start >= requested:
                continue
            leave.hpe_past_label = self.env._("Past days")
            dates = {
                "requested": format_date(self.env, requested),
                "start": format_date(self.env, start),
                "end": format_date(self.env, end or start),
            }
            if dates["start"] == dates["end"]:
                leave.hpe_past_warning = self.env._(
                    "This request is for a past day: it was made on %(requested)s for "
                    "%(start)s. Please check the date before you approve it.",
                    **dates,
                )
                continue
            leave.hpe_past_warning = self.env._(
                "This request is for past days: it was made on %(requested)s for "
                "%(start)s to %(end)s. Please check the dates before you approve it.",
                **dates,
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
        self.hpe_attendance_warning = self.hpe_attendance_label = False
        waiting = self.filtered(lambda leave: leave.state in ("confirm", "validate1"))
        attendances = waiting._hpe_attendances()
        for leave in waiting:
            days = leave._hpe_worked_days(attendances)
            if not days:
                continue
            leave.hpe_attendance_label = self.env._("Has attendance")
            leave.hpe_attendance_warning = self.env._(
                "The employee has attendance on %(dates)s. If you approve this "
                "request, the same time counts as work and as time off.",
                dates=", ".join(format_date(self.env, day) for day in days),
            )

    def _hpe_attendances(self):
        """Return the attendances of these employees in the days of these requests.

        One search for all of them: the list and the cards show many requests.
        """
        leaves = self.filtered(lambda leave: leave._hpe_compares_attendance())
        if not leaves:
            return None
        # sudo: who approves time off may not read attendances; only dates are used
        return (
            self.env["hr.attendance"]
            .sudo()
            .search(
                Domain("employee_id", "in", leaves.employee_id._origin.ids)
                & Domain("date", ">=", min(leaves.mapped("request_date_from")))
                & Domain("date", "<=", max(leaves.mapped("request_date_to")))
                # Odoo's own records of an absence
                & Domain("in_mode", "!=", "technical")
            )
        )

    def _hpe_compares_attendance(self):
        """Nobody checks out for an authorization, so it is not compared."""
        self.ensure_one()
        # The portal does not need Odoo's attendance app
        return (
            "hr.attendance" in self.env
            and self.holiday_status_id.request_unit != "hour"
            and self.request_date_from
            and self.request_date_to
        )

    def _hpe_worked_days(self, attendances=None):
        """Return the days on which the employee worked in the time of this request.

        A full day counts as soon as it has an attendance, half a day only with work in
        that half.
        """
        self.ensure_one()
        if not self._hpe_compares_attendance():
            return []
        first, last = self.request_date_from, self.request_date_to
        employee = self.employee_id._origin
        if attendances is None:
            attendances = self._hpe_attendances()
        attendances = attendances.filtered(
            lambda attendance: attendance.employee_id == employee
            and first <= attendance.date <= last
        )
        half_days = set()
        if self.holiday_status_id.request_unit == "half_day":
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
    def _cron_hpe_close_unanswered(self):
        """Close the authorizations that nobody approved in time.

        One hour after its start an authorization is of no use any more, and its hours
        would stay taken off the month (spec 019, decision 29).
        """
        # sudo: a scheduled job for every company; only the types of the settings
        env = self.sudo().env
        companies = env["res.company"].search(
            [("hpe_authorization_type_id", "!=", False)]
        )
        leaves = env["hr.leave"].search(
            Domain("state", "in", ("confirm", "validate1"))
            & Domain("holiday_status_id", "in", companies.hpe_authorization_type_id.ids)
            & Domain("request_unit_hours", "=", True)
            & Domain(
                "date_from", "<=", fields.Datetime.now() - HPE_AUTHORIZATION_ANSWER
            )
        )
        for leave in leaves:
            employee = leave.employee_id
            leave = leave.with_context(lang=employee.lang or self.env.lang)
            leave.hpe_closed_unanswered = True
            leave._force_cancel(
                leave.env._("Nobody approved it within one hour after its start.")
            )

    @api.model
    def _hpe_time_off_state_labels(self):
        """Return {state: native label} in the user's language."""
        return dict(self._fields["state"]._description_selection(self.env))

    def _hpe_portal_status(self):
        """Return the portal status of this leave."""
        self.ensure_one()
        return HPE_LEAVE_STATUS_MAP[self.state]
