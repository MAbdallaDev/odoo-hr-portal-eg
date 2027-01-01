from odoo import Command
from odoo.exceptions import AccessError, UserError
from odoo.tests import new_test_user, tagged
from odoo.tools import SQL

from .common import HpeAttendanceCommon


@tagged("post_install", "-at_install", "hpe_security")
class TestAllowedLocations(HpeAttendanceCommon):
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

    def test_current_work_location_is_allowed(self):
        self.assertEqual(self.employee_a._hpe_allowed_work_locations(), self.loc_cairo)

    def test_extra_locations_added(self):
        self.employee_a.hpe_extra_work_location_ids = self.loc_alex
        allowed = self.employee_a._hpe_allowed_work_locations()
        self.assertEqual(allowed, self.loc_cairo | self.loc_alex)
        self.assertEqual(allowed.ids, sorted(allowed.ids))

    def test_other_company_extra_location_ignored(self):
        self._force_extra(self.employee_a, self.loc_riyadh)
        self.assertIn(self.loc_riyadh, self.employee_a.hpe_extra_work_location_ids)
        self.assertEqual(self.employee_a._hpe_allowed_work_locations(), self.loc_cairo)

    def test_other_company_work_location_ignored(self):
        self.env.flush_all()
        self.env.cr.execute(
            SQL(
                "UPDATE hr_version SET work_location_id = %s WHERE id = %s",
                self.loc_riyadh.id,
                self.employee_a.version_id.id,
            )
        )
        self.env.invalidate_all()
        self.assertEqual(self.employee_a.work_location_id, self.loc_riyadh)
        self.assertFalse(self.employee_a._hpe_allowed_work_locations())

    def test_archived_location_ignored(self):
        self.employee_a.hpe_extra_work_location_ids = self.loc_alex
        self.loc_cairo.active = False
        self.loc_alex.active = False
        self.assertFalse(self.employee_a._hpe_allowed_work_locations())

    def test_no_location_is_empty(self):
        self.employee_a.work_location_id = False
        allowed = self.employee_a._hpe_allowed_work_locations()
        self.assertFalse(allowed)
        self.assertEqual(allowed._name, "hr.work.location")

    def test_called_with_portal_env(self):
        employee = self.employee_a.with_user(self.user_a)
        employee.sudo().hpe_extra_work_location_ids = self.loc_alex
        self.assertEqual(
            employee._hpe_allowed_work_locations(), self.loc_cairo | self.loc_alex
        )

    def test_extra_field_hidden_from_non_hr(self):
        with self.assertRaises(AccessError):
            plain = self.employee_a.with_user(self.user_internal_plain)
            self.assertFalse(plain.hpe_extra_work_location_ids)
        # A settings user reads hr.employee (native ACL) but is not an HR user.
        settings_user = new_test_user(
            self.env,
            login="hpe_settings",
            groups="base.group_system",
            company_id=self.company_a.id,
            company_ids=[Command.set(self.company_a.ids)],
        )
        employee = self.employee_a.with_user(settings_user)
        self.assertEqual(employee.name, "HPE Employee A")
        with self.assertRaises(AccessError):
            self.assertFalse(employee.hpe_extra_work_location_ids)

    def test_extra_field_company_check(self):
        with self.assertRaises(UserError):  # ValidationError is a UserError too
            self.employee_a.with_user(self.user_officer).write(
                {"hpe_extra_work_location_ids": [Command.link(self.loc_riyadh.id)]}
            )
