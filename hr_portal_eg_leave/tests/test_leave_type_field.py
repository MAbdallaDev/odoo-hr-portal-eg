from odoo.tests import tagged

from .common import HpeLeaveCommon


@tagged("post_install", "-at_install")
class TestLeaveFixtures(HpeLeaveCommon):
    def test_fixtures_exist(self):
        types = (
            self.type_paid
            | self.type_free
            | self.type_noalloc
            | self.type_half
            | self.type_hours
            | self.type_hours_other
            | self.type_doc
            | self.type_hidden
            | self.type_other_company
            | self.type_auto
        )
        self.assertEqual(len(types), 10)
        for employee in (self.employee_a, self.employee_b):
            paid = self.type_paid.with_context(employee_id=employee.id)
            self.assertEqual(paid.virtual_remaining_leaves, 10)
        self.assertEqual(self._hpe_monday().weekday(), 0)
