"""The demo data of spec 005. Runs only where demo data is loaded (`make demo-ci`)."""

from unittest import SkipTest

from odoo import fields
from odoo.tests import TransactionCase, tagged
from odoo.tests.common import loaded_demo_data

from odoo.addons.hr_portal_eg.tests.translation_helpers import HPE_ARABIC_LANG

# In the order of the form, with the unit in which a request is counted.
DEMO_TYPES = {
    "annual": ("Annual leave", "إجازة سنوية", "day"),
    "casual": ("Casual leave", "إجازة عارضة", "day"),
    "sick": ("Sick leave", "إجازة مرضية", "day"),
    "unpaid": ("Unpaid leave", "إجازة بدون أجر", "half_day"),
    "maternity": ("Maternity leave", "إجازة وضع", "day"),
    "hajj": ("Hajj leave", "إجازة حج", "day"),
    "bereavement": ("Bereavement leave", "إجازة وفاة", "day"),
    "authorization": ("Authorization", "إذن", "hour"),
}
WITH_BALANCE = {"annual": 14, "casual": 7}
WITH_ACCESS = ("mona", "youssef", "mostafa", "ahmed")


@tagged("post_install", "-at_install")
class TestTimeOffDemo(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if not loaded_demo_data(cls.env):
            raise SkipTest("Demo data is not loaded")
        cls.types = {
            name: cls.env.ref(f"hr_portal_eg_leave.hpe_leave_type_{name}")
            for name in DEMO_TYPES
        }
        cls.annual = cls.types["annual"]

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

    def test_only_the_short_list_is_offered(self):
        marked = (
            self.env["hr.leave.type"]
            .with_context(active_test=False)
            .search([("hpe_portal_available", "=", True)])
        )
        self.assertEqual(set(marked), set(self.types.values()))
        for name in WITH_ACCESS:
            with self.subTest(employee=name):
                offered = self._employee(name)._hpe_leave_form_values()["types"]
                self.assertEqual(
                    [(row["name"], row["request_unit"]) for row in offered],
                    [
                        (english, unit)
                        for english, _arabic, unit in DEMO_TYPES.values()
                        if unit != "hour"
                    ],
                )

    def test_types_in_arabic(self):
        self.env["res.lang"]._activate_lang(HPE_ARABIC_LANG)
        self.env["ir.module.module"]._get("hr_portal_eg_leave")._update_translations(
            [HPE_ARABIC_LANG]
        )
        for name, (_english, arabic, _unit) in DEMO_TYPES.items():
            with self.subTest(type=name):
                in_arabic = self.types[name].with_context(lang=HPE_ARABIC_LANG)
                self.assertEqual(in_arabic.name, arabic)

    def test_types_of_the_demo(self):
        for name, leave_type in self.types.items():
            with self.subTest(type=name):
                self.assertFalse(leave_type.company_id or leave_type.country_id)
                self.assertEqual(leave_type.requires_allocation, name in WITH_BALANCE)
                self.assertEqual(leave_type.support_document, name == "sick")

    def test_native_types_are_kept(self):
        # Only the switch of the portal is off: HR uses them in Odoo as before.
        for name in ("paid_time_off", "unpaid", "sick_time_off"):
            with self.subTest(type=name):
                native = self.env.ref(f"hr_holidays.leave_type_{name}")
                self.assertTrue(native.active)
                self.assertFalse(native.hpe_portal_available)
        unpaid = self.env.ref("hr_holidays.leave_type_unpaid")
        self.assertEqual(unpaid.request_unit, "hour")

    def test_demo_allocations_and_requests(self):
        for name in WITH_ACCESS:
            for leave_type, days in WITH_BALANCE.items():
                with self.subTest(employee=name, type=leave_type):
                    allocation = self.env.ref(
                        f"hr_portal_eg_leave.hpe_leave_alloc_{name}_{leave_type}"
                    )
                    self.assertEqual(
                        allocation.holiday_status_id, self.types[leave_type]
                    )
                    self.assertEqual(allocation.state, "validate")
                    self.assertEqual(allocation.number_of_days, days)
        # What the pages show, as in quickstart.md §2.
        mona = self._employee("mona")._hpe_time_off_page_values()
        self.assertEqual(
            [(row["portal_status"], row["duration"]) for row in mona["rows"]],
            [("pending", "2 days"), ("approved", "2 days")],
        )
        self.assertTrue(mona["can_request_authorization"])
        self.assertEqual(self._employee("mona")._hpe_annual_leave_remaining_days(), 10)
        for name in ("youssef", "mostafa", "ahmed"):
            with self.subTest(employee=name):
                employee = self._employee(name)
                self.assertFalse(employee._hpe_time_off_page_values()["rows"])
                self.assertEqual(employee._hpe_annual_leave_remaining_days(), 14)
        today = fields.Date.today()
        approved = self.env.ref("hr_portal_eg_leave.hpe_leave_mona_approved")
        pending = self.env.ref("hr_portal_eg_leave.hpe_leave_mona_pending")
        self.assertLess(approved.request_date_to, today)
        self.assertGreater(pending.request_date_from, today)

    def test_demo_settings_and_roles(self):
        authorization = self.types["authorization"]
        for name in ("nile_heights", "nile_heights_ksa"):
            company = self.env.ref(f"hr_portal_eg.hpe_company_{name}")
            self.assertEqual(company.hpe_annual_leave_type_id, self.annual)
            self.assertEqual(company.hpe_authorization_type_id, authorization)
        hala = self.env.ref("hr_portal_eg.hpe_user_hala")
        # The field shows the officers of the current company only.
        for name, leave_type in self.types.items():
            if leave_type.leave_validation_type in ("hr", "both"):
                with self.subTest(type=name):
                    officers = leave_type.with_company(hala.company_id).responsible_ids
                    self.assertIn(hala, officers)
        self.assertTrue(hala.has_group("hr_holidays.group_hr_holidays_user"))
        # Odoo makes the manager of an employee the approver of the time off.
        mona = self.env.ref("hr_portal_eg.hpe_employee_mona")
        self.assertEqual(
            mona.leave_manager_id, self.env.ref("hr_portal_eg.hpe_user_karim")
        )
