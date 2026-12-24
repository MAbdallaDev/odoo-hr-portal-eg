from datetime import timedelta

from odoo.tests import tagged

from .common import HpeLeaveCommon


@tagged("post_install", "-at_install", "hpe_security")
class TestOfferedTypes(HpeLeaveCommon):
    def _offered(self, employee):
        """Ask as the portal user of the employee, like the controller does."""
        return employee.with_user(employee.user_id)._hpe_offered_leave_types()

    def test_returns_free_and_allocated_types(self):
        offered = self._offered(self.employee_a)
        for leave_type in (
            self.type_paid,
            self.type_free,
            self.type_half,
            self.type_hours,
            self.type_doc,
            self.type_auto,
        ):
            with self.subTest(name=leave_type.name):
                self.assertIn(leave_type, offered)

    def test_type_without_allocation_hidden(self):
        self.assertNotIn(self.type_noalloc, self._offered(self.employee_a))

    def test_hidden_flag_removes_type(self):
        self.assertNotIn(self.type_hidden, self._offered(self.employee_a))
        self.type_hidden.hpe_portal_available = True
        self.assertIn(self.type_hidden, self._offered(self.employee_a))

    def test_other_company_type_absent(self):
        self.assertNotIn(self.type_other_company, self._offered(self.employee_a))
        offered_c = self._offered(self.employee_c)
        self.assertIn(self.type_other_company, offered_c)
        self.assertNotIn(self.type_free, offered_c)

    def test_shared_type_visible_to_both_companies(self):
        shared = self._hpe_new_type("HPE Shared", company_id=False, country_id=False)
        self.assertIn(shared, self._offered(self.employee_a))
        self.assertIn(shared, self._offered(self.employee_c))

    def test_country_rule(self):
        self.company_a.country_id = self.env.ref("base.eg")
        egypt = self._hpe_new_type(
            "HPE Egypt", company_id=False, country_id=self.env.ref("base.eg").id
        )
        saudi = self._hpe_new_type(
            "HPE Saudi", company_id=False, country_id=self.env.ref("base.sa").id
        )
        offered = self._offered(self.employee_a)
        self.assertIn(egypt, offered)
        self.assertNotIn(saudi, offered)

    def test_archived_type_absent(self):
        self.type_free.active = False
        self.assertNotIn(self.type_free, self._offered(self.employee_a))
        archived = (
            self.employee_a.with_user(self.user_a)
            .with_context(active_test=False)
            ._hpe_offered_leave_types()
        )
        self.assertNotIn(self.type_free, archived)

    def test_no_allocation_for_other_employee(self):
        shared = self._hpe_new_type(
            "HPE Shared Paid",
            requires_allocation=True,
            company_id=False,
            country_id=False,
        )
        self._hpe_allocate(self.employee_b, shared, 5)
        self.assertIn(shared, self._offered(self.employee_b))
        self.assertNotIn(shared, self._offered(self.employee_a))
        self.assertNotIn(shared, self._offered(self.employee_c))

    def test_result_is_ordered_by_sequence(self):
        self.type_free.sequence = 1
        self.type_half.sequence = 2
        self.type_doc.sequence = 0
        offered = self._offered(self.employee_a)
        ordered = offered.filtered(
            lambda t: t in self.type_free | self.type_half | self.type_doc
        )
        self.assertEqual(
            ordered.ids, [self.type_doc.id, self.type_free.id, self.type_half.id]
        )

    def test_hour_type_only_when_authorization(self):
        self.assertNotIn(self.type_hours_other, self._offered(self.employee_a))
        self.assertIn(self.type_hours, self._offered(self.employee_a))
        self.company_a.hpe_authorization_type_id = False
        self.assertNotIn(self.type_hours, self._offered(self.employee_a))

    def test_allocation_of_a_later_period(self):
        """In December an employee asks for January: next year's allocation counts."""
        today = self.employee_a._hpe_today()
        for start, end, offered in (
            (timedelta(30), timedelta(300), True),
            (timedelta(30), None, True),
            (timedelta(-30), timedelta(0), True),
            (timedelta(-30), timedelta(-1), False),
        ):
            with self.subTest(start=start.days, end=end and end.days):
                leave_type = self._hpe_new_type("HPE Period", requires_allocation=True)
                self._hpe_allocate(
                    self.employee_a,
                    leave_type,
                    5,
                    date_from=today + start,
                    date_to=end is not None and today + end,
                )
                found = leave_type in self._offered(self.employee_a)
                self.assertIs(found, offered)

    def test_used_up_now_but_allocated_later(self):
        today = self.employee_a._hpe_today()
        leave_type = self._hpe_new_type("HPE Two Years", requires_allocation=True)
        self._hpe_allocate(
            self.employee_a, leave_type, 2, date_to=today + timedelta(30)
        )
        self._hpe_make_leave(
            self.employee_a, leave_type, self._hpe_day(0), self._hpe_day(1)
        )
        self.assertNotIn(leave_type, self._offered(self.employee_a))
        self._hpe_allocate(
            self.employee_a, leave_type, 2, date_from=today + timedelta(31)
        )
        self.assertIn(leave_type, self._offered(self.employee_a))
