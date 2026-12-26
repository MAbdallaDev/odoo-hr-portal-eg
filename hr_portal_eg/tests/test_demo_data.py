import base64
from unittest import SkipTest

from lxml import etree

from odoo.tests import TransactionCase, tagged
from odoo.tests.common import loaded_demo_data
from odoo.tools import file_open

XML_IDS = [
    "hpe_company_nile_heights",
    "hpe_company_nile_heights_ksa",
    "hpe_calendar_cairo",
    "hpe_calendar_riyadh",
    "hpe_department_sales",
    "hpe_department_hr",
    "hpe_department_it",
    "hpe_job_sales_rep",
    "hpe_job_sales_manager",
    "hpe_job_hr_officer",
    "hpe_job_it_support",
    "hpe_work_location_cairo_hq",
    "hpe_work_location_alexandria",
    "hpe_work_location_riyadh",
    "hpe_work_location_home",
    "hpe_work_location_minya",
    "hpe_user_mona",
    "hpe_user_youssef",
    "hpe_user_mostafa",
    "hpe_user_karim",
    "hpe_user_hala",
    "hpe_user_omar",
    "hpe_user_ahmed",
    "hpe_user_sara_customer",
    "hpe_employee_mona",
    "hpe_employee_youssef",
    "hpe_employee_mostafa",
    "hpe_employee_karim",
    "hpe_employee_hala",
    "hpe_employee_omar",
    "hpe_employee_ahmed",
]


@tagged("post_install", "-at_install")
class TestDemoData(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if not loaded_demo_data(cls.env):
            raise SkipTest("Demo data is not loaded")

    def _ref(self, name):
        return self.env.ref(f"hr_portal_eg.{name}")

    def test_company_names(self):
        self.assertEqual(
            self._ref("hpe_company_nile_heights").name, "Nile Heights Developments"
        )
        self.assertEqual(
            self._ref("hpe_company_nile_heights_ksa").name, "Nile Heights KSA"
        )

    def test_companies_have_the_demo_logo(self):
        with file_open("hr_portal_eg/static/img/hpe_demo_logo.png", "rb") as image:
            logo = image.read()
        for name in ("hpe_company_nile_heights", "hpe_company_nile_heights_ksa"):
            with self.subTest(company=name):
                company = self._ref(name)
                self.assertFalse(company.uses_default_logo)
                self.assertEqual(base64.b64decode(company.logo), logo)

    def test_companies_and_currencies(self):
        self.assertEqual(self._ref("hpe_company_nile_heights").currency_id.name, "EGP")
        self.assertEqual(
            self._ref("hpe_company_nile_heights_ksa").currency_id.name, "SAR"
        )
        self.assertEqual(self._ref("hpe_calendar_cairo").tz, "Africa/Cairo")
        self.assertEqual(self._ref("hpe_calendar_riyadh").tz, "Asia/Riyadh")

    def test_personas_groups(self):
        employee_group = self.env.ref("hr_portal_eg.group_hpe_employee")
        officer_group = self.env.ref("hr_portal_eg.group_hpe_officer")
        for name in ("mona", "youssef", "mostafa", "omar", "ahmed"):
            user = self._ref(f"hpe_user_{name}")
            self.assertTrue(user._is_portal(), name)
            self.assertIn(employee_group, user.group_ids, name)
        karim = self._ref("hpe_user_karim")
        self.assertTrue(karim.has_group("base.group_user"))
        self.assertFalse(karim.has_group("hr.group_hr_user"))
        self.assertFalse(karim.has_group("hr.group_hr_manager"))
        self.assertNotIn(employee_group, karim.group_ids)
        hala = self._ref("hpe_user_hala")
        self.assertIn(officer_group, hala.group_ids)
        self.assertFalse(hala.has_group("hr.group_hr_manager"))
        sara = self._ref("hpe_user_sara_customer")
        self.assertTrue(sara._is_portal())
        self.assertNotIn(employee_group, sara.group_ids)

    def test_portal_flags(self):
        enabled = {
            "mona": True,
            "youssef": True,
            "mostafa": True,
            "karim": False,
            "hala": False,
            "omar": False,
            "ahmed": True,
        }
        for name, flag in enabled.items():
            employee = self._ref(f"hpe_employee_{name}")
            self.assertEqual(employee.hpe_portal_enabled, flag, name)
            self.assertEqual(employee.user_id, self._ref(f"hpe_user_{name}"), name)

    def test_manager_links(self):
        karim = self._ref("hpe_employee_karim")
        self.assertEqual(self._ref("hpe_employee_mona").parent_id, karim)
        self.assertEqual(self._ref("hpe_employee_youssef").parent_id, karim)
        self.assertEqual(self._ref("hpe_employee_mostafa").parent_id, karim)
        for name in ("karim", "hala", "omar", "ahmed"):
            self.assertFalse(self._ref(f"hpe_employee_{name}").parent_id, name)

    def test_work_locations(self):
        expected = {
            "mona": "hpe_work_location_cairo_hq",
            "youssef": "hpe_work_location_alexandria",
            "mostafa": "hpe_work_location_cairo_hq",
            "karim": "hpe_work_location_cairo_hq",
            "hala": "hpe_work_location_cairo_hq",
            "omar": "hpe_work_location_home",
            "ahmed": "hpe_work_location_riyadh",
        }
        for name, location in expected.items():
            employee = self._ref(f"hpe_employee_{name}")
            self.assertEqual(employee.work_location_id, self._ref(location), name)
        self.assertEqual(self._ref("hpe_work_location_home").location_type, "home")
        self.assertEqual(
            self._ref("hpe_work_location_cairo_hq").location_type, "office"
        )

    def test_sara_has_no_employee(self):
        sara = self._ref("hpe_user_sara_customer")
        employees = (
            self.env["hr.employee"]
            .with_context(active_test=False)
            .search([("user_id", "=", sara.id)])
        )
        self.assertFalse(employees)

    def test_xml_ids_stable(self):
        for name in XML_IDS:
            self.assertTrue(self._ref(name).exists(), name)

    def test_every_person_and_location_has_an_arabic_name(self):
        found = {"hr.employee": 0, "hr.work.location": 0}
        for name in ("hpe_demo_companies.xml", "hpe_demo_employees.xml"):
            with file_open(f"hr_portal_eg/data/{name}", "rb") as data:
                records = etree.parse(data).findall("record")
            for node in records:
                if node.get("model") in found:
                    found[node.get("model")] += 1
                    with self.subTest(record=node.get("id")):
                        record = self._ref(node.get("id"))
                        self.assertRegex(
                            record.hpe_name_ar or "", "^[\u0621-\u064a ]+$"
                        )
        self.assertEqual(found, {"hr.employee": 7, "hr.work.location": 5})
