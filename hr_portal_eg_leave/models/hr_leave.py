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

# Requests that ended earlier are left alone: also those from before the addon
HPE_CLOSE_WITHIN = timedelta(days=7)


def float_to_time_text(hour):
    """Return 8.5 as "08:30"."""
    hours, minutes = divmod(round(hour * 60), 60)
    return f"{hours:02d}:{minutes:02d}"


class HrLeave(models.Model):
    _inherit = "hr.leave"

    hpe_closed_unanswered = fields.Boolean(
        string="Closed Without an Answer", readonly=True, copy=False
    )
    hpe_withdrawn = fields.Boolean(
        string="Withdrawn by the Employee", readonly=True, copy=False
    )
    hpe_closed_label = fields.Char(
        string="How It Ended", compute="_compute_hpe_closed_label"
    )

    # What a new working schedule did to this request, and its hours before that
    hpe_schedule_change = fields.Selection(
        [("moved", "Moved"), ("refused", "Refused"), ("split", "Split")],
        string="Changed by a New Schedule",
        readonly=True,
        copy=False,
    )
    hpe_schedule_hour_from = fields.Float(
        string="Start Before the New Schedule", readonly=True, copy=False
    )
    hpe_schedule_hour_to = fields.Float(
        string="End Before the New Schedule", readonly=True, copy=False
    )
    hpe_schedule_label = fields.Char(
        string="Working Hours", compute="_compute_hpe_schedule_note"
    )
    hpe_schedule_note = fields.Char(
        string="Change of the Working Hours", compute="_compute_hpe_schedule_note"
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

    @api.depends("state", "hpe_closed_unanswered", "hpe_withdrawn")
    @api.depends_context("lang")
    def _compute_hpe_closed_label(self):
        """Say more than "Cancelled": withdrawn, or closed without an answer."""
        for leave in self:
            label = False
            if leave.state == "cancel" and leave.hpe_withdrawn:
                label = self.env._("Withdrawn")
            elif leave.state == "cancel" and leave.hpe_closed_unanswered:
                label = self.env._("Closed without an answer")
            leave.hpe_closed_label = label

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

    @api.depends(
        "state",
        "hpe_schedule_change",
        "hpe_schedule_hour_from",
        "hpe_schedule_hour_to",
        "date_from",
        "date_to",
    )
    @api.depends_context("lang")
    def _compute_hpe_schedule_note(self):
        """Say what a new working schedule did to this request."""
        for leave in self:
            note = False
            hours = [leave.hpe_schedule_hour_from, leave.hpe_schedule_hour_to]
            before = [float_to_time_text(hour) for hour in hours]
            if leave.hpe_schedule_change == "refused" and leave.state == "refuse":
                if leave.request_unit_hours:
                    note = self.env._(
                        "Refused because the working hours changed: %(start)s to "
                        "%(end)s is not in the new working hours.",
                        start=before[0],
                        end=before[1],
                    )
                else:
                    note = self.env._(
                        "Refused because the working hours changed: there is no work "
                        "in this time any more."
                    )
            elif leave.hpe_schedule_change == "split" and leave.state == "refuse":
                note = self.env._(
                    "The working hours change during this time off, so it was replaced "
                    "by one request for each working schedule."
                )
            elif (
                leave.hpe_schedule_change == "moved"
                and leave.state in HPE_LEAVE_ACTIVE_STATES
            ):
                now = [float_to_time_text(hour) for hour in leave._hpe_local_hours()]
                if now != before:
                    note = self.env._(
                        "The working hours changed: this time off was from %(start)s "
                        "to %(end)s and is now from %(new_start)s to %(new_end)s.",
                        start=before[0],
                        end=before[1],
                        new_start=now[0],
                        new_end=now[1],
                    )
            leave.hpe_schedule_note = note
            leave.hpe_schedule_label = note and self.env._("Working hours changed")

    def _hpe_local_times(self):
        """Return the start and end of this request in the timezone of the employee."""
        self.ensure_one()
        tz = pytz.timezone(self.employee_id.tz or self.tz or "UTC")
        return [
            pytz.utc.localize(moment).astimezone(tz)
            for moment in (self.date_from, self.date_to)
        ]

    def _hpe_local_hours(self):
        """Return the start and end hour of this request, such as 8.5."""
        return [time.hour + time.minute / 60 for time in self._hpe_local_times()]

    def _hpe_is_half_day(self):
        self.ensure_one()
        return bool(
            self.request_unit_half
            and self.request_date_from == self.request_date_to
            and self.request_date_from_period == self.request_date_to_period
        )

    def _hpe_work_inside(self):
        """Return the hours of the schedule of the employee inside this request.

        None without fixed hours. Public holidays count: they are not a new schedule.
        """
        self.ensure_one()
        start, stop = self._hpe_local_times()
        calendar = self.employee_id._hpe_calendar_on(self.request_date_from)
        if not calendar or calendar.flexible_hours:
            return None
        intervals = calendar._attendance_intervals_batch(start, stop, tz=start.tzinfo)
        return sum(
            (end - begin).total_seconds() / 3600
            for begin, end, _line in intervals[False]
        )

    @api.model
    def _hpe_before_new_schedule(self, employee_ids):
        """Return the hours and the work of the coming requests of these employees."""
        # sudo: who changes a schedule may not read time off; nothing is shown
        leaves = self.sudo().search(
            Domain("employee_id", "in", employee_ids)
            & Domain("state", "in", HPE_LEAVE_ACTIVE_STATES)
            & Domain("date_from", ">", fields.Datetime.now())
        )
        return {
            leave: (leave._hpe_local_hours(), leave._hpe_work_inside())
            for leave in leaves
        }

    @api.model
    def _hpe_after_new_schedule(self, before):
        """Refuse what has no work any more, and tell who has other hours now.

        Odoo itself moves full and half days to the hours of the new schedule. It
        leaves an authorization where it was (spec 019, decisions 31 and 32).
        """
        for leave, (hours, work) in before.items():
            leave = leave.exists()
            # Odoo splits a request over two schedules: the parts are full days
            if not leave or leave.state not in HPE_LEAVE_ACTIVE_STATES or not work:
                continue
            new_work = leave._hpe_work_inside()
            if new_work is None:
                continue
            lost = new_work < work if leave.request_unit_hours else not new_work
            moved = leave._hpe_is_half_day() and leave._hpe_local_hours() != hours
            if not lost and not moved:
                continue
            leave.write(
                {
                    "hpe_schedule_change": "refused" if lost else "moved",
                    "hpe_schedule_hour_from": hours[0],
                    "hpe_schedule_hour_to": hours[1],
                }
            )
            if lost:
                leave.action_refuse()
            leave._hpe_tell_new_schedule()

    def _hpe_tell_split(self):
        """Mark a request that was replaced by its parts, and tell the employee."""
        self.ensure_one()
        self.hpe_schedule_change = "split"
        self._hpe_tell_new_schedule()

    def _hpe_tell_new_schedule(self):
        """Tell the employee what the new schedule did to this request."""
        self.ensure_one()
        employee = self.employee_id
        leave = self.with_context(lang=employee.lang or self.env.lang)
        leave.message_post(
            body=" ".join(
                [
                    leave.hpe_schedule_note or "",
                    leave.env._("If this is a problem, please contact HR."),
                ]
            ),
            partner_ids=employee.user_id.partner_id.ids,
        )

    @api.model
    def _cron_hpe_close_unanswered(self):
        """Close the requests that nobody approved by the end of their last day.

        They are of no use any more, and would keep their time out of the balance (spec
        019, decisions 29 and 36). A request made after its days, such as sick leave or
        one that HR enters later, still waits for its answer.
        """
        # sudo: a scheduled job for every company; the types of the portal only
        env = self.sudo().env
        types = env["hr.leave.type"].search([("hpe_portal_available", "=", True)])
        authorizations = (
            env["res.company"]
            .search([("hpe_authorization_type_id", "!=", False)])
            .hpe_authorization_type_id
        )
        now = fields.Datetime.now()
        leaves = env["hr.leave"].search(
            Domain("date_to", "<", now)
            & Domain("date_to", ">", now - HPE_CLOSE_WITHIN)
            & (
                Domain("holiday_status_id", "in", authorizations.ids)
                & Domain("request_unit_hours", "=", True)
                & Domain("state", "in", ("confirm", "validate1"))
                | Domain("holiday_status_id", "in", (types - authorizations).ids)
                & Domain("holiday_status_id.hpe_past_days", "=", 0)
                & Domain("state", "=", "confirm")
            )
        )
        for leave in leaves:
            end = leave._hpe_local_times()[1]
            today = pytz.utc.localize(now).astimezone(end.tzinfo).date()
            if end.date() >= today or leave.create_date > leave.date_to:
                continue
            leave = leave.with_context(lang=leave.employee_id.lang or self.env.lang)
            leave.hpe_closed_unanswered = True
            leave._force_cancel(
                leave.env._("Nobody approved it by the end of its last day.")
            )

    @api.model
    def _hpe_time_off_state_labels(self):
        """Return {state: native label} in the user's language."""
        return dict(self._fields["state"]._description_selection(self.env))

    def _hpe_portal_status(self):
        """Return the portal status of this leave."""
        self.ensure_one()
        return HPE_LEAVE_STATUS_MAP[self.state]
