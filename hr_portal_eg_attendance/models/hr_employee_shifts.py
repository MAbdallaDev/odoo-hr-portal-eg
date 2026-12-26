# pylint: disable=consider-merging-classes-inherited
"""When an employee may check in; research D21 to D24 of spec 018."""

from datetime import datetime, time, timedelta

import pytz

from odoo import models

from ..tools.shifts import DAY, group_shifts, merge_periods

HPE_SHIFT_DAYS = 2


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    def _hpe_attendance_shifts(self):
        """The shifts of the days around today; contracts/methods.md §12.2.

        Returns (shifts, reasons): [{"day", "windows": [(opens, closes)]}] in naive
        UTC, and the reason of every day without a shift.
        """
        self.ensure_one()
        # sudo: no ACL for portal employees; the schedule and company of self only
        employee = self.sudo()
        tz = pytz.timezone(employee._get_tz())
        today = self._hpe_today()
        days = [today + n * DAY for n in range(-HPE_SHIFT_DAYS, HPE_SHIFT_DAYS + 1)]
        calendar = employee._get_version(today).resource_calendar_id
        if not calendar or calendar.flexible_hours:
            windows = {day: [self._hpe_whole_day(day, tz)] for day in days}
        else:
            early = timedelta(minutes=employee.company_id.hpe_check_in_early_minutes)
            main = self._hpe_calendar_shifts(calendar, days, tz)
            second = self._hpe_calendar_shifts(
                calendar._hpe_valid_second_calendar(), days, tz
            )
            windows = {
                # Only the days of the main schedule (spec 003)
                day: merge_periods(
                    (hours[0][0] - early, hours[-1][1])
                    for hours in (main[day], second.get(day))
                    if hours
                )
                for day in days
                if day in main
            }
        return (
            [{"day": day, "windows": windows[day]} for day in days if day in windows],
            {day: "day_off" for day in days if day not in windows},
        )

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
