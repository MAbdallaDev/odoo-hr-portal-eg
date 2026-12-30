"""Authorizations are for this month, and one that nobody approves in time is closed.

The clock stands on Tuesday 12 January 2027 in Cairo; the schedule of the fixtures is
08:00 - 12:00 and 13:00 - 17:00.
"""

from datetime import date

from freezegun import freeze_time

from odoo.tests import tagged

from odoo.addons.hr_portal_eg.tools.validation import HpeUserError

from .test_attended_days import TODAY, HpeAttendedCommon, at

MONTH = "You can request an authorization for this month only."
CLOSED = "Closed without an answer"


@tagged("post_install", "-at_install", "hpe_security")
@freeze_time(at(9))
class TestAuthorizationMonth(HpeAttendedCommon):
    hpe_this_month_only = True

    def _posted(self, day):
        return {
            "request_date_from": day.isoformat(),
            "request_hour_from": "13.0",
            "request_hour_to": "15.0",
        }

    def test_this_month_only(self):
        values = self.employee._hpe_authorization_form_values()
        self.assertEqual(values["last_day"], "2027-01-31")
        for day in (date(2027, 2, 1), date(2027, 3, 10)):
            with self.subTest(day=day):
                posted = self._posted(day)
                with self.assertRaises(HpeUserError) as caught:
                    self.employee._hpe_leave_create(posted, authorization=True)
                self.assertEqual(str(caught.exception), MONTH)
                self.assertEqual(
                    self.employee._hpe_leave_preview(posted, authorization=True),
                    {"ok": False, "message": MONTH},
                )
        last_working_day = self._posted(date(2027, 1, 29))
        self.assertTrue(
            self.employee._hpe_leave_create(last_working_day, authorization=True)
        )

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
