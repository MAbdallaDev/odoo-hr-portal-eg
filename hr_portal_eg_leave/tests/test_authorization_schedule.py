"""The hours of a month stay the same when the working hours change (G-L1-152).

The quota is the one of the quickstart: 8 hours a month, never more than 8. The schedule
has 8 hours a day until HR changes it with the window "Change Working Hours". The clock
stands on Tuesday 12 January 2027; Ramadan 2027 is from 8 February to 9 March.
"""

from contextlib import contextmanager
from datetime import date

from freezegun import freeze_time

from odoo import Command, fields
from odoo.tests import Form, tagged
from odoo.tools import date_utils

from odoo.addons.hr_portal_eg.tools.validation import HpeUserError

from .common import HpeLeaveCommon
from .test_authorization import TOO_LONG

NOW = "2027-01-12 10:00:00"
CHANGE = date(2027, 1, 18)
RAMADAN = (date(2027, 2, 8), date(2027, 3, 9))
SUNDAY_TO_THURSDAY = (6, 0, 1, 2, 3)


@tagged("post_install", "-at_install", "hpe_security")
@freeze_time(NOW)
class TestAuthorizationSchedule(HpeLeaveCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.type_hours.requires_allocation = True
        # With Attendances installed, an employee with an approved allocation in hours
        # gets a new schedule only from an Officer of Time Off (G-L1-152)
        cls.hr_user = cls._hpe_new_user(
            "hpe_hr",
            "hr_portal_eg.group_hpe_manager,hr_holidays.group_hr_holidays_user",
        )
        cls.day_8 = cls._calendar("HPE 8 hours", 9, 17)
        cls.day_6 = cls._calendar("HPE Ramadan", 9, 15)
        cls.day_12 = cls._calendar("HPE Shift", 8, 20)
        cls.day_24 = cls._calendar("HPE Any time", 0, 24, days=range(7))
        for employee in (cls.employee_a, cls.employee_b):
            employee.version_id.write(
                {
                    "contract_date_start": date(2026, 1, 1),
                    "date_version": date(2026, 1, 1),
                    "resource_calendar_id": cls.day_8.id,
                }
            )

    def setUp(self):
        super().setUp()
        self.employee = self.employee_a.with_user(self.user_a)

    @classmethod
    def _calendar(cls, name, start, end, days=SUNDAY_TO_THURSDAY):
        return cls.env["resource.calendar"].create(
            {
                "name": name,
                "company_id": cls.company_a.id,
                "tz": "Africa/Cairo",
                "attendance_ids": [
                    Command.clear(),
                    *(
                        Command.create(
                            {
                                "name": name,
                                "dayofweek": str(day),
                                "hour_from": start,
                                "hour_to": end,
                                "day_period": "morning",
                            }
                        )
                        for day in days
                    ),
                ],
            }
        )

    @contextmanager
    def _undone(self, **params):
        """A subtest that leaves nothing behind."""
        with self.subTest(**params), self.env.cr.savepoint() as savepoint:
            yield
            savepoint.rollback()
            self.env.invalidate_all()

    def _quota(self, today=NOW):
        """The quota as HR sets it up on this day: from the month before."""
        with freeze_time(today):
            return self._hpe_quota(self.employee_a, self.type_hours)

    def _change(self, calendar, first=CHANGE, last=False):
        """The window of HR, for everybody in the company."""
        wizard = (
            self.env["hr.schedule.change.wizard"]
            .with_user(self.hr_user)
            .create({"calendar_id": calendar.id, "date_from": first, "date_to": last})
        )
        wizard.action_apply()
        self.assertNotIn("please check", wizard.result)
        self.assertNotIn("Changed employees: 0", wizard.result)

    def _left(self, day=None):
        """The hours on the portal; the screens of Odoo must have the same number."""
        self.env.flush_all()
        self.env.invalidate_all()
        day = day or fields.Date.today()
        left = self.employee._hpe_authorization_left(self.type_hours.sudo(), day)
        # Odoo leaves requests after the asked day out, as the portal knows (D29)
        last = date_utils.end_of(day, "month")
        data = self.type_hours.get_allocation_data(self.employee_a, last)
        [(_name, native, _requires, _type_id)] = data[self.employee_a]
        self.assertAlmostEqual(left["amount"], native["virtual_remaining_leaves"], 2)
        return round(left["amount"], 2)

    def _book(self, day, hours, start=9, state="validate"):
        return self._hpe_make_leave(
            self.employee_a,
            self.type_hours,
            day,
            day,
            state=state,
            request_hour_from=start,
            request_hour_to=start + hours,
        )

    def _send(self, day, hours, start=9):
        return self.employee._hpe_leave_create(
            {
                "request_date_from": day.isoformat(),
                "request_hour_from": str(start),
                "request_hour_to": str(start + hours),
            },
            authorization=True,
        )

    def assertMonths(self, expected):
        """Run Odoo's daily job on the first of each month of 2027, then compare."""
        found = {}
        for month in expected:
            with freeze_time(date(2027, month, 1)):
                self.env["hr.leave.allocation"]._update_accrual()
                found[month] = self._left()
        self.assertEqual(found, expected)

    # One test for each kind of change

    def test_hours_per_day_of_the_schedules(self):
        schedules = self.day_6 | self.day_8 | self.day_12 | self.day_24
        self.assertEqual(schedules.mapped("hours_per_day"), [6, 8, 12, 24])

    def test_no_change(self):
        self._quota()
        self.assertEqual(self._left(), 8)
        self.assertMonths({2: 8, 3: 8, 4: 8})

    def test_every_hour_of_the_day(self):
        self._quota()
        self._change(self.day_24)
        self.assertEqual(self._left(), 8)
        self.assertMonths({2: 8, 3: 8, 4: 8})

    def test_ramadan(self):
        self._quota()
        self._change(self.day_6, *RAMADAN)
        self.assertEqual(self._left(), 8)
        self.assertMonths({2: 8, 3: 8, 4: 8, 5: 8})

    def test_quota_that_starts_in_ramadan(self):
        self._change(self.day_6, date(2027, 2, 1), RAMADAN[1])
        self._quota("2027-03-15")
        with freeze_time("2027-03-15"):
            self.assertEqual(self._left(), 8)
        self.assertMonths({4: 8, 5: 8, 6: 8})

    def test_longer_shift(self):
        self._quota()
        self._change(self.day_12)
        self.assertEqual(self._left(), 8)
        self.assertMonths({2: 8, 3: 8, 4: 8})

    def test_no_schedule(self):
        """Odoo counts 24 hours a day for a fully flexible employee."""
        self._quota()
        version = self.employee_a.create_version({"date_version": CHANGE})
        version.resource_calendar_id = False
        self.assertMonths({2: 8, 3: 8, 4: 8})

    def test_schedule_edited_in_place(self):
        """HR may change the lines of the schedule instead of using the window."""
        self._quota()
        for month in (1, 2, 3):
            self._use_six_hours(month)
        self.day_8.attendance_ids.write({"hour_to": 15})
        self.assertEqual(self.day_8.hours_per_day, 6)
        self.assertMonths({4: 8, 5: 8})
        self.day_8.attendance_ids.write({"hour_to": 21})
        self.assertMonths({6: 8, 7: 8})

    def test_change_entered_after_its_first_day(self):
        """The first day of the allocation gets another schedule later."""
        for calendar in (self.day_6, self.day_12):
            with self._undone(hours=calendar.hours_per_day):
                self._quota()
                self._book(date(2027, 1, 13), 3)
                self._change(calendar, date(2026, 12, 1))
                self.assertEqual(self._left(), 5)
                self.assertMonths({2: 8, 3: 8})

    # Hours that were used

    def _use_six_hours(self, month):
        with freeze_time(date(2027, month, 1)):
            self.env["hr.leave.allocation"]._update_accrual()
            for day in (10, 11) if month == 3 else (13, 14) if month == 1 else (9, 10):
                self._book(date(2027, month, day), 3)
            self.assertEqual(self._left(), 2)

    def test_used_before_and_after_the_change(self):
        for calendar in (self.day_6, self.day_12, self.day_24):
            with self._undone(hours=calendar.hours_per_day):
                self._quota()
                self._book(date(2027, 1, 13), 3)
                self._change(calendar)
                self.assertEqual(self._left(), 5)
                after = self._book(date(2027, 1, 20), 3, state="confirm")
                self.assertEqual(self._left(), 2)
                after._action_validate(check_state=False)
                self.assertEqual(self._left(), 2)
                self.assertMonths({2: 8, 3: 8})

    def test_many_hours_used_before_the_change(self):
        """Odoo's total holds every hour since the start: none of them comes back."""
        self._quota()
        for month in (1, 2, 3):
            self._use_six_hours(month)
        self._change(self.day_24, date(2027, 3, 20))
        self.assertMonths({4: 8, 5: 8})
        self._change(self.day_6, date(2027, 5, 20))
        self.assertMonths({6: 8, 7: 8})

    def test_later_month(self):
        """A request for a month that has not begun: the change is already known."""
        self._quota()
        self._change(self.day_6, *RAMADAN)
        self.assertEqual(self._left(date(2027, 3, 3)), 8)
        self.assertEqual(self._left(date(2027, 4, 7)), 8)
        self._book(date(2027, 3, 3), 3, state="confirm")
        self.assertEqual(self._left(date(2027, 3, 3)), 5)
        self._change(self.day_24, date(2027, 4, 1))
        self.assertEqual(self._left(date(2027, 5, 5)), 5)

    # The limit

    def test_limit_in_ramadan(self):
        self._quota()
        self._change(self.day_6, *RAMADAN)
        with freeze_time("2027-03-01 06:00:00"):
            self.env["hr.leave.allocation"]._update_accrual()
            self._send(date(2027, 3, 1), 3)
            self._send(date(2027, 3, 2), 3)
            self.assertEqual(self._left(), 2)
            self.assertRefused(date(2027, 3, 3), 2.5, "Left this month: 2 hours.")
            self.assertTrue(self._send(date(2027, 3, 3), 2))
            self.assertRefused(date(2027, 3, 4), 1, "Left this month: 0 hours.")

    def test_limit_to_the_minute(self):
        """3 hours when 3 are left, and when one minute less is left."""
        for calendar in (self.day_6, self.day_12, self.day_24):
            for booked, left in ((2, None), (2 + 1 / 60, "2:59 hours")):
                with self._undone(hours=calendar.hours_per_day, left=left):
                    self._quota()
                    self._change(calendar)
                    with freeze_time("2027-02-01 06:00:00"):
                        self.env["hr.leave.allocation"]._update_accrual()
                        self._book(date(2027, 2, 2), 3)
                        self._book(date(2027, 2, 3), booked)
                        if left:
                            text = f"Left this month: {left}."
                            self.assertRefused(date(2027, 2, 4), 3, text)
                        else:
                            self.assertTrue(self._send(date(2027, 2, 4), 3))
                            self.assertEqual(self._left(), 0)

    def assertRefused(self, day, hours, left):
        with self.assertRaises(HpeUserError) as caught:
            self._send(day, hours)
        self.assertEqual(str(caught.exception), TOO_LONG.format(left=left))

    # A wrong number from before the fix

    def test_wrong_balance_is_right_in_the_next_month(self):
        for hours in (8 / 3, 32 / 3):
            with self._undone(hours=hours):
                self._quota().number_of_days = hours / 8
                self.assertEqual(self._left(), round(hours, 2))
                self.assertMonths({2: 8})

    def test_wrong_balance_after_many_used_hours(self):
        """More hours used than the wrong total: one month is not enough, HR helps."""
        allocation = self._quota()
        for month in (1, 2):
            self._use_six_hours(month)
        self.assertMonths({3: 8})
        self.assertEqual(allocation.number_of_hours_display, 20)
        allocation.number_of_days = 20 / 24
        with self._undone(correction=False):
            self.assertMonths({4: 2.67, 5: 8})
        view = "hr_holidays.hr_leave_allocation_view_form_manager"
        with freeze_time(date(2027, 3, 2)):
            self.assertEqual(self._left(), 0)
            with Form(allocation.with_user(self.hr_user), view=view) as form:
                form.number_of_hours_display = 12 + 8
            self.assertEqual(self._left(), 8)
        self.assertMonths({4: 8, 5: 8})

    # What stays with Odoo

    def test_other_allocations_of_the_employee(self):
        """Each allocation counts with its own first day."""
        self._change(self.day_6, *RAMADAN)
        in_ramadan = self._quota("2027-03-15")
        before = self._quota()
        self.type_hours_other.requires_allocation = True
        fixed = self._hpe_allocate(self.employee_a, self.type_hours_other, 2)
        in_ramadan.date_from = date(2027, 2, 10)
        self.assertEqual(fixed.number_of_hours_display, 16)
        for month in (4, 5):
            with self.subTest(month=month), freeze_time(date(2027, month, 1)):
                (in_ramadan | before)._process_accrual_plans()
                self.env.flush_all()
                self.env.invalidate_all()
                for allocation in (in_ramadan, before):
                    self.assertAlmostEqual(allocation.number_of_hours_display, 8, 2)
                self.assertEqual(fixed.number_of_hours_display, 16)
                self.assertEqual(fixed.number_of_days, 2)

    def test_balances_in_days_stay_as_in_odoo(self):
        """No change for a type in days, not even with a plan in hours."""
        self.type_half.requires_allocation = True
        in_hours = self._hpe_quota(self.employee_a, self.type_half)
        in_days = self._hpe_quota(self.employee_b, self.type_half)
        in_days.accrual_plan_id.level_ids.write(
            {"added_value": 2, "added_value_type": "day", "maximum_leave": 2}
        )
        self.assertEqual(in_hours.number_of_days, 1)
        self._change(self.day_24)
        with freeze_time(date(2027, 2, 1)):
            (in_hours | in_days)._process_accrual_plans()
        self.assertAlmostEqual(in_hours.number_of_days, 8 / 24, 4)
        self.assertEqual(in_days.number_of_days, 2)

    def test_hours_with_a_plan_in_days(self):
        """One day a month stays one day, and the used hours count with its hours."""
        allocation = self._quota()
        allocation.accrual_plan_id.level_ids.write(
            {"added_value": 1, "added_value_type": "day", "maximum_leave": 1}
        )
        self._book(date(2027, 1, 13), 3)
        self._change(self.day_24)
        self.assertMonths({2: 8, 3: 8})
        self.assertEqual(allocation.number_of_days, 11 / 8)
        # Only a balance in hours keeps its hours when the schedule is edited
        self.day_8.attendance_ids.write({"hour_to": 15})
        allocation._hpe_keep_hours()
        self.assertEqual(allocation.number_of_days, 11 / 8)

    def test_context_of_a_client_is_ignored(self):
        self._change(self.day_24)
        for value in ("2026-01-01", 1, True):
            employee = self.employee_a.with_context(hpe_accrual_start=value)
            self.assertEqual(employee._get_hours_per_day(CHANGE), 24)
