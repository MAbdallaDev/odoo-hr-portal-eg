from unittest.mock import patch

from psycopg2 import OperationalError

from odoo.tests import tagged
from odoo.tools import mute_logger

from .common import HpeLeaveCommon

LOGGER = "odoo.addons.hr_portal_eg_leave.models.hr_employee"


@tagged("post_install", "-at_install")
class TestLeavePreview(HpeLeaveCommon):
    def _portal(self):
        return self.employee_a.with_user(self.user_a)

    def _preview(self, values):
        return self._portal()._hpe_leave_preview(values)

    def _values(self, leave_type=None, start=0, end=1, **extra):
        return self._hpe_values(
            leave_type or self.type_free,
            self._hpe_day(start),
            self._hpe_day(end),
            **extra,
        )

    def _half(self, start=0):
        return {
            "holiday_status_id": str(self.type_half.id),
            "leave_length": "half",
            "half_day_date": self._hpe_day(start).isoformat(),
            "half_day_period": "am",
        }

    def test_full_days(self):
        self.assertEqual(
            self._preview(self._values()),
            {"ok": True, "display": "2 days", "days": 2.0, "hours": 16.0},
        )

    def test_range_with_weekend_counts_working_days_only(self):
        self.assertEqual(self._preview(self._values(start=4, end=7))["days"], 2.0)

    def test_half_day(self):
        result = self._preview(self._half())
        self.assertEqual((result["display"], result["days"]), ("Half a day", 0.5))

    def test_no_working_time_message(self):
        self.assertEqual(
            self._preview(self._values(start=5, end=6)),
            {"ok": False, "message": "The selected dates contain no working time."},
        )

    def test_invalid_input_returns_message_not_exception(self):
        result = self._preview(self._values(request_date_to="soon"))
        self.assertEqual(result, {"ok": False, "message": "Please enter a valid date."})
        self.assertIs(type(result["message"]), str)

    def test_preview_creates_nothing(self):
        models = ("hr.leave", "mail.message", "mail.activity")
        counts = [self.env[model].sudo().search_count([]) for model in models]
        self._preview(self._values())
        self.env.flush_all()
        self.assertEqual(
            counts, [self.env[model].sudo().search_count([]) for model in models]
        )

    def test_preview_skips_overlap_balance_mandatory(self):
        self._hpe_make_leave(
            self.employee_a, self.type_free, self._hpe_day(0), self._hpe_day(1)
        )
        self.assertTrue(self._preview(self._values(self.type_paid, 0, 20))["ok"])
        self.assertTrue(self._preview(self._values(self.type_doc))["ok"])

    def test_preview_equals_created_duration(self):
        cases = (
            self._values(start=0, end=1),
            self._values(start=3, end=8),
            self._values(self.type_half, 14, 15),
            self._half(16),
            {**self._half(17), "half_day_period": "pm"},
        )
        for values in cases:
            with self.subTest(values=values):
                preview = self._preview(values)
                leave = (
                    self.env["hr.leave"]
                    .sudo()
                    .browse(self._portal()._hpe_leave_create(values))
                )
                self.assertEqual(
                    (preview["days"], preview["hours"], preview["display"]),
                    (
                        leave.number_of_days,
                        leave.number_of_hours,
                        self._portal()._hpe_leave_detail_values(leave.id)["duration"],
                    ),
                )

    def test_balance_is_the_one_of_the_first_day(self):
        """The form shows today's balance; next year's can be another one."""
        leave_type = self._hpe_new_type("HPE Periods", requires_allocation=True)
        self._hpe_allocate(self.employee_a, leave_type, 2, date_to=self._hpe_day(6))
        self._hpe_allocate(self.employee_a, leave_type, 5, date_from=self._hpe_day(7))
        for start, balance in ((0, "2 days"), (7, "5 days")):
            with self.subTest(start=start):
                result = self._preview(self._values(leave_type, start, start))
                self.assertEqual(result["balance"], balance)
        self.assertNotIn("balance", self._preview(self._values()))

    def test_unexpected_error_returns_fixed_message(self):
        check = patch.object(
            self.env.registry["hr.employee"],
            "_hpe_leave_check",
            side_effect=RuntimeError("Mona"),
        )
        with check, self.assertLogs(LOGGER, "ERROR") as logs:
            result = self._preview(self._values())
        self.assertEqual(
            result,
            {"ok": False, "message": "The duration could not be calculated."},
        )
        self.assertEqual(len(logs.output), 1)

    def test_operational_error_is_left_to_odoo(self):
        """Odoo runs a request again after a serialization failure."""
        check = patch.object(
            self.env.registry["hr.employee"],
            "_hpe_leave_check",
            side_effect=OperationalError(),
        )
        with check, mute_logger(LOGGER), self.assertRaises(OperationalError):
            self._preview(self._values())
