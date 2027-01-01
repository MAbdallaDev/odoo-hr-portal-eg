"""Days that are closed in the calendar of the two forms.

The clock stands on Tuesday 12 January 2027 in Cairo; the schedule of the fixtures is
08:00 - 12:00 and 13:00 - 17:00, so time off for today is possible until 14:00.
"""

from datetime import timedelta

from freezegun import freeze_time
from psycopg2.errors import CheckViolation

from odoo.tests import tagged
from odoo.tools import mute_logger

from odoo.addons.hr_portal_eg.tools.validation import HpeUserError

from .test_attended_days import TODAY, HpeAttendedCommon, at

PAST = (
    "Time off cannot start on a day that has passed. For earlier days, please contact "
    "HR."
)
LATE = "It is too late to request time off for today. "
WITH_AUTHORIZATION = (
    f"{LATE}You can request an authorization instead, or choose another day."
)
WITHOUT = f"{LATE}Please choose another day or contact HR."
DAY = timedelta(days=1)


@tagged("post_install", "-at_install")
class TestOpenDays(HpeAttendedCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.calendar = cls.employee_a.resource_calendar_id.copy({"tz": "Africa/Cairo"})
        cls.employee_a.resource_calendar_id = cls.calendar

    def _first_days(self, hour, day=TODAY):
        """How many days after `day` the two calendars begin."""
        with freeze_time(at(hour, day)):
            return tuple(
                (first_day - day).days
                for first_day in (
                    self.employee._hpe_leave_open_from(),
                    self.employee._hpe_authorization_open_from(),
                )
            )

    def _today(self):
        return self._hpe_values(self.type_free, TODAY, TODAY)

    def test_first_days_of_the_calendars(self):
        for hour, expected in (
            (7, (0, 0)),
            (14, (0, 0)),
            (14.25, (1, 0)),
            (15, (1, 0)),
            (15.25, (1, 1)),
            (18, (1, 1)),
        ):
            with self.subTest(hour=hour):
                self.assertEqual(self._first_days(hour), expected)

    def test_day_off_stays_open(self):
        # Friday 15 January without work
        self.calendar.attendance_ids.filtered(
            lambda line: line.dayofweek == "4"
        ).unlink()
        self.assertEqual(self._first_days(20, TODAY + 3 * DAY), (0, 0))

    def test_without_fixed_hours_today_stays_open(self):
        self.calendar.flexible_hours = True
        self.assertEqual(self._first_days(20), (0, 0))
        self.employee_a.resource_calendar_id = False
        self.assertEqual(self._first_days(20), (0, 0))

    def test_later_end_of_the_second_schedule(self):
        second = self.calendar.copy({"name": "HPE until 19:00"})
        second.attendance_ids.filtered(lambda line: line.hour_to == 17).hour_to = 19
        self.calendar.hpe_second_calendar_id = second
        # An authorization fits only the main schedule (gap G-L1-114)
        self.assertEqual(self._first_days(16), (0, 1))
        self.assertEqual(self._first_days(16.25), (1, 1))

    def test_past_refused(self):
        with freeze_time(at(9)):
            for start, end in ((-1, -1), (-5, 1)):
                with self.subTest(start=start, end=end):
                    self.assertRefused(
                        PAST,
                        self._ask,
                        self.type_free,
                        TODAY + start * DAY,
                        TODAY + end * DAY,
                    )

    def test_today_refused_when_it_is_late(self):
        with freeze_time(at(14)):
            self.assertTrue(self.employee._hpe_leave_preview(self._today())["ok"])
        # Also without any attendance, and before the message about attendance
        for attended in (False, True):
            if attended and "hr.attendance" not in self.env:
                continue
            if attended:
                self._attend(8)
            with self.subTest(attended=attended), freeze_time(at(14.5)):
                self.assertRefused(WITH_AUTHORIZATION, self._ask, self.type_free)
                self.assertRefused(WITH_AUTHORIZATION, self._ask_half, "pm")
                self.assertEqual(
                    self.employee._hpe_leave_preview(self._today()),
                    {"ok": False, "message": WITH_AUTHORIZATION},
                )
        with freeze_time(at(20)):
            self.assertTrue(self._ask(self.type_free, TODAY + DAY, TODAY + DAY))

    def test_authorization_is_named_only_when_possible(self):
        with freeze_time(at(16)):
            self.assertRefused(WITHOUT, self._ask, self.type_free)
        self.company_a.hpe_authorization_type_id = False
        with freeze_time(at(14.5)):
            self.assertRefused(WITHOUT, self._ask, self.type_free)

    def test_type_with_past_days(self):
        self.type_half.hpe_past_days = 7
        with freeze_time(at(20)):
            form = self.employee._hpe_leave_form_values()
            self.assertEqual(
                (form["first_day"], form["earliest_day"]), ("2027-01-13", "2027-01-05")
            )
            self.assertRefused(
                "This time off type can start at most 7 days ago. For earlier days, "
                "please contact HR.",
                self._ask,
                self.type_half,
                TODAY - 8 * DAY,
                TODAY,
            )
            # Another type keeps its rule
            self.assertRefused(PAST, self._ask, self.type_free, TODAY - DAY, TODAY)
            self.assertTrue(self._ask_half("am"))
            self.assertTrue(self._ask(self.type_half, TODAY - 7 * DAY, TODAY - DAY))

    def test_past_days_do_not_cover_work(self):
        if "hr.attendance" not in self.env:
            self.skipTest("needs hr_attendance")
        self.type_half.hpe_past_days = 7
        self._attend(8, 16, day=TODAY - DAY)
        with freeze_time(at(9)):
            with self.assertRaises(HpeUserError) as caught:
                self._ask(self.type_half, TODAY - 2 * DAY, TODAY - DAY)
            self.assertIn("You have attendance on 01/11/2027.", str(caught.exception))
            self.assertTrue(self._ask(self.type_half, *[TODAY - 4 * DAY] * 2))

    def test_past_days_limits(self):
        for days in (-1, 367):
            with (
                self.subTest(days=days),
                mute_logger("odoo.sql_db"),
                self.assertRaisesRegex(CheckViolation, "hpe_past_days_check"),
                self.env.cr.savepoint(),
            ):
                self.type_half.hpe_past_days = days
                self.env.flush_all()
            self.type_half.invalidate_recordset()

    def test_company_setting(self):
        self.company_a.hpe_time_off_today_hours = 0
        self.assertEqual(self._first_days(16.75)[0], 0)
        self.assertEqual(self._first_days(17)[0], 1)
        for hours in (-1, 25):
            with (
                self.subTest(hours=hours),
                mute_logger("odoo.sql_db"),
                self.assertRaisesRegex(CheckViolation, "hpe_time_off_today_check"),
                self.env.cr.savepoint(),
            ):
                self.company_a.hpe_time_off_today_hours = hours
                self.env.flush_all()
            self.company_a.invalidate_recordset()
