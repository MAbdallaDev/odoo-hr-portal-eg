from odoo.tests import tagged

from .common import HpeLeaveCommon


@tagged("post_install", "-at_install", "hpe_security")
class TestFindOwnLeave(HpeLeaveCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.portal_employee = cls.employee_a.with_user(cls.user_a)

    def _leave(self, employee, leave_type):
        return self._hpe_make_leave(
            employee, leave_type, self._hpe_day(0), self._hpe_day(1)
        )

    def test_own_leave_found(self):
        leave = self._leave(self.employee_a, self.type_free)
        self.assertEqual(self.portal_employee._hpe_find_own_leave(leave.id), leave)

    def test_foreign_leave_returns_empty(self):
        leave = self._leave(self.employee_b, self.type_free)
        self.assertFalse(self.portal_employee._hpe_find_own_leave(leave.id))

    def test_other_company_leave_returns_empty(self):
        leave = self._leave(self.employee_c, self.type_other_company)
        self.assertFalse(self.portal_employee._hpe_find_own_leave(leave.id))

    def test_unknown_id_returns_empty(self):
        self.assertFalse(self.portal_employee._hpe_find_own_leave(2**31 - 1))

    def test_non_int_returns_empty(self):
        leave = self._leave(self.employee_a, self.type_free)
        for value in (str(leave.id), None, True, 1.5, float(leave.id), [leave.id]):
            with self.subTest(value=value):
                self.assertFalse(self.portal_employee._hpe_find_own_leave(value))

    def test_negative_zero_and_huge_return_empty(self):
        for value in (0, -1, 2**31, 10**30):
            with self.subTest(value=value):
                self.assertFalse(self.portal_employee._hpe_find_own_leave(value))

    def test_result_is_sudo_record(self):
        leave = self._leave(self.employee_a, self.type_free)
        self.assertTrue(self.portal_employee._hpe_find_own_leave(leave.id).env.su)
