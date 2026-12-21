from odoo.tests import tagged

from .common_access import HpeAccessCommon


@tagged("post_install", "-at_install")
class TestAccessFixtures(HpeAccessCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()
        cls._hpe_access_setup()

    def test_fixtures_exist(self):
        self.assertTrue(self.officer_b)
        self.assertTrue(self.user_noof)
        self.assertTrue(self.officer_b.has_group("hr_portal_eg.group_hpe_officer"))
        self.assertEqual(self.officer_b.company_id, self.company_b)
        self.assertTrue(self.user_noof.has_group("hr.group_hr_user"))
        self.assertFalse(self.user_noof.has_group("hr_portal_eg.group_hpe_officer"))

        employee = self._hpe_make_employee("HPE Made", "made@example.com")
        self.assertFalse(employee.user_id)
        self.assertFalse(employee.hpe_portal_enabled)
        self.assertTrue(employee.work_contact_id)
        self.assertEqual(employee.work_email, "made@example.com")
