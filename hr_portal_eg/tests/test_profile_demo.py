from datetime import datetime
from unittest import SkipTest

from dateutil.relativedelta import relativedelta

from odoo import fields
from odoo.tests import tagged
from odoo.tests.common import loaded_demo_data

from .common_profile import HpeProfileHttpCommon


@tagged("post_install", "-at_install")
class TestProfileDemo(HpeProfileHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if not loaded_demo_data(cls.env):
            raise SkipTest("Demo data is not loaded")

    def _demo_ref(self, name):
        return self.env.ref(f"hr_portal_eg.{name}")

    def test_contract_types(self):
        self.assertEqual(
            self._demo_ref("hpe_employee_mona").contract_type_id,
            self.env.ref("hr.contract_type_permanent"),
        )
        self.assertEqual(
            self._demo_ref("hpe_employee_youssef").contract_type_id,
            self.env.ref("hr.contract_type_temporary"),
        )
        self.assertEqual(
            self._demo_ref("hpe_employee_ahmed").contract_type_id,
            self.env.ref("hr.contract_type_full_time"),
        )

    def test_youssef_fixed_term_dates(self):
        employee = self._demo_ref("hpe_employee_youssef")
        today = datetime.today()
        self.assertEqual(
            fields.Date.to_date(employee.contract_date_end),
            (today + relativedelta(months=6)).date(),
        )
        self.assertEqual(
            fields.Date.to_date(employee.trial_date_end),
            (today + relativedelta(months=1)).date(),
        )

    def test_mona_old_version_exists_and_is_not_current(self):
        old = self._demo_ref("hpe_version_mona_old")
        mona = self._demo_ref("hpe_employee_mona")
        self.assertEqual(old.employee_id, mona)
        self.assertEqual(old.job_title, "Junior Sales Representative")
        self.assertNotEqual(mona.current_version_id, old)

    def test_mona_contract_values_ignore_old_version(self):
        values = self._demo_ref("hpe_employee_mona")._hpe_contract_values()
        text = repr(values)
        self.assertTrue(values["has_version"])
        self.assertNotIn("Junior Sales Representative", text)
        self.assertNotIn("7,311", text)
        self.assertNotIn("7311", text)

    def test_sales_department_manager(self):
        karim = self._demo_ref("hpe_employee_karim")
        self.assertEqual(self._demo_ref("hpe_department_sales").manager_id, karim)
        values = self._demo_ref("hpe_employee_mona")._hpe_department_values()
        self.assertEqual(values["manager"], "Karim Fathy")
        # Odoo gives a new department manager to every member without a manager;
        # Ahmed works for the other company and keeps none.
        self.assertFalse(self._demo_ref("hpe_employee_ahmed").parent_id)

    def test_demo_pages_200(self):
        self.authenticate("mona", "demo")
        for page in ("/my/ess/profile", "/my/ess/contract", "/my/ess/department"):
            with self.subTest(page=page):
                response = self.url_open(page)
                self.assertEqual(response.status_code, 200)

    def test_mona_second_time(self):
        values = self._demo_ref("hpe_employee_mona")._hpe_contract_values()
        rows = {row["day"]: row for row in values["schedule_rows"]}
        self.assertEqual(rows["Sunday"]["second_hours"], "10:00 - 18:00")
        self.assertEqual(rows["Thursday"]["second_hours"], "10:00 - 18:00")
        for day in ("Monday", "Tuesday", "Wednesday"):
            self.assertEqual(rows[day]["second_hours"], "", day)
