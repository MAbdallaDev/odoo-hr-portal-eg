"""Authorizations are for the next days, and one without an answer is closed.

The clock stands on Tuesday 12 January 2027 in Cairo; the schedule of the fixtures is
08:00 - 12:00 and 13:00 - 17:00.
"""

from datetime import date

from freezegun import freeze_time
from psycopg2.errors import CheckViolation

from odoo.tests import tagged
from odoo.tools import mute_logger

from .test_attended_days import TODAY, HpeAttendedCommon, at

CLOSED = "Closed without an answer"


@tagged("post_install", "-at_install", "hpe_security")
@freeze_time(at(9))
class TestAuthorizationDays(HpeAttendedCommon):
    hpe_real_last_day = True

    def _posted(self, day):
        return {
            "request_date_from": day.isoformat(),
            "request_hour_from": "13.0",
            "request_hour_to": "15.0",
        }

    def _authorize(self, day):
        return self.employee._hpe_leave_create(self._posted(day), authorization=True)

    def _last_day(self, hour=9, day=TODAY):
        with freeze_time(at(hour, day)):
            return self.employee._hpe_authorization_last_day()

    def test_today_and_the_next_working_day(self):
        tomorrow = date(2027, 1, 13)
        text = (
            "You can request an authorization until 01/13/2027. For a later day, "
            "please request time off."
        )
        values = self.employee._hpe_authorization_form_values()
        self.assertEqual(
            (values["first_day"], values["last_day"], values["days_text"]),
            ("2027-01-12", "2027-01-13", text),
        )
        for day in (date(2027, 1, 14), date(2027, 3, 10)):
            with self.subTest(day=day):
                self.assertRefused(text, self._authorize, day)
                self.assertEqual(
                    self.employee._hpe_leave_preview(
                        self._posted(day), authorization=True
                    ),
                    {"ok": False, "message": text},
                )
        for day in (TODAY, tomorrow):
            with self.subTest(day=day):
                self.assertTrue(self._authorize(day))

    def test_days_without_work_are_not_counted(self):
        friday, monday = date(2027, 1, 15), date(2027, 1, 18)
        self.assertEqual(self._last_day(day=friday), monday)
        self.assertEqual(self._last_day(day=date(2027, 1, 16)), monday)
        self.env["resource.calendar.leaves"].create(
            {
                "name": "HPE Public Holiday",
                "calendar_id": self.employee_a.resource_calendar_id.id,
                "company_id": self.company_a.id,
                "date_from": at(0, monday),
                "date_to": at(23.9, monday),
            }
        )
        self.assertEqual(self._last_day(day=friday), date(2027, 1, 19))

    def test_company_number(self):
        self.company_a.hpe_authorization_days_ahead = 0
        self.assertEqual(self._last_day(), TODAY)
        text = (
            "You can request an authorization for today only. For a later day, please "
            "request time off."
        )
        self.assertEqual(self.employee._hpe_authorization_days_text(), text)
        self.assertRefused(text, self._authorize, date(2027, 1, 13))
        # Too late for today: the form still has one day, and the server says why
        with freeze_time(at(16.5)):
            values = self.employee._hpe_authorization_form_values()
        self.assertEqual(values["first_day"], values["last_day"])
        self.company_a.hpe_authorization_days_ahead = 5
        self.assertEqual(self._last_day(), date(2027, 1, 19))

    def test_number_is_checked(self):
        for number in (-1, 21):
            with (
                self.subTest(number=number),
                self.assertRaises(CheckViolation),
                mute_logger("odoo.sql_db"),
                self.cr.savepoint(),
            ):
                self.company_a.hpe_authorization_days_ahead = number

    def test_time_off_of_a_later_month_stays_possible(self):
        day = date(2027, 3, 10)
        self.assertTrue(self._ask(self.type_free, day, day))


@tagged("post_install", "-at_install", "hpe_security")
class TestCloseUnanswered(HpeAttendedCommon):
    def _authorization(self, state="confirm", start=13):
        return self._hpe_make_leave(
            self.employee_a,
            self.type_hours,
            TODAY,
            TODAY,
            state=state,
            request_hour_from=start,
            request_hour_to=start + 2,
        )

    def _close_at(self, hour):
        with freeze_time(at(hour)):
            self.env["hr.leave"]._cron_hpe_close_unanswered()

    def test_closed_one_hour_after_the_start(self):
        leave = self._authorization()
        self._close_at(13.9)
        self.assertEqual(leave.state, "confirm")
        self._close_at(14)
        self.assertEqual((leave.state, leave.hpe_closed_unanswered), ("cancel", True))
        row = self.employee._hpe_leave_row(leave.sudo())
        self.assertEqual((row["status_label"], row["state_label"]), (CLOSED, CLOSED))
        self.assertTrue(
            leave.message_ids.filtered(lambda m: "Nobody approved it" in m.body)
        )

    def test_hours_come_back(self):
        self.type_hours.requires_allocation = True
        self._hpe_allocate(self.employee_a, self.type_hours, 1)
        self._authorization()

        def left():
            with freeze_time(at(15)):
                return self.employee._hpe_authorization_left(
                    self.type_hours.sudo(), TODAY
                )["amount"]

        self.assertEqual(left(), 6)
        self._close_at(14)
        self.assertEqual(left(), 8)

    def test_others_are_left_alone(self):
        approved = self._authorization(state="validate", start=8)
        day_off = self._hpe_make_leave(
            self.employee_b, self.type_free, TODAY, TODAY, state="confirm"
        )
        self._close_at(17)
        self.assertEqual((approved.state, day_off.state), ("validate", "confirm"))

    def test_cancelled_by_the_employee_keeps_its_name(self):
        leave = self._authorization(state="cancel")
        row = self.employee._hpe_leave_row(leave.sudo())
        self.assertEqual(row["status_label"], "Cancelled")

    def test_job_is_registered(self):
        cron = self.env.ref("hr_portal_eg_leave.ir_cron_hpe_close_unanswered")
        self.assertTrue(cron.active)
        cron.method_direct_trigger()
