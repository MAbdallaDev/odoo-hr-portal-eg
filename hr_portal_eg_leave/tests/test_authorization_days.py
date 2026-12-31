"""Authorizations are for the next days, and one without an answer is closed.

The clock stands on Tuesday 12 January 2027 in Cairo; the schedule of the fixtures is
08:00 - 12:00 and 13:00 - 17:00.
"""

from datetime import date

from freezegun import freeze_time
from psycopg2.errors import CheckViolation

from odoo.tests import tagged
from odoo.tools import mute_logger

from odoo.addons.hr_portal_eg.tools.validation import HpeUserError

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
            "You can request an authorization for today or tomorrow only. For a later "
            "day, please request time off."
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

    def test_words_for_the_next_working_day(self):
        text = (
            "You can request an authorization until the next working day only, {}. For "
            "a later day, please request time off."
        )
        for moment, day in (
            # Before a weekend, on a day off, and too late for today
            (at(9, date(2027, 1, 15)), "Monday 18 January"),
            (at(9, date(2027, 1, 17)), "Monday 18 January"),
            (at(18), "Wednesday 13 January"),
        ):
            with self.subTest(moment=moment), freeze_time(moment):
                self.assertEqual(
                    self.employee._hpe_authorization_days_text(), text.format(day)
                )
        self.company_a.hpe_authorization_days_ahead = 2
        self.assertIn("until 01/14/2027.", self.employee._hpe_authorization_days_text())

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

    def _hours(self, start, end, day=TODAY):
        posted = {
            "request_date_from": day.isoformat(),
            "request_hour_from": str(start),
            "request_hour_to": str(end),
        }
        return self.employee._hpe_leave_create(posted, authorization=True)

    def test_one_authorization_a_day(self):
        self._hours(10.0, 12.0)
        text = (
            "You already have an authorization on 01/12/2027 from 10:00 to 12:00 "
            "(Pending). Only one authorization a day is possible."
        )
        self.assertRefused(text, self._hours, 13.0, 14.0)
        self.assertTrue(self._hours(13.0, 16.0, day=date(2027, 1, 13)))
        own = self.env["hr.leave"].search(
            [
                ("employee_id", "=", self.employee_a.id),
                ("request_date_from", "=", TODAY),
            ]
        )
        own.action_refuse()
        self.assertTrue(self._hours(13.0, 14.0))

    def test_used_authorization_cannot_be_cancelled(self):
        leave = self._hpe_make_leave(
            self.employee_a,
            self.type_hours,
            TODAY,
            TODAY,
            state="validate",
            request_hour_from=10,
            request_hour_to=12,
        )
        with freeze_time(at(10)):
            self.assertIs(
                self.employee._hpe_leave_detail_values(leave.id)["can_cancel"], False
            )
            with self.assertRaises(HpeUserError):
                self.employee._hpe_leave_cancel(leave.id)
        self.assertEqual(leave.state, "validate")
        self.assertIs(self.employee._hpe_leave_cancel(leave.id), True)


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

    def test_closed_after_its_day(self):
        leave = self._authorization()
        self._close_at(23.9)
        self.assertEqual(leave.state, "confirm")
        self._close_at(24)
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
        self._close_at(24)
        self.assertEqual(left(), 8)

    def _days_off(self, leave_type=None, end=TODAY, **values):
        self.employee_b.tz = "Africa/Cairo"
        leave = self._hpe_make_leave(
            self.employee_b, leave_type or self.type_free, TODAY, end, **values
        )
        self.env.flush_all()
        self.env.cr.execute(
            "UPDATE hr_leave SET create_date = %s WHERE id = %s",
            [at(8), leave.id],
        )
        leave.invalidate_recordset(["create_date"])
        return leave

    def test_time_off_is_closed_after_its_last_day(self):
        one = self._days_off()
        self._close_at(23)
        self.assertEqual(one.state, "confirm")
        self._close_at(24)
        self.assertEqual((one.state, one.hpe_closed_unanswered), ("cancel", True))
        two = self._days_off(end=date(2027, 1, 14))
        self._close_at(48)
        self.assertEqual(two.state, "confirm")
        self._close_at(72)
        self.assertEqual(two.state, "cancel")

    def test_others_are_left_alone(self):
        approved = self._authorization(state="validate", start=8)
        self.type_half.hpe_past_days = 7
        sick = self._days_off(self.type_half)
        self._close_at(24)
        self.assertEqual((approved.state, sick.state), ("validate", "confirm"))
        sick.action_refuse()
        native = self._days_off(self.type_hidden)
        self._close_at(24)
        self.assertEqual(native.state, "confirm")

    def test_first_approval_waits_for_the_second(self):
        leave = self._days_off(state="validate1")
        self._close_at(48)
        self.assertEqual(leave.state, "validate1")

    def test_old_and_later_entered_requests_are_left_alone(self):
        old = self._days_off()
        self._close_at(24 * 9)
        self.assertEqual(old.state, "confirm")
        # HR enters a day that has passed: created after it
        self.env.cr.execute(
            "UPDATE hr_leave SET create_date = %s WHERE id = %s", [at(26), old.id]
        )
        old.invalidate_recordset(["create_date"])
        self._close_at(27)
        self.assertEqual(old.state, "confirm")

    def test_cancelled_by_the_employee_keeps_its_name(self):
        leave = self._authorization(state="cancel")
        row = self.employee._hpe_leave_row(leave.sudo())
        self.assertEqual(row["status_label"], "Cancelled")

    def test_job_is_registered(self):
        cron = self.env.ref("hr_portal_eg_leave.ir_cron_hpe_close_unanswered")
        self.assertTrue(cron.active)
        cron.method_direct_trigger()
