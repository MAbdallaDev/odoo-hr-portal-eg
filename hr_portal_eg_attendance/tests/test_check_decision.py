from unittest.mock import patch

from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged
from odoo.tools import SQL

from odoo.addons.hr_attendance.models.hr_employee import (
    HrEmployee as HrEmployeeAttendance,
)

from .common import ALEXANDRIA, CAIRO, HpeAttendanceCommon


@tagged("post_install", "-at_install")
class TestAttendanceFields(HpeAttendanceCommon):
    def test_hpe_portal_mode_selectable(self):
        attendance = self.env["hr.attendance"].create(
            {
                "employee_id": self.employee_a.id,
                "check_in": "2026-12-01 08:00:00",
                "check_out": "2026-12-01 16:00:00",
                "in_mode": "hpe_portal",
                "out_mode": "hpe_portal",
            }
        )
        self.assertEqual(attendance.in_mode, "hpe_portal")
        self.assertEqual(attendance.out_mode, "hpe_portal")

    def test_hpe_fields_default(self):
        attendance = self.env["hr.attendance"].create(
            {"employee_id": self.employee_a.id, "check_in": "2026-12-01 08:00:00"}
        )
        self.assertFalse(attendance.hpe_in_work_location_id)
        self.assertFalse(attendance.hpe_out_work_location_id)
        self.assertEqual(attendance.hpe_in_distance_m, 0)
        self.assertEqual(attendance.hpe_out_distance_m, 0)
        self.assertEqual(attendance.hpe_in_accuracy_m, 0)
        self.assertEqual(attendance.hpe_out_accuracy_m, 0)


