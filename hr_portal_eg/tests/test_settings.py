from lxml import etree

from odoo import Command
from odoo.exceptions import AccessError, ValidationError
from odoo.tests import tagged
from odoo.tools import mute_logger

from .common_access import HpeAccessCommon

UPLOAD_MESSAGE = "The maximum upload size must be between 1 and 25 MB."


@tagged("post_install", "-at_install")
class TestSettings(HpeAccessCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()
        cls._hpe_access_setup()

    def _admin(self):
        return self.env.ref("base.user_admin")

    def _settings_form(self):
        view = (
            self.env["res.config.settings"]
            .with_user(self._admin())
            .get_view(view_type="form")
        )
        return etree.fromstring(view["arch"].encode())

    def test_defaults(self):
        self.assertFalse(self.company_a.hpe_show_wage)
        self.assertEqual(self.company_a.hpe_max_upload_mb, 10)

    def test_company_scoped(self):
        admin = self._admin()
        admin.sudo().write({"company_ids": [Command.link(self.company_b.id)]})
        settings = (
            self.env["res.config.settings"]
            .with_user(admin)
            .with_company(self.company_b)
            .create({"hpe_show_wage": True, "hpe_max_upload_mb": 5})
        )

        settings.execute()

        self.company_a.invalidate_recordset()
        self.company_b.invalidate_recordset()
        self.assertFalse(self.company_a.hpe_show_wage)
        self.assertEqual(self.company_a.hpe_max_upload_mb, 10)
        self.assertTrue(self.company_b.hpe_show_wage)
        self.assertEqual(self.company_b.hpe_max_upload_mb, 5)

    def test_upload_range(self):
        for value in (0, 26):
            with (
                self.subTest(value=value),
                mute_logger("odoo.sql_db"),
                self.assertRaises(ValidationError) as caught,
            ):
                self.company_a.write({"hpe_max_upload_mb": value})
            self.assertEqual(str(caught.exception), UPLOAD_MESSAGE)

        for value in (1, 25):
            with self.subTest(value=value):
                self.company_a.write({"hpe_max_upload_mb": value})
                self.assertEqual(self.company_a.hpe_max_upload_mb, value)

    def test_view_has_app_and_blocks(self):
        form = self._settings_form()

        apps = form.xpath("//app[@name='hr_portal_eg']")
        self.assertEqual(len(apps), 1)
        self.assertTrue(form.xpath("//block[@name='hpe_contract_block']"))
        self.assertTrue(form.xpath("//block[@name='hpe_uploads_block']"))
        self.assertTrue(form.xpath("//setting[@id='hpe_show_wage_setting']"))
        self.assertTrue(form.xpath("//setting[@id='hpe_max_upload_setting']"))

    def test_view_extensible(self):
        self.env["ir.ui.view"].create(
            {
                "name": "HPE Settings Extension Test",
                "model": "res.config.settings",
                "inherit_id": self.env.ref(
                    "hr_portal_eg.res_config_settings_view_form"
                ).id,
                "arch": (
                    '<xpath expr="//app[@name=\'hr_portal_eg\']" position="inside">'
                    '<block name="hpe_test_block" title="Test block"/>'
                    "</xpath>"
                ),
            }
        )

        form = self._settings_form()

        self.assertTrue(
            form.xpath("//app[@name='hr_portal_eg']//block[@name='hpe_test_block']")
        )

    def test_manager_not_admin_cannot_save(self):
        self.assertFalse(self.user_manager.has_group("base.group_erp_manager"))
        settings = self.env["res.config.settings"].create({"hpe_show_wage": True})

        with self.assertRaises(AccessError):
            settings.with_user(self.user_manager).execute()

    def test_max_upload_bytes(self):
        employee = self.employee_a.with_user(self.user_a)

        self.assertEqual(employee._hpe_max_upload_bytes(), 10 * 1048576)

        self.company_a.write({"hpe_max_upload_mb": 5})
        self.company_a.invalidate_recordset()

        self.assertEqual(employee._hpe_max_upload_bytes(), 5 * 1048576)
