from odoo.tests import tagged

from .common import HpeAttendanceCommon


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