@tagged("post_install", "-at_install")
class TestCheckDecision(HpeAttendanceCommon):
    def _attendances(self, employee=None):
        employee = employee or self.employee_a
        return self.env["hr.attendance"].search([("employee_id", "=", employee.id)])

    def _force_extra(self, employee, location):
        """Link a location without the ORM checks, as old or imported data could."""
        self.env.flush_all()
        self.env.cr.execute(
            SQL(
                "INSERT INTO hr_employee_hpe_extra_work_location_rel"
                " (employee_id, work_location_id) VALUES (%s, %s)",
                employee.id,
                location.id,
            )
        )
        employee.invalidate_recordset(["hpe_extra_work_location_ids"])

    def _assert_refused(self, result, code, employee=None):
        self.assertIs(result["ok"], False)
        self.assertEqual(result["code"], code)
        self.assertEqual(result["state"], "checked_out")
        self.assertFalse(self._attendances(employee))

    def test_check_in_inside_creates_attendance(self):
        lat = self._hpe_offset_lat(CAIRO[0], 40)
        result = self._hpe_check(self.employee_a, lat=lat, accuracy=15)
        self.assertIs(result["ok"], True)
        self.assertEqual(result["code"], "checked_in")
        self.assertEqual(result["message"], "You are checked in at Cairo HQ Test.")
        self.assertEqual(result["state"], "checked_in")
        self.assertEqual(result["location_name"], "Cairo HQ Test")
        self.assertIn(result["distance_m"], (39, 40, 41))
        attendance = self._attendances()
        self.assertEqual(len(attendance), 1)
        self.assertFalse(attendance.check_out)
        self.assertAlmostEqual(attendance.in_latitude, lat, places=6)
        self.assertAlmostEqual(attendance.in_longitude, CAIRO[1], places=6)
        self.assertEqual(attendance.in_ip_address, "10.0.0.1")
        self.assertEqual(attendance.in_browser, "chrome")
        self.assertEqual(attendance.in_mode, "hpe_portal")
        self.assertEqual(attendance.in_location, "Cairo HQ Test")
        self.assertEqual(attendance.hpe_in_work_location_id, self.loc_cairo)
        self.assertIn(attendance.hpe_in_distance_m, (39, 40, 41))
        self.assertEqual(attendance.hpe_in_accuracy_m, 15)

    def test_check_out_closes_attendance(self):
        self._hpe_check(self.employee_a)
        lat = self._hpe_offset_lat(CAIRO[0], -60)
        result = self._hpe_check(
            self.employee_a,
            action="check_out",
            lat=lat,
            accuracy=22.6,
            ip_address="10.0.0.2",
            browser="firefox",
        )
        self.assertIs(result["ok"], True)
        self.assertEqual(result["code"], "checked_out")
        self.assertEqual(result["message"], "You are checked out.")
        self.assertEqual(result["state"], "checked_out")
        attendance = self._attendances()
        self.assertEqual(len(attendance), 1)
        self.assertTrue(attendance.check_out)
        self.assertEqual(attendance.out_mode, "hpe_portal")
        self.assertAlmostEqual(attendance.out_latitude, lat, places=6)
        self.assertEqual(attendance.out_ip_address, "10.0.0.2")
        self.assertEqual(attendance.out_browser, "firefox")
        self.assertEqual(attendance.out_location, "Cairo HQ Test")
        self.assertEqual(attendance.hpe_out_work_location_id, self.loc_cairo)
        self.assertIn(attendance.hpe_out_distance_m, (59, 60, 61))
        self.assertEqual(attendance.hpe_out_accuracy_m, 23)
        # The check-in values stay.
        self.assertEqual(attendance.in_ip_address, "10.0.0.1")
        self.assertEqual(attendance.hpe_in_distance_m, 0)

    def test_check_in_as_portal_user(self):
        # The portal employee has no ACL on hr.employee, hr.attendance or
        # hr.work.location: the method reads and writes under its own sudo.
        employee = self.employee_a.with_user(self.user_a)
        result = self._hpe_check(employee)
        self.assertEqual(result["code"], "checked_in")
        out = self._hpe_check(employee, action="check_out")
        self.assertEqual(out["code"], "checked_out")
        self.assertEqual(len(self._attendances()), 1)
        self.assertFalse(self._attendances(self.employee_b))

    def test_non_text_ip_and_browser_not_stored(self):
        result = self._hpe_check(self.employee_a, ip_address=123, browser=["x"])
        self.assertEqual(result["code"], "checked_in")
        self.assertFalse(self._attendances().in_ip_address)
        self.assertFalse(self._attendances().in_browser)

    def test_browser_truncated_to_255(self):
        result = self._hpe_check(self.employee_a, browser="b" * 300)
        self.assertEqual(result["code"], "checked_in")
        self.assertEqual(self._attendances().in_browser, "b" * 255)

    def test_outside_radius_rejected(self):
        lat = self._hpe_offset_lat(CAIRO[0], 900)
        result = self._hpe_check(self.employee_a, lat=lat)
        self._assert_refused(result, "outside")
        distance = result["distance_m"]
        self.assertLessEqual(abs(distance - 900), 1)
        self.assertEqual(
            result["message"],
            f"You are {distance} m away from Cairo HQ Test. "
            "The allowed distance is 150 m.",
        )
        self.assertEqual(result["location_name"], "Cairo HQ Test")

    def test_check_out_far_away_is_marked(self):
        """A day can end at a customer: accepted, and marked for HR."""
        self.assertTrue(self._hpe_check(self.employee_a)["ok"])
        lat = self._hpe_offset_lat(CAIRO[0], 900)
        result = self._hpe_check(self.employee_a, action="check_out", lat=lat)
        self.assertEqual((result["ok"], result["state"]), (True, "checked_out"))
        self.assertEqual(result["code"], "checked_out_external")
        self.assertIn("away from your work location", result["message"])
        self.assertIs(result["location_name"], False)
        attendance = self._attendances()
        self.assertTrue(attendance.check_out and attendance.hpe_out_external)
        self.assertFalse(attendance.hpe_out_work_location_id)
        self.assertLessEqual(abs(attendance.hpe_out_distance_m - 900), 1)
        row = self.employee_a._hpe_attendance_row(attendance, "Africa/Cairo")
        self.assertIs(row["external"], True)

    def test_check_out_inside_is_not_external(self):
        self._hpe_check(self.employee_a)
        self._hpe_check(self.employee_a, action="check_out")
        self.assertFalse(self._attendances().hpe_out_external)

    def test_check_out_with_a_weak_position(self):
        """Near the location a weak position is refused; far away it is external."""
        self._hpe_check(self.employee_a)
        near = self._hpe_offset_lat(CAIRO[0], 200)
        result = self._hpe_check(
            self.employee_a, action="check_out", lat=near, accuracy=120
        )
        self.assertEqual((result["ok"], result["code"]), (False, "low_accuracy"))
        self.assertNotIn("external", result)
        far = self._hpe_offset_lat(CAIRO[0], 5000)
        result = self._hpe_check(
            self.employee_a, action="check_out", lat=far, accuracy=120
        )
        self.assertEqual(result["code"], "checked_out_external")

    def test_distance_text(self):
        for metres, text in (
            (151, "151 m"),
            (999, "999 m"),
            (2449, "2.4 km"),
            (163732, "164 km"),
        ):
            self.assertEqual(self.employee_a._hpe_distance_text(metres), text)

    def test_exactly_on_radius_accepted(self):
        lat = self._hpe_offset_lat(CAIRO[0], 150)
        result = self._hpe_check(self.employee_a, lat=lat)
        if result["code"] == "outside":
            # Rounding gave 151: step back a little so the rounded distance is 150.
            lat = self._hpe_offset_lat(CAIRO[0], 149.4)
            result = self._hpe_check(self.employee_a, lat=lat)
        self.assertIs(result["ok"], True)
        self.assertEqual(result["distance_m"], 150)
        self.assertEqual(self._attendances().hpe_in_distance_m, 150)

    def test_one_metre_outside_radius_rejected(self):
        lat = self._hpe_offset_lat(CAIRO[0], 151)
        result = self._hpe_check(self.employee_a, lat=lat)
        self._assert_refused(result, "outside")
        self.assertEqual(result["distance_m"], 151)

    def test_low_accuracy_rejected(self):
        result = self._hpe_check(self.employee_a, accuracy=120)
        self._assert_refused(result, "low_accuracy")
        self.assertEqual(
            result["message"],
            "The reading of your location is weak and may be wrong by about 120 m. "
            "At most 50 m is allowed. Move to an open area and try again.",
        )
        self.assertEqual(result["location_name"], "Cairo HQ Test")
        self.assertEqual(result["distance_m"], 0)

    def test_accuracy_on_maximum_accepted(self):
        result = self._hpe_check(self.employee_a, accuracy=50)
        self.assertEqual(result["code"], "checked_in")

    def test_accuracy_rounded_in_message(self):
        result = self._hpe_check(self.employee_a, accuracy=50.6)
        self._assert_refused(result, "low_accuracy")
        self.assertIn("about 51 m. At most 50 m", result["message"])

    def test_weak_position_far_away_says_the_distance(self):
        """An open area helps only somebody who can be inside the 150 m."""
        for metres, code in ((260, "low_accuracy"), (280, "outside"), (900, "outside")):
            with self.subTest(metres=metres):
                lat = self._hpe_offset_lat(CAIRO[0], metres)
                result = self._hpe_check(self.employee_a, lat=lat, accuracy=120)
                self._assert_refused(result, code)
        self.assertIn("You are 900 m away", result["message"])

    def test_extra_location_accepted(self):
        self.employee_b.hpe_extra_work_location_ids = self.loc_cairo
        result = self._hpe_check(self.employee_b)
        self.assertEqual(result["code"], "checked_in")
        self.assertEqual(
            self._attendances(self.employee_b).hpe_in_work_location_id, self.loc_cairo
        )

    def test_home_location_accepts_any_position(self):
        self.employee_a.work_location_id = self.loc_home
        result = self._hpe_check(self.employee_a, lat=0.0001, lon=0.0001)
        self.assertIs(result["ok"], True)
        self.assertEqual(result["message"], "You are checked in at Home Test.")
        self.assertEqual(result["distance_m"], 0)
        attendance = self._attendances()
        self.assertEqual(attendance.hpe_in_work_location_id, self.loc_home)
        self.assertEqual(attendance.hpe_in_distance_m, 0)

    def test_home_location_does_not_check_accuracy(self):
        self.employee_a.work_location_id = self.loc_home
        result = self._hpe_check(self.employee_a, accuracy=5000)
        self.assertEqual(result["code"], "checked_in")
        self.assertEqual(self._attendances().hpe_in_accuracy_m, 5000)

    def test_nearest_of_two_locations_decides(self):
        self.employee_a.hpe_extra_work_location_ids = self.loc_alex
        result = self._hpe_check(self.employee_a, lat=ALEXANDRIA[0], lon=ALEXANDRIA[1])
        self.assertEqual(result["code"], "checked_in")
        self.assertEqual(result["location_name"], "Alexandria Test")
        self.assertEqual(self._attendances().hpe_in_work_location_id, self.loc_alex)

    def test_nearest_location_named_on_refusal(self):
        self.employee_a.hpe_extra_work_location_ids = self.loc_alex
        lat = self._hpe_offset_lat(ALEXANDRIA[0], 1000)
        result = self._hpe_check(self.employee_a, lat=lat, lon=ALEXANDRIA[1])
        self._assert_refused(result, "outside")
        self.assertEqual(result["location_name"], "Alexandria Test")
        self.assertIn("The allowed distance is 200 m.", result["message"])

    def test_home_fallback_when_outside_geofence(self):
        self.employee_a.hpe_extra_work_location_ids = self.loc_home
        result = self._hpe_check(self.employee_a, lat=ALEXANDRIA[0], lon=ALEXANDRIA[1])
        self.assertIs(result["ok"], True)
        self.assertEqual(result["location_name"], "Home Test")
        self.assertEqual(result["distance_m"], 0)
        self.assertEqual(self._attendances().hpe_in_work_location_id, self.loc_home)

    def test_geofence_inside_wins_over_home(self):
        self.employee_a.hpe_extra_work_location_ids = self.loc_home
        result = self._hpe_check(self.employee_a)
        self.assertEqual(result["location_name"], "Cairo HQ Test")
        self.assertEqual(self._attendances().hpe_in_work_location_id, self.loc_cairo)

    def test_no_location(self):
        self.employee_a.work_location_id = False
        result = self._hpe_check(self.employee_a)
        self._assert_refused(result, "no_location")
        self.assertEqual(
            result["message"], "No work location is set for you. Please contact HR."
        )
        self.assertIs(result["location_name"], False)
        self.assertIs(result["distance_m"], False)

    def test_location_not_configured(self):
        unset = self.env["hr.work.location"].create(
            {
                "name": "Unset Test",
                "location_type": "office",
                "company_id": self.company_a.id,
                "address_id": self.company_a.partner_id.id,
            }
        )
        self.employee_a.work_location_id = unset
        result = self._hpe_check(self.employee_a, lat=0.0, lon=0.0)
        self._assert_refused(result, "location_not_configured")
        self.assertEqual(
            result["message"],
            "Your work location is not set up for check-in yet. Please contact HR.",
        )

    def test_unconfigured_location_skipped_when_another_is_usable(self):
        unset = self.env["hr.work.location"].create(
            {
                "name": "Unset Test",
                "location_type": "office",
                "company_id": self.company_a.id,
                "address_id": self.company_a.partner_id.id,
            }
        )
        self.employee_a.hpe_extra_work_location_ids = unset
        result = self._hpe_check(self.employee_a, lat=0.0, lon=0.0)
        self._assert_refused(result, "outside")
        self.assertEqual(result["location_name"], "Cairo HQ Test")

    def test_archived_location_not_used(self):
        self.loc_cairo.active = False
        result = self._hpe_check(self.employee_a)
        self._assert_refused(result, "no_location")

    def test_other_company_location_not_used(self):
        self.employee_c.work_location_id = False
        self._force_extra(self.employee_c, self.loc_cairo)
        result = self._hpe_check(self.employee_c)
        self._assert_refused(result, "no_location", self.employee_c)

    def test_native_attendance_visible_to_hr(self):
        self._hpe_check(self.employee_a)
        hr_user = self._hpe_new_user(
            "hpe_attendance_user", "hr_attendance.group_hr_attendance_user"
        )
        attendance = (
            self.env["hr.attendance"]
            .with_user(hr_user)
            .search([("employee_id", "=", self.employee_a.id)])
        )
        self.assertEqual(len(attendance), 1)
        self.assertEqual(attendance.in_mode, "hpe_portal")
        self.assertEqual(attendance.hpe_in_work_location_id, self.loc_cairo)


