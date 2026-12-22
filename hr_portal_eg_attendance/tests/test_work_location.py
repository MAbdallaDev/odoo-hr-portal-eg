from odoo.tests import tagged

from .common import HpeAttendanceCommon


@tagged("post_install", "-at_install")
class TestWorkLocationFixtures(HpeAttendanceCommon):
    def test_fixtures_exist(self):
        self.assertEqual(self.employee_a.work_location_id, self.loc_cairo)
        self.assertEqual(self.employee_c.work_location_id, self.loc_riyadh)
