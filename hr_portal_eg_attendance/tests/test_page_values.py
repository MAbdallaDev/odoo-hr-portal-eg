from datetime import date, datetime, timedelta
from unittest.mock import patch

from freezegun import freeze_time

from odoo.tests import tagged
from odoo.tools.misc import format_date

from .common import HpeAttendanceCommon, HpeShiftCommon

# Wednesday 16 December 2026, 12:00 in Cairo (UTC+2)
NOW = "2026-12-16 10:00:00"
TODAY = date(2026, 12, 16)


@tagged("post_install", "-at_install")
class TestPageValues(HpeAttendanceCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        calendar = cls.env["resource.calendar"].create(
            {
                "name": "Cairo Test Calendar",
                "tz": "Africa/Cairo",
                "company_id": cls.company_a.id,
            }
        )
        for employee in cls.employee_a | cls.employee_b:
            employee.sudo().write(
                {"resource_calendar_id": calendar.id, "tz": "Africa/Cairo"}
            )
            employee.sudo().version_id.date_version = date(2026, 1, 1)
        cls.lang = cls.env["res.lang"]._lang_get("en_US")
        # en_US ships with a 12-hour clock; times follow the language format.
        cls.lang.write({"week_start": "7", "time_format": "%H:%M:%S"})

    def _attend(self, employee, check_in, hours=1.0, **values):
        """A closed attendance from check_in (UTC text) lasting hours."""
        start = datetime.fromisoformat(check_in)
        values = {
            "employee_id": employee.id,
            "check_in": start,
            "check_out": hours is not None and start + timedelta(hours=hours),
            **values,
        }
        return self.env["hr.attendance"].sudo().create(values)

    def _values(self, employee=None):
        employee = employee or self.employee_a
        return employee.with_user(employee.user_id)._hpe_attendance_page_values()

    @freeze_time(NOW)
    def test_empty_state(self):
        values = self._values()
        self.assertEqual(values["state"], "checked_out")
        self.assertIs(values["since"], False)
        self.assertIs(values["since_location"], False)
        self.assertIs(values["can_punch"], True)
        self.assertEqual(values["location_names"], ["Cairo HQ Test"])
        self.assertEqual(values["today_rows"], [])
        self.assertEqual(values["today_total"], "0:00")
        self.assertEqual(values["month_total"], "0:00")
        self.assertIs(values["has_history"], True)
        for week in values["weeks"]:
            self.assertFalse(any(day["rows"] for day in week["days"]))
            self.assertEqual(week["total"], "0:00")

    @freeze_time(NOW)
    def test_days_are_shown_before_the_first_check_in(self):
        before = self._values()["weeks"]
        self.assertEqual(before[0]["days"][0]["status"], "Not checked in")
        self.assertEqual(before[0]["days"][1]["status"], "No attendance")
        # The first check-in changes the line of its day, not which days are shown
        self._attend(self.employee_a, "2026-12-16 06:00:00", 1)
        after = self._values()["weeks"]
        self.assertEqual(
            [[day["date"] for day in week["days"]] for week in before],
            [[day["date"] for day in week["days"]] for week in after],
        )

    @freeze_time(NOW)
    def test_no_history_without_a_day_of_work(self):
        # The first day of this employee is a day off
        self.employee_a.sudo().version_id.resource_calendar_id.attendance_ids.filtered(
            lambda line: line.dayofweek == str(TODAY.weekday())
        ).unlink()
        self.employee_a.sudo().version_id.date_version = TODAY
        values = self._values()
        self.assertEqual(values["weeks"], [])
        self.assertIs(values["has_history"], False)

    @freeze_time(NOW)
    def test_can_punch_false_without_location(self):
        self.employee_a.work_location_id = False
        values = self._values()
        self.assertIs(values["can_punch"], False)
        self.assertEqual(values["location_names"], [])

    @freeze_time(NOW)
    def test_location_names_lists_extra_locations(self):
        self.employee_a.hpe_extra_work_location_ids = self.loc_home
        values = self._values()
        self.assertEqual(values["location_names"], ["Cairo HQ Test", "Home Test"])

    @freeze_time(NOW)
    def test_today_rows_and_total(self):
        # 08:00-09:30 and 10:00-11:00 in Cairo
        self._attend(
            self.employee_a,
            "2026-12-16 06:00:00",
            1.5,
            hpe_in_work_location_id=self.loc_cairo.id,
        )
        self._attend(self.employee_a, "2026-12-16 08:00:00", 1)
        values = self._values()
        self.assertEqual(
            values["today_rows"],
            [
                {
                    "check_in": "10:00",
                    "check_out": "11:00",
                    "hours": "1:00",
                    "location": False,
                    "missed": False,
                    "external": False,
                },
                {
                    "check_in": "08:00",
                    "check_out": "09:30",
                    "hours": "1:30",
                    "location": "Cairo HQ Test",
                    "missed": False,
                    "external": False,
                },
            ],
        )
        self.assertEqual(values["today_total"], "2:30")
        self.assertEqual(values["month_total"], "2:30")

    @freeze_time(NOW)
    def test_hours_without_leading_zero(self):
        # 8:06 hours on Sunday 13 December (no working day, so no lunch break)
        self._attend(self.employee_a, "2026-12-13 05:00:00", 8.1)
        day = self._values()["weeks"][0]["days"][-1]
        self.assertEqual(day["rows"][0]["hours"], "8:06")
        self.assertEqual(day["total"], "8:06")

    @freeze_time(NOW)
    def test_after_midnight_cairo_counts_today(self):
        # 00:30 Cairo on 16 December is 22:30 UTC on 15 December
        self._attend(self.employee_a, "2026-12-15 22:30:00", 1)
        values = self._values()
        self.assertEqual(len(values["today_rows"]), 1)
        self.assertEqual(values["today_rows"][0]["check_in"], "00:30")
        self.assertEqual(values["today_total"], "1:00")

    def _dates(self, start, end):
        return f"{format_date(self.env, start)} - {format_date(self.env, end)}"

    def _weeks(self, values):
        return [
            (week["label"], week["dates"], week["total"]) for week in values["weeks"]
        ]

    @freeze_time(NOW)
    def test_weeks(self):
        # The language starts the week on Sunday; 1 November 2026 is a Sunday
        self._attend(self.employee_a, "2026-12-16 06:00:00", 2)
        self._attend(self.employee_a, "2026-12-14 06:00:00", 1)
        self._attend(self.employee_a, "2026-12-01 06:00:00", 3)
        self._attend(self.employee_a, "2026-11-30 06:00:00", 4)
        self._attend(self.employee_a, "2026-11-01 06:00:00", 1)
        self._attend(self.employee_a, "2026-10-31 06:00:00", 5)
        values = self._values()
        # From Monday to Friday; this week up to today, and 1 November was worked
        starts = [date(2026, 12, 14) - timedelta(weeks=n) for n in range(7)]
        ends = [start + timedelta(days=4) for start in starts]
        ends[0], starts[-1] = TODAY, date(2026, 11, 1)
        labels = (
            ("This week", "3:00"),
            ("Last week", "0:00"),
            # From 29 November to 5 December: most of it is in December
            ("First week of December", "7:00"),
            ("Fourth week of November", "0:00"),
            ("Third week of November", "0:00"),
            ("Second week of November", "0:00"),
            ("First week of November", "1:00"),
        )
        self.assertEqual(
            self._weeks(values),
            [
                (label, self._dates(start, end), total)
                for start, end, (label, total) in zip(starts, ends, labels, strict=True)
            ],
        )
        self.assertEqual(values["month_label"], "December 2026")
        self.assertEqual(values["month_total"], "6:00")
        self.assertEqual(values["today_total"], "2:00")

    @freeze_time(NOW)
    def test_days_of_a_week(self):
        self._attend(self.employee_a, "2026-12-16 06:00:00", 2)
        self._attend(self.employee_a, "2026-12-14 06:00:00", 1)
        this_week, last_week = self._values()["weeks"][:2]
        # Up to today, the newest first; Saturday and Sunday are days off
        self.assertEqual(
            [
                (day["date"], day["total"], day["status"], day["tone"])
                for day in this_week["days"]
            ],
            [
                ("Wednesday 16 December", "2:00", False, False),
                ("Tuesday 15 December", False, "No attendance", "absent"),
                ("Monday 14 December", "1:00", False, False),
            ],
        )
        self.assertEqual(len(last_week["days"]), 5)

    @freeze_time(NOW)
    def test_day_off(self):
        sunday = "Sunday 13 December"
        dates = [day["date"] for day in self._values()["weeks"][0]["days"]]
        self.assertNotIn(sunday, dates)
        # Work on a day off is part of the history
        self._attend(self.employee_a, "2026-12-13 06:00:00", 2)
        day = self._day(sunday)
        self.assertEqual((day["status"], day["total"]), (False, "2:00"))

    @freeze_time("2026-12-13 10:00:00")
    def test_week_of_days_off_only(self):
        # Sunday: the week has begun, but no day of work has
        self._attend(self.employee_a, "2026-12-09 06:00:00", 2)
        self.assertEqual(self._values()["weeks"][0]["label"], "Last week")

    @freeze_time(NOW)
    def test_today_without_attendance(self):
        self._attend(self.employee_a, "2026-12-14 06:00:00", 1)
        today = self._values()["weeks"][0]["days"][0]
        self.assertEqual((today["status"], today["tone"]), ("Not checked in", "free"))

    def _absence(self, start, stop, employee=None, **values):
        """An absence of the schedule in UTC text; a public holiday without employee."""
        return (
            self.env["resource.calendar.leaves"]
            .sudo()
            .create(
                {
                    "name": "Secret note",
                    "date_from": start,
                    "date_to": stop,
                    "time_type": "leave",
                    "company_id": self.company_a.id,
                    "calendar_id": self.employee_a.resource_calendar_id.id,
                    "resource_id": employee and employee.resource_id.id,
                    **values,
                }
            )
        )

    def _day(self, name):
        [day] = [
            day
            for week in self._values()["weeks"]
            for day in week["days"]
            if day["date"] == name
        ]
        return day

    @freeze_time(NOW)
    def test_days_with_absences(self):
        self._attend(self.employee_a, "2026-12-08 06:00:00", 1)
        whole = ("2026-12-{0} 00:00:00", "2026-12-{0} 21:00:00")
        for day, employee, values in (
            ("15", self.employee_a, {}),
            ("14", None, {"name": "Test Holiday"}),
            ("10", self.employee_b, {}),
            ("08", self.employee_a, {}),
        ):
            self._absence(*(text.format(day) for text in whole), employee, **values)
        # The words of somebody else are never shown, only what kind of day it was
        for name, status, tone in (
            ("Tuesday 15 December", "Time off", "off"),
            ("Monday 14 December", "Test Holiday", "off"),
            ("Thursday 10 December", "No attendance", "absent"),
        ):
            with self.subTest(name=name):
                day = self._day(name)
                self.assertEqual((day["status"], day["tone"]), (status, tone))
                self.assertEqual(day["absences"], [])
        # Attendance and time off on one day: both are shown
        day = self._day("Tuesday 8 December")
        self.assertEqual((day["status"], day["total"]), (False, "1:00"))
        self.assertEqual(day["absences"], ["Time off"])

    @freeze_time(NOW)
    def test_part_of_a_day_off(self):
        # 08:00 to 10:00 in Cairo: the rest of the day is still a day of work
        self._attend(self.employee_a, "2026-12-08 06:00:00", 1)
        self._absence("2026-12-15 06:00:00", "2026-12-15 08:00:00", self.employee_a)
        day = self._day("Tuesday 15 December")
        self.assertEqual((day["status"], day["tone"]), ("No attendance", "absent"))
        self.assertEqual(day["absences"], ["Time off"])

    @freeze_time(NOW)
    def test_time_off_type_is_named(self):
        if "hr.leave" not in self.env:
            self.skipTest("needs hr_holidays")
        self._attend(self.employee_a, "2026-12-08 06:00:00", 1)
        leave_type = self.env["hr.leave.type"].create(
            {"name": "Test Sick Leave", "requires_allocation": False}
        )
        leave = (
            self.env["hr.leave"]
            .sudo()
            .create(
                {
                    "employee_id": self.employee_a.id,
                    "holiday_status_id": leave_type.id,
                    "request_date_from": date(2026, 12, 15),
                    "request_date_to": date(2026, 12, 15),
                }
            )
        )
        name = "Tuesday 15 December"
        # A request that waits is no time off yet
        self.assertEqual(self._day(name)["status"], "No attendance")
        leave._action_validate(check_state=False)
        self.assertEqual(self._day(name)["status"], "Test Sick Leave")

    @freeze_time(NOW)
    def test_new_schedule_from_a_date_keeps_the_days_before(self):
        """A schedule that starts on a date does not touch older time off."""
        self._attend(self.employee_a, "2026-12-08 06:00:00", 1)
        old = self.employee_a.resource_calendar_id
        self._absence("2026-12-14 06:00:00", "2026-12-14 15:00:00", self.employee_a)
        self.assertEqual(self._day("Monday 14 December")["status"], "Time off")
        evening = old.copy({"name": "HPE Evening"})
        for line in evening.attendance_ids:
            line.write({"hour_from": line.hour_from + 6, "hour_to": line.hour_to + 6})
        self.employee_a.create_version(
            {"date_version": date(2026, 12, 15), "resource_calendar_id": evening.id}
        )
        self.assertEqual(self._day("Monday 14 December")["status"], "Time off")
        self.assertEqual(self._day("Monday 14 December")["absences"], [])

    @freeze_time(NOW)
    def test_half_day_says_which_half(self):
        if "hr.leave" not in self.env:
            self.skipTest("needs hr_holidays")
        self._attend(self.employee_a, "2026-12-08 06:00:00", 1)
        leave_type = self.env["hr.leave.type"].create(
            {
                "name": "Test Casual",
                "requires_allocation": False,
                "request_unit": "half_day",
            }
        )
        for day, period, name in (
            (14, "am", "Monday 14 December"),
            (15, "pm", "Tuesday 15 December"),
        ):
            leave = (
                self.env["hr.leave"]
                .sudo()
                .create(
                    {
                        "employee_id": self.employee_a.id,
                        "holiday_status_id": leave_type.id,
                        "request_date_from": date(2026, 12, day),
                        "request_date_to": date(2026, 12, day),
                        "request_date_from_period": period,
                        "request_date_to_period": period,
                    }
                )
            )
            leave._action_validate(check_state=False)
            half = {"am": "morning", "pm": "afternoon"}[period]
            found = self._day(name)
            self.assertEqual(found["status"], "No attendance")
            self.assertEqual(found["absences"], [f"Test Casual ({half})"])

    @freeze_time(NOW)
    def test_flexible_schedule(self):
        self.employee_a.sudo().resource_calendar_id = False
        self._attend(self.employee_a, "2026-12-08 06:00:00", 1)
        # Without hours no day is a day off
        self.assertEqual(self._day("Sunday 13 December")["status"], "No attendance")

    @freeze_time(NOW)
    def test_history_begins_with_the_employee(self):
        self.employee_a.sudo().version_id.date_version = date(2026, 12, 9)
        weeks = self._values()["weeks"]
        self.assertEqual([week["label"] for week in weeks], ["This week", "Last week"])
        self.assertEqual(weeks[-1]["days"][-1]["date"], "Wednesday 9 December")
        self.assertEqual(len(weeks[-1]["days"]), 3)
        # An attendance from before is part of the history
        self._attend(self.employee_a, "2026-12-01 06:00:00", 3)
        weeks = self._values()["weeks"]
        self.assertEqual(len(weeks), 3)
        self.assertEqual(weeks[-1]["days"][-1]["date"], "Tuesday 1 December")

    @freeze_time("2027-01-05 10:00:00")
    def test_week_over_two_months(self):
        weeks = self._values()["weeks"]
        self.assertEqual(
            [week["label"] for week in weeks[:4]],
            [
                "This week",
                "Last week",
                "Fourth week of December",
                "Third week of December",
            ],
        )
        # The week of 1 December begins in November
        self.assertEqual(weeks[-1]["label"], "First week of December")
        self.assertEqual(weeks[-1]["days"][-1]["date"], "Monday 30 November")

    @freeze_time("2027-01-20 10:00:00")
    def test_fifth_week(self):
        labels = [week["label"] for week in self._values()["weeks"]]
        self.assertEqual(
            labels[2:4], ["First week of January", "Fifth week of December"]
        )

    @freeze_time(NOW)
    def test_week_start_of_the_language(self):
        self._attend(self.employee_a, "2026-12-13 06:00:00", 1)
        self._attend(self.employee_a, "2026-12-14 06:00:00", 2)
        self.assertEqual(self._values()["weeks"][0]["total"], "3:00")
        self.lang.week_start = "1"
        weeks = self._values()["weeks"]
        self.assertEqual([week["total"] for week in weeks[:2]], ["2:00", "1:00"])
        self.assertEqual(
            [week["dates"] for week in weeks[:2]],
            [
                self._dates(date(2026, 12, 14), TODAY),
                self._dates(date(2026, 12, 7), date(2026, 12, 13)),
            ],
        )

    @freeze_time(NOW)
    def test_other_employee_rows_not_listed(self):
        self._attend(self.employee_b, "2026-12-16 06:00:00", 2)
        self._attend(self.employee_b, "2026-12-14 06:00:00", 2)
        values = self._values()
        self.assertEqual(values["today_rows"], [])
        self.assertEqual(values["today_total"], "0:00")
        self.assertEqual(values["month_total"], "0:00")
        self.assertFalse(
            any(day["rows"] for week in values["weeks"] for day in week["days"])
        )
        self.assertEqual(len(self._values(self.employee_b)["today_rows"]), 1)

    @freeze_time(NOW)
    def test_open_attendance_state(self):
        result = self._hpe_check(self.employee_a)
        self.assertTrue(result["ok"], result)
        values = self._values()
        self.assertEqual(values["state"], "checked_in")
        self.assertEqual(values["since"], "12:00")
        self.assertEqual(values["since_location"], "Cairo HQ Test")
        self.assertEqual(
            values["today_rows"],
            [
                {
                    "check_in": "12:00",
                    "check_out": False,
                    "hours": "0:00",
                    "location": "Cairo HQ Test",
                    "missed": False,
                    "external": False,
                }
            ],
        )
        self.assertEqual(values["today_total"], "0:00")

    @freeze_time(NOW)
    def test_open_attendance_of_yesterday_has_date(self):
        # At work since 23:00 of the day before: without fixed hours the last 16
        # hours count (D24)
        self.employee_a.resource_calendar_id = self._hpe_schedule(
            [], schedule_type="flexible"
        )
        self._attend(
            self.employee_a,
            "2026-12-15 21:00:00",
            None,
            hpe_in_work_location_id=self.loc_cairo.id,
        )
        values = self._values()
        self.assertEqual(values["state"], "checked_in")
        self.assertIn("23:00", values["since"])
        self.assertIn(format_date(self.env, date(2026, 12, 15)), values["since"])

    @freeze_time(NOW)
    def test_times_follow_language_format(self):
        self._attend(self.employee_a, "2026-12-16 06:00:00", 1)
        self.lang.time_format = "%I:%M:%S %p"
        row = self._values()["today_rows"][0]
        self.assertEqual(row["check_in"], "08:00 AM")
        self.assertEqual(row["check_out"], "09:00 AM")

    @freeze_time(NOW)
    def test_values_are_plain(self):
        self._attend(
            self.employee_a,
            "2026-12-16 06:00:00",
            1,
            hpe_in_work_location_id=self.loc_cairo.id,
        )
        values = self._values()

        def check(value):
            if isinstance(value, dict):
                for item in value.values():
                    check(item)
            elif isinstance(value, list):
                for item in value:
                    check(item)
            else:
                self.assertIsInstance(value, (str, bool), value)

        check(values)

    @freeze_time(NOW)
    def test_query_count_independent_of_rows(self):
        def add(count, first_day):
            for index in range(count):
                day = TODAY - timedelta(days=first_day + index // 2)
                hour = 4 if index % 2 else 6
                self._attend(self.employee_a, f"{day} {hour:02d}:00:00", 1)

        add(3, 0)
        # Older than the days that the status reads (spec 018)
        self._attend(self.employee_a, "2026-12-01 10:00:00", 1)
        employee = self.employee_a.with_user(self.user_a)
        employee._hpe_attendance_page_values()
        self.env.invalidate_all()
        before = self.env.cr.sql_log_count
        self.assertEqual(len(employee._hpe_attendance_page_values()["today_rows"]), 2)
        queries = self.env.cr.sql_log_count - before
        add(27, 2)
        self.env.invalidate_all()
        with self.assertQueryCount(queries):
            values = employee._hpe_attendance_page_values()
        rows = sum(len(day["rows"]) for week in values["weeks"] for day in week["days"])
        self.assertEqual(rows, 31)


@tagged("post_install", "-at_install")
class TestPageStates(HpeShiftCommon):
    """What the page offers in every state (FR-040, FR-046, FR-049)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["res.lang"]._lang_get("en_US").time_format = "%H:%M:%S"
        cls.employee = cls.employee_a.with_user(cls.user_a)

    def _values_at(self, local_text, **kwargs):
        with freeze_time(self._hpe_at(local_text)):
            return self.employee._hpe_attendance_page_values(**kwargs)

    def test_check_in_possible(self):
        values = self._values_at("2026-12-16 08:00")
        self.assertIs(values["can_check_in"], True)
        self.assertIs(values["refusal"], False)
        self.assertEqual(values["missed"], [])
        self.assertIs(values["confirm_check_out"], True)

    def test_refusal_is_the_text_of_the_server(self):
        for local_text, start in (
            ("2026-12-16 06:59", "Check-in opens at 07:00."),
            ("2026-12-16 16:01", "Check-in closed at 16:00."),
            ("2026-12-18 10:00", "Today is not a working day for you."),
        ):
            with self.subTest(at=local_text):
                values = self._values_at(local_text)
                self.assertIs(values["can_check_in"], False)
                self.assertTrue(values["refusal"].startswith(start), values["refusal"])
                self.assertEqual(
                    self._hpe_check_at(local_text)["message"], values["refusal"]
                )

    def test_no_check_in_without_location(self):
        self.employee_a.work_location_id = False
        values = self._values_at("2026-12-16 08:00")
        self.assertIs(values["can_check_in"], False)
        self.assertIs(values["refusal"], False)

    def test_heading_says_what_the_card_says(self):
        self.assertEqual(
            self._values_at("2026-12-16 08:00")["status"], "Not checked in"
        )
        self.assertTrue(self._hpe_check_at("2026-12-16 08:00")["ok"])
        self.assertIs(self._values_at("2026-12-16 09:00")["status"], False)
        result = self._hpe_check_at("2026-12-16 15:30", action="check_out")
        self.assertTrue(result["ok"])
        # Not "Not checked in": the day is done
        values = self._values_at("2026-12-16 15:40")
        self.assertEqual(values["status"], "Checked out at 15:30")
        self.assertIn("You already checked in and out today.", values["refusal"])
        self.assertEqual(self._values_at("2026-12-18 09:00")["status"], "Day off")

    def test_checked_in_has_no_refusal(self):
        self.assertTrue(self._hpe_check_at("2026-12-16 08:00")["ok"])
        values = self._values_at("2026-12-16 21:00")
        self.assertEqual(values["state"], "checked_in")
        self.assertIs(values["can_check_in"], False)
        self.assertIs(values["refusal"], False)
        self.assertIs(values["can_punch"], True)

    def test_no_question_with_several_a_day(self):
        self.company_a.hpe_several_check_ins = True
        self.assertIs(self._values_at("2026-12-16 08:00")["confirm_check_out"], False)

    def test_authorizations_are_named_in_the_question(self):
        self.assertIs(self._values_at("2026-12-16 08:00")["has_authorizations"], False)
        with patch.object(
            type(self.env["hr.employee"]), "_hpe_has_authorizations", lambda self: True
        ):
            values = self._values_at("2026-12-16 08:00")
        self.assertIs(values["has_authorizations"], True)

    def test_old_forgotten_day_is_left_out(self):
        """HR can leave such a day without hours: the message ends after last month."""
        self.assertTrue(self._hpe_check_at("2026-12-15 08:00")["ok"])
        # The next check-in ends the day without hours
        self.assertTrue(self._hpe_check_at("2026-12-16 08:00")["ok"])
        self.assertTrue(self._hpe_check_at("2026-12-16 16:00", "check_out")["ok"])
        self.assertTrue(self._values_at("2027-01-31 08:00")["missed"])
        self.assertEqual(self._values_at("2027-02-01 08:00")["missed"], [])

    def test_forgotten_day(self):
        self.assertTrue(self._hpe_check_at("2026-12-15 08:00")["ok"])
        values = self._values_at("2026-12-16 08:00")
        self.assertEqual(values["state"], "checked_out")
        self.assertIs(values["since"], False)
        self.assertIs(values["can_check_in"], True)
        day = format_date(self.env, date(2026, 12, 15))
        self.assertEqual(
            values["missed"],
            [f"You did not check out on {day}. Please contact HR."],
        )

    def test_missed_day_has_no_hours(self):
        self.assertTrue(self._hpe_check_at("2026-12-15 08:00")["ok"])
        # Before the next check-in the record is open, after it has one second
        for step in ("open", "ended"):
            with self.subTest(step=step):
                values = self._values_at("2026-12-16 08:30")
                [row] = [
                    row
                    for week in values["weeks"]
                    for day in week["days"]
                    for row in day["rows"]
                    if row["missed"]
                ]
                self.assertEqual(row["check_in"], "08:00")
                self.assertIs(row["check_out"], False)
                self.assertIs(row["hours"], False)
                self.assertEqual(values["month_total"], "0:00")
            if step == "open":
                self.assertTrue(self._hpe_check_at("2026-12-16 08:30")["ok"])
