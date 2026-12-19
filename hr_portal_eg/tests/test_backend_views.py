from lxml import etree

from odoo import Command
from odoo.tests import new_test_user, tagged
from odoo.tools.safe_eval import safe_eval

from .common_access import HpeAccessCommon


@tagged("post_install", "-at_install")
class TestBackendViews(HpeAccessCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()
        cls._hpe_access_setup()

    def _view(self, xml_id, view_type, user):
        view = self.env.ref(xml_id)
        result = (
            self.env["hr.employee"]
            .with_user(user)
            .get_view(view_id=view.id, view_type=view_type)
        )
        return etree.fromstring(result["arch"].encode())

    def _form(self, user=None):
        return self._view("hr.view_employee_form", "form", user or self.user_officer)

    def _search(self, user=None):
        return self._view(
            "hr.view_employee_filter", "search", user or self.user_officer
        )

    def test_form_has_buttons_and_badge(self):
        form = self._form()

        self.assertTrue(form.xpath("//button[@name='action_hpe_grant_portal_access']"))
        self.assertTrue(form.xpath("//button[@name='action_hpe_revoke_portal_access']"))
        self.assertTrue(
            form.xpath("//field[@name='hpe_portal_state'][@widget='badge']")
        )

        plain_form = self._form(self.user_noof)

        self.assertFalse(
            plain_form.xpath("//button[@name='action_hpe_grant_portal_access']")
        )
        self.assertFalse(
            plain_form.xpath("//button[@name='action_hpe_revoke_portal_access']")
        )
        self.assertTrue(
            plain_form.xpath("//field[@name='hpe_portal_state'][@widget='badge']")
        )

    def test_buttons_invisible_conditions(self):
        form = self._form()

        grant = form.xpath("//button[@name='action_hpe_grant_portal_access']")
        revoke = form.xpath("//button[@name='action_hpe_revoke_portal_access']")
        self.assertEqual(len(grant), 1)
        self.assertEqual(len(revoke), 1)
        self.assertEqual(
            grant[0].get("invisible"),
            "hpe_portal_state == 'active' or not active",
        )
        self.assertEqual(revoke[0].get("invisible"), "not hpe_portal_enabled")
        self.assertEqual(
            revoke[0].get("confirm"),
            "Revoke the portal access of this employee? "
            "The employee will not be able to use Employee Self-Service.",
        )
        for name in ("hpe_portal_enabled", "hpe_portal_state", "active"):
            fields = form.xpath(f"//header//field[@name='{name}']")
            self.assertEqual(len(fields), 1, name)
            self.assertEqual(fields[0].get("invisible"), "1", name)

    def test_search_filters_exist(self):
        search = self._search()

        expected = {
            "hpe_portal_granted": "Portal Access Granted",
            "hpe_portal_not_granted": "No Portal Access",
            "hpe_portal_attention": "Portal Access Needs Attention",
        }
        for name, label in expected.items():
            with self.subTest(filter=name):
                nodes = search.xpath(f"//filter[@name='{name}']")
                self.assertEqual(len(nodes), 1)
                self.assertEqual(nodes[0].get("string"), label)
                self.assertTrue(nodes[0].get("domain"))

    def test_attention_filter_domain(self):
        search = self._search()
        filter_node = search.xpath("//filter[@name='hpe_portal_attention']")[0]
        domain = safe_eval(filter_node.get("domain"))

        user = new_test_user(
            self.env,
            login="hpe_backend_archived",
            groups="base.group_portal",
            company_id=self.company_a.id,
            company_ids=[Command.set(self.company_a.ids)],
        )
        broken = self._hpe_make_employee(
            "Backend Archived User",
            "backend.archived@example.com",
            user_id=user.id,
            hpe_portal_enabled=True,
        )
        user.sudo().write({"active": False})

        found = self.env["hr.employee"].search(domain)

        self.assertIn(broken, found)
        self.assertNotIn(self.employee_a, found)
        self.assertNotIn(self.employee_b, found)

    def test_list_view_loads(self):
        action = self.env.ref("hr_portal_eg.action_hpe_portal_access")
        self.assertEqual(action.name, "Portal Access")
        self.assertEqual(action.res_model, "hr.employee")
        self.assertEqual(action.view_mode, "list,form")
        self.assertEqual(
            action.view_id,
            self.env.ref("hr_portal_eg.hr_employee_view_list_hpe_access"),
        )
        self.assertEqual(action.search_view_id, self.env.ref("hr.view_employee_filter"))

        self.user_officer.sudo().write(
            {"group_ids": [Command.link(self.env.ref("base.group_multi_company").id)]}
        )
        view = (
            self.env["hr.employee"]
            .with_user(self.user_officer)
            .get_view(view_id=action.view_id.id, view_type="list")
        )
        arch = etree.fromstring(view["arch"].encode())

        for name in (
            "name",
            "department_id",
            "job_id",
            "company_id",
            "work_email",
            "user_id",
            "hpe_portal_state",
            "active",
        ):
            with self.subTest(field=name):
                self.assertTrue(arch.xpath(f"//field[@name='{name}']"))
        self.assertTrue(
            arch.xpath("//field[@name='user_id'][@widget='many2one_avatar_user']")
        )
        self.assertTrue(
            arch.xpath("//field[@name='hpe_portal_state'][@widget='badge']")
        )

    def test_menus_visible_for_officer_not_plain(self):
        root = self.env.ref("hr_portal_eg.menu_hpe_root")
        access = self.env.ref("hr_portal_eg.menu_hpe_portal_access")
        menus = self.env["ir.ui.menu"]

        officer_ids = menus.with_user(self.user_officer)._visible_menu_ids()
        self.assertIn(root.id, officer_ids)
        self.assertIn(access.id, officer_ids)

        plain_ids = menus.with_user(self.user_internal_plain)._visible_menu_ids()
        self.assertNotIn(root.id, plain_ids)
        self.assertNotIn(access.id, plain_ids)

        admin = self.env.ref("base.user_admin")
        self.assertTrue(admin.has_group("hr_portal_eg.group_hpe_manager"))
        manager_ids = menus.with_user(admin)._visible_menu_ids()
        self.assertIn(root.id, manager_ids)
        self.assertIn(access.id, manager_ids)

        settings = self.env.ref("hr_portal_eg.menu_hpe_settings")
        self.assertIn(settings.id, manager_ids)
        self.assertNotIn(settings.id, officer_ids)
        self.assertNotIn(settings.id, plain_ids)
