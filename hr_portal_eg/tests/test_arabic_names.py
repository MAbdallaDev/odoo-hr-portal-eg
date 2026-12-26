"""The Arabic names that HR types: who may use the fields (spec 018)."""

import logging

from lxml import etree, html

from odoo.exceptions import AccessError
from odoo.tests import tagged

from .common_access import HpeAccessHttpCommon
from .common_profile import HpeProfileCommon, HpeProfileHttpCommon
from .test_profile_pages import HPE_PROFILE_MAX_QUERIES
from .translation_helpers import HPE_ARABIC_LANG, HpeArabicMixin

_logger = logging.getLogger(__name__)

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

    def test_change_is_in_the_chatter(self):
        self.env.flush_all()
        self.env.cr.precommit.run()
        before = self.employee_a.message_ids
        self.employee_a.with_user(self.user_officer).hpe_name_ar = "منى"
        self.env.flush_all()
        self.env.cr.precommit.run()

        changes = (self.employee_a.message_ids - before).sudo().tracking_value_ids
        self.assertEqual(changes.field_id.mapped("name"), ["hpe_name_ar"])
        self.assertEqual(changes.old_value_char, NAME_AR)
        self.assertEqual(changes.new_value_char, "منى")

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


class HpeArabicNamesMixin:
    """Arabic names for the fixtures of HpeProfileMixin, typed as HR does it."""

    @classmethod
    def _hpe_arabic_names(cls):
        cls.env["res.lang"]._activate_lang(HPE_ARABIC_LANG)
        cls.employee_a.hpe_name_ar = NAME_AR
        cls.manager.hpe_name_ar = "ميا المديرة"
        cls.colleague.hpe_name_ar = "آدم الزميل"
        cls.location.hpe_name_ar = LOCATION_AR
        cls.dept_sales.with_context(lang=HPE_ARABIC_LANG).name = "المبيعات"
        cls.job_sales.with_context(lang=HPE_ARABIC_LANG).name = "مندوب مبيعات"


