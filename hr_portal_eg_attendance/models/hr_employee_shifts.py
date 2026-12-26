# pylint: disable=consider-merging-classes-inherited
"""When an employee may check in; research D21 to D24 of spec 018."""

from datetime import datetime, time, timedelta

import pytz

from odoo import models
from odoo.fields import Domain

from ..tools.shifts import (
    DAY,
    TOUCH,
    cut,
    extend_absences,
    group_shifts,
    merge_periods,
)

HPE_SHIFT_DAYS = 2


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
