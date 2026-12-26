from datetime import date, datetime, timedelta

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
        self.assertEqual(values["week_total"], "0:00")
        self.assertEqual(len(values["weeks"]), 4)
        for week in values["weeks"]:
            self.assertEqual(week["days"], [])
            self.assertEqual(week["total"], "0:00")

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
                },
                {
                    "check_in": "08:00",
                    "check_out": "09:30",
                    "hours": "1:30",
                    "location": "Cairo HQ Test",
                    "missed": False,
                },
            ],
        )
        self.assertEqual(values["today_total"], "2:30")
        self.assertEqual(values["week_total"], "2:30")

    @freeze_time(NOW)
    def test_hours_without_leading_zero(self):
        # 8:06 hours on Sunday 13 December (no working day, so no lunch break)
        self._attend(self.employee_a, "2026-12-13 05:00:00", 8.1)
        day = self._values()["weeks"][0]["days"][0]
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

    @freeze_time(NOW)
    def test_four_weeks_shape(self):
        # Sunday start: this week is 13-16 December
        self._attend(self.employee_a, "2026-12-16 06:00:00", 2)
        self._attend(self.employee_a, "2026-12-14 06:00:00", 1)
        self._attend(self.employee_a, "2026-12-01 06:00:00", 3)
        values = self._values()
        weeks = values["weeks"]
        self.assertEqual(
            [week["label"] for week in weeks],
            ["This week", "Last week", "2 weeks ago", "3 weeks ago"],
        )
        self.assertEqual(
            [week["total"] for week in weeks], ["3:00", "0:00", "3:00", "0:00"]
        )
        self.assertEqual(weeks[1]["days"], [])
        starts = [
            date(2026, 12, 13),
            date(2026, 12, 6),
            date(2026, 11, 29),
            date(2026, 11, 22),
        ]
        ends = [TODAY, date(2026, 12, 12), date(2026, 12, 5), date(2026, 11, 28)]
        for week, start, end in zip(weeks, starts, ends, strict=True):
            self.assertIn(format_date(self.env, start), week["dates"])
            self.assertIn(format_date(self.env, end), week["dates"])
        # Days newest first, each with its own rows and total
        self.assertEqual(
            [day["date"] for day in weeks[0]["days"]],
            [format_date(self.env, TODAY), format_date(self.env, date(2026, 12, 14))],
        )
        self.assertEqual([day["total"] for day in weeks[0]["days"]], ["2:00", "1:00"])
        self.assertEqual(len(weeks[0]["days"][0]["rows"]), 1)
        self.assertEqual(weeks[2]["days"][0]["rows"][0]["check_in"], "08:00")

    @freeze_time(NOW)
    def test_week_boundary(self):
        # First day of the week three weeks ago: Sunday 22 November
        self._attend(self.employee_a, "2026-11-22 06:00:00", 1)
        self._attend(self.employee_a, "2026-11-21 06:00:00", 1)
        values = self._values()
        listed = [day["date"] for week in values["weeks"] for day in week["days"]]
        self.assertEqual(listed, [format_date(self.env, date(2026, 11, 22))])
        self.assertEqual(values["weeks"][3]["total"], "1:00")

    @freeze_time(NOW)
    def test_first_week_total_equals_week_total(self):
        self._attend(self.employee_a, "2026-12-16 06:00:00", 2)
        self._attend(self.employee_a, "2026-12-13 06:00:00", 1.25)
        self._attend(self.employee_a, "2026-12-12 06:00:00", 4)
        values = self._values()
        self.assertEqual(values["week_total"], "3:15")
        self.assertEqual(values["weeks"][0]["total"], values["week_total"])
        self.assertEqual(values["today_total"], "2:00")

    @freeze_time(NOW)
    def test_other_employee_rows_not_listed(self):
        self._attend(self.employee_b, "2026-12-16 06:00:00", 2)
        self._attend(self.employee_b, "2026-12-14 06:00:00", 2)
        values = self._values()
        self.assertEqual(values["today_rows"], [])
        self.assertEqual(values["today_total"], "0:00")
        self.assertEqual(values["week_total"], "0:00")
        self.assertTrue(all(week["days"] == [] for week in values["weeks"]))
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
    def test_week_total_uses_language_week_start(self):
        # Sunday 13 December is in this week only when the week starts on Sunday
        self._attend(self.employee_a, "2026-12-13 06:00:00", 1)
        self._attend(self.employee_a, "2026-12-14 06:00:00", 2)
        self.assertEqual(self._values()["week_total"], "3:00")
        self.lang.week_start = "1"
        values = self._values()
        self.assertEqual(values["week_total"], "2:00")
        self.assertEqual(values["weeks"][1]["total"], "1:00")
        self.assertIn(
            format_date(self.env, date(2026, 12, 14)), values["weeks"][0]["dates"]
        )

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
            if step == "open":
                self.assertTrue(self._hpe_check_at("2026-12-16 08:30")["ok"])
