import io
from datetime import timedelta

from werkzeug.datastructures import FileStorage

from odoo.tests import tagged
from odoo.tools import date_utils
from odoo.tools.misc import format_date

from odoo.addons.hr_portal_eg.tools.validation import HpeUserError

from .common import HpeLeaveCommon

TYPE = "This time off type is not available."
DATE = "Please enter a valid date."
HOURS = "Please choose a start and end time. The end must be after the start."
LENGTH = "An authorization must be from 1 hour to 3 hours."
SCHEDULE = (
    "Please choose a working day and a time inside your working hours. "
    "For another time, please contact HR."
)
BALANCE = "You do not have enough balance for this time off type."
TOO_LONG = (
    "This authorization is longer than what is left. {left} "
    "You can request time off instead."
)


@tagged("post_install", "-at_install", "hpe_security")
class TestAuthorization(HpeLeaveCommon):
    """The schedule of the fixtures is 08:00 - 12:00 and 13:00 - 17:00."""

    def setUp(self):
        super().setUp()
        self.employee = self.employee_a.with_user(self.user_a)

    def _values(self, start, end, offset=0, **extra):
        return {
            "request_date_from": self._hpe_day(offset).isoformat(),
            "request_hour_from": str(start),
            "request_hour_to": str(end),
            **extra,
        }

    def _create(self, start, end, offset=0, upload=None, **extra):
        leave_id = self.employee._hpe_leave_create(
            self._values(start, end, offset, **extra),
            upload=upload,
            authorization=True,
        )
        return self.env["hr.leave"].browse(leave_id)

    def _next_month(self):
        """The offset of the first Monday of the next month."""
        next_month = date_utils.end_of(self.employee._hpe_today(), "month")
        first = next_month + timedelta(days=1)
        monday = first + timedelta(days=-first.weekday() % 7)
        return (monday - self._hpe_day(0)).days

    def _left_in_month(self, offset, amount):
        month = format_date(self.env, self._hpe_day(offset), date_format="LLLL yyyy")
        return f"Left in {month}: {amount}."

    def _leaves(self):
        return self.env["hr.leave"].search([("employee_id", "=", self.employee_a.id)])

    def assertRefused(self, message, *args, **extra):
        before = self._leaves()
        with self.assertRaises(HpeUserError) as caught:
            self._create(*args, **extra)
        self.assertEqual(str(caught.exception), message)
        self.assertEqual(self._leaves(), before)

    def test_type_from_setting(self):
        company = self.company_a
        leave_type = self.type_hours
        self.assertEqual(self.employee._hpe_authorization_type(), leave_type)
        for record, field, value in (
            (company, "hpe_authorization_type_id", False),
            (leave_type, "active", False),
            (leave_type, "hpe_portal_available", False),
            (leave_type, "company_id", self.company_b.id),
            (leave_type, "request_unit", "day"),
        ):
            with self.subTest(field=field):
                old = record[field]
                record[field] = value
                self.assertFalse(self.employee._hpe_authorization_type())
                self.assertIsNone(self.employee._hpe_authorization_form_values())
                self.assertRefused(TYPE, 9, 11)
                record[field] = old
        self.assertEqual(self.employee._hpe_authorization_type(), leave_type)

    def test_form_values(self):
        values = self.employee._hpe_authorization_form_values()
        options = values.pop("hour_options")
        self.assertEqual(options[0], {"value": "8.0", "label": "08:00"})
        self.assertEqual(options[1], {"value": "8.5", "label": "08:30"})
        self.assertEqual(options[-1], {"value": "17.0", "label": "17:00"})
        self.assertEqual(len(options), 19)
        self.assertEqual(
            values,
            {
                "work_start": "08:00",
                "work_end": "17:00",
                "min_hours": 1.0,
                "max_hours": 3.0,
                "length_text": "From 1 hour to 3 hours.",
                "notice_text": "Ask for it at least 1 hour before it starts.",
                "has_quota": False,
                "remaining_text": "",
                "left_text": "",
                "first_day": self.employee_a._hpe_authorization_open_from().isoformat(),
                "last_day": "9999-12-31",
                "days_text": "You can request an authorization until the next working "
                "day only, Friday 31 December. For a later day, please request time "
                "off.",
                "new_hours_text": "",
                "description_max": 1000,
            },
        )

    def test_working_hours(self):
        calendar = self.employee_a.resource_calendar_id
        lines = calendar.attendance_ids
        lines.filtered(lambda line: line.hour_from == 8).hour_from = 8.25
        lines.filtered(lambda line: line.hour_to == 17).hour_to = 16.75
        # Rounded inwards: 08:00 and 17:00 are outside this schedule.
        self.assertEqual(self.employee._hpe_working_hours(), (8.5, 16.5))
        lines.filtered(lambda line: line.hour_to == 16.75).hour_to = 24
        self.assertEqual(self.employee._hpe_working_hours(), (8.5, 23.5))
        calendar.flexible_hours = True
        self.assertEqual(self.employee._hpe_working_hours(), (0.0, 23.5))
        self.employee_a.resource_calendar_id = False
        self.assertEqual(self.employee._hpe_working_hours(), (0.0, 23.5))

    def test_create_two_hours(self):
        leave = self._create(9, 11, name="Bank")
        self.assertEqual(leave.employee_id, self.employee_a)
        self.assertEqual(leave.holiday_status_id, self.type_hours)
        self.assertEqual(leave.state, "confirm")
        self.assertEqual(leave.number_of_hours, 2.0)
        self.assertEqual(leave.request_date_from, self._hpe_day(0))
        self.assertEqual(leave.request_date_to, self._hpe_day(0))
        self.assertEqual((leave.request_hour_from, leave.request_hour_to), (9.0, 11.0))
        self.assertEqual(leave.private_name, "Bank")

    def test_length_limits(self):
        self.assertEqual(self._create(8, 9).number_of_hours, 1.0)
        self.assertEqual(self._create(13, 16, offset=1).number_of_hours, 3.0)
        self.assertRefused(LENGTH, 8, 8.5, offset=2)
        self.assertRefused(LENGTH, 8, 11.5, offset=2)

    def test_company_limits_used(self):
        self.company_a.hpe_authorization_max_hours = 2.5
        self.assertRefused("An authorization must be from 1 hour to 2:30 hours.", 9, 12)
        self.assertEqual(self._create(9, 11.5).number_of_hours, 2.5)

    def test_bad_hours(self):
        for start, end in (
            ("-1", "1"),
            ("22", "24"),
            ("abc", "10"),
            ("9.25", "11.25"),
            ("9", "10.25"),
            ("nan", "10"),
            (None, "10"),
            ("9", ""),
            ("11", "9"),
            ("9", "9"),
        ):
            with self.subTest(start=start, end=end):
                self.assertRefused(
                    HOURS, 0, 0, request_hour_from=start, request_hour_to=end
                )

    def test_bad_date_and_description(self):
        self.assertRefused(DATE, 9, 11, request_date_from="tomorrow")
        self.assertRefused(
            "The description is too long. The maximum is 1000 characters.",
            9,
            11,
            name="x" * 1001,
        )

    def test_outside_schedule_refused(self):
        for start, end in ((7, 9), (16, 18), (17, 18), (0, 2)):
            with self.subTest(start=start, end=end):
                self.assertRefused(SCHEDULE, start, end)

    def test_midnight_is_not_the_start_of_the_schedule(self):
        # Odoo reads an hour of 0.0 as "not given" and takes the schedule's hour.
        self.company_a.hpe_authorization_max_hours = 24
        for end in (9, 10, 16):
            with self.subTest(end=end):
                self.assertRefused(SCHEDULE, 0, end)

    def test_across_break_refused(self):
        self.assertRefused(SCHEDULE, 11, 14)

    def test_non_working_day_refused(self):
        self.assertRefused(SCHEDULE, 9, 11, offset=5)

    def test_second_schedule_not_considered(self):
        lines = self.employee_a.resource_calendar_id.attendance_ids
        lines.filtered(lambda line: line.hour_to == 17).hour_to = 16
        late = self.env["resource.calendar"].create(
            {
                "name": "HPE Late",
                "attendance_ids": [
                    (
                        0,
                        0,
                        {
                            "name": str(day),
                            "dayofweek": str(day),
                            "hour_from": hour_from,
                            "hour_to": hour_to,
                            "day_period": period,
                        },
                    )
                    for day in range(5)
                    for hour_from, hour_to, period in (
                        (10, 14, "morning"),
                        (14, 18, "afternoon"),
                    )
                ],
            }
        )
        self.employee_a.resource_calendar_id.hpe_second_calendar_id = late
        self.assertEqual(self.employee._hpe_working_hours(), (8.0, 16.0))
        self.assertRefused(SCHEDULE, 15, 17)

    def test_posted_type_ignored(self):
        leave = self._create(9, 11, holiday_status_id=str(self.type_paid.id))
        self.assertEqual(leave.holiday_status_id, self.type_hours)

    def test_posted_employee_ignored(self):
        leave = self._create(9, 11, employee_id=str(self.employee_b.id))
        self.assertEqual(leave.employee_id, self.employee_a)

    def test_upload_ignored(self):
        self.type_hours.support_document = True
        upload = FileStorage(io.BytesIO(b"no document"), filename="x.exe")
        leave = self._create(9, 11, upload=upload)
        self.assertFalse(leave.attachment_ids)
        self.assertTrue(self._create(14, 16, offset=1))

    def _overlap(self, status):
        day = format_date(self.env, self._hpe_day(0))
        hours = "from 09:00 to 11:00"
        return f"You already have an authorization on {day} {hours} ({status})."

    def test_overlap_refused(self):
        leave = self._create(9, 11)
        self.assertRefused(self._overlap("Pending"), 10, 12)
        # Odoo counts approved hours as free, so the length would not fit either.
        leave.sudo()._action_validate(check_state=False)
        self.assertRefused(self._overlap("Approved"), 9, 11)

    def test_no_allocation_no_limit(self):
        for offset in range(4):
            self.assertTrue(self._create(9, 12, offset=offset))

    def test_balance_with_allocation(self):
        self.type_hours.requires_allocation = True
        self._hpe_allocate(self.employee_a, self.type_hours, 0.5)
        values = self.employee._hpe_authorization_form_values()
        self.assertEqual(values["remaining_text"], "4 hours")
        self._create(9, 12)
        self.assertRefused(BALANCE, 9, 11, offset=1)
        self.assertTrue(self._create(9, 10, offset=1))

    def test_monthly_accrual_plan(self):
        """FR-024 and US5.5: a plan of 4 hours each month, never more than 4."""
        self.type_hours.requires_allocation = True
        # This month's 4 hours: half of a day of 8 hours.
        self._hpe_accrue(self.employee_a, self.type_hours, 4, days=0.5)
        values = self.employee._hpe_authorization_form_values()
        self.assertEqual(values["remaining_text"], "4 hours")
        first = self._next_month()
        self._create(9, 12, offset=first)
        self._create(9, 10, offset=first + 1)
        left = self._left_in_month(first, "0 hours")
        self.assertRefused(TOO_LONG.format(left=left), 9, 10, offset=first + 2)
        # The month of the chosen day is used up; this month keeps its own hours.
        preview = self.employee._hpe_leave_preview(
            self._values(9, 10, offset=first + 2), authorization=True
        )
        self.assertEqual(preview["balance"], left)
        values = self.employee._hpe_authorization_form_values()
        self.assertEqual(values["left_text"], "Left this month: 4 hours.")

    def test_accrual_of_a_later_month(self):
        self.type_hours.requires_allocation = True
        self._hpe_accrue(self.employee_a, self.type_hours, 4)
        values = self.employee._hpe_authorization_form_values()
        self.assertEqual(values["remaining_text"], "0 hours")
        # Six weeks ahead: at least one month has been added.
        request = self._values(9, 12, offset=35)
        preview = self.employee._hpe_leave_preview(request, authorization=True)
        self.assertEqual(preview["balance"], self._left_in_month(35, "4 hours"))
        self.assertTrue(self._create(9, 12, offset=35))

    def test_accrual_leaves_later_requests_out(self):
        """A request of a later month: more is earned until then."""
        self.type_hours.requires_allocation = True
        self._hpe_accrue(self.employee_a, self.type_hours, 4, days=0.5)
        first = self._next_month()
        self.assertTrue(self._create(9, 12, offset=first + 35))
        self.assertTrue(self._create(9, 12, offset=first))
        left = self._left_in_month(first, "1 hour")
        self.assertRefused(TOO_LONG.format(left=left), 9, 12, offset=first + 1)

    def test_too_far_away_refused(self):
        """Odoo works out the accrual plan up to the day: far away blocks the server."""
        day = self.employee._hpe_today() + timedelta(days=367)
        self.assertRefused(DATE, 9, 10, request_date_from=day.isoformat())
        for text in ("9999-12-31", "0001-01-01"):
            with self.subTest(text=text):
                self.assertRefused(DATE, 9, 10, request_date_from=text)

    def test_preview_equals_created_hours(self):
        values = self._values(9, 11.5)
        before = self._leaves()
        preview = self.employee._hpe_leave_preview(values, authorization=True)
        self.assertEqual(self._leaves(), before)
        leave = self._create(9, 11.5)
        self.assertEqual(
            preview,
            {
                "ok": True,
                "display": "2:30 hours",
                "days": leave.number_of_days,
                "hours": 2.5,
            },
        )
        self.assertEqual(leave.number_of_hours, 2.5)

    def test_preview_refusal(self):
        self.assertEqual(
            self.employee._hpe_leave_preview(self._values(16, 18), authorization=True),
            {"ok": False, "message": SCHEDULE},
        )
