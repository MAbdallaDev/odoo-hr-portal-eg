from odoo.exceptions import AccessError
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


@tagged("post_install", "-at_install")
class TestLeaveTypeField(HpeLeaveCommon):
    def test_default_true(self):
        self.assertIs(self.type_free.hpe_portal_available, True)

    def test_copy_keeps_value(self):
        self.assertFalse(self.type_hidden.hpe_portal_available)
        self.assertFalse(self.type_hidden.copy().hpe_portal_available)

    def test_form_view_has_group(self):
        view = self.env.ref("hr_holidays.edit_holiday_status_form")
        arch = self.env["hr.leave.type"].get_view(view.id, "form")["arch"]
        self.assertIn("hpe_portal_available", arch)

    def test_field_follows_native_acl(self):
        leave_type = self.type_free.with_user(self.user_internal_plain)
        with self.assertRaises(AccessError):
            leave_type.hpe_portal_available = False
