"""The demo data of spec 005. Runs only where demo data is loaded (`make demo-ci`)."""

from unittest import SkipTest

from odoo import fields
from odoo.tests import TransactionCase, tagged
from odoo.tests.common import loaded_demo_data


@tagged("post_install", "-at_install")
class TestTimeOffDemo(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if not loaded_demo_data(cls.env):
            raise SkipTest("Demo data is not loaded")
        cls.paid = cls.env.ref("hr_holidays.leave_type_paid_time_off")

    def _employee(self, name):
        """The demo employee, as the portal gets it from the session."""
        user = self.env.ref(f"hr_portal_eg.hpe_user_{name}")
        employee = (
            self.env["hr.employee"]
            .with_user(user)
            .with_company(user.company_id)
            ._hpe_get_portal_employee()
        )
        self.assertEqual(
            employee.id, self.env.ref(f"hr_portal_eg.hpe_employee_{name}").id
        )
        return employee

    def test_demo_allocations_and_requests(self):
        for name in ("mona", "youssef", "ahmed"):
            with self.subTest(employee=name):
                allocation = self.env.ref(f"hr_portal_eg_leave.hpe_leave_alloc_{name}")
                self.assertEqual(allocation.state, "validate")
                self.assertEqual(allocation.number_of_days, 21)
        # What the pages show, as in quickstart.md §2.
        mona = self._employee("mona")._hpe_time_off_page_values()
        self.assertEqual(
            [(row["portal_status"], row["duration"]) for row in mona["rows"]],
            [("pending", "2 days"), ("approved", "2 days")],
        )
        self.assertTrue(mona["can_request_authorization"])
        self.assertEqual(self._employee("mona")._hpe_annual_leave_remaining_days(), 17)
        for name in ("youssef", "ahmed"):
            with self.subTest(employee=name):
                employee = self._employee(name)
                self.assertFalse(employee._hpe_time_off_page_values()["rows"])
                self.assertEqual(employee._hpe_annual_leave_remaining_days(), 21)
        today = fields.Date.today()
        approved = self.env.ref("hr_portal_eg_leave.hpe_leave_mona_approved")
        pending = self.env.ref("hr_portal_eg_leave.hpe_leave_mona_pending")
        self.assertLess(approved.request_date_to, today)
        self.assertGreater(pending.request_date_from, today)

    def test_demo_settings_and_roles(self):
        authorization = self.env.ref("hr_portal_eg_leave.hpe_leave_type_authorization")
        self.assertEqual(authorization.request_unit, "hour")
        self.assertFalse(authorization.requires_allocation)
        self.assertFalse(authorization.company_id or authorization.country_id)
        for name in ("nile_heights", "nile_heights_ksa"):
            company = self.env.ref(f"hr_portal_eg.hpe_company_{name}")
            self.assertEqual(company.hpe_annual_leave_type_id, self.paid)
            self.assertEqual(company.hpe_authorization_type_id, authorization)
        unpaid = self.env.ref("hr_holidays.leave_type_unpaid")
        self.assertEqual(unpaid.request_unit, "half_day")
        hala = self.env.ref("hr_portal_eg.hpe_user_hala")
        # The field shows the officers of the current company only.
        paid = self.paid.with_company(hala.company_id)
        self.assertIn(hala, paid.responsible_ids)
        self.assertTrue(hala.has_group("hr_holidays.group_hr_holidays_user"))
        # Odoo makes the manager of an employee the approver of the time off.
        mona = self.env.ref("hr_portal_eg.hpe_employee_mona")
        self.assertEqual(
            mona.leave_manager_id, self.env.ref("hr_portal_eg.hpe_user_karim")
        )
        offered = self._employee("mona")._hpe_leave_form_values()["types"]
        self.assertIn(self.paid.id, [leave_type["id"] for leave_type in offered])
        self.assertNotIn(authorization.id, [leave_type["id"] for leave_type in offered])
