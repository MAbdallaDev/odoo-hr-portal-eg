from odoo.tests import tagged

from .common import HpeLeaveCommon


@tagged("post_install", "-at_install")
class TestBalances(HpeLeaveCommon):
    def _balances(self, employee):
        return employee.with_user(employee.user_id)._hpe_time_off_balances()

    def _remaining(self, employee):
        [balance] = self._balances(employee)
        return balance["remaining"]

    def test_only_allocation_types(self):
        self.assertEqual(
            self._balances(self.employee_a),
            [
                {
                    "type_id": self.type_paid.id,
                    "name": "HPE Paid",
                    "remaining": 10.0,
                    "unit": "days",
                    "remaining_text": "10 days",
                }
            ],
        )
        self.assertEqual(self._balances(self.employee_c), [])

    def test_pending_request_reduces_balance(self):
        self._hpe_make_leave(
            self.employee_a, self.type_paid, self._hpe_day(0), self._hpe_day(1)
        )
        self.assertEqual(self._remaining(self.employee_a), 8.0)

    def test_approved_request_reduces_balance(self):
        self._hpe_make_leave(
            self.employee_a,
            self.type_paid,
            self._hpe_day(0),
            self._hpe_day(2),
            state="validate",
        )
        self.assertEqual(self._remaining(self.employee_a), 7.0)

    def test_refused_request_does_not_reduce(self):
        self._hpe_make_leave(
            self.employee_a,
            self.type_paid,
            self._hpe_day(0),
            self._hpe_day(1),
            state="refuse",
        )
        self.assertEqual(self._remaining(self.employee_a), 10.0)

    def test_half_balance_text(self):
        self._hpe_allocate(self.employee_a, self.type_paid, 0.5)
        [balance] = self._balances(self.employee_a)
        self.assertEqual(balance["remaining_text"], "10.50 days")

    def test_hour_type_balance_unit(self):
        hours = self._hpe_new_type(
            "HPE Hours Paid", requires_allocation=True, request_unit="hour"
        )
        self.company_a.hpe_authorization_type_id = hours
        # Odoo stores an allocation in days: 5 days of 8 hours are 40 hours.
        self._hpe_allocate(self.employee_a, hours, 5)
        balance = next(
            b for b in self._balances(self.employee_a) if b["type_id"] == hours.id
        )
        self.assertEqual(balance["unit"], "hours")
        self.assertEqual(balance["remaining"], 40.0)
        self.assertEqual(balance["remaining_text"], "40 hours")

    def test_equals_native_dashboard_value(self):
        self._hpe_make_leave(
            self.employee_a, self.type_paid, self._hpe_day(0), self._hpe_day(1)
        )
        native = self.type_paid.get_allocation_data(
            self.employee_a, self.employee_a._hpe_today()
        )[self.employee_a][0][1]["virtual_remaining_leaves"]
        self.assertEqual(self._remaining(self.employee_a), native)

    def test_other_employee_not_included(self):
        self._hpe_make_leave(
            self.employee_b, self.type_paid, self._hpe_day(0), self._hpe_day(1)
        )
        self.assertEqual(self._remaining(self.employee_b), 8.0)
        self.assertEqual(self._remaining(self.employee_a), 10.0)
