from odoo.tests import tagged

from .common_profile import HpeProfileCommon


@tagged("post_install", "-at_install")
class TestProfileValues(HpeProfileCommon):
    def test_keys(self):
        values = self.employee_a._hpe_profile_values()
        self.assertEqual(
            set(values),
            {
                "name",
                "avatar",
                "job_title",
                "company",
                "department",
                "work_location",
                "work_email",
                "work_phone",
                "mobile_phone",
            },
        )

    def test_values_of_employee_a(self):
        values = self.employee_a._hpe_profile_values()
        self.assertEqual(values["name"], self.employee_a.name)
        self.assertEqual(values["job_title"], "HPE Sales Rep")
        self.assertEqual(values["company"], self.company_a.name)
        self.assertEqual(values["department"], "HPE Sales")
        self.assertEqual(values["work_location"], self.location.name)
        self.assertEqual(values["work_email"], "emp.a@example.test")
        self.assertEqual(values["work_phone"], "+20 100 000 0001")
        self.assertEqual(values["mobile_phone"], "+20 100 000 0002")

    def test_plain_values_only(self):
        values = self.employee_a._hpe_profile_values()
        for key, value in values.items():
            self.assertIsInstance(value, str, key)

    def test_called_with_portal_env(self):
        values = self.employee_a.with_user(self.user_a)._hpe_profile_values()
        self.assertEqual(values["name"], self.employee_a.name)
        self.assertEqual(values["job_title"], "HPE Sales Rep")

    def test_avatar_is_data_uri(self):
        values = self.employee_a._hpe_profile_values()
        self.assertTrue(values["avatar"].startswith("data:image/"))

        employee = self.env["hr.employee"].create(
            {"name": "HPE No Image", "company_id": self.company_a.id}
        )
        employee.image_1920 = False
        values = employee._hpe_profile_values()
        self.assertTrue(values["avatar"].startswith("data:image/"))

    def test_empty_values_are_empty_strings(self):
        employee = self.env["hr.employee"].create(
            {"name": "HPE Empty", "company_id": self.company_a.id}
        )
        values = employee._hpe_profile_values()
        for key in (
            "department",
            "work_location",
            "work_email",
            "work_phone",
            "mobile_phone",
        ):
            self.assertEqual(values[key], "", key)

    def test_job_title_falls_back_to_job_position(self):
        employee = self.env["hr.employee"].create(
            {"name": "HPE Fallback", "company_id": self.company_a.id}
        )
        version = employee.current_version_id
        version.write({"job_id": self.job_sales.id})
        version.write({"job_title": ""})
        self.assertEqual(version.job_title, "")
        values = employee._hpe_profile_values()
        self.assertEqual(values["job_title"], "HPE Sales Rep")

    def test_no_sensitive_key(self):
        values = self.employee_a._hpe_profile_values()
        for marker in self.HPE_MARKERS.values():
            self.assertNotIn(marker, repr(values))

    def test_ensure_one(self):
        employees = self.employee_a | self.employee_b
        with self.assertRaises(ValueError):
            employees._hpe_profile_values()