@tagged("post_install", "-at_install")
class TestCheckError(HpeAttendanceCommon):
    # Stands for a native message that may name other employees.
    SECRET = "secret detail"
    LOGGER = "odoo.addons.hr_portal_eg_attendance.models.hr_employee"
    ERROR = "Something went wrong. Please try again or contact HR."

    def _attendances(self):
        return self.env["hr.attendance"].search(
            [("employee_id", "=", self.employee_a.id)]
        )

    def _assert_error(self, result, logs, state="checked_out"):
        self.assertIs(result["ok"], False)
        self.assertEqual(result["code"], "error")
        self.assertEqual(result["message"], self.ERROR)
        self.assertNotIn(self.SECRET, result["message"])
        self.assertEqual(result["state"], state)
        output = "\n".join(logs.output)
        self.assertNotIn(self.SECRET, output)
        self.assertNotIn("30.07", output)
        self.assertNotIn("31.01", output)

    def test_native_validation_error_returns_error_code(self):
        def refuse(employee, geo_information=None):
            raise ValidationError(self.SECRET)

        with (
            patch.object(HrEmployeeAttendance, "_attendance_action_change", refuse),
            self.assertLogs(self.LOGGER, "WARNING") as logs,
        ):
            result = self._hpe_check(self.employee_a)
        self._assert_error(result, logs)
        self.assertFalse(self._attendances())

    def test_native_user_error_returns_error_code(self):
        def refuse(employee, geo_information=None):
            raise UserError(self.SECRET)

        self._hpe_check(self.employee_a)
        with (
            patch.object(HrEmployeeAttendance, "_attendance_action_change", refuse),
            self.assertLogs(self.LOGGER, "WARNING") as logs,
        ):
            result = self._hpe_check(self.employee_a, action="check_out")
        self._assert_error(result, logs, state="checked_in")
        self.assertFalse(self._attendances().check_out)

    def test_partial_write_is_undone(self):
        native = HrEmployeeAttendance._attendance_action_change

        def create_then_refuse(employee, geo_information=None):
            native(employee, geo_information)
            raise ValidationError(self.SECRET)

        with (
            patch.object(
                HrEmployeeAttendance, "_attendance_action_change", create_then_refuse
            ),
            self.assertLogs(self.LOGGER, "WARNING") as logs,
        ):
            result = self._hpe_check(self.employee_a)
        self._assert_error(result, logs)
        self.assertFalse(self._attendances())
        # The employee can check in afterwards.
        self.assertEqual(self._hpe_check(self.employee_a)["code"], "checked_in")
