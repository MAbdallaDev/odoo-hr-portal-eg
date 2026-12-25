"""The Arabic names that HR types: who may use the fields (spec 018)."""

from lxml import etree

from odoo.exceptions import AccessError
from odoo.tests import tagged

from .common_access import HpeAccessHttpCommon

NAME_AR = "منى عادل"
LOCATION_AR = "المقر الرئيسي بالقاهرة"


@tagged("post_install", "-at_install", "hpe_security")
class TestArabicNameAccess(HpeAccessHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()
        cls._hpe_access_setup()
        cls.employee_a.hpe_name_ar = NAME_AR

    def _form(self, user):
        view = self.env.ref("hr.view_employee_form")
        arch = self.env["hr.employee"].with_user(user).get_view(view.id, "form")["arch"]
        return etree.fromstring(arch.encode())

    def test_officer_reads_and_writes(self):
        for user in (self.user_officer, self.user_noof):
            with self.subTest(user=user.login):
                employee = self.employee_a.with_user(user)
                self.assertEqual(
                    employee.read(["hpe_name_ar"])[0]["hpe_name_ar"], NAME_AR
                )
                employee.write({"hpe_name_ar": "منى"})
                self.assertEqual(self.employee_a.hpe_name_ar, "منى")
                self.employee_a.hpe_name_ar = NAME_AR

    def test_internal_user_refused(self):
        employee = self.employee_a.with_user(self.user_internal_plain)
        with self.assertRaises(AccessError):
            employee.read(["hpe_name_ar"])
        with self.assertRaises(AccessError):
            employee.write({"hpe_name_ar": "x"})
        self.assertNotIn("hpe_name_ar", employee.fields_get())
        self.assertEqual(self.employee_a.hpe_name_ar, NAME_AR)

    def test_portal_user_refused(self):
        own = self.employee_a.ids
        for login in ("hpe_emp_a", "hpe_customer"):
            for method, args in (
                ("read", [own, ["hpe_name_ar"]]),
                ("write", [own, {"hpe_name_ar": "x"}]),
                ("search_read", [[("hpe_name_ar", "!=", False)], ["hpe_name_ar"]]),
            ):
                with self.subTest(login=login, method=method):
                    self.assertCallKwDenied(login, "hr.employee", method, args)
        self.employee_a.invalidate_recordset()
        self.assertEqual(self.employee_a.hpe_name_ar, NAME_AR)

    def test_not_on_public_employee_nor_user(self):
        for model in ("hr.employee.public", "res.users"):
            self.assertNotIn("hpe_name_ar", self.env[model]._fields, model)

    def test_not_copied(self):
        # Not copy(): Odoo gives the new employee two versions of the same day.
        self.assertNotIn("hpe_name_ar", self.employee_a.copy_data()[0])

    def test_field_in_form_for_officer_only(self):
        fields = self._form(self.user_officer).xpath("//field[@name='hpe_name_ar']")
        self.assertEqual(len(fields), 1)
        # Under the name: the first field after it.
        before = fields[0].xpath("preceding::field[1]")
        self.assertEqual(before[0].get("name"), "name")
        # The form of a user without the group is the one of the public employee.
        view = (
            self.env["hr.employee"]
            .with_user(self.user_internal_plain)
            .get_view(self.env.ref("hr.view_employee_form").id, "form")
        )
        self.assertNotIn("hpe_name_ar", view["arch"])


@tagged("post_install", "-at_install")
class TestArabicLocationField(HpeAccessHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()
        cls.location = cls.env["hr.work.location"].create(
            {
                "name": "HPE Cairo HQ",
                "company_id": cls.company_a.id,
                "address_id": cls.company_a.partner_id.id,
                "hpe_name_ar": LOCATION_AR,
            }
        )

    def test_field_in_form(self):
        view = self.env.ref("hr.hr_work_location_form_view")
        arch = self.location.with_user(self.user_manager).get_view(view.id, "form")
        fields = etree.fromstring(arch["arch"].encode()).xpath(
            "//field[@name='name']/following-sibling::field[1]"
        )
        self.assertEqual(fields[0].get("name"), "hpe_name_ar")

    def test_hr_manager_writes(self):
        location = self.location.with_user(self.user_manager)
        location.write({"hpe_name_ar": "القاهرة"})
        self.assertEqual(location.hpe_name_ar, "القاهرة")
        plain = self.location.with_user(self.user_internal_plain)
        self.assertEqual(plain.hpe_name_ar, "القاهرة")
        with self.assertRaises(AccessError):
            plain.write({"hpe_name_ar": "x"})

    def test_portal_user_refused(self):
        ids = self.location.ids
        for login in ("hpe_emp_a", "hpe_customer"):
            for method, args in (
                ("read", [ids, ["hpe_name_ar"]]),
                ("write", [ids, {"hpe_name_ar": "x"}]),
            ):
                with self.subTest(login=login, method=method):
                    self.assertCallKwDenied(login, "hr.work.location", method, args)
        self.location.invalidate_recordset()
        self.assertEqual(self.location.hpe_name_ar, LOCATION_AR)
