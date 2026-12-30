"""Time off cannot cover time that was worked; an authorization is asked for ahead.

The clock stands on Tuesday 12 January 2027 in Cairo; the schedule of the fixtures is
08:00 - 12:00 and 13:00 - 17:00.
"""

from datetime import date, datetime, timedelta
from unittest import SkipTest
from unittest.mock import patch

import pytz
from freezegun import freeze_time
from psycopg2.errors import CheckViolation

from odoo.tests import Form, tagged
from odoo.tools import mute_logger

from odoo.addons.hr_portal_eg.tools.validation import HpeUserError

from .common import HpeLeaveCommon

TODAY = date(2027, 1, 12)
CAIRO = pytz.timezone("Africa/Cairo")
WORKED = (
    "You have attendance on 01/12/2027. You cannot request a full day of time off "
    "when you have already checked in."
)
WORKED_FULL = f"{WORKED} You can request the half day that you did not work."
WORKED_HALF = (
    "You have attendance on 01/12/2027. You cannot request time off for a half day in "
    "which you already worked."
)


def at(hour, day=TODAY):
    """The naive UTC time of an hour such as 11.5 in Cairo."""
    local = datetime.combine(day, datetime.min.time()) + timedelta(hours=hour)
    return CAIRO.localize(local).astimezone(pytz.utc).replace(tzinfo=None)


