"""HR sees at a glance that a request is for days that had passed.

The clock stands on Tuesday 12 January 2027 in Cairo.
"""

from datetime import timedelta

from freezegun import freeze_time
from lxml import etree

from odoo.tests import Form, tagged

from .test_attended_days import TODAY, HpeAttendedCommon, at

DAY = timedelta(days=1)


@tagged("post_install", "-at_install")
class TestPastLabel(HpeAttendedCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # The approver of the employee, without any other right on time off
        cls.approver = cls.user_internal_plain
        cls.employee_a.leave_manager_id = cls.approver

    def _leave(self, start, end, requested=None, state="confirm"):
        leave = self._hpe_make_leave(
            self.employee_a, self.type_free, start, end, state=state
        )
        # The database gives the time of the transaction, not that of the test
        self.env.cr.execute(
            "UPDATE hr_leave SET create_date = %s WHERE id = %s",
            (requested or at(9), leave.id),
        )
        leave.invalidate_recordset()
        return leave.with_user(self.approver)

    def test_label(self):
        for start, end, expected in (
            (TODAY - 2 * DAY, TODAY - DAY, "Past days"),
            (TODAY - DAY, TODAY + 3 * DAY, "Past days"),
            (TODAY + 6 * DAY, TODAY + 7 * DAY, False),
        ):
            with self.subTest(start=start):
                leave = self._leave(start, end)
                self.assertEqual(leave.hpe_past_label, expected)
                self.assertEqual(bool(leave.hpe_past_warning), bool(expected))
                leave.sudo().action_refuse()
        self.assertFalse(self._leave(TODAY, TODAY).hpe_past_label)

    def test_day_of_the_employee(self):
        # 00:30 on Wednesday in the schedule of the employee is still Tuesday in UTC
        self.employee_a.resource_calendar_id = (
            self.employee_a.resource_calendar_id.copy({"tz": "Africa/Cairo"})
        )
        leave = self._leave(TODAY, TODAY, requested=at(24.5))
        self.assertEqual(leave.hpe_past_label, "Past days")

    def test_waiting_does_not_make_it_past(self):
        leave = self._leave(TODAY, TODAY)
        with freeze_time(at(9, TODAY + 5 * DAY)):
            leave.invalidate_recordset()
            self.assertFalse(leave.hpe_past_label)

    def test_form_list_and_cards(self):
        leave = self._leave(TODAY - 2 * DAY, TODAY - DAY)
        with Form(leave, "hr_holidays.hr_leave_view_form_manager") as form:
            self.assertEqual(
                form.hpe_past_warning,
                "This request is for past days: it was made on 01/12/2027 for "
                "01/10/2027 to 01/11/2027. Please check the dates before you approve "
                "it.",
            )
        leave.sudo().action_refuse()
        self.assertEqual(
            self._leave(TODAY - DAY, TODAY - DAY).hpe_past_warning,
            "This request is for a past day: it was made on 01/12/2027 for "
            "01/11/2027. Please check the date before you approve it.",
        )
        for view_type, view in (
            ("list", "hr_holidays.hr_leave_view_tree"),
            ("kanban", "hr_holidays.hr_leave_view_kanban"),
        ):
            with self.subTest(view=view_type):
                arch = self.env["hr.leave"].get_view(self.env.ref(view).id, view_type)
                found = etree.fromstring(arch["arch"]).xpath(
                    "//field[@name='hpe_past_label']"
                )
                self.assertTrue(found)
