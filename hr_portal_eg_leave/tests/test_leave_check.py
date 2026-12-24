from odoo.tests import tagged

from odoo.addons.hr_portal_eg.tools.validation import HpeUserError

from .common import HpeLeaveCommon

TYPE = "This time off type is not available."
DATE = "Please enter a valid date."
PERIOD = "The selected period is not valid."


class HpeLeaveCheckMixin:
    def _check(self, values, **kw):
        kw.setdefault("full", False)
        return self.employee_a.with_user(self.user_a)._hpe_leave_check(values, **kw)

    def assertRefused(self, message, values, **kw):
        with self.assertRaises(HpeUserError) as caught:
            self._check(values, **kw)
        self.assertEqual(str(caught.exception), message)


@tagged("post_install", "-at_install", "hpe_security")
class TestLeaveCheckInput(HpeLeaveCheckMixin, HpeLeaveCommon):
    def _free(self, **extra):
        return self._hpe_values(
            self.type_free, self._hpe_day(0), self._hpe_day(1), **extra
        )

    def _half(self, **extra):
        return {
            "holiday_status_id": str(self.type_half.id),
            "leave_length": "half",
            "half_day_date": self._hpe_day(0).isoformat(),
            "half_day_period": "am",
            **extra,
        }

    def test_valid_request(self):
        type_id, vals = self._check(self._free(name="  Family visit "))[:2]
        self.assertEqual(type_id, self.type_free.id)
        self.assertEqual(
            vals,
            {
                "holiday_status_id": self.type_free.id,
                "request_date_from": self._hpe_day(0),
                "request_date_to": self._hpe_day(1),
                "private_name": "Family visit",
            },
        )

    def test_type_missing_or_not_numeric(self):
        for value in (None, "", "abc", "1; drop", "0", "-5", "99999999999"):
            with self.subTest(value=value):
                self.assertRefused(TYPE, self._free(holiday_status_id=value))

    def test_type_not_offered(self):
        for leave_type in (
            self.type_hidden,
            self.type_other_company,
            self.type_noalloc,
        ):
            with self.subTest(name=leave_type.name):
                self.assertRefused(
                    TYPE, self._free(holiday_status_id=str(leave_type.id))
                )

    def test_authorization_type_refused_in_time_off_form(self):
        for leave_type in (self.type_hours, self.type_hours_other):
            with self.subTest(name=leave_type.name):
                self.assertRefused(
                    TYPE, self._free(holiday_status_id=str(leave_type.id))
                )

    def test_bad_date_format(self):
        for value in ("2026-13-01", "01/02/2026", "", None):
            for key in ("request_date_from", "request_date_to"):
                with self.subTest(value=value, key=key):
                    self.assertRefused(DATE, self._free(**{key: value}))

    def test_end_before_start(self):
        self.assertRefused(
            "The end date must be on or after the start date.",
            self._hpe_values(self.type_free, self._hpe_day(1), self._hpe_day(0)),
        )

    def test_full_day_on_half_day_type(self):
        values = self._hpe_values(self.type_half, self._hpe_day(0), self._hpe_day(1))
        vals = self._check(values)[1]
        self.assertEqual(vals["request_date_from_period"], "am")
        self.assertEqual(vals["request_date_to_period"], "pm")
        self.assertEqual(vals["request_date_to"], self._hpe_day(1))

    def test_half_day(self):
        for period in ("am", "pm"):
            with self.subTest(period=period):
                vals = self._check(self._half(half_day_period=period))[1]
                self.assertEqual(vals["request_date_from"], self._hpe_day(0))
                self.assertEqual(vals["request_date_to"], self._hpe_day(0))
                self.assertEqual(vals["request_date_from_period"], period)
                self.assertEqual(vals["request_date_to_period"], period)
        for period in ("xx", "", None):
            with self.subTest(period=period):
                self.assertRefused(PERIOD, self._half(half_day_period=period))
        self.assertRefused(DATE, self._half(half_day_date="tomorrow"))

    def test_leave_length_invalid(self):
        self.assertRefused(PERIOD, self._free(leave_length="xx"))

    def test_leave_length_absent_is_full(self):
        expected = self._check(self._free(leave_length="full"))[1]
        self.assertEqual(self._check(self._free())[1], expected)
        self.assertEqual(self._check(self._free(leave_length=""))[1], expected)

    def test_half_day_refused_on_day_type(self):
        self.assertRefused(
            "This time off type cannot be taken as a half day.",
            self._half(holiday_status_id=str(self.type_free.id)),
        )

    def test_hours_ignored(self):
        expected = self._check(self._free())[1]
        values = self._free(
            request_hour_from="8",
            request_hour_to="9",
            request_date_from_period="pm",
            request_date_to_period="am",
        )
        self.assertEqual(self._check(values)[1], expected)

    def test_description_too_long(self):
        self._check(self._free(name="x" * 1000))
        self.assertRefused(
            "The description is too long. The maximum is 1000 characters.",
            self._free(name="x" * 1001),
        )

    def test_unknown_keys_ignored(self):
        expected = self._check(self._free())[1]
        values = self._free(
            employee_id=str(self.employee_b.id), state="validate", user_id="1"
        )
        self.assertEqual(self._check(values)[1], expected)
