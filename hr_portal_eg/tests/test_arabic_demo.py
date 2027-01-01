"""The Arabic of the demo data that Odoo translates: departments, jobs, contracts."""

from unittest import SkipTest

from odoo.tests import TransactionCase, tagged
from odoo.tests.common import loaded_demo_data

from .translation_helpers import HPE_ARABIC_LANG

DEMO_NAMES = {
    "hpe_department_sales": ("Sales", "المبيعات"),
    "hpe_department_hr": ("Human Resources", "الموارد البشرية"),
    "hpe_department_it": ("IT", "تقنية المعلومات"),
    "hpe_job_sales_rep": ("Sales Representative", "مندوب مبيعات"),
    "hpe_job_sales_manager": ("Sales Manager", "مدير المبيعات"),
    "hpe_job_hr_officer": ("HR Officer", "مسؤول موارد بشرية"),
    "hpe_job_it_support": ("IT Support", "دعم تقني"),
}


@tagged("post_install", "-at_install")
class TestArabicDemo(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        if not loaded_demo_data(cls.env):
            raise SkipTest("Demo data is not loaded")
        cls.env["res.lang"]._activate_lang(HPE_ARABIC_LANG)
        cls.env["ir.module.module"].search(
            [("name", "in", ("hr", "hr_portal_eg"))]
        )._update_translations([HPE_ARABIC_LANG])

    def _name(self, xml_id, lang):
        return self.env.ref(xml_id).with_context(lang=lang).name

    def test_departments_and_jobs_in_arabic(self):
        for xml_id, (_english, arabic) in DEMO_NAMES.items():
            with self.subTest(xml_id=xml_id):
                name = self._name(f"hr_portal_eg.{xml_id}", HPE_ARABIC_LANG)
                self.assertEqual(name, arabic)

    def test_contract_type_in_arabic(self):
        mona = self.env.ref("hr_portal_eg.hpe_employee_mona")
        contract_type = mona.contract_type_id.with_context(lang=HPE_ARABIC_LANG)
        self.assertEqual(contract_type.name, "دائم")

    def test_english_unchanged(self):
        for xml_id, (english, _arabic) in DEMO_NAMES.items():
            with self.subTest(xml_id=xml_id):
                self.assertEqual(self._name(f"hr_portal_eg.{xml_id}", "en_US"), english)
        mona = self.env.ref("hr_portal_eg.hpe_employee_mona")
        self.assertEqual(
            mona.contract_type_id.with_context(lang="en_US").name, "Permanent"
        )
