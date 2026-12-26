# pylint: disable=consider-merging-classes-inherited
"""When an employee may check in; research D21 to D24 of spec 018."""

from datetime import datetime, time, timedelta

import pytz

from odoo import fields, models
from odoo.fields import Domain
from odoo.tools.misc import format_time

from ..tools.shifts import (
    DAY,
    TOUCH,
    cut,
    extend_absences,
    group_shifts,
    holds,
    merge_periods,
    work_days,
)

HPE_SHIFT_DAYS = 2
# The first shift that is read may open up to two days before its own day
HPE_READ_DAYS = timedelta(days=HPE_SHIFT_DAYS + 2)


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    def _hpe_attendance_shifts(self):
        """The shifts of the days around today; contracts/methods.md §12.2.

        Returns (shifts, reasons): [{"day", "windows": [(opens, closes)]}] in naive
        UTC, and the reason of every day without a shift.
        """
        self.ensure_one()
        # sudo: no ACL for portal employees; schedule, company and absences of self only
        employee = self.sudo()
        tz = pytz.timezone(employee._get_tz())
        today = self._hpe_today()
        days = [today + n * DAY for n in range(-HPE_SHIFT_DAYS, HPE_SHIFT_DAYS + 1)]
        calendar = employee._get_version(today).resource_calendar_id
        absences = employee._hpe_absences(calendar, days, tz)
        if not calendar or calendar.flexible_hours:
            day_windows = employee._hpe_flexible_windows(calendar, days, tz, absences)
        else:
            day_windows = employee._hpe_fixed_windows(calendar, days, tz, absences)
        shifts, reasons = [], {}
        for day, windows in zip(days, day_windows, strict=True):
            if isinstance(windows, str):
                reasons[day] = windows
            else:
                shifts.append({"day": day, "windows": windows})
        return shifts, reasons

    def _hpe_attendance_status(self):
        """State and reason for the page, the card and the check (FR-049).

        Reads only; contracts/methods.md §12.2.
        """
        self.ensure_one()
        # sudo: no ACL for portal employees; domain pinned to self.id
        employee = self.sudo()
        shifts = employee._hpe_attendance_shifts()
        # Odoo's own records of an absence are not a check-in
        attendances = employee.env["hr.attendance"].search(
            Domain("employee_id", "=", employee.id)
            & (
                Domain("check_out", "=", False)
                | (
                    Domain("check_in", ">=", fields.Datetime.now() - HPE_READ_DAYS)
                    & Domain("in_mode", "!=", "technical")
                )
            ),
            order="check_in, id",
        )
        days = work_days(
            [(attendance.check_in, attendance.date) for attendance in attendances],
            shifts[0],
        )
        open_attendance = attendances.filtered(lambda record: not record.check_out)[:1]
        return {
            "state": "checked_in" if open_attendance else "checked_out",
            "open": open_attendance,
            "refusal": not open_attendance
            and employee._hpe_check_in_refusal(*shifts, set(days)),
        }

    def _hpe_check_in_refusal(self, shifts, reasons, used):
        """Why a check-in is not possible now: False or (code, params) (D22)."""
        now = fields.Datetime.now()
        today = self._hpe_today()
        if self.company_id.hpe_several_check_ins:
            used = set()
        held = [shift["day"] for shift in shifts if holds(shift, now)]
        if any(day not in used for day in held):
            return False
        if held or today in used:
            return "already_today", {}
        windows = next(
            (shift["windows"] for shift in shifts if shift["day"] == today), False
        )
        if not windows:
            return reasons[today], {}
        later = [opens for opens, _closes in windows if opens > now]
        # A shift until 24:00 ends one microsecond before
        code, moment = (
            ("too_early", later[0])
            if later
            else ("too_late", windows[-1][1] + timedelta(microseconds=1))
        )
        time_text = format_time(
            self.env, moment, tz=self._get_tz(), time_format="short"
        )
        return code, {"time": time_text}

    def _hpe_absences(self, calendar, days, tz):
        """Approved time off and public holidays: [(start, stop, is_public)] (D23)."""
        # The last shift may end one day later
        first = self._hpe_whole_day(days[0], tz)[0]
        last = self._hpe_whole_day(days[-1] + DAY, tz)[1]
        lines = self.env["resource.calendar.leaves"].search(
            Domain("time_type", "=", "leave")
            & Domain("date_from", "<=", last)
            & Domain("date_to", ">=", first)
            & (
                Domain("resource_id", "=", self.resource_id.id)
                | (
                    Domain("resource_id", "=", False)
                    & Domain("company_id", "in", [False, self.company_id.id])
                    & Domain("calendar_id", "in", [False, calendar.id])
                )
            )
        )
        return [(line.date_from, line.date_to, not line.resource_id) for line in lines]

    def _hpe_absence_reason(self, periods, absences):
        """Why nothing is left of the periods."""
        public = any(
            is_public and start < period[1] and stop > period[0]
            for start, stop, is_public in absences
            for period in periods
        )
        return "public_holiday" if public else "time_off"

    def _hpe_flexible_windows(self, calendar, days, tz, absences):
        """One item per day: the whole day, or the reason why it is off.

        Odoo knows no hours here, so an absence counts by its length: the day is off
        when it is as long as the hours per day.
        """
        hours = (calendar or self.company_id.resource_calendar_id).hours_per_day or 8
        enough = timedelta(hours=hours) - TOUCH
        result = []
        for day in days:
            start, stop = self._hpe_whole_day(day, tz)
            covered = merge_periods(
                (max(start, line[0]), min(stop, line[1]))
                for line in absences
                if line[0] < stop and line[1] > start
            )
            if sum((part[1] - part[0] for part in covered), timedelta()) >= enough:
                result.append(self._hpe_absence_reason([(start, stop)], absences))
            else:
                result.append([(start, stop)])
        return result

    def _hpe_fixed_windows(self, calendar, days, tz, absences):
        """One item per day: the windows of a fixed schedule, or the reason."""
        early = timedelta(minutes=self.company_id.hpe_check_in_early_minutes)
        periods = [line[:2] for line in absences]
        main = self._hpe_calendar_shifts(calendar, days, tz)
        second = self._hpe_calendar_shifts(
            calendar._hpe_valid_second_calendar(), days, tz
        )
        result = []
        for day in days:
            # Only the days of the main schedule have second hours (spec 003)
            hours = main.get(day)
            if not hours:
                result.append("day_off")
                continue
            left = cut(hours, periods)
            if not left:
                result.append(self._hpe_absence_reason(hours, absences))
                continue
            windows = [(left[0][0] - early, left[-1][1])]
            more = second.get(day)
            if more:
                more = cut(more, extend_absences(periods, hours, more))
            if more:
                windows.append((more[0][0] - early, more[-1][1]))
            result.append(merge_periods(windows))
        return result

    def _hpe_whole_day(self, day, tz):
        """The day from 00:00 to its last moment, in naive UTC."""
        start, stop = (
            tz.localize(datetime.combine(date, time.min))
            .astimezone(pytz.utc)
            .replace(tzinfo=None)
            for date in (day, day + DAY)
        )
        return start, stop - timedelta(microseconds=1)

    def _hpe_calendar_shifts(self, calendar, days, tz):
        """{day: [(start, stop)]}: the hours of a fixed schedule by shift.

        One more day on both sides, so that no shift over midnight is cut.
        """
        if not calendar:
            return {}
        start, stop = (
            tz.localize(datetime.combine(day, time.min))
            for day in (days[0] - DAY, days[-1] + 2 * DAY)
        )
        # Two-week schedules, breaks and daylight saving are the work of Odoo
        intervals = calendar._work_intervals_batch(
            start, stop, tz=tz, compute_leaves=False
        )[False]
        return group_shifts(
            (
                period[0].date(),
                period[0].astimezone(pytz.utc).replace(tzinfo=None),
                period[1].astimezone(pytz.utc).replace(tzinfo=None),
            )
            for period in intervals
        )