class HpeAttendedCommon(HpeLeaveCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.employee_a.tz = "Africa/Cairo"
        cls.employee = cls.employee_a.with_user(cls.user_a)

    def _attend(self, start, stop=None, day=TODAY, employee=None, **values):
        return self.env["hr.attendance"].create(
            {
                "employee_id": (employee or self.employee_a).id,
                "check_in": at(start, day),
                "check_out": stop and at(stop, day),
                **values,
            }
        )

    def _ask(self, leave_type, start=TODAY, end=TODAY):
        return self.employee._hpe_leave_create(self._hpe_values(leave_type, start, end))

    def _ask_half(self, period):
        return self.employee._hpe_leave_create(
            {
                "holiday_status_id": str(self.type_half.id),
                "leave_length": "half",
                "half_day_date": TODAY.isoformat(),
                "half_day_period": period,
            }
        )

    def assertRefused(self, message, method, *args):
        with self.assertRaises(HpeUserError) as caught:
            method(*args)
        self.assertEqual(str(caught.exception), message)


@tagged("post_install", "-at_install")
class TestAttendedDays(HpeAttendedCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if "hr.attendance" not in cls.env:
            raise SkipTest("needs hr_attendance")

    def test_full_day_refused_after_a_check_in(self):
        self._attend(8)
        with freeze_time(at(9)):
            self.assertRefused(WORKED, self._ask, self.type_free)
            self.assertRefused(WORKED_FULL, self._ask, self.type_half)
            # Also as one day of a longer request
            week = (self.type_free, TODAY, TODAY + timedelta(days=2))
            self.assertRefused(WORKED, self._ask, *week)
            self.assertTrue(self._ask(self.type_free, *[TODAY + timedelta(days=1)] * 2))

    def test_second_half_before_it_begins(self):
        self._attend(8)
        with freeze_time(at(11)):
            self.assertRefused(WORKED_HALF, self._ask_half, "am")
            self.assertTrue(self._ask_half("pm"))

    def test_second_half_after_it_began(self):
        self._attend(8)
        with freeze_time(at(14)):
            self.assertRefused(WORKED_HALF, self._ask_half, "pm")

    def test_first_half_for_somebody_who_came_at_noon(self):
        # A few minutes inside the other half are no work in it
        self._attend(11.9)
        with freeze_time(at(14)):
            self.assertTrue(self._ask_half("am"))

    def test_half_after_the_check_out(self):
        self._attend(8, 11.5)
        with freeze_time(at(13.5)):
            self.assertTrue(self._ask_half("pm"))

    def test_what_is_no_work(self):
        self._attend(8, 8.01, in_mode="technical", out_mode="technical")
        self._attend(8, 16, employee=self.employee_b)
        with freeze_time(at(13.5)):
            self.assertTrue(self._ask(self.type_free))

    def test_forgotten_check_out_does_not_reach_later_days(self):
        self._attend(8, day=TODAY - timedelta(days=1))
        with freeze_time(at(9)):
            self.assertTrue(self._ask(self.type_free))

    def test_authorization_is_not_concerned(self):
        # Nobody checks out for an authorization
        self._attend(8)
        leave = self._hpe_make_leave(
            self.employee_a,
            self.type_hours,
            TODAY,
            TODAY,
            request_hour_from=13,
            request_hour_to=15,
        )
        with freeze_time(at(16)):
            self.assertFalse(leave.hpe_attendance_warning)

    def test_warning_for_hr(self):
        leave = self._hpe_make_leave(self.employee_a, self.type_free, TODAY, TODAY)
        self.assertFalse(leave.hpe_attendance_warning)
        self._attend(8, 16)
        leave.invalidate_recordset(["hpe_attendance_warning"])
        warning = (
            "The employee has attendance on 01/12/2027. If you approve this request, "
            "the same time counts as work and as time off."
        )
        self.assertEqual(leave.hpe_attendance_warning, warning)
        with Form(leave, "hr_holidays.hr_leave_view_form_manager") as form:
            self.assertEqual(form.hpe_attendance_warning, warning)
        # HR decides: the approval is not blocked, and then the warning is over
        leave._action_validate(check_state=False)
        self.assertFalse(leave.hpe_attendance_warning)
        self.assertFalse(leave.hpe_attendance_label)

    def test_label_in_the_list_and_on_the_cards(self):
        """There a request is approved without opening it; one query for all rows."""
        day = timedelta(days=1)
        worked = self._hpe_make_leave(self.employee_a, self.type_free, TODAY, TODAY)
        free = self._hpe_make_leave(
            self.employee_a, self.type_free, TODAY + day, TODAY + day
        )
        other = self._hpe_make_leave(self.employee_b, self.type_free, TODAY, TODAY)
        self._attend(8, 16)
        leaves = worked | free | other
        leaves.invalidate_recordset()
        attendances = type(self.env["hr.attendance"])
        with patch.object(
            attendances, "search", autospec=True, side_effect=attendances.search
        ) as search:
            labels = leaves.mapped(lambda leave: leave.hpe_attendance_label)
        self.assertEqual(labels, ["Has attendance", False, False])
        self.assertEqual(search.call_count, 1)
        for view_type, view in (
            ("list", "hr_holidays.hr_leave_view_tree"),
            ("kanban", "hr_holidays.hr_leave_view_kanban"),
        ):
            with self.subTest(view=view_type):
                arch = self.env["hr.leave"].get_view(self.env.ref(view).id, view_type)
                self.assertIn('name="hpe_attendance_label"', arch["arch"])


@tagged("post_install", "-at_install")
class TestAuthorizationNotice(HpeAttendedCommon):
    AHEAD = "An authorization must be asked for at least 1 hour before it starts. "

    def _send(self, start, end, day=TODAY):
        return self.employee._hpe_leave_create(
            {
                "request_date_from": day.isoformat(),
                "request_hour_from": str(start),
                "request_hour_to": str(end),
            },
            authorization=True,
        )

    def test_one_hour_ahead(self):
        with freeze_time(at(10)):
            message = f"{self.AHEAD}The first one can start at 11:00."
            self.assertRefused(message, self._send, 10.5, 11.5)
            self.assertTrue(self._send(11, 12))

    def test_next_half_hour_is_offered(self):
        with freeze_time(at(10) + timedelta(minutes=1)):
            message = f"{self.AHEAD}The first one can start at 11:30."
            self.assertRefused(message, self._send, 11, 12)

    def test_too_late_for_today(self):
        with freeze_time(at(15.5)):
            message = (
                f"{self.AHEAD}It is too late for today: please choose another day or "
                "contact HR."
            )
            self.assertRefused(message, self._send, 16, 17)
            self.assertTrue(self._send(8, 10, TODAY + timedelta(days=1)))

    def test_past(self):
        message = (
            "An authorization cannot start in the past. For an earlier time, please "
            "contact HR."
        )
        with freeze_time(at(10)):
            self.assertRefused(message, self._send, 8, 9)
            self.assertRefused(message, self._send, 8, 9, TODAY - timedelta(days=1))

    def test_company_setting(self):
        self.company_a.hpe_authorization_notice_hours = 0
        with freeze_time(at(10)):
            self.assertTrue(self._send(10, 11))
        self.company_a.hpe_authorization_notice_hours = 24
        with freeze_time(at(10)):
            with self.assertRaises(HpeUserError) as caught:
                self._send(8, 9, TODAY + timedelta(days=1))
            self.assertIn("01/13/2027, 10:00", str(caught.exception))
        for hours in (-1, 25):
            with (
                self.subTest(hours=hours),
                mute_logger("odoo.sql_db"),
                self.assertRaisesRegex(
                    CheckViolation, "hpe_authorization_notice_check"
                ),
                self.env.cr.savepoint(),
            ):
                self.company_a.hpe_authorization_notice_hours = hours
                self.env.flush_all()
            self.company_a.invalidate_recordset()

    def test_form_and_preview_say_it(self):
        with freeze_time(at(10)):
            values = self.employee._hpe_authorization_form_values()
            self.assertEqual(
                values["notice_text"], "Ask for it at least 1 hour before it starts."
            )
            preview = self.employee._hpe_leave_preview(
                {
                    "request_date_from": TODAY.isoformat(),
                    "request_hour_from": "10.5",
                    "request_hour_to": "11.5",
                },
                authorization=True,
            )
            self.assertFalse(preview["ok"])
            self.assertIn("11:00", preview["message"])
        self.company_a.hpe_authorization_notice_hours = 0
        values = self.employee._hpe_authorization_form_values()
        self.assertEqual(values["notice_text"], "")
