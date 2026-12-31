# pylint: disable=consider-merging-classes-inherited
"""When an employee may check in; research D21 to D24 of spec 018."""

from datetime import datetime, time, timedelta

import pytz
from dateutil.relativedelta import relativedelta

from odoo import SUPERUSER_ID, fields, models
from odoo.fields import Domain
from odoo.tools.misc import format_date, format_time

from ..tools.shifts import (
    DAY,
    TOUCH,
    cut,
    extend_absences,
    group_shifts,
    holds,
    merge_periods,
    next_minute,
    overlaps,
    work_days,
    work_end,
)

# Odoo itself suspects an error in an attendance that is longer (D24)
HPE_OPEN_HOURS = 16
# After the end of a long shift a check-out stays possible for this time (D24)
HPE_OVERTIME_HOURS = 4
HPE_MISSED_LIMIT = 3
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
        calendar = employee._hpe_today_calendar()
        absences = employee._hpe_absences(calendar, days, tz)
        day_windows = employee._hpe_day_windows(calendar, days, tz, absences)
        shifts, reasons = [], {}
        for day, windows in zip(days, day_windows, strict=True):
            if isinstance(windows, str):
                reasons[day] = windows
            else:
                shifts.append({"day": day, "windows": windows})
        return shifts, reasons

    def _hpe_today_calendar(self):
        """The schedule of today's version; empty when the employee has none."""
        return self._get_version(self._hpe_today()).resource_calendar_id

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
        # Not last_attendance_id: HR may have added a later record (D24)
        current = left_open = attendances.browse()
        for attendance, day in zip(attendances, days, strict=True):
            if attendance.check_out:
                continue
            if employee._hpe_is_current(attendance, day, shifts[0]):
                current = attendance
            else:
                left_open = attendance
        # A record of HR outside the hours of a shift does not use it up (FR-037)
        used = {
            shift["day"]
            for shift in shifts[0]
            for attendance, day in zip(attendances, days, strict=True)
            if shift["day"] == day
            and overlaps(shift, attendance.check_in, attendance.check_out)
        }
        return {
            "state": "checked_in" if current else "checked_out",
            "open": current,
            "left_open": left_open,
            "refusal": not current and employee._hpe_check_in_refusal(*shifts, used),
            "missed": employee._hpe_missed_dates(left_open),
            "last": attendances.filtered("check_out")[-1:],
        }

    def _hpe_is_current(self, attendance, day, shifts):
        """True while an open attendance of a working day can be checked out (D24).

        Always until its shift has ended. After that a check-out is overtime until
        the next check-in opens, and at most HPE_OPEN_HOURS after the check-in; on
        the working day itself only both together end it.
        """
        now = fields.Datetime.now()
        same_day = day >= self._hpe_today()
        limit = attendance.check_in + timedelta(hours=HPE_OPEN_HOURS)
        early = timedelta(minutes=self.company_id.hpe_check_in_early_minutes)
        calendar = self._hpe_today_calendar()
        end = work_end(day, shifts, early)
        # Without hours, or around the clock, no end says when the work is over
        endless = end and end - attendance.check_in > DAY + early
        if not calendar or calendar.flexible_hours or endless:
            return same_day or now <= limit
        overtime = attendance.check_in
        if end:
            if now <= end:
                return True
            overtime = end + timedelta(hours=HPE_OVERTIME_HOURS)
            limit = max(limit, overtime)
        # A check-in that opens before the end of this shift says nothing yet
        opened = any(
            shift["day"] > day
            and shift["windows"][0][0] <= now
            and (not end or shift["windows"][0][0] > end or now > overtime)
            for shift in shifts
        )
        if same_day:
            return now <= limit or not opened
        return now <= limit and not opened

    def _hpe_missed_dates(self, left_open):
        """The dates of the last forgotten check-outs, the newest first.

        An attendance that the portal ended has this mode until HR enters the time.
        Days before last month are left out: HR may decide that such a day has no hours.
        """
        today = datetime.now(pytz.timezone(self._get_tz())).date()
        first = today.replace(day=1) - relativedelta(months=1)
        ended = left_open.search(
            [
                ("employee_id", "=", self.id),
                ("date", ">=", first),
                ("out_mode", "=", "technical"),
                ("in_mode", "!=", "technical"),
                ("check_out", "!=", False),
            ],
            order="check_in desc",
            limit=HPE_MISSED_LIMIT,
        )
        dates = sorted({*ended.mapped("date"), *left_open.mapped("date")}, reverse=True)
        return dates[:HPE_MISSED_LIMIT]

    def _hpe_attendance_end_left_open(self, attendance):
        """End a forgotten attendance without hours, with a mark and a note (D24).

        Only _hpe_attendance_check calls it, in the savepoint of the new check-in.
        """
        self.ensure_one()
        # sudo: no ACL for portal employees; the company of self only
        company = self.sudo().company_id
        # The system user writes, so that the note is not signed by the employee
        # sudo: no ACL for portal employees; the open attendance of self only
        record = attendance.sudo().with_user(SUPERUSER_ID)
        record = record.with_context(lang=company.partner_id.lang or "en_US")
        record.check_out = record.check_in + timedelta(seconds=1)
        # Alone and afterwards: a new check-out sets the mode back to manual
        record.out_mode = "technical"
        record.message_post(
            body=record.env._(
                "The employee did not check out and checked in again on %(date)s. "
                "This attendance counts no hours until HR enters the real check-out "
                "time.",
                date=format_date(record.env, self._hpe_today()),
            )
        )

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

    def _hpe_day_windows(self, calendar, days, tz, absences):
        """One item per day: its windows, or the reason why it has none."""
        if not calendar or calendar.flexible_hours:
            return self._hpe_flexible_windows(calendar, days, tz, absences)
        return self._hpe_fixed_windows(calendar, days, tz, absences)

    def _hpe_attendance_days(self, days):
        """What the schedule says of past days: {day: (reason, [names])}.

        The reason is the one of _hpe_day_windows, or False for a day of work. The
        names are those of the approved time off and public holidays of the day.
        The caller passes the own employee under sudo, and days without a gap.
        """
        tz = pytz.timezone(self._get_tz())
        days_by_calendar = {}
        for day in sorted(days):
            calendar = self._get_version(day).resource_calendar_id
            days_by_calendar.setdefault(calendar, []).append(day)
        result = {}
        for calendar, own_days in days_by_calendar.items():
            lines = self._hpe_absence_lines(calendar, own_days, tz)
            windows = self._hpe_day_windows(
                calendar, own_days, tz, self._hpe_absence_periods(lines)
            )
            fixed = calendar and not calendar.flexible_hours
            hours = fixed and self._hpe_calendar_shifts(calendar, own_days, tz)
            for day, item in zip(own_days, windows, strict=True):
                periods = (
                    hours.get(day, []) if fixed else [self._hpe_whole_day(day, tz)]
                )
                names = [
                    self._hpe_absence_name(line, day)
                    for line in lines
                    if any(
                        line.date_from < stop and line.date_to > start
                        for start, stop in periods
                    )
                ]
                reason = item if isinstance(item, str) else False
                result[day] = reason, list(dict.fromkeys(names))
        return result

    def _hpe_absence_name(self, line, day):
        """The name that the employee knows: the holiday or the time off type.

        Half a day says which half, else "No attendance" beside it looks wrong.
        """
        if not line.resource_id:
            return line.name or self.env._("Public holiday")
        # The field belongs to Odoo's time off app, which this addon does not need
        leave = "holiday_id" in line._fields and line.holiday_id
        if not leave:
            return self.env._("Time off")
        name = leave.holiday_status_id.name
        if leave.request_unit_half:
            if (
                day == leave.request_date_from
                and leave.request_date_from_period == "pm"
            ):
                return self.env._("%(name)s (afternoon)", name=name)
            if day == leave.request_date_to and leave.request_date_to_period == "am":
                return self.env._("%(name)s (morning)", name=name)
        return name

    def _hpe_absences(self, calendar, days, tz):
        """Approved time off and public holidays: [(start, stop, is_public)] (D23)."""
        return self._hpe_absence_periods(self._hpe_absence_lines(calendar, days, tz))

    def _hpe_absence_periods(self, lines):
        return [(line.date_from, line.date_to, not line.resource_id) for line in lines]

    def _hpe_absence_lines(self, calendar, days, tz):
        """The records of _hpe_absences for the days and the day after them."""
        # The last shift may end one day later
        first = self._hpe_whole_day(days[0], tz)[0]
        last = self._hpe_whole_day(days[-1] + DAY, tz)[1]
        return self.env["resource.calendar.leaves"].search(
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
            windows = [(next_minute(left[0][0]) - early, left[-1][1])]
            more = second.get(day)
            if more:
                more = cut(more, extend_absences(periods, hours, more))
            if more:
                windows.append((next_minute(more[0][0]) - early, more[-1][1]))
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
