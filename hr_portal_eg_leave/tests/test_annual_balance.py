from odoo.tests import tagged

from .common import HpeLeaveCommon

STATES = ("confirm", "validate1", "validate", "refuse", "cancel")


@tagged("post_install", "-at_install")
class TestAnnualBalance(HpeLeaveCommon):
    def _portal(self, employee=None):
        employee = employee or self.employee_a
        return employee.with_user(employee.user_id)

    def _configure(self, leave_type, company=None):
        (company or self.company_a).hpe_annual_leave_type_id = leave_type

    def _balance(self, employee=None):
        return self._portal(employee)._hpe_annual_leave_balance()

    def test_none_when_no_type_configured(self):
        self.assertFalse(self.company_a.hpe_annual_leave_type_id)
        self.assertIsNone(self._balance())

    def test_balance_of_configured_type(self):
        self._configure(self.type_paid)
        self.assertEqual(
            self._balance(), {"remaining": 10.0, "pending": 0.0, "unit": "days"}
        )

    def test_only_approved_requests_reduce_the_balance(self):
        self._configure(self.type_paid)
        leave = self._hpe_make_leave(
            self.employee_a, self.type_paid, self._hpe_day(0), self._hpe_day(1)
        )
        balance = self._balance()
        self.assertEqual((balance["remaining"], balance["pending"]), (10.0, 2.0))
        leave._action_validate(check_state=False)
        balance = self._balance()
        self.assertEqual((balance["remaining"], balance["pending"]), (8.0, 0.0))
        self.assertEqual(self._balance(self.employee_b)["remaining"], 10.0)

    def test_none_when_type_archived(self):
        self._configure(self.type_paid)
        self.type_paid.active = False
        self.assertIsNone(self._balance())

    def test_none_when_type_of_other_company(self):
        self._configure(self.type_noalloc)
        self.assertEqual(self._balance()["remaining"], 0.0)
        # The company constraint does not run again when the type changes.
        self.type_noalloc.company_id = self.company_b
        self.assertIsNone(self._balance())

    def test_shared_type(self):
        shared = self._hpe_new_type(
            "HPE Shared", company_id=False, requires_allocation=True
        )
        self._hpe_allocate(self.employee_a, shared, 7)
        self._configure(shared)
        self.assertEqual(
            self._balance(), {"remaining": 7.0, "pending": 0.0, "unit": "days"}
        )

    def test_none_when_type_needs_no_allocation(self):
        self._configure(self.type_free)
        self.assertIsNone(self._balance())

    def test_zero_when_no_allocation_tuple(self):
        self._configure(self.type_noalloc)
        self.assertEqual(
            self._balance(), {"remaining": 0.0, "pending": 0.0, "unit": "days"}
        )

    def test_hours_unit(self):
        hours = self._hpe_new_type(
            "HPE Annual Hours", request_unit="hour", requires_allocation=True
        )
        self._configure(hours)
        self.assertEqual(
            self._balance(), {"remaining": 0.0, "pending": 0.0, "unit": "hours"}
        )
        self._hpe_allocate(self.employee_a, hours, 2)
        self.assertEqual(
            self._balance(), {"remaining": 16.0, "pending": 0.0, "unit": "hours"}
        )

    def test_remaining_days_wrapper(self):
        self.assertIsNone(self._portal()._hpe_annual_leave_remaining_days())
        self._configure(self.type_paid)
        self.assertEqual(self._portal()._hpe_annual_leave_remaining_days(), 10.0)

    def test_other_company_employee_uses_own_company_setting(self):
        self._configure(self.type_paid)
        self.assertIsNone(self._balance(self.employee_c))
        type_b = self._hpe_new_type(
            "HPE Annual B", company_id=self.company_b.id, requires_allocation=True
        )
        self._hpe_allocate(self.employee_c, type_b, 5)
        self._configure(type_b, self.company_b)
        self.assertEqual(
            self._balance(self.employee_c),
            {"remaining": 5.0, "pending": 0.0, "unit": "days"},
        )
        self.assertEqual(self._balance()["remaining"], 10.0)

    def _leaves_in_all_states(self, employee):
        for offset, state in enumerate(STATES):
            day = self._hpe_day(offset)
            self._hpe_make_leave(employee, self.type_free, day, day, state=state)

    def test_pending_count_counts_confirm_and_validate1_only(self):
        self._leaves_in_all_states(self.employee_a)
        self.assertEqual(self._portal()._hpe_pending_leave_count(), 2)

    def test_pending_count_only_own(self):
        self._leaves_in_all_states(self.employee_b)
        self.assertEqual(self._portal()._hpe_pending_leave_count(), 0)

    def test_pending_count_is_int(self):
        self.assertIs(type(self._portal()._hpe_pending_leave_count()), int)