@tagged("post_install", "-at_install")
class TestArabicValues(HpeArabicNamesMixin, HpeProfileCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_arabic_names()

    def _as_a(self, lang=HPE_ARABIC_LANG):
        """The employee as a page of the portal has it: no superuser, one language."""
        return self.employee_a.with_user(self.user_a).with_context(lang=lang)

    def test_welcome_and_header(self):
        header = self._as_a()._hpe_portal_header_values()
        self.assertEqual(header["name"], NAME_AR)
        self.assertEqual(header["job_title"], "مندوب مبيعات")
        self.assertEqual(self._as_a()._hpe_account_header_values()["name"], NAME_AR)

    def test_profile(self):
        values = self._as_a()._hpe_profile_values()
        self.assertEqual(values["name"], NAME_AR)
        self.assertEqual(values["job_title"], "مندوب مبيعات")

    def test_contract(self):
        values = self._as_a()._hpe_contract_values()
        self.assertEqual(values["manager"], "ميا المديرة")
        self.assertEqual(values["work_location"], LOCATION_AR)
        self.assertEqual(values["job_title"], "مندوب مبيعات")

    def test_department(self):
        self.colleague.write(
            {"job_id": self.job_sales.id, "job_title": "HPE Sales Rep"}
        )
        values = self._as_a()._hpe_department_values()
        self.assertEqual(values["manager"], "ميا المديرة")
        self.assertEqual(
            [(row["name"], row["job_title"]) for row in values["members"]],
            [("آدم الزميل", "مندوب مبيعات"), (NAME_AR, "مندوب مبيعات")],
        )

    def test_empty_arabic_name_shows_normal_name(self):
        records = self.employee_a | self.manager | self.colleague
        for empty in (False, "", "   "):
            with self.subTest(empty=empty):
                records.write({"hpe_name_ar": empty})
                self.location.hpe_name_ar = empty
                employee = self._as_a()
                name = self.employee_a.name
                self.assertEqual(employee._hpe_portal_header_values()["name"], name)
                self.assertEqual(employee._hpe_account_header_values()["name"], name)
                self.assertEqual(employee._hpe_profile_values()["name"], name)
                contract = employee._hpe_contract_values()
                self.assertEqual(contract["manager"], "HPE Manager Mia")
                self.assertEqual(contract["work_location"], "HPE Cairo HQ")
                department = employee._hpe_department_values()
                self.assertEqual(department["manager"], "HPE Manager Mia")
                self.assertEqual(
                    [row["name"] for row in department["members"]],
                    ["HPE Colleague Col", name],
                )

    def test_english_page_shows_normal_name(self):
        for lang in ("en_US", None):
            with self.subTest(lang=lang):
                employee = self._as_a(lang)
                values = [
                    employee._hpe_portal_header_values(),
                    employee._hpe_account_header_values(),
                    employee._hpe_profile_values(),
                    employee._hpe_contract_values(),
                    employee._hpe_department_values(),
                ]
                self.assertNotRegex(repr(values), "[\u0600-\u06ff]")
                self.assertEqual(values[0]["name"], self.employee_a.name)
                self.assertEqual(values[0]["job_title"], "HPE Sales Rep")

    def test_job_and_department_translated_by_odoo(self):
        for lang, department, job in (
            (HPE_ARABIC_LANG, "المبيعات", "مندوب مبيعات"),
            ("en_US", "HPE Sales", "HPE Sales Rep"),
        ):
            with self.subTest(lang=lang):
                employee = self._as_a(lang)
                for values in (
                    employee._hpe_portal_header_values(),
                    employee._hpe_profile_values(),
                    employee._hpe_contract_values(),
                ):
                    self.assertEqual(values["department"], department)
                    self.assertEqual(values["job_title"], job)
                self.assertEqual(
                    employee._hpe_department_values()["department"], department
                )

    def test_custom_job_title_in_both_languages(self):
        self.employee_a.job_title = "Key Account Lead"
        for lang in (HPE_ARABIC_LANG, "en_US"):
            with self.subTest(lang=lang):
                employee = self._as_a(lang)
                for values in (
                    employee._hpe_portal_header_values(),
                    employee._hpe_profile_values(),
                    employee._hpe_contract_values(),
                ):
                    self.assertEqual(values["job_title"], "Key Account Lead")

    def test_empty_records_give_empty_text(self):
        for model in ("hr.employee", "hr.work.location"):
            self.assertEqual(self.env[model]._hpe_local_name(), "", model)
        self.assertEqual(self.env["hr.employee"]._hpe_job_title_text(), "")

    def test_colleagues_sorted_by_normal_name(self):
        # The Arabic names stand in the opposite order of the normal ones.
        self.colleague.hpe_name_ar = "ياسر"
        self.employee_a.hpe_name_ar = "أحمد"
        for lang in (HPE_ARABIC_LANG, "en_US"):
            with self.subTest(lang=lang):
                rows = self._as_a(lang)._hpe_department_values()["members"]
                self.assertEqual([row["is_me"] for row in rows], [False, True])


@tagged("post_install", "-at_install", "hpe_security")
class TestArabicPagesSecurity(
    HpeArabicMixin, HpeArabicNamesMixin, HpeProfileHttpCommon
):
    DASHBOARD = "/ar/my/ess"
    PROFILE = "/ar/my/ess/profile"
    CONTRACT = "/ar/my/ess/contract"
    DEPARTMENT = "/ar/my/ess/department"
    HEADER = "/ar/my/security"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_arabic_setup(["hr_portal_eg"], cls.user_a)
        cls._hpe_arabic_names()

    def _arabic_page(self, path):
        response = self.url_open(path, allow_redirects=False)
        self.assertEqual(response.status_code, 200, path)
        self.assertEqual(html.fromstring(response.text).get("dir"), "rtl", path)
        return response.text

    def test_hostile_arabic_names_escaped(self):
        records = {
            "person": self.employee_a,
            "manager": self.manager,
            "colleague": self.colleague,
            "location": self.location,
        }
        for mark, record in records.items():
            record.hpe_name_ar = (
                f'<script>{mark}()</script>"><img src=x onerror={mark}()>'
            )
        self._hpe_login("hpe_emp_a")
        for path, marks in (
            (self.DASHBOARD, ("person",)),
            (self.HEADER, ("person",)),
            (self.PROFILE, ("person",)),
            (self.CONTRACT, ("person", "manager", "location")),
            (self.DEPARTMENT, ("person", "manager", "colleague")),
        ):
            text = self._arabic_page(path)
            document = html.fromstring(text)
            self.assertFalse(document.xpath("//img[@onerror]"), path)
            for mark in marks:
                with self.subTest(path=path, mark=mark):
                    self.assertIn(f"&lt;script&gt;{mark}()", text)
                    self.assertNotIn(f"<script>{mark}()", text)

    def test_other_company_not_listed(self):
        shared = self.env["hr.department"].create(
            {"name": "HPE Shared Dept", "company_id": False}
        )
        (self.employee_a | self.colleague).write({"department_id": shared.id})
        self.employee_c.write({"department_id": shared.id, "hpe_name_ar": "سارة"})
        self.employee_b.hpe_name_ar = "بسمة"
        self._hpe_login("hpe_emp_a")

        department = self._arabic_page(self.DEPARTMENT)

        self.assertIn("آدم الزميل", department)
        for path in (self.DASHBOARD, self.PROFILE, self.CONTRACT, self.DEPARTMENT):
            text = self._arabic_page(path)
            for employee in (self.employee_b, self.employee_c):
                with self.subTest(path=path, employee=employee.name):
                    self.assertNotIn(employee.hpe_name_ar, text)
                    self.assertNotIn(employee.name, text)

    def _department_queries(self, colleagues):
        self._arabic_page(self.DEPARTMENT)
        before = self.cr.sql_log_count
        text = self._arabic_page(self.DEPARTMENT)
        count = self.cr.sql_log_count - before
        self.assertEqual(text.count("زميل رقم"), colleagues - 1)
        _logger.info(
            "HPE_DEPARTMENT_QUERY_COUNT colleagues=%s count=%s", colleagues, count
        )
        return count

    def test_queries_do_not_grow_with_colleagues(self):
        self._hpe_login("hpe_emp_a")
        few = self._department_queries(1)
        self.env["hr.employee"].create(
            [
                {
                    "name": f"HPE Colleague {number}",
                    "hpe_name_ar": f"زميل رقم {number}",
                    "company_id": self.company_a.id,
                    "department_id": self.dept_sales.id,
                    "job_id": self.job_sales.id,
                }
                for number in range(2, 26)
            ]
        )

        many = self._department_queries(25)

        self.assertGreater(few, 0)
        self.assertEqual(many, few)
        self.assertLessEqual(many, HPE_PROFILE_MAX_QUERIES)
