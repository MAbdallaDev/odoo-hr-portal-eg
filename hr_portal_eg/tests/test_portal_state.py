from odoo import Command
from odoo.exceptions import ValidationError
from odoo.tests import tagged

from .common_access import HpeAccessCommon

FLAG_WITHOUT_USER_MESSAGE = (
    "An employee with portal access must have a linked user. "
    "Revoke the portal access first."
)


@tagged("post_install", "-at_install")
class TestPortalState(HpeAccessCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()
        cls._hpe_access_setup()

    def test_not_granted_default(self):
        employee = self._hpe_make_employee("HPE No Access", "noaccess@example.com")

        self.assertEqual(employee.hpe_portal_state, "not_granted")

    def test_active_state(self):
        self.assertEqual(self.employee_a.hpe_portal_state, "active")

    def test_broken_when_group_missing(self):
        group = self.env.ref("hr_portal_eg.group_hpe_employee")
        self.user_a.sudo().write({"group_ids": [Command.unlink(group.id)]})

        self.employee_a.invalidate_recordset()
        self.assertEqual(self.employee_a.hpe_portal_state, "broken")

    def test_broken_when_user_archived(self):
        self.user_a.sudo().write({"active": False})

        self.employee_a.invalidate_recordset()
        self.assertEqual(self.employee_a.hpe_portal_state, "broken")

    def test_archived_employee_not_granted(self):
        self.employee_a.sudo().write({"active": False})

        self.employee_a.invalidate_recordset()
        self.assertEqual(self.employee_a.hpe_portal_state, "not_granted")

    def test_flag_requires_user(self):
        employee = self._hpe_make_employee("HPE Flag No User", "flag@example.com")

        with self.assertRaises(ValidationError) as caught:
            employee.write({"hpe_portal_enabled": True})

        self.assertEqual(str(caught.exception), FLAG_WITHOUT_USER_MESSAGE)

    def test_demo_personas_still_valid(self):
        flagged = self.env["hr.employee"].search([("hpe_portal_enabled", "=", True)])

        self.assertTrue(flagged)
        for employee in flagged:
            with self.subTest(employee=employee.name):
                self.assertTrue(employee.user_id)
