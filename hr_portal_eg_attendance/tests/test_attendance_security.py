import csv

from odoo.exceptions import AccessError
from odoo.tests import tagged
from odoo.tools import file_open

from .common import HpeAttendanceCommon


@tagged("post_install", "-at_install", "hpe_security")
class TestAttendanceAcl(HpeAttendanceCommon):
    def test_officer_can_create_and_edit_location(self):
        model = self.env["hr.work.location"].with_user(self.user_officer)
        location = model.create(
            {
                "name": "Officer Location",
                "address_id": self.company_a.partner_id.id,
                "company_id": self.company_a.id,
            }
        )
        location.write(
            {
                "hpe_latitude": 30.05,
                "hpe_longitude": 31.25,
                "hpe_radius_m": 300,
                "hpe_max_accuracy_m": 80,
            }
        )
        self.assertEqual(location.hpe_radius_m, 300)
        self.assertTrue(location.hpe_geofence_enabled)

    def test_officer_cannot_delete_location(self):
        with self.assertRaises(AccessError):
            self.loc_alex.with_user(self.user_officer).unlink()

    def test_internal_user_reads_but_cannot_write_location(self):
        location = self.loc_cairo.with_user(self.user_internal_plain)
        self.assertEqual(location.name, "Cairo HQ Test")
        with self.assertRaises(AccessError):
            location.write({"hpe_radius_m": 500})

    def test_employee_group_has_no_acl(self):
        for model in ("hr.work.location", "hr.attendance", "hr.employee"):
            with self.subTest(model=model), self.assertRaises(AccessError):
                self.env[model].with_user(self.user_a).search([])

    def test_no_acl_row_names_portal_or_employee_group(self):
        path = "hr_portal_eg_attendance/security/ir.model.access.csv"
        with file_open(path) as handle:
            rows = list(csv.DictReader(handle))
        self.assertTrue(rows)
        forbidden = {"base.group_portal", "hr_portal_eg.group_hpe_employee"}
        for row in rows:
            self.assertNotIn(row["group_id:id"], forbidden, row["id"])
