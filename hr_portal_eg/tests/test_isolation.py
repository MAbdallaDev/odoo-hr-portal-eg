from odoo.exceptions import AccessError
from odoo.tests import tagged
from odoo.tests.common import JsonRpcException
from odoo.tools import mute_logger

from .common_access import HpeAccessHttpCommon
from .test_access_matrix import PORTAL_DENIED_MODELS

# Odoo's own addresses below /odoo. HpeHome.web_client only registers them again and
# never reads the path; no other rule of the addon may take a parameter.
WEB_CLIENT_MODULE = "odoo.addons.hr_portal_eg.controllers.web"
NATIVE_WEB_CLIENT_RULES = ("/odoo/<path:subpath>", "/scoped_app/<path:subpath>")


@tagged("post_install", "-at_install", "hpe_security")
class TestIsolation(HpeAccessHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._hpe_setup_base()
        cls._hpe_access_setup()

    def _rpc(self, model, method, args, kwargs=None):
        return self.make_jsonrpc_request(
            f"/web/dataset/call_kw/{model}/{method}",
            {
                "model": model,
                "method": method,
                "args": args,
                "kwargs": kwargs or {},
            },
        )

    def _assert_rpc_access_error(self, model, method, args):
        with mute_logger("odoo.http"), self.assertRaises(JsonRpcException) as caught:
            self._rpc(model, method, args)
        self.assertEqual(str(caught.exception), "odoo.exceptions.AccessError")

    def test_employee_cannot_use_other_employee_ids(self):
        routing_map = self.env["ir.http"].routing_map()
        own_rules = [
            rule
            for rule in routing_map.iter_rules()
            if (getattr(rule.endpoint, "__module__", "") or "").startswith(
                "odoo.addons.hr_portal_eg."
            )
        ]

        self.assertIn("/my/ess", {rule.rule for rule in own_rules})
        for rule in own_rules:
            if (
                rule.rule in NATIVE_WEB_CLIENT_RULES
                and rule.endpoint.__module__ == WEB_CLIENT_MODULE
                and rule.endpoint.__qualname__ == "HpeHome.web_client"
            ):
                continue
            with self.subTest(rule=rule.rule):
                self.assertFalse(
                    rule.arguments,
                    f"The route {rule.rule} takes a path parameter.",
                )

        self._hpe_login("hpe_emp_a")
        self.assertHpeNotFound(f"/my/ess/{self.employee_b.id}")
        self.assertHpeNotFound(f"/my/ess/{self.employee_a.id}")

    def test_company_a_officer_cannot_grant_company_b(self):
        employee_b2 = self._hpe_make_employee(
            "HPE Company B Grant", "company.b.grant@example.com", company=self.company_b
        )
        users_before = (
            self.env["res.users"].with_context(active_test=False).search_count([])
        )
        flags_before = (
            self.env["hr.employee"]
            .with_context(active_test=False)
            .search_count([("hpe_portal_enabled", "=", True)])
        )

        self._hpe_login("hpe_officer")
        action = self._rpc(
            "hr.employee",
            "action_hpe_grant_portal_access",
            [[employee_b2.id]],
        )
        self.assertEqual(action["res_model"], "hr.portal.access.wizard")
        self._assert_rpc_access_error(
            "hr.portal.access.wizard",
            "create",
            [{"employee_id": employee_b2.id}],
        )
        with self.assertRaises(AccessError):
            employee_b2.with_user(self.user_officer)._hpe_grant_portal_access(
                send_invitation=False
            )

        self.assertEqual(
            self.env["res.users"].with_context(active_test=False).search_count([]),
            users_before,
        )
        self.assertEqual(
            self.env["hr.employee"]
            .with_context(active_test=False)
            .search_count([("hpe_portal_enabled", "=", True)]),
            flags_before,
        )
        employee_b2.invalidate_recordset()
        self.assertFalse(employee_b2.hpe_portal_enabled)
        self.assertFalse(employee_b2.user_id)

    def test_company_b_employee_sees_only_own_header(self):
        self._hpe_login("hpe_emp_c")

        response = self.url_open("/my/ess", allow_redirects=False)

        self.assertEqual(response.status_code, 200)
        self.assertIn(self.employee_c.name, response.text)
        self.assertIn(self.company_b.name, response.text)
        self.assertNotIn(self.employee_a.name, response.text)
        self.assertNotIn(self.employee_b.name, response.text)
        self.assertNotIn(self.company_a.name, response.text)

    def test_grant_never_sets_parent_id(self):
        employee = self._hpe_make_employee(
            "HPE Isolated Contact", "isolated.contact@example.com"
        )
        self.assertFalse(employee.work_contact_id.parent_id)

        self._hpe_grant(self.user_officer, employee, send_invitation=False)

        employee.invalidate_recordset()
        self.assertTrue(employee.user_id)
        self.assertEqual(employee.user_id.partner_id, employee.work_contact_id)
        self.assertFalse(employee.user_id.partner_id.parent_id)

    def test_shared_partner_not_exposed(self):
        first = self._hpe_make_employee("HPE Shared One", "shared.one@example.com")
        second = self._hpe_make_employee("HPE Shared Two", "shared.two@example.com")
        self._hpe_grant(self.user_officer, first, send_invitation=False)
        self._hpe_grant(self.user_officer, second, send_invitation=False)
        first.invalidate_recordset()
        second.invalidate_recordset()
        user_one = first.user_id
        user_two = second.user_id
        self.assertTrue(user_one and user_two)
        self.assertFalse(user_one.partner_id.parent_id)
        self.assertFalse(user_two.partner_id.parent_id)

        self._hpe_login(user_one.login)
        users = self._rpc("res.users", "search_read", [[], ["id"]])
        self.assertEqual([row["id"] for row in users], [user_one.id])
        self._assert_rpc_access_error("res.users", "read", [[user_two.id], ["id"]])

    def test_wizard_not_listed_for_portal(self):
        access = self.env["ir.model.access"]
        for user in (self.user_a, self.user_customer):
            with self.subTest(user=user.login):
                access_as_user = access.with_user(user)
                self.assertFalse(
                    access_as_user.check(
                        "hr.portal.access.wizard", "read", raise_exception=False
                    )
                )
                self.assertFalse(
                    access_as_user.check("ir.model", "read", raise_exception=False)
                )

        for login in ("hpe_emp_a", "hpe_customer"):
            for model in ("ir.model", "hr.portal.access.wizard"):
                with self.subTest(login=login, model=model):
                    self.assertCallKwDenied(login, model, "search_read", [[]])

    def test_revoked_user_rpc_still_denied(self):
        self.employee_a.with_user(self.user_officer)._hpe_revoke_portal_access()
        self.employee_a.invalidate_recordset()
        self.user_a.invalidate_recordset()
        group = self.env.ref("hr_portal_eg.group_hpe_employee")
        self.assertFalse(self.employee_a.hpe_portal_enabled)
        self.assertNotIn(group, self.user_a.all_group_ids)
        self.assertTrue(self.user_a._is_portal())

        for model in PORTAL_DENIED_MODELS:
            with self.subTest(model=model):
                self.assertCallKwDenied("hpe_emp_a", model, "search_read", [[]])

        self._hpe_login("hpe_emp_a")
        users = self._rpc("res.users", "search_read", [[], ["id"]])
        self.assertEqual([row["id"] for row in users], [self.user_a.id])
        self._assert_rpc_access_error(
            "res.users", "read", [[self.employee_b.user_id.id], ["id"]]
        )
        companies = self._rpc("res.company", "search_read", [[], ["id"]])
        self.assertEqual([row["id"] for row in companies], [self.company_a.id])
