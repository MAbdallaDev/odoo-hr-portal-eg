import time

from odoo.tests import tagged

from .common import CAIRO, HpeAttendanceCommon

INVALID_ACTION = "This action is not valid."
INVALID_POSITION = "Your location could not be read correctly. Please try again."
INVALID_ACCURACY = "The accuracy of your location is not valid. Please try again."
INVALID_TIMESTAMP = (
    "The time of your device looks wrong. Please check the date and time of "
    "your device and try again."
)
STALE_POSITION = (
    "Your device sent an old reading of your location, so nothing was recorded. "
    "Please try again."
)

# Codes the input checks (steps 1-3) may answer.
INPUT_CODES = {
    "invalid_action",
    "invalid_position",
    "invalid_accuracy",
    "invalid_timestamp",
    "stale_position",
}


@tagged("post_install", "-at_install")
class TestCheckValidation(HpeAttendanceCommon):
    def _now_ms(self):
        return int(time.time() * 1000)

    def _check_raw(self, latitude, longitude, accuracy, position_ts):
        """Call the method with exact raw values (``_hpe_check`` replaces None)."""
        return self.employee_a._hpe_attendance_check(
            "check_in", latitude, longitude, accuracy, position_ts, "10.0.0.1", "chrome"
        )

    def _assert_refused(self, result, code, message):
        self.assertIs(result["ok"], False)
        self.assertEqual(result["code"], code)
        self.assertEqual(result["message"], message)
        # Input refusals come before the state is read.
        self.assertIs(result["state"], False)
        self.assertIs(result["location_name"], False)
        self.assertIs(result["distance_m"], False)
        self.assertEqual(
            self.env["hr.attendance"].search_count(
                [("employee_id", "=", self.employee_a.id)]
            ),
            0,
        )

    def _assert_input_accepted(self, result, code="checked_in"):
        self.assertNotIn(result["code"], INPUT_CODES)
        self.assertEqual(result["code"], code)

    # Step 1: action

    def test_invalid_action(self):
        result = self._hpe_check(self.employee_a, action="delete")
        self._assert_refused(result, "invalid_action", INVALID_ACTION)

    def test_action_missing(self):
        result = self._hpe_check(self.employee_a, action=None)
        self._assert_refused(result, "invalid_action", INVALID_ACTION)

    def test_action_empty(self):
        result = self._hpe_check(self.employee_a, action="")
        self._assert_refused(result, "invalid_action", INVALID_ACTION)

    def test_action_checked_before_position(self):
        result = self._hpe_check(self.employee_a, action="punch", lat="abc")
        self._assert_refused(result, "invalid_action", INVALID_ACTION)

    # Step 2: latitude, longitude, accuracy

    def test_latitude_nan(self):
        result = self._hpe_check(self.employee_a, lat=float("nan"))
        self._assert_refused(result, "invalid_position", INVALID_POSITION)

    def test_latitude_nan_text(self):
        result = self._hpe_check(self.employee_a, lat="NaN")
        self._assert_refused(result, "invalid_position", INVALID_POSITION)

    def test_latitude_infinity(self):
        result = self._hpe_check(self.employee_a, lat=float("inf"))
        self._assert_refused(result, "invalid_position", INVALID_POSITION)

    def test_latitude_infinity_text(self):
        result = self._hpe_check(self.employee_a, lat="Infinity")
        self._assert_refused(result, "invalid_position", INVALID_POSITION)

    def test_latitude_out_of_range(self):
        result = self._hpe_check(self.employee_a, lat=91)
        self._assert_refused(result, "invalid_position", INVALID_POSITION)

    def test_latitude_below_range(self):
        result = self._hpe_check(self.employee_a, lat="-90.5")
        self._assert_refused(result, "invalid_position", INVALID_POSITION)

    def test_longitude_out_of_range(self):
        result = self._hpe_check(self.employee_a, lon=181)
        self._assert_refused(result, "invalid_position", INVALID_POSITION)

    def test_latitude_text(self):
        result = self._hpe_check(self.employee_a, lat="north")
        self._assert_refused(result, "invalid_position", INVALID_POSITION)

    def test_longitude_text(self):
        result = self._hpe_check(self.employee_a, lon="east")
        self._assert_refused(result, "invalid_position", INVALID_POSITION)

    def test_latitude_missing(self):
        result = self._check_raw(None, CAIRO[1], 10, self._now_ms())
        self._assert_refused(result, "invalid_position", INVALID_POSITION)

    def test_longitude_missing(self):
        result = self._check_raw(CAIRO[0], None, 10, self._now_ms())
        self._assert_refused(result, "invalid_position", INVALID_POSITION)

    def test_latitude_empty(self):
        result = self._hpe_check(self.employee_a, lat="")
        self._assert_refused(result, "invalid_position", INVALID_POSITION)

    def test_latitude_boolean(self):
        result = self._hpe_check(self.employee_a, lat=True)
        self._assert_refused(result, "invalid_position", INVALID_POSITION)

    def test_accuracy_negative(self):
        result = self._hpe_check(self.employee_a, accuracy=-1)
        self._assert_refused(result, "invalid_accuracy", INVALID_ACCURACY)

    def test_accuracy_nan(self):
        result = self._hpe_check(self.employee_a, accuracy=float("nan"))
        self._assert_refused(result, "invalid_accuracy", INVALID_ACCURACY)

    def test_accuracy_text(self):
        result = self._hpe_check(self.employee_a, accuracy="good")
        self._assert_refused(result, "invalid_accuracy", INVALID_ACCURACY)

    def test_accuracy_missing(self):
        result = self._check_raw(CAIRO[0], CAIRO[1], None, self._now_ms())
        self._assert_refused(result, "invalid_accuracy", INVALID_ACCURACY)

    def test_accuracy_empty(self):
        result = self._hpe_check(self.employee_a, accuracy="")
        self._assert_refused(result, "invalid_accuracy", INVALID_ACCURACY)

    def test_accuracy_too_large(self):
        result = self._hpe_check(self.employee_a, accuracy=100001)
        self._assert_refused(result, "invalid_accuracy", INVALID_ACCURACY)

    def test_position_checked_before_accuracy(self):
        result = self._hpe_check(self.employee_a, lat="abc", accuracy="abc")
        self._assert_refused(result, "invalid_position", INVALID_POSITION)

    # Step 3: timestamp and freshness

    def test_timestamp_not_a_number(self):
        result = self._hpe_check(self.employee_a, position_ts="yesterday")
        self._assert_refused(result, "invalid_timestamp", INVALID_TIMESTAMP)

    def test_timestamp_missing(self):
        result = self._check_raw(CAIRO[0], CAIRO[1], 10, None)
        self._assert_refused(result, "invalid_timestamp", INVALID_TIMESTAMP)

    def test_timestamp_empty(self):
        result = self._hpe_check(self.employee_a, position_ts="")
        self._assert_refused(result, "invalid_timestamp", INVALID_TIMESTAMP)

    def test_timestamp_zero_is_stale(self):
        # 0 parses (1970-01-01) and is far too old.
        result = self._hpe_check(self.employee_a, position_ts=0)
        self._assert_refused(result, "stale_position", STALE_POSITION)

    def test_timestamp_decimal(self):
        result = self._hpe_check(self.employee_a, position_ts="1766400000000.5")
        self._assert_refused(result, "invalid_timestamp", INVALID_TIMESTAMP)

    def test_timestamp_negative(self):
        result = self._hpe_check(self.employee_a, position_ts=-1)
        self._assert_refused(result, "invalid_timestamp", INVALID_TIMESTAMP)

    def test_stale_position(self):
        result = self._hpe_check(self.employee_a, age_s=121)
        self._assert_refused(result, "stale_position", STALE_POSITION)

    def test_position_age_119_seconds_accepted(self):
        self._assert_input_accepted(self._hpe_check(self.employee_a, age_s=119))

    def test_future_timestamp_61_seconds(self):
        result = self._hpe_check(self.employee_a, age_s=-61)
        self._assert_refused(result, "invalid_timestamp", INVALID_TIMESTAMP)

    def test_future_timestamp_30_seconds_accepted(self):
        self._assert_input_accepted(self._hpe_check(self.employee_a, age_s=-30))

    def test_string_inputs_accepted(self):
        # The controller passes the raw request strings.
        result = self._check_raw(
            str(CAIRO[0]), str(CAIRO[1]), "12.5", str(self._now_ms())
        )
        self._assert_input_accepted(result)

    def test_small_float_latitude_accepted(self):
        # str(0.00001) is "1e-05", which parse_float alone would refuse.
        employee = self.employee_a
        result = employee._hpe_attendance_check(
            "check_in", 0.00001, 0.00001, 10, self._now_ms()
        )
        # Parsed, then refused because it is far from Cairo.
        self._assert_input_accepted(result, "outside")
